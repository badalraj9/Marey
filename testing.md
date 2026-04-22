# docs/testing.md — Marey Testing Guide for Agents

Every module gets tests before the next module is started. No exceptions.

---

## Structure

```
tests/
├── unit/
│   ├── test_types.py
│   ├── test_retina.py
│   ├── test_sentinel.py
│   ├── test_cortex.py
│   ├── test_fovea.py
│   ├── test_atlas.py
│   ├── test_nerve.py
│   ├── test_spine.py
│   ├── test_iris.py
│   ├── test_lobe.py
│   ├── test_reflex.py
│   └── test_lens.py
├── integration/
│   ├── test_sentinel_to_cortex.py
│   ├── test_cortex_to_fovea.py
│   ├── test_fovea_to_atlas.py
│   ├── test_atlas_to_nerve.py
│   └── test_full_pipeline.py
└── fixtures/
    ├── crops/
    │   ├── text_light.png
    │   ├── text_dark.png
    │   ├── button_enabled.png
    │   ├── button_disabled.png
    │   ├── table_simple.png
    │   ├── spinner.png
    │   ├── clock.png
    │   └── form_fields.png
    ├── frames/
    │   ├── desktop_idle.pkl
    │   ├── desktop_active.pkl
    │   └── browser_form.pkl
    └── plans/
        └── sample_action_plan.json
```

---

## Required Tests Per Module

### types/
```python
def test_roi_sentinel_score_bounds():
    """ROI with score > 1.0 or < 0.0 raises ValueError"""

def test_region_confidence_bounds():
    """Region with confidence > 1.0 raises ValueError"""

def test_region_history_cap():
    """Region with 11 history items gets capped to 10"""

def test_action_plan_empty_steps():
    """ActionPlan with zero steps raises ValueError"""

def test_verification_contract_defaults():
    """VerificationContract has sensible defaults"""

def test_region_action_coords_fallback():
    """action_coords returns coords when precise_coords is None"""

def test_roi_bbox_property():
    """bbox returns correct (x, y, w, h) tuple"""
```

### retina/
```python
def test_mss_backend_starts_and_stops():
    """MssBackend starts without error, stops cleanly"""

def test_capture_returns_frame():
    """capture() returns Frame with non-None pixels"""

def test_frame_resolution_matches_monitor():
    """Frame resolution matches listed monitor resolution"""

def test_list_monitors_returns_at_least_one():
    """list_monitors() returns non-empty list"""

def test_invalid_monitor_raises():
    """capture(monitor_id=999) raises CaptureError"""
```

### sentinel/
```python
def test_diff_detects_change():
    """compute_diff on two different frames returns non-zero mask"""

def test_diff_stable_frame_is_zero():
    """compute_diff on identical frames returns all-zero mask"""

def test_contours_scale_correctly():
    """get_rois_from_diff returns bboxes in full-res coords, not sentinel-scaled"""

def test_stability_gate_requires_n_frames():
    """ROI must appear in N consecutive frames before propagating"""

def test_temporal_gate_resets_on_disappear():
    """StabilityGate resets count when ROI disappears for one frame"""

def test_sentinel_loop_starts_and_stops():
    """SentinelLoop starts without blocking, stops cleanly"""

def test_change_classifier_appeared():
    """New region with no prior state classifies as ChangeType.appeared"""

def test_change_classifier_disappeared():
    """Region present previously, absent now classifies as ChangeType.disappeared"""
```

### cortex/
```python
def test_spinner_crop_scores_low():
    """Spinner fixture crop scores below CORTEX_SALIENCE_THRESHOLD"""

def test_button_crop_scores_high():
    """Button fixture crop scores above CORTEX_SALIENCE_THRESHOLD"""

def test_rules_suppress_known_noise():
    """apply_rules returns 0.0 for clock and spinner crops"""

def test_scorer_runs_under_2ms():
    """score() completes in under 2ms on CPU for a 200x100 crop"""

def test_batch_score_matches_individual():
    """batch_score results match individual score() calls"""
```

### fovea/
```python
def test_text_extraction_accuracy():
    """OCR on text_light.png fixture returns expected string with confidence > 0.8"""

def test_dark_mode_extraction():
    """OCR on text_dark.png fixture returns expected string"""

def test_table_extractor_returns_2d_list():
    """extract_table on table_simple.png returns non-empty 2d list"""

def test_coordinate_resolution_2pass():
    """resolve_coordinates returns precise coords within ROI bbox"""

def test_low_confidence_triggers_flagged():
    """Extraction with confidence < FOVEA_OCR_FALLBACK_THRESHOLD sets is_flagged"""

def test_content_type_detection():
    """detect_content_type correctly identifies text, table, button crops"""

def test_extraction_never_raises():
    """extract() on a completely black crop returns Region with confidence=0.0, not exception"""
```

### atlas/
```python
def test_commit_region_persists():
    """Committed region is retrievable via get_region()"""

def test_delta_returns_only_changed():
    """delta(since=T) returns only regions changed after T"""

def test_low_confidence_region_is_flagged():
    """Region below ATLAS_MIN_CONFIDENCE is stored as is_flagged=True"""

def test_history_cap_enforced():
    """Committing 11 updates to same region keeps only last 10 in history"""

def test_invalidate_marks_stale():
    """invalidate() marks region is_flagged=True without deleting"""

def test_reset_clears_world_model():
    """reset() leaves world model empty"""

def test_query_returns_relevant_regions():
    """query('submit button') returns regions containing submit-related content"""
```

### nerve/
```python
def test_publish_reaches_subscriber():
    """Published event is delivered to subscribed handler"""

def test_bounded_queue_drops_on_overflow():
    """Publishing beyond NERVE_QUEUE_MAX_DEPTH drops events, not blocks"""

def test_staleness_ttl_drops_old_events():
    """Events older than NERVE_STALENESS_TTL_MS are dropped before delivery"""

def test_pattern_subscription_fires_on_match():
    """on_pattern('submit') handler fires when RegionChanged contains 'submit'"""

def test_unsubscribe_stops_delivery():
    """Unsubscribed handler no longer receives events"""

async def test_wait_until_resolves():
    """wait_until resolves when matching event is published"""

async def test_wait_until_times_out():
    """wait_until returns None after timeout_ms with no matching event"""

def test_queue_pressure_event_emitted():
    """QueuePressure event is emitted when queue exceeds max depth"""
```

### iris/
```python
def test_blacklisted_app_returns_not_safe():
    """is_safe() returns False for ROI from blacklisted app"""

def test_secure_field_returns_not_safe():
    """is_safe() returns False for ROI with secure field hint from spine/"""

def test_privacy_blocked_event_emitted():
    """PrivacyBlocked event is emitted when region is blocked"""

def test_audit_log_written():
    """Blocked region writes to audit log"""

def test_audit_log_contains_no_content():
    """Audit log entry does not contain extracted content, only metadata"""

def test_non_blacklisted_passes():
    """is_safe() returns True for normal region from non-blacklisted app"""
```

---

## Fixture Generation

Generate fixtures once and commit to repo. Do not regenerate in test runs.

```python
# scripts/generate_fixtures.py
# Run manually: python scripts/generate_fixtures.py
# Creates all PNG and PKL fixtures in tests/fixtures/

import pickle
import numpy as np
import cv2

def generate_spinner():
    """Create a synthetic circular spinner crop."""
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    cv2.circle(img, (50, 50), 30, (180, 180, 180), 3)
    cv2.imwrite("tests/fixtures/crops/spinner.png", img)

# etc. for each fixture
```

---

## Running Tests

```bash
# All tests
pytest tests/

# Unit only
pytest tests/unit/

# Single module
pytest tests/unit/test_sentinel.py

# With coverage
pytest tests/ --cov=marey --cov-report=term-missing

# Verbose
pytest tests/ -v
```

---

## What Makes a Good Test Here

- **Tests behavior, not implementation.** Test what the function returns, not how it does it.
- **Uses fixtures, not live screen capture.** Never write a test that requires a real monitor.
- **Fast.** Unit tests must all complete in under 5 seconds total.
- **Deterministic.** Same input always produces same output.
- **One assertion per test.** If you need to test two things, write two tests.
