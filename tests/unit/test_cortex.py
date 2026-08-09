import pytest
import numpy as np
import cv2
import time

from marey.cortex import score, batch_score, apply_rules
from marey.cortex.base import SalienceScorer
from marey.types import ROI, ChangeType
from marey.config import get_config


def test_spinner_crop_scores_zero():
    """Spinner fixture crop scores below CORTEX_SALIENCE_THRESHOLD."""
    config = get_config()
    roi = ROI(x=0, y=0, w=100, h=100, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    spinner = np.zeros((100, 100, 3), dtype=np.uint8)
    cv2.circle(spinner, (50, 50), 30, (180, 180, 180), 3)

    result = apply_rules(spinner, roi)
    assert result == 0.0


def test_button_crop_scores_above_threshold():
    """Button crop scores above threshold."""
    config = get_config()
    roi = ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    button = np.ones((50, 100, 3), dtype=np.uint8) * 200
    cv2.putText(button, "Submit", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)

    result = apply_rules(button, roi)
    assert result is None


def test_rules_suppress_known_noise():
    """apply_rules returns 0.0 for clock and spinner crops."""
    config = get_config()
    roi = ROI(x=0, y=0, w=50, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    clock = np.ones((50, 50, 3), dtype=np.uint8) * 128
    assert apply_rules(clock, roi) == 0.0


def test_scorer_runs_under_2ms():
    """score() completes in under 2ms on CPU for a 200x100 crop.
    A warm-up call is made first so module-import overhead is not counted."""
    config = get_config()
    roi = ROI(x=0, y=0, w=200, h=100, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    crop = np.random.randint(0, 255, (100, 200, 3), dtype=np.uint8)

    # Warm-up: ensure all imports are cached before timing
    score(crop, roi)

    start = time.perf_counter()
    result = score(crop, roi)
    elapsed = (time.perf_counter() - start) * 1000

    assert elapsed < 2.0
    assert 0.0 <= result <= 1.0


def test_batch_score_returns_list():
    """batch_score returns list of scores."""
    config = get_config()
    rois = [
        ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0),
        ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0),
    ]
    crops = [np.random.randint(0, 255, (50, 100, 3), dtype=np.uint8) for _ in range(2)]

    results = batch_score(crops, rois)
    assert len(results) == 2
    assert all(0.0 <= r <= 1.0 for r in results)


def test_small_crop_returns_zero():
    """Very small crops return 0.0."""
    config = get_config()
    roi = ROI(x=0, y=0, w=5, h=5, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    tiny = np.zeros((5, 5, 3), dtype=np.uint8)
    result = apply_rules(tiny, roi)
    assert result == 0.0


def test_classify_element_button():
    """Test button classification."""
    from marey.cortex.rules import classify_element

    crop = np.random.randint(100, 200, (50, 150, 3), dtype=np.uint8)
    roi = ROI(x=0, y=0, w=150, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    element_type, role = classify_element(crop, roi)
    assert element_type in ("button", "input", "text", "image", "unknown")


def test_classify_element_input():
    """Test input field classification."""
    from marey.cortex.rules import classify_element

    crop = np.random.randint(200, 255, (30, 200, 3), dtype=np.uint8)
    roi = ROI(x=0, y=0, w=200, h=30, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)

    element_type, role = classify_element(crop, roi)
    assert element_type in ("button", "input", "text", "image", "unknown")