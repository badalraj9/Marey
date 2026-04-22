import mss
import mss.tools
import numpy as np
import time
from typing import Any

from marey.types import Frame, MonitorInfo
from marey.retina.base import CaptureBackend, CaptureError, WindowNotFoundError

class MssBackend(CaptureBackend):
    def __init__(self):
        self.sct: mss.mss | None = None
        self._monitors: list[MonitorInfo] | None = None

    def start(self) -> None:
        if self.sct is None:
            self.sct = mss.mss()
            self._monitors = self.list_monitors()

    def stop(self) -> None:
        if self.sct is not None:
            self.sct.close()
            self.sct = None
            self._monitors = None

    def list_monitors(self) -> list[MonitorInfo]:
        if self.sct is None:
            with mss.mss() as temp_sct:
                monitors = temp_sct.monitors
        else:
            monitors = self.sct.monitors

        res = []
        # mss.monitors[0] is a combined screen of all monitors
        # mss.monitors[1...] are individual monitors
        for idx, mon in enumerate(monitors[1:], start=1):
            res.append(
                MonitorInfo(
                    id=idx,
                    width=mon["width"],
                    height=mon["height"],
                    scale_factor=1.0,  # default, logic to query OS scale factor would go here
                    is_primary=(idx == 1),
                    left=mon["left"],
                    top=mon["top"]
                )
            )
        return res

    def capture(self, monitor_id: int = 1) -> Frame:
        if self.sct is None:
            raise CaptureError("Backend not started. Call start() first.")

        if monitor_id < 1 or monitor_id >= len(self.sct.monitors):
             raise CaptureError(f"Invalid monitor_id: {monitor_id}")

        monitor = self.sct.monitors[monitor_id]
        try:
            sct_img = self.sct.grab(monitor)
            # mss captures as BGRA, convert to BGR to match our spec
            pixels = np.array(sct_img)[..., :3]

            return Frame(
                pixels=pixels,
                resolution=(monitor["width"], monitor["height"]),
                timestamp=time.time(),
                monitor_id=monitor_id,
            )
        except Exception as e:
            raise CaptureError(f"Failed to capture monitor {monitor_id}: {str(e)}")

    def list_windows(self) -> list[dict[str, str]]:
        # Not easily supported by pure mss across platforms without OS specific libs.
        # Returning empty list as a stub for this MVP.
        return []

    def capture_window(self, window_id: str) -> Frame:
        raise WindowNotFoundError(f"Window capture not implemented in pure mss backend.")
