import asyncio
import cv2
import time
import numpy as np
from typing import Callable

from marey.types import ROI, Frame
from marey.retina.base import CaptureBackend
from marey.config import get_config
from marey.sentinel.diff import compute_diff, get_rois_from_diff
from marey.sentinel.stability import StabilityGate


class SentinelLoop:
    """
    Async sentinel that runs capture in the event loop instead of a background thread.
    This fixes the mss Windows threading issue.
    """
    
    def __init__(self, capture_backend: CaptureBackend, on_roi_detected: Callable[[list[ROI], Frame], None]):
        self.capture_backend = capture_backend
        self.on_roi_detected = on_roi_detected
        self.config = get_config()
        self.gate = StabilityGate(required_frames=self.config.SENTINEL_STABILITY_FRAMES)

        self._running = False
        self._prev_frame_gray: np.ndarray | None = None
        self._monitor_id = self.config.RETINA_DEFAULT_MONITOR
        self._fps = 0.0
        self._last_capture_time = 0.0

    @property
    def fps(self) -> float:
        return self._fps

    @property
    def is_running(self) -> bool:
        return self._running

    def set_monitor(self, monitor_id: int) -> None:
        self._monitor_id = monitor_id

    async def start(self):
        """Start the sentinel (initializes capture backend)."""
        if self._running:
            return
        self._running = True
        self.capture_backend.start()

    def stop(self):
        """Stop the sentinel."""
        self._running = False
        self.capture_backend.stop()

    async def run_async(self):
        """
        Run the sentinel in the async event loop.
        """
        if not self._running:
            await self.start()

        frames_this_second = 0
        last_fps_time = time.time()
        last_change_time = time.time()

        while self._running:
            loop_start = time.time()

            try:
                frame: Frame = self.capture_backend.capture(monitor_id=self._monitor_id)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning("Sentinel capture error: %s", e)
                await asyncio.sleep(0.1)
                continue

            gray = cv2.cvtColor(frame.pixels, cv2.COLOR_BGR2GRAY)

            if self.config.SENTINEL_SCALE < 1.0:
                h, w = gray.shape
                new_size = (int(w * self.config.SENTINEL_SCALE), int(h * self.config.SENTINEL_SCALE))
                scaled = cv2.resize(gray, new_size, interpolation=cv2.INTER_LINEAR)
            else:
                scaled = gray

            if self._prev_frame_gray is not None:
                mask = compute_diff(self._prev_frame_gray, scaled, threshold=self.config.SENTINEL_DIFF_THRESHOLD)
                raw_bboxes = get_rois_from_diff(
                    mask,
                    full_frame=frame.pixels,
                    min_area=self.config.SENTINEL_MIN_ROI_AREA,
                    scale_factor=self.config.SENTINEL_SCALE,
                    dilation_kernel=self.config.SENTINEL_DILATION_KERNEL
                )

                if raw_bboxes:
                    print(f"[DIFF] {len(raw_bboxes)} raw bboxes found", flush=True)

                stable_rois, disappeared_rois = self.gate.process_frame(
                    frame_id=frame.id,
                    timestamp=frame.timestamp,
                    new_rois=raw_bboxes
                )

                if stable_rois or disappeared_rois:
                    print(f"[GATE] {len(stable_rois)} stable, {len(disappeared_rois)} disappeared", flush=True)

                all_changes = stable_rois + disappeared_rois
                if all_changes:
                    last_change_time = time.time()
                    self.on_roi_detected(all_changes, frame)

            self._prev_frame_gray = scaled

            frames_this_second += 1
            if time.time() - last_fps_time >= 1.0:
                self._fps = frames_this_second / (time.time() - last_fps_time)
                frames_this_second = 0
                last_fps_time = time.time()

            idle_duration = time.time() - last_change_time
            target_fps = self.config.SENTINEL_IDLE_FPS if idle_duration > self.config.SENTINEL_IDLE_TIMEOUT_S else self.config.SENTINEL_MAX_FPS

            target_frame_time = 1.0 / target_fps
            elapsed = time.time() - loop_start
            sleep_time = target_frame_time - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)