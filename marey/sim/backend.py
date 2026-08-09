import cv2
import numpy as np
import time
from marey.types import Frame, MonitorInfo
from marey.retina.base import CaptureBackend, CaptureError


class SimulatedBackend(CaptureBackend):
    """
    Capture backend that serves synthetic frames from a scripted scene.

    frame_sequence is a list of scene_name strings — each call to capture()
    advances through the list and renders the corresponding scene.
    Call reset() to restart from the beginning.
    """

    def __init__(self, frame_sequence: list[str] | None = None, resolution: tuple[int, int] = (1920, 1080)):
        from marey.sim.scenarios import scenes
        self._scenes = scenes
        self._sequence = frame_sequence or ["blank_desktop"]
        self._index = 0
        self._resolution = resolution
        self._started = False

    def start(self) -> None:
        self._started = True

    def stop(self) -> None:
        self._started = False
        self._index = 0

    def reset(self, frame_sequence: list[str] | None = None) -> None:
        self._index = 0
        if frame_sequence is not None:
            self._sequence = frame_sequence

    def list_monitors(self) -> list[MonitorInfo]:
        w, h = self._resolution
        return [MonitorInfo(id=1, width=w, height=h, scale_factor=1.0, is_primary=True)]

    def list_windows(self) -> list[dict[str, str]]:
        return [{"window_id": "sim", "title": "Simulated Desktop", "app_name": "marey-sim"}]

    def capture_window(self, window_id: str) -> Frame:
        return self.capture()

    def capture(self, monitor_id: int = 1) -> Frame:
        if not self._started:
            raise CaptureError("Backend not started. Call start() first.")

        if self._index >= len(self._sequence):
            self._index = len(self._sequence) - 1

        scene_name = self._sequence[self._index]
        self._index += 1

        pixels = render_scene(scene_name, self._resolution, self._scenes)
        return Frame(
            pixels=pixels,
            resolution=self._resolution,
            timestamp=time.time(),
            monitor_id=monitor_id,
        )

    @property
    def current_scene(self) -> str:
        idx = min(self._index, len(self._sequence) - 1) if self._sequence else 0
        return self._sequence[idx] if self._sequence else "blank_desktop"

    @property
    def advance_count(self) -> int:
        return self._index

    def __len__(self) -> int:
        return len(self._sequence)


def render_scene(name: str, resolution: tuple[int, int], scene_registry: dict | None = None) -> np.ndarray:
    """
    Render a named scene to a BGR numpy array.
    Scenes draw basic shapes to simulate UI elements.
    """
    from marey.sim.scenarios import render_scene as _render
    if scene_registry:
        return _render(name, resolution, scene_registry)
    return _render(name, resolution, {})
