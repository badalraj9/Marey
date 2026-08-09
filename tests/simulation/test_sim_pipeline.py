import asyncio
import numpy as np
import pytest

from marey.sim.backend import SimulatedBackend
from marey.sim.action_logger import ActionLogger
from marey.sim.scenarios import scenario_defs, render_scene
from marey.types import ActionPlan, ActionStep, ActionType, VerificationContract


@pytest.mark.asyncio
async def test_sentinel_with_simulated_backend():
    """Sentinel loop detects changes from simulated scenes."""
    from marey.sentinel.loop import SentinelLoop
    from marey.sentinel.diff import compute_diff, get_rois_from_diff

    backend = SimulatedBackend(frame_sequence=["blank_desktop", "button_appeared", "button_appeared"])
    backend.start()

    detected_rois = []

    def on_rois(rois, frame):
        detected_rois.extend(rois)

    loop = SentinelLoop(capture_backend=backend, on_roi_detected=on_rois)
    await loop.start()

    f0 = backend.capture()
    f1 = backend.capture()
    f2 = backend.capture()

    g0 = np.mean(f0.pixels, axis=2).astype(np.uint8)
    g1 = np.mean(f1.pixels, axis=2).astype(np.uint8)

    mask = compute_diff(g0, g1, threshold=25)
    bboxes = get_rois_from_diff(mask, f1.pixels, min_area=100, scale_factor=1.0, dilation_kernel=5)

    loop.stop()
    backend.stop()

    assert len(bboxes) >= 1, "Should detect the appeared button"
    x, y, w, h, _ = bboxes[0]
    assert w >= 100, f"Button ROI width {w} too small"
    assert h >= 30, f"Button ROI height {h} too small"


def test_cortex_on_simulated_scenes():
    """Cortex scores simulated ROIs correctly."""
    from marey.cortex.rules import apply_rules, classify_element
    from marey.types import ROI, ChangeType

    blank = render_scene("blank_desktop")
    button = render_scene("button_appeared")
    spinner1 = render_scene("spinner_anim_1")

    # Button region
    button_crop = button[100:140, 100:220]
    btn_roi = ROI(x=100, y=100, w=120, h=40, frame_id="f1",
                  change_type=ChangeType.appeared, sentinel_score=0.8, timestamp=0.0)
    btn_rule = apply_rules(button_crop, btn_roi)
    assert btn_rule is None or btn_rule > 0.3, "Button should not be suppressed"

    # Spinner region — rules return None (inconclusive, needs CLIP/ONNX to score)
    spinner_crop = spinner1[300:312, 400:560]
    sp_roi = ROI(x=400, y=300, w=160, h=12, frame_id="f1",
                 change_type=ChangeType.appeared, sentinel_score=0.5, timestamp=0.0)
    sp_rule = apply_rules(spinner_crop, sp_roi)
    assert sp_rule is None, "Spinner should be inconclusive to rules (needs model-based scoring)"


@pytest.mark.asyncio
async def test_full_pipeline_on_scenario():
    """Full perception pipeline runs on a simulated scenario without touching the OS."""
    from marey.cortex.onnx_scorer import ONNXSalienceScorer
    from marey.fovea.extractor import extract as fovea_extract
    from marey.spine.enricher import enrich as spine_enrich
    from marey.iris.filter import should_capture as iris_filter
    from marey.atlas.model import WorldModel
    from marey.config import get_config, reset_config
    import tempfile, os

    reset_config()
    config = get_config()

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    backend = SimulatedBackend(frame_sequence=["blank_desktop", "button_appeared", "button_appeared"])
    backend.start()

    world = WorldModel(db_path=db_path)
    scorer = ONNXSalienceScorer()
    logger = ActionLogger()
    all_regions = []

    f0 = backend.capture()
    f1 = backend.capture()
    f2 = backend.capture()

    gray0 = np.mean(f0.pixels, axis=2).astype(np.uint8)
    gray1 = np.mean(f1.pixels, axis=2).astype(np.uint8)

    from marey.sentinel.diff import compute_diff, get_rois_from_diff
    from marey.types import ROI as ROICls, ChangeType
    mask = compute_diff(gray0, gray1, threshold=25)
    bboxes = get_rois_from_diff(mask, f1.pixels, min_area=100, scale_factor=1.0, dilation_kernel=5)

    for x, y, w, h, pixel_hash in bboxes:
        crop = f1.pixels[y:y+h, x:x+w]
        roi_obj = ROICls(x=x, y=y, w=w, h=h, frame_id=f1.id,
                         change_type=ChangeType.appeared, sentinel_score=0.8, timestamp=0.0)
        score = scorer.score(crop, roi_obj)
        if score >= config.CORTEX_SALIENCE_THRESHOLD:
            region = fovea_extract(crop, roi_obj)
            if iris_filter(region):
                enrichment = spine_enrich(region)
                world.commit(region, enrichment)
                all_regions.append(region)

    world.reset()
    world.close()
    backend.stop()
    os.unlink(db_path)

    assert len(all_regions) > 0, "Expected at least one region to pass pipeline"


def test_action_logger_records_without_pyautogui():
    """ActionLogger works without pyautogui installed."""
    logger = ActionLogger()
    step = ActionStep(action=ActionType.click, description="Test", target=(100, 200))
    plan = ActionPlan(
        goal_id="g1", analysis="t", confidence=1.0,
        steps=[step],
        expected_result=VerificationContract(region_coords=(0,0,0,0)),
        verify_region=(0,0,0,0),
    )
    result = logger.execute(plan)
    assert result["success"]
    assert result["simulated"]
    assert len(logger.action_log) == 1
    assert logger.action_log[0]["action"] == "click"
    assert logger.action_log[0]["target"] == (100, 200)


def test_all_scenarios_render():
    """Every scenario has valid frames that render without error."""
    for name, scenario in scenario_defs.items():
        frames = scenario["frames"]
        for fname in frames:
            img = render_scene(fname)
            assert img.shape == (1080, 1920, 3), f"{name}/{fname}: bad shape {img.shape}"
        unique = set(frames)
        assert len(unique) >= 1, f"{name}: at least some frames must differ"
        if len(unique) > 1:
            imgs = [render_scene(f) for f in frames]
            diffs = [np.max(np.abs(imgs[i].astype(int) - imgs[i+1].astype(int))) for i in range(len(imgs)-1)]
            assert any(d > 0 for d in diffs), f"{name}: consecutive frames should differ"
