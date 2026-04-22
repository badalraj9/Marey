from abc import ABC, abstractmethod
from marey.types import Frame, MonitorInfo

class CaptureBackend(ABC):

    @abstractmethod
    def capture(self, monitor_id: int = 1) -> Frame:
        """Capture full frame from monitor. Blocks until frame is ready.
        Raises: CaptureError if monitor_id is invalid or capture fails."""
        ...

    @abstractmethod
    def capture_window(self, window_id: str) -> Frame:
        """Capture frame from a specific window by handle.
        Raises: WindowNotFoundError if window_id is invalid."""
        ...

    @abstractmethod
    def list_monitors(self) -> list[MonitorInfo]:
        """Return all available monitors with their properties."""
        ...

    @abstractmethod
    def list_windows(self) -> list[dict[str, str]]:
        """Return list of dicts with keys: window_id, title, app_name."""
        ...

    @abstractmethod
    def start(self) -> None:
        """Initialize capture backend. Must be called before capture()."""
        ...

    @abstractmethod
    def stop(self) -> None:
        """Release all capture resources."""
        ...

class CaptureError(Exception):
    pass

class WindowNotFoundError(Exception):
    pass
