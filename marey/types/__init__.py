from enum import Enum
from dataclasses import dataclass, field
from typing import Any
import uuid
import time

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

BBox = tuple[int, int, int, int]   # (x, y, w, h)
Crop = Any                         # np.ndarray
Coords = tuple[int, int]           # (x, y)

@dataclass
class MonitorInfo:
    id: int
    width: int
    height: int
    scale_factor: float
    is_primary: bool
    left: int = 0
    top: int = 0

@dataclass
class Frame:
    pixels: Any            # np.ndarray shape (H, W, 3), dtype uint8, BGR
    resolution: tuple[int, int]
    timestamp: float
    monitor_id: int = 1
    window_id: str | None = None
    scale_factor: float = 1.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        if self.pixels is None:
            raise ValueError("Frame.pixels cannot be None")

@dataclass
class ROI:
    x: int
    y: int
    w: int
    h: int
    frame_id: str
    change_type: ChangeType
    sentinel_score: float         # pixel diff magnitude [0.0, 1.0]
    timestamp: float
    salience_score: float = 0.0
    pixel_hash: str = ""
    consecutive_frames: int = 1
    element_type: str = "unknown"  # button, input, text, image, unknown
    role: str | None = None       # semantic role: submit, cancel, nav, etc.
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
    content: str
    content_type: ContentType
    confidence: float
    coords: tuple[int, int, int, int]
    last_changed: float
    precise_coords: tuple[int, int, int, int] | None = None
    label: str | None = None
    role: str | None = None
    is_secure: bool = False
    is_blacklisted: bool = False
    is_flagged: bool = False
    history: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        assert 0.0 <= self.confidence <= 1.0, "confidence out of range"
        if len(self.history) > 10:
            self.history = self.history[-10:]

    @property
    def action_coords(self) -> tuple[int, int, int, int]:
        return self.precise_coords if self.precise_coords else self.coords

@dataclass
class ActionStep:
    action: ActionType
    description: str
    target: tuple[int, int] | None = None
    value: str | None = None
    delay_ms: int = 0

@dataclass
class VerificationContract:
    region_coords: tuple[int, int, int, int]
    timeout_ms: int = 5000
    expected_content: str | None = None
    expected_role: str | None = None
    content_contains: str | None = None
    disappeared: bool = False
    appeared: bool = False
    fuzzy_threshold: float = 0.85

@dataclass
class ActionPlan:
    goal_id: str
    analysis: str
    confidence: float
    steps: list[ActionStep]
    expected_result: VerificationContract
    verify_region: tuple[int, int, int, int]
    created_at: float = field(default_factory=time.time)
    fallback: str | None = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __post_init__(self):
        assert 0.0 <= self.confidence <= 1.0, "confidence out of range"
        assert len(self.steps) > 0, "ActionPlan must have at least one step"

@dataclass
class TaskContext:
    goal: str
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    completed_steps: list[ActionStep] = field(default_factory=list)
    failed_steps: list[tuple[ActionStep, str]] = field(default_factory=list)
    replan_count: int = 0
    started_at: float = field(default_factory=time.time)

@dataclass
class LobeDelta:
    task: TaskContext
    delta: list[Region]
    relevant_world: list[Region]
    last_plan: ActionPlan | None = None
    screenshot_crop: bytes | None = None


__all__ = [
    "ChangeType", "ContentType", "ActionType", "BackendType",
    "MonitorInfo", "Frame", "ROI", "Region",
    "ActionStep", "ActionPlan", "VerificationContract",
    "TaskContext", "LobeDelta",
    "BBox", "Crop", "Coords",
]
