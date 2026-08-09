import pytest
import numpy as np
import cv2
import time
import threading
import hashlib

from marey.sentinel import compute_diff, get_rois_from_diff, StabilityGate, SentinelLoop, classify_change
from marey.retina.base import CaptureBackend
from marey.types import Frame, ChangeType

def _hash(crop):
    return hashlib.md5(crop.tobytes()).hexdigest()

def test_diff_detects_change():
    f1 = np.zeros((100, 100), dtype=np.uint8)
    f2 = np.zeros((100, 100), dtype=np.uint8)
    cv2.rectangle(f2, (10, 10), (50, 50), 255, -1)

    mask = compute_diff(f1, f2, threshold=25)
    assert np.any(mask > 0)
    assert mask[20, 20] == 255
    assert mask[0, 0] == 0

def test_diff_stable_frame_is_zero():
    f1 = np.ones((100, 100), dtype=np.uint8) * 100
    mask = compute_diff(f1, f1, threshold=25)
    assert np.all(mask == 0)

def test_contours_scale_correctly():
    mask = np.zeros((100, 100), dtype=np.uint8)
    cv2.rectangle(mask, (10, 10), (30, 30), 255, -1)
    full_frame = np.zeros((200, 200, 3), dtype=np.uint8)

    rois = get_rois_from_diff(mask, full_frame=full_frame, min_area=10, scale_factor=0.5, dilation_kernel=1)
    assert len(rois) == 1
    x, y, w, h, pixel_hash = rois[0]
    assert x == 20
    assert y == 20

def test_stability_gate_requires_n_frames():
    gate = StabilityGate(required_frames=3)
    full_frame = np.zeros((200, 200, 3), dtype=np.uint8)
    cv2.rectangle(full_frame, (10, 10), (50, 50), (255, 255, 255), -1)
    crop = full_frame[10:50, 10:50]
    roi_hash = _hash(crop)

    rois = [(10, 10, 40, 40, roi_hash)]

    stable, disappeared = gate.process_frame("f1", 0.1, rois)
    assert len(stable) == 0

    stable, disappeared = gate.process_frame("f2", 0.2, rois)
    assert len(stable) == 0

    stable, disappeared = gate.process_frame("f3", 0.3, rois)
    assert len(stable) == 1
    assert stable[0].change_type == ChangeType.appeared

def test_temporal_gate_resets_on_disappear():
    gate = StabilityGate(required_frames=2)
    full_frame = np.zeros((200, 200, 3), dtype=np.uint8)
    cv2.rectangle(full_frame, (10, 10), (50, 50), (255, 255, 255), -1)
    crop = full_frame[10:50, 10:50]
    roi_hash = _hash(crop)

    rois = [(10, 10, 40, 40, roi_hash)]

    gate.process_frame("f1", 0.1, rois)
    stable, disappeared = gate.process_frame("f2", 0.2, rois)
    assert len(stable) == 1

    stable, disappeared = gate.process_frame("f3", 0.3, [])
    assert len(stable) == 0
    assert len(disappeared) == 1
    assert disappeared[0].change_type == ChangeType.disappeared

    stable, disappeared = gate.process_frame("f4", 0.4, rois)
    assert len(stable) == 0

def test_change_classifier_appeared():
    assert classify_change("roi_1", "test", None) == ChangeType.appeared
    assert classify_change("roi_1", "test", []) == ChangeType.appeared

def test_change_classifier_disappeared():
    assert classify_change("roi_1", "", ["old_val"]) == ChangeType.disappeared

class MockBackend(CaptureBackend):
    def start(self): pass
    def stop(self): pass
    def list_monitors(self): return []
    def list_windows(self): return []
    def capture_window(self, win): pass
    def capture(self, monitor_id=1):
        return Frame(pixels=np.zeros((100, 100, 3), dtype=np.uint8), resolution=(100,100), timestamp=time.time())

@pytest.mark.asyncio
async def test_sentinel_loop_starts_and_stops():
    """start() is async (fixes Windows mss/GDI thread constraint).
    No background thread — sentinel runs in the event loop."""
    cb_called = threading.Event()
    def cb(rois, frame):
        cb_called.set()

    loop = SentinelLoop(capture_backend=MockBackend(), on_roi_detected=cb)
    assert loop.is_running is False

    await loop.start()
    assert loop.is_running is True

    loop.stop()
    assert loop.is_running is False