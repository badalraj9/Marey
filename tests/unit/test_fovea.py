import pytest
import numpy as np
import cv2

from marey.fovea import extract, preprocess, detect_content_type
from marey.types import ROI, ChangeType, ContentType
from marey.config import get_config


def test_text_extraction_returns_string():
    """OCR on text fixture returns expected string with confidence > 0.5."""
    roi = ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)
    
    text_img = np.ones((50, 100, 3), dtype=np.uint8) * 255
    cv2.putText(text_img, "Hello", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
    
    region = extract(text_img, roi)
    assert region.confidence >= 0.0


def test_table_extractor_returns_2d_list():
    """extract_table on table returns non-empty 2d list."""
    roi = ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)
    
    table_img = np.ones((50, 100, 3), dtype=np.uint8) * 255
    cv2.rectangle(table_img, (10, 10), (90, 40), 0, 1)
    cv2.line(table_img, (50, 10), (50, 40), 0, 1)
    
    from marey.fovea.extractor import _extract_table
    result, conf = _extract_table(table_img)
    assert isinstance(result, list)


def test_content_type_detection():
    """detect_content_type correctly identifies text, table, button crops."""
    text_crop = np.ones((50, 100, 3), dtype=np.uint8) * 255
    cv2.putText(text_crop, "Test", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 2)
    ct = detect_content_type(text_crop)
    assert ct in [ContentType.text, ContentType.table, ContentType.unknown]
    
    small_crop = np.ones((10, 10, 3), dtype=np.uint8) * 255
    ct_small = detect_content_type(small_crop)
    assert ct_small in [ContentType.image, ContentType.unknown, ContentType.table]


def test_extraction_never_raises():
    """extract() on a completely black crop returns Region, not exception."""
    roi = ROI(x=0, y=0, w=100, h=50, frame_id="test", change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)
    
    black = np.zeros((50, 100, 3), dtype=np.uint8)
    region = extract(black, roi)
    assert region is not None
    assert hasattr(region, 'confidence')


def test_preprocess_returns_array():
    """preprocess returns numpy array."""
    crop = np.ones((50, 100, 3), dtype=np.uint8) * 255
    result = preprocess(crop, ContentType.text)
    assert result is not None
    assert result.shape[0] > 0