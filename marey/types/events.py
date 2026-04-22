from dataclasses import dataclass, field
import time
import uuid

@dataclass
class MareyEvent:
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
    drift_regions: list[str] = field(default_factory=list)
    drift_fraction: float = 0.0

@dataclass
class PrivacyBlocked(MareyEvent):
    window_id: str = ""
    reason: str = ""
