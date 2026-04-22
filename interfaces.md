# docs/interfaces.md — Marey Interface Contracts

Every abstract base class and public interface for every module. Implement exactly these signatures. Do not add parameters, do not change return types, do not rename methods.

All types referenced here are defined in `marey/types/__init__.py`.

---

## retina/ — CaptureBackend

```python
# retina/base.py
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
```

### retina/ Exceptions

```python
# retina/base.py
class CaptureError(Exception): ...
class WindowNotFoundError(Exception): ...
class BackendInitError(Exception): ...
```

---

## sentinel/ — SentinelLoop

```python
# sentinel/loop.py
from marey.types import Frame, ROI
from typing import Callable

class SentinelLoop:

    def __init__(
        self,
        capture_backend: CaptureBackend,
        on_roi_detected: Callable[[list[ROI], Frame], None],
        monitor_id: int = 1,
    ) -> None: ...

    def start(self) -> None:
        """Start sentinel loop on a background thread. Non-blocking."""
        ...

    def stop(self) -> None:
        """Stop sentinel loop. Blocks until thread exits cleanly."""
        ...

    def set_monitor(self, monitor_id: int) -> None:
        """Switch active monitor. Thread-safe."""
        ...

    @property
    def fps(self) -> float:
        """Current measured FPS of sentinel loop."""
        ...

    @property
    def is_running(self) -> bool: ...
```

### sentinel/ Internal Interfaces

```python
# sentinel/diff.py
import numpy as np

def compute_diff(prev: np.ndarray, curr: np.ndarray, threshold: int) -> np.ndarray:
    """Return binary mask of changed pixels. Both arrays must be grayscale."""
    ...

def get_rois_from_diff(
    mask: np.ndarray,
    scale: float,
    min_area: int,
    kernel_size: int,
) -> list[tuple[int, int, int, int]]:
    """Return list of (x, y, w, h) bounding boxes in full-resolution coords."""
    ...
```

```python
# sentinel/classifier.py
from marey.types import ROI, ChangeType

def classify_change(
    prev_frame: np.ndarray,
    curr_frame: np.ndarray,
    roi: ROI,
    prev_roi: ROI | None,
) -> ChangeType:
    """Classify the change type for a detected ROI."""
    ...
```

```python
# sentinel/stability.py

class StabilityGate:

    def __init__(self, required_frames: int) -> None: ...

    def update(self, roi_hash: str) -> bool:
        """Returns True if ROI has been stable for required_frames consecutive frames."""
        ...

    def reset(self, roi_hash: str) -> None:
        """Reset frame count for a given ROI hash."""
        ...
```

---

## cortex/ — SalienceScorer

```python
# cortex/base.py
from marey.types import ROI
import numpy as np

class SalienceScorer(ABC):

    @abstractmethod
    def score(self, crop: np.ndarray, roi: ROI) -> float:
        """Return salience score in range [0.0, 1.0].
        Must complete in under 2ms on CPU."""
        ...

    @abstractmethod
    def batch_score(self, crops: list[np.ndarray], rois: list[ROI]) -> list[float]:
        """Score multiple ROIs. More efficient than calling score() in a loop."""
        ...
```

```python
# cortex/rules.py
import numpy as np
from marey.types import ROI

def apply_rules(crop: np.ndarray, roi: ROI) -> float | None:
    """Apply hardcoded suppression rules.
    Returns 0.0 if ROI is known noise.
    Returns None if rules are inconclusive — pass to scorer."""
    ...
```

---

## fovea/ — Extractor & Preprocessor

```python
# fovea/preprocessor.py
import numpy as np
from marey.types import ContentType

def preprocess(crop: np.ndarray, content_type: ContentType) -> np.ndarray:
    """Apply preprocessing pipeline appropriate for content type.
    - text: adaptive threshold + 2x upscale
    - table: grid detection preprocessing
    - image: contrast normalization
    - unknown: adaptive threshold default"""
    ...

def detect_content_type(crop: np.ndarray) -> ContentType:
    """Heuristic detection of content type from pixel structure."""
    ...
```

```python
# fovea/extractor.py
import numpy as np
from marey.types import ROI, Region

class Extractor:

    def extract(self, crop: np.ndarray, roi: ROI) -> Region:
        """Auto-select extractor, run extraction, return Region.
        Never raises — returns Region with confidence=0.0 on total failure."""
        ...

    def extract_async(
        self,
        crop: np.ndarray,
        roi: ROI,
        callback: Callable[[Region], None],
    ) -> None:
        """Submit extraction to thread pool. Calls callback on completion."""
        ...
```

```python
# fovea/coordinator.py
import numpy as np
from marey.types import ROI

def resolve_coordinates(
    roi: ROI,
    full_frame: np.ndarray,
) -> tuple[int, int, int, int]:
    """2-pass coordinate resolution.
    Pass 1: sentinel bbox (already in roi.x, roi.y, roi.w, roi.h)
    Pass 2: re-analyse full_frame within roi bbox for precise element boundary.
    Returns: (x, y, w, h) in absolute screen coordinates."""
    ...
```

### fovea/ocr/ Interfaces

```python
# fovea/ocr/tesseract.py
import numpy as np

def extract_text(img: np.ndarray, psm: int = 6) -> tuple[str, float]:
    """Returns (text, confidence). confidence in [0.0, 1.0]."""
    ...

def extract_words_with_boxes(img: np.ndarray) -> list[dict]:
    """Returns list of {text, confidence, x, y, w, h} per word."""
    ...
```

```python
# fovea/table.py
import numpy as np

def extract_table(img: np.ndarray) -> tuple[list[list[str]], float]:
    """Detect grid structure and extract cell contents.
    Returns (table_as_2d_list, confidence)."""
    ...
```

---

## atlas/ — WorldModel

```python
# atlas/model.py
from marey.types import Region, ROI
from datetime import datetime

class WorldModel:

    def commit(self, region: Region, enrichment: dict | None = None) -> None:
        """Commit a region to world model. Enrichment is optional spine/ data.
        Low confidence regions are flagged, not rejected."""
        ...

    def delta(self, since: float) -> list[Region]:
        """Return all regions that changed since given Unix timestamp.
        Never returns the full world state."""
        ...

    def snapshot(self) -> dict[str, Region]:
        """Return current full world state as {region_id: Region}.
        Use sparingly — prefer delta()."""
        ...

    def query(self, semantic: str, top_k: int = 5) -> list[Region]:
        """Semantic search over current world state content.
        Returns top_k most relevant regions."""
        ...

    def get_region(self, region_id: str) -> Region | None:
        """Get a specific region by ID. Returns None if not found."""
        ...

    def invalidate(self, region_id: str) -> None:
        """Mark a region as stale. Does not delete — marks for reconciliation."""
        ...

    def reset(self) -> None:
        """Full world model reset. Used by reconciler on catastrophic drift."""
        ...
```

```python
# atlas/reconciler.py

class Reconciler:

    def __init__(self, world_model: WorldModel, capture_backend: CaptureBackend) -> None: ...

    def start(self) -> None:
        """Start background reconciliation loop."""
        ...

    def stop(self) -> None: ...

    def reconcile_now(self) -> dict:
        """Force immediate full-frame reconciliation.
        Returns: {drift_count, corrected_regions, elapsed_ms}"""
        ...
```

---

## nerve/ — EventBus

```python
# nerve/bus.py
from marey.types.events import MareyEvent
from typing import Callable

class EventBus:

    def publish(self, event: MareyEvent) -> None:
        """Publish event to all subscribers. Non-blocking.
        If queue is full: drop event, increment drop counter, emit QueuePressure."""
        ...

    def subscribe(
        self,
        event_type: type[MareyEvent],
        handler: Callable[[MareyEvent], None],
    ) -> str:
        """Subscribe to an event type. Returns subscription_id."""
        ...

    def unsubscribe(self, subscription_id: str) -> None: ...

    def on_pattern(
        self,
        pattern: str,
        handler: Callable[[MareyEvent], None],
        semantic: bool = False,
    ) -> str:
        """Subscribe to regions matching a text pattern.
        semantic=True uses embedding similarity, False uses regex."""
        ...

    async def wait_until(
        self,
        condition: Callable[[MareyEvent], bool],
        timeout_ms: int,
    ) -> MareyEvent | None:
        """Block until condition is met or timeout. Returns None on timeout."""
        ...

    @property
    def queue_depth(self) -> int: ...

    @property
    def drop_count(self) -> int: ...
```

---

## spine/ — AccessibilityBackend

```python
# spine/base.py
from marey.types import ROI
from abc import ABC, abstractmethod

class AccessibilityBackend(ABC):

    @abstractmethod
    def query(self, bbox: tuple[int, int, int, int]) -> dict | None:
        """Query accessibility tree for element at given bbox.
        Returns dict with keys: role, label, value, precise_coords, is_secure.
        Returns None if no element found or app exposes nothing."""
        ...

    @abstractmethod
    def is_secure_field(self, bbox: tuple[int, int, int, int]) -> bool:
        """Returns True if bbox contains a password/secure input field."""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """Returns True if accessibility APIs are available on this platform."""
        ...
```

---

## iris/ — PrivacyLayer

```python
# iris/blacklist.py

class Blacklist:

    def add_window(self, window_id: str | None = None, app_name: str | None = None) -> None:
        """Blacklist a window or app. Either window_id or app_name required."""
        ...

    def is_blacklisted(self, window_id: str | None = None, app_name: str | None = None) -> bool:
        """Check if window or app is blacklisted."""
        ...

    def load_from_config(self) -> None:
        """Load blacklist from config.py IRIS_BLACKLIST_APPS."""
        ...
```

```python
# iris/sanitizer.py
import numpy as np
from marey.types import ROI

def is_safe(roi: ROI, crop: np.ndarray, spine_hint: dict | None) -> bool:
    """Returns True if ROI is safe to extract.
    Checks: blacklist, secure field markers, accessibility role.
    If False: caller must emit PrivacyBlocked and skip extraction."""
    ...
```

---

## lobe/ — ReasoningBackend

```python
# lobe/base.py
from marey.types import ActionPlan, Region
from abc import ABC, abstractmethod

class ReasoningBackend(ABC):

    @abstractmethod
    async def reason(
        self,
        delta: list[Region],
        world_snapshot: dict[str, Region],
        goal: str,
        context_crops: list[tuple[str, bytes]] | None = None,
    ) -> ActionPlan:
        """Given world delta and goal, return an ActionPlan.
        context_crops: list of (region_id, png_bytes) for ambiguous regions only.
        Never receives full screen image."""
        ...

    @abstractmethod
    def confidence(self) -> float:
        """Confidence of last reason() call. Used by hybrid routing."""
        ...
```

---

## reflex/ — ActionExecutor

```python
# reflex/base.py
from marey.types import ActionPlan, ActionStep
from abc import ABC, abstractmethod

class ActionExecutor(ABC):

    @abstractmethod
    async def execute(self, plan: ActionPlan) -> dict:
        """Execute all steps in ActionPlan sequentially.
        Returns: {steps_executed, elapsed_ms, verification_result}"""
        ...

    @abstractmethod
    async def execute_step(self, step: ActionStep) -> bool:
        """Execute a single ActionStep. Returns True on success."""
        ...
```

```python
# reflex/verifier.py
from marey.types import VerificationContract

class Verifier:

    async def verify(
        self,
        contract: VerificationContract,
        capture_backend: CaptureBackend,
    ) -> tuple[bool, dict]:
        """Take verification snapshot and compare against contract.
        Returns (matched, diff_details)."""
        ...
```

---

## lens/ — Public SDK

```python
# lens/marey.py
from marey.types import Region, ActionPlan

class Marey:
    """The only class external agents interact with."""

    def __init__(self, config_path: str | None = None) -> None: ...

    def start(self) -> None:
        """Start all internal systems. Blocks until ready."""
        ...

    def stop(self) -> None:
        """Graceful shutdown of all systems."""
        ...

    def on(self, event_type: str, handler: Callable) -> str:
        """Subscribe to a named event type. Returns subscription_id."""
        ...

    def on_pattern(self, pattern: str, handler: Callable, semantic: bool = False) -> str:
        """Subscribe to regions matching a pattern."""
        ...

    async def wait_until(self, contains: str, timeout_ms: int = 10000) -> Region | None:
        """Block until any region matches contains string. Returns matching Region."""
        ...

    async def extract(self, region: tuple[int, int, int, int]) -> Region:
        """One-shot high-res extraction of a specific screen region."""
        ...

    def stream(self, fps: int = 5) -> AsyncIterator[list[Region]]:
        """Stream delta regions at given FPS. Yields only changed regions."""
        ...

    @property
    def world(self) -> WorldModelProxy:
        """Access to world model queries."""
        ...


class WorldModelProxy:
    """Thin proxy over atlas/WorldModel exposed via lens/."""

    def snapshot(self) -> dict[str, Region]: ...
    def delta(self, since: float) -> list[Region]: ...
    def query(self, semantic: str, top_k: int = 5) -> list[Region]: ...
```
