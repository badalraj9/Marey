from marey.types import ROI
from marey.config import get_config
from marey.cortex.base import SalienceScorer
from marey.cortex.rules import apply_rules, classify_element

def score(crop, roi: ROI) -> float:
    """Compute salience score.
    Returns 0.0-1.0. Runs in under 2ms on CPU."""
    config = get_config()
    result = apply_rules(crop, roi)
    if result is not None:
        return result
    return config.CORTEX_SALIENCE_THRESHOLD

def batch_score(crops: list, rois: list[ROI]) -> list[float]:
    """Score multiple ROIs efficiently."""
    return [score(c, r) for c, r in zip(crops, rois)]

__all__ = [
    "SalienceScorer",
    "score",
    "batch_score",
    "apply_rules",
    "classify_element",
]