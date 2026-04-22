import cv2
import time
import threading
import numpy as np
from typing import Callable
from concurrent.futures import ThreadPoolExecutor

from marey.types import ROI, Frame
from marey.retina.base import CaptureBackend
from marey.config import get_config
from marey.sentinel.diff import compute_diff, get_rois_from_diff
from marey.sentinel.stability import StabilityGate

class SentinelLoop:
    def __init__(self, capture_backend: CaptureBackend, on_roi_detected: Callable[[list[ROI], Frame], None]):
        self.capture_backend = capture_backend
        self.on_roi_detected = on_roi_detected
        self.config = get_config()
        self.gate = StabilityGate(stability_frames=self.config.SENTINEL_STABILITY_FRAMES)

        self._running = False
        self._thread: threading.Thread | None = None
        self._prev_frame_gray: np.ndarray | None = None
        self._monitor_id = self.config.RETINA_DEFAULT_MONITOR
        self._fps = 0.0
        self._executor = ThreadPoolExecutor(max_workers=1)

    @property
    def fps(self) -> float:
        return self._fps

    @property
    def is_running(self) -> bool:
        return self._running

    def set_monitor(self, monitor_id: int) -> None:
        self._monitor_id = monitor_id

    def start(self):
        if self._running:
            return
        self._running = True
        self.capture_backend.start()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        self.capture_backend.stop()
        self._executor.shutdown(wait=False)

    def _loop(self):
        last_change_time = time.time()
        frames_this_second = 0
        last_fps_time = time.time()

        while self._running:
            loop_start = time.time()

            try:
                frame: Frame = self.capture_backend.capture(monitor_id=self._monitor_id)
            except Exception as e:
                time.sleep(0.1)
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
                    min_area=self.config.SENTINEL_MIN_ROI_AREA,
                    scale_factor=self.config.SENTINEL_SCALE,
                    dilation_kernel=self.config.SENTINEL_DILATION_KERNEL
                )

                stable_rois, disappeared_rois = self.gate.process_frame(
                    frame_id=frame.id,
                    timestamp=frame.timestamp,
                    new_rois=raw_bboxes,
                    full_frame=frame.pixels
                )

                all_changes = stable_rois + disappeared_rois
                if all_changes:
                    last_change_time = time.time()
                    # Fire callback off-thread so the loop does not block
                    self._executor.submit(self.on_roi_detected, all_changes, frame)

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
                time.sleep(sleep_time)
