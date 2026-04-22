import pytest
import numpy as np
import cv2
import time
import threading

from marey.sentinel import compute_diff, get_rois_from_diff, StabilityGate, SentinelLoop, classify_change
from marey.retina.base import CaptureBackend
from marey.types import Frame, ChangeType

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

    rois = get_rois_from_diff(mask, min_area=10, scale_factor=0.5, dilation_kernel=1)
    assert len(rois) == 1
    x, y, w, h = rois[0]
    assert x == 20
    assert y == 20

def test_stability_gate_requires_n_frames():
    gate = StabilityGate(stability_frames=3)
    full_frame = np.zeros((200, 200, 3), dtype=np.uint8)
    cv2.rectangle(full_frame, (10, 10), (50, 50), (255, 255, 255), -1)

    rois = [(10, 10, 40, 40)]

    stable, disappeared = gate.process_frame("f1", 0.1, rois, full_frame)
    assert len(stable) == 0

    stable, disappeared = gate.process_frame("f2", 0.2, rois, full_frame)
    assert len(stable) == 0

    stable, disappeared = gate.process_frame("f3", 0.3, rois, full_frame)
    assert len(stable) == 1
    assert stable[0].change_type == "appeared"

def test_temporal_gate_resets_on_disappear():
    gate = StabilityGate(stability_frames=2)
    full_frame = np.zeros((200, 200, 3), dtype=np.uint8)
    rois = [(10, 10, 40, 40)]

    gate.process_frame("f1", 0.1, rois, full_frame)
    stable, disappeared = gate.process_frame("f2", 0.2, rois, full_frame)
    assert len(stable) == 1

    stable, disappeared = gate.process_frame("f3", 0.3, [], full_frame)
    assert len(stable) == 0
    assert len(disappeared) == 1
    assert disappeared[0].change_type == "disappeared"

    stable, disappeared = gate.process_frame("f4", 0.4, rois, full_frame)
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

def test_sentinel_loop_starts_and_stops():
    cb_called = threading.Event()
    def cb(rois, frame):
        cb_called.set()

    loop = SentinelLoop(capture_backend=MockBackend(), on_roi_detected=cb)
    loop.start()
    assert loop.is_running is True
    assert loop._thread is not None
    time.sleep(0.1)
    loop.stop()
    assert loop.is_running is False
