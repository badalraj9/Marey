import pytest
from marey.spine import enrich, enrich_batch
from marey.types import Region, ContentType


def test_enrich_returns_role():
    """enrich() returns dict with role key."""
    region = Region(
        roi_id="test",
        content="Submit button",
        content_type=ContentType.button,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    result = enrich(region)
    
    assert "role" in result
    assert result["role"] == "button"


def test_enrich_returns_label():
    """enrich() returns dict with label key."""
    region = Region(
        roi_id="test",
        content="Click here to submit",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    result = enrich(region)
    
    assert "label" in result


def test_enrich_detects_textbox():
    """enrich() detects textbox from input keywords."""
    region = Region(
        roi_id="test",
        content="Search input field",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    result = enrich(region)
    
    assert result["role"] == "textbox"


def test_enrich_batch_returns_list():
    """enrich_batch() returns list of dicts."""
    regions = [
        Region(roi_id="r1", content="Button", content_type=ContentType.button, confidence=0.9, coords=(0,0,10,10), last_changed=0.0),
        Region(roi_id="r2", content="Link", content_type=ContentType.text, confidence=0.9, coords=(0,0,10,10), last_changed=0.0),
    ]
    
    results = enrich_batch(regions)
    
    assert len(results) == 2
    assert all("role" in r for r in results)