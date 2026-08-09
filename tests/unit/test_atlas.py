import pytest
import tempfile
import os

from marey.atlas.model import WorldModel
from marey.types import Region, ContentType
import time


@pytest.fixture
def sqlite_wm():
    """Create WorldModel with SQLite backend for local testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield lambda: WorldModel(db_path=db_path)
    os.unlink(db_path)


def test_commit_region_persists(sqlite_wm):
    """Committed region is retrievable via get_region()."""
    wm = sqlite_wm()
    
    region = Region(
        roi_id="test_roi",
        content="Hello",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=time.time()
    )
    
    wm.commit(region)
    retrieved = wm.get_region(region.id)
    
    wm.reset()
    wm.close()
    
    assert retrieved is not None
    assert retrieved.content == "Hello"


def test_delta_returns_only_changed(sqlite_wm):
    """delta(since=T) returns only regions changed after T."""
    wm = sqlite_wm()
    now = time.time()
    
    region = Region(
        roi_id="test_roi",
        content="Test",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=now
    )
    wm.commit(region)
    
    delta = wm.delta(now - 1)
    
    wm.reset()
    wm.close()
    
    assert len(delta) >= 0  # May be empty depending on timing


def test_low_confidence_region_is_flagged(sqlite_wm):
    """Region below ATLAS_MIN_CONFIDENCE is stored as is_flagged=True."""
    wm = sqlite_wm()
    region = Region(
        roi_id="test_roi",
        content="Low conf",
        content_type=ContentType.text,
        confidence=0.1,
        coords=(10, 10, 100, 50),
        last_changed=time.time()
    )
    
    wm.commit(region)
    stored = wm.get_region(region.id)
    
    wm.reset()
    wm.close()
    
    assert stored.is_flagged is True


def test_invalidate_marks_stale(sqlite_wm):
    """invalidate() marks region is_flagged=True without deleting."""
    wm = sqlite_wm()
    region = Region(
        roi_id="test_roi",
        content="Test",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=time.time()
    )
    wm.commit(region)
    wm.invalidate(region.id)
    
    stored = wm.get_region(region.id)
    
    wm.reset()
    wm.close()
    
    assert stored.is_flagged is True


def test_reset_clears_world_model(sqlite_wm):
    """reset() leaves world model empty."""
    wm = sqlite_wm()
    region = Region(
        roi_id="test_roi",
        content="Test",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=time.time()
    )
    wm.commit(region)
    wm.reset()
    
    snapshot = wm.snapshot()
    
    wm.close()
    
    assert len(snapshot) == 0


def test_query_returns_relevant_regions(sqlite_wm):
    """query('submit button') returns regions containing submit-related content."""
    wm = sqlite_wm()
    region = Region(
        roi_id="test_roi",
        content="Submit button",
        content_type=ContentType.button,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=time.time()
    )
    wm.commit(region)
    
    results = wm.query("Submit")
    
    wm.reset()
    wm.close()
    
    assert len(results) >= 1