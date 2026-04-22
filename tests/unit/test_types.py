import pytest
from marey.types import ROI, ChangeType, Region, ContentType, Frame
import numpy as np

def test_roi_validation():
    with pytest.raises(AssertionError):
        ROI(x=0, y=0, w=100, h=100, frame_id="f1", change_type=ChangeType.modified, sentinel_score=1.5, timestamp=0.0)

    with pytest.raises(AssertionError):
        ROI(x=0, y=0, w=-10, h=100, frame_id="f1", change_type=ChangeType.modified, sentinel_score=0.5, timestamp=0.0)

    roi = ROI(x=0, y=0, w=100, h=100, frame_id="f1", change_type=ChangeType.modified, sentinel_score=0.5, timestamp=0.0)
    assert roi.area == 10000

def test_region_history_cap():
    region = Region(roi_id="r1", content="test", content_type=ContentType.text, confidence=1.0, coords=(0,0,10,10), last_changed=0.0)
    for i in range(15):
        region.history.append(f"test{i}")
    region.__post_init__() # re-trigger validation
    assert len(region.history) == 10

def test_frame_validation():
    with pytest.raises(ValueError):
        Frame(pixels=None, resolution=(100,100), timestamp=0.0)

    frame = Frame(pixels=np.zeros((100, 100, 3)), resolution=(100,100), timestamp=0.0)
    assert frame.pixels is not None
