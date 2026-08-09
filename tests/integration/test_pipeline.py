import asyncio
import numpy as np
import pytest
from unittest.mock import MagicMock, patch, AsyncMock

from marey.types import ROI, ActionPlan, ActionStep, ActionType, VerificationContract, ChangeType, TaskContext


class FakeFrame:
    def __init__(self):
        self.pixels = np.random.randint(50, 200, (100, 100, 3), dtype=np.uint8)
        self.resolution = (100, 100)
        self.timestamp = 1234567890.0
        self.monitor_id = 1
        self.id = "fake-frame-id"


class MockWorldModel:
    def __init__(self):
        self._committed = []
    
    def commit(self, region, enrichment=None):
        self._committed.append((region, enrichment))
    
    def delta(self, since):
        return [r for r, _ in self._committed]
    
    def query(self, semantic, top_k=10):
        return [r for r, _ in self._committed]
    
    def close(self):
        pass


def make_fake_roi():
    return ROI(
        x=10, y=10, w=50, h=20,
        frame_id="fake-frame-id",
        change_type=ChangeType.appeared,
        sentinel_score=0.5,
        timestamp=1234567890.0,
    )


@pytest.mark.asyncio
async def test_pipeline_wiring():
    """End-to-end pipeline test"""
    
    from marey.cortex.onnx_scorer import ONNXSalienceScorer
    from marey.fovea.extractor import extract as f_extract
    from marey.spine.enricher import enrich as spine_enrich
    from marey.iris.filter import should_capture as iris_capture
    
    fixed_plan = ActionPlan(
        goal_id="test goal",
        analysis="test",
        confidence=1.0,
        steps=[ActionStep(action=ActionType.wait, description="test")],
        expected_result=VerificationContract(region_coords=(0,0,0,0)),
        verify_region=(0,0,0,0),
    )
    
    executed = []
    class MockExec:
        def execute(self, plan):
            executed.append(plan)
            return {"success": True}
    
    with patch('marey.lens.client.WorldModel'):
        from marey.lens.client import MareyClient
        client = MareyClient(goal="test goal", backend="cloud", db_path=":memory:")
    
    client._world = MockWorldModel()
    client._task = TaskContext(goal="test goal")
    client._reasoner = MagicMock()
    client._reasoner.plan = MagicMock(return_value=fixed_plan)
    client._reasoner.plan_async = AsyncMock(return_value=fixed_plan)
    
    scorer = ONNXSalienceScorer()
    roi = make_fake_roi()
    frame = FakeFrame()
    
    await client._process_rois(
        rois=[roi],
        frame=frame,
        scorer=scorer,
        fovea_extract=f_extract,
        spine_enrich=spine_enrich,
        iris_should_capture=iris_capture,
        executor=MockExec(),
    )
    
    assert len(executed) == 1
    assert executed[0].goal_id == "test goal"
    assert len(client._task.completed_steps) == 1
    print("[PASS] Pipeline wiring")


@pytest.mark.asyncio
async def test_cortex_threshold():
    from marey.cortex.onnx_scorer import ONNXSalienceScorer
    from marey.config import get_config
    
    cfg = get_config()
    scorer = ONNXSalienceScorer()
    
    crop = np.random.randint(50, 200, (50, 50, 3), dtype=np.uint8)
    roi = make_fake_roi()
    
    score = scorer.score(crop, roi)
    
    assert score == cfg.CORTEX_SALIENCE_THRESHOLD
    print(f"[PASS] Cortex threshold = {score}")


if __name__ == "__main__":
    asyncio.run(test_pipeline_wiring())
    asyncio.run(test_cortex_threshold())
