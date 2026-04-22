# docs/types.md — Marey Shared Types Specification

All types in `marey/types/__init__.py`. No logic. No methods beyond `__post_init__` validation. Import from here universally.

---

## Enums

```python
from enum import Enum, auto

class ChangeType(str, Enum):
    appeared    = "appeared"      # region detected for first time
    disappeared = "disappeared"   # region no longer on screen
    modified    = "modified"      # region content changed
    moved       = "moved"         # region at new coordinates, same content

class ContentType(str, Enum):
    text        = "text"
    table       = "table"
    image       = "image"
    form_field  = "form_field"
    button      = "button"
    unknown     = "unknown"

class ActionType(str, Enum):
    click       = "click"
    type        = "type"
    scroll      = "scroll"
    hotkey      = "hotkey"
    wait        = "wait"          # wait delay_ms before next step

class BackendType(str, Enum):
    claude_api  = "claude_api"
    local_vlm   = "local_vlm"
    hybrid      = "hybrid"
```

---

## Core Dataclasses

```python
from dataclasses import dataclass, field
from typing import Any
import uuid
import time

@dataclass
class MonitorInfo:
    id: int
    width: int
    height: int
    scale_factor: float
    is_primary: bool
    left: int = 0          # x offset from virtual screen origin
    top: int = 0           # y offset from virtual screen origin


@dataclass
class Frame:
    pixels: Any            # np.ndarray shape (H, W, 3), dtype uint8, BGR
    resolution: tuple[int, int]   # (width, height) native pixels
    timestamp: float              # Unix timestamp
    monitor_id: int = 1
    window_id: str | None = None  # set if per-window capture
    scale_factor: float = 1.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        if self.pixels is None:
            raise ValueError("Frame.pixels cannot be None")


@dataclass
class ROI:
    x: int                        # absolute screen x (top-left)
    y: int                        # absolute screen y (top-left)
    w: int                        # width in native pixels
    h: int                        # height in native pixels
    frame_id: str
    change_type: ChangeType
    sentinel_score: float         # pixel diff magnitude [0.0, 1.0]
    timestamp: float
    salience_score: float = 0.0   # filled by cortex/
    pixel_hash: str = ""          # MD5 of crop, filled by sentinel/
    consecutive_frames: int = 1   # frames this change has been sustained
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        assert 0.0 <= self.sentinel_score <= 1.0, "sentinel_score out of range"
        assert self.w > 0 and self.h > 0, "ROI dimensions must be positive"

    @property
    def bbox(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    @property
    def area(self) -> int:
        return self.w * self.h


@dataclass
class Region:
    roi_id: str
    content: str                          # extracted text or structured content
    content_type: ContentType
    confidence: float                     # extraction confidence [0.0, 1.0]
    coords: tuple[int, int, int, int]     # (x, y, w, h) sentinel-derived
    last_changed: float                   # Unix timestamp
    precise_coords: tuple[int, int, int, int] | None = None  # 2-pass refined
    label: str | None = None              # semantic label from spine/
    role: str | None = None               # accessibility role from spine/
    is_secure: bool = False               # password field detected by iris/
    is_blacklisted: bool = False          # blocked by iris/
    is_flagged: bool = False              # low confidence, not committed
    history: list[str] = field(default_factory=list)   # previous content values
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        assert 0.0 <= self.confidence <= 1.0, "confidence out of range"
        if len(self.history) > 10:
            self.history = self.history[-10:]   # enforce cap

    @property
    def action_coords(self) -> tuple[int, int, int, int]:
        """Returns precise_coords if available, else coords. Use for action targeting."""
        return self.precise_coords if self.precise_coords else self.coords


@dataclass
class ActionStep:
    action: ActionType
    description: str
    target: tuple[int, int] | None = None   # absolute screen coords for click/scroll
    value: str | None = None                # text for type, key combo for hotkey
    delay_ms: int = 0                       # wait before this step


@dataclass
class VerificationContract:
    region_coords: tuple[int, int, int, int]
    timeout_ms: int = 5000
    expected_content: str | None = None
    expected_role: str | None = None
    content_contains: str | None = None     # substring match (looser than exact)
    disappeared: bool = False               # region should no longer exist
    appeared: bool = False                  # region should newly exist
    fuzzy_threshold: float = 0.85           # similarity threshold for fuzzy match


@dataclass
class ActionPlan:
    goal_id: str
    analysis: str                           # reasoning model's interpretation
    confidence: float                       # model confidence in this plan
    steps: list[ActionStep]
    expected_result: VerificationContract
    verify_region: tuple[int, int, int, int]
    created_at: float = field(default_factory=time.time)
    fallback: str | None = None             # instruction to lobe/ if verify fails
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        assert 0.0 <= self.confidence <= 1.0, "confidence out of range"
        assert len(self.steps) > 0, "ActionPlan must have at least one step"
```

---

## Events

All events inherit from `MareyEvent`. All events live in `marey/types/events.py`.

```python
# marey/types/events.py
from dataclasses import dataclass, field
import time
import uuid

@dataclass
class MareyEvent:
    """Base class for all Marey events."""
    timestamp: float = field(default_factory=time.time)
    source_module: str = ""
    session_id: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class RegionChanged(MareyEvent):
    roi_id: str = ""
    region_id: str = ""
    old_content: str = ""
    new_content: str = ""
    salience_score: float = 0.0
    coords: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class RegionAppeared(MareyEvent):
    roi_id: str = ""
    region_id: str = ""
    content: str = ""
    content_type: str = ""
    coords: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class RegionDisappeared(MareyEvent):
    region_id: str = ""
    last_known_content: str = ""
    coords: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class RegionMoved(MareyEvent):
    region_id: str = ""
    old_coords: tuple[int, int, int, int] = (0, 0, 0, 0)
    new_coords: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class PatternMatched(MareyEvent):
    pattern_name: str = ""
    region_id: str = ""
    matched_content: str = ""
    coords: tuple[int, int, int, int] = (0, 0, 0, 0)


@dataclass
class GoalConditionMet(MareyEvent):
    goal_id: str = ""
    region_id: str = ""
    matched_content: str = ""
    elapsed_ms: float = 0.0


@dataclass
class GoalConditionTimeout(MareyEvent):
    goal_id: str = ""
    timeout_ms: int = 0
    last_state: str = ""


@dataclass
class ActionPlanExecuted(MareyEvent):
    goal_id: str = ""
    plan_id: str = ""
    steps_executed: int = 0
    elapsed_ms: float = 0.0


@dataclass
class VerificationFailed(MareyEvent):
    goal_id: str = ""
    plan_id: str = ""
    expected: str = ""
    actual: str = ""
    delta: str = ""


@dataclass
class QueuePressure(MareyEvent):
    queue_depth: int = 0
    drop_policy: str = "drop_newest"
    dropped_count: int = 0


@dataclass
class WorldModelDrift(MareyEvent):
    drift_regions: list[str] = field(default_factory=list)   # region_ids that drifted
    drift_fraction: float = 0.0


@dataclass
class PrivacyBlocked(MareyEvent):
    window_id: str = ""
    reason: str = ""   # "blacklisted_app" | "secure_field" | "blacklisted_title"
    # NOTE: never includes content of blocked region
```

---

## Type Aliases

```python
# marey/types/__init__.py — additional aliases
BBox = tuple[int, int, int, int]   # (x, y, w, h) — use this everywhere
Crop = Any                          # np.ndarray, avoids numpy import in types/
Coords = tuple[int, int]            # (x, y) for action targeting
```

---

## Validation Rules

These are enforced in `__post_init__` of each dataclass:

| Type | Rule |
|---|---|
| `Frame.pixels` | Must not be None |
| `ROI.sentinel_score` | Must be in [0.0, 1.0] |
| `ROI.w, ROI.h` | Must be > 0 |
| `Region.confidence` | Must be in [0.0, 1.0] |
| `Region.history` | Capped at 10 entries |
| `ActionPlan.confidence` | Must be in [0.0, 1.0] |
| `ActionPlan.steps` | Must have at least 1 step |
