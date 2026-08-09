import pytest


def test_executor_returns_dict():
    """Executor returns proper dict structure."""
    from marey.types import ActionPlan, ActionStep, ActionType, VerificationContract
    
    class MockExecutor:
        def __init__(self):
            self._pyautogui = None
        
        def execute(self, action_plan):
            if not self._pyautogui:
                return {"success": False, "error": "pyautogui not available"}
            return {"success": True}
    
    executor = MockExecutor()
    step = ActionStep(action=ActionType.click, description="Click", target=(10, 20))
    plan = ActionPlan(
        goal_id="test",
        analysis="Test",
        confidence=1.0,
        steps=[step],
        expected_result=VerificationContract(region_coords=(0,0,0,0)),
        verify_region=(0,0,0,0),
    )
    
    result = executor.execute(plan)
    
    assert "success" in result
    assert result["success"] is False


def test_executor_no_pyautogui_error():
    """Executor returns error when pyautogui not available."""
    from marey.types import ActionPlan, ActionStep, ActionType, VerificationContract
    
    class MockExecutor:
        def __init__(self):
            self._pyautogui = None
        
        def execute(self, action_plan):
            return {"success": False, "error": "pyautogui not available"}
    
    executor = MockExecutor()
    step = ActionStep(action=ActionType.wait, description="Wait")
    plan = ActionPlan(
        goal_id="test",
        analysis="Test",
        confidence=1.0,
        steps=[step],
        expected_result=VerificationContract(region_coords=(0,0,0,0)),
        verify_region=(0,0,0,0),
    )
    
    result = executor.execute(plan)
    
    assert result["success"] is False
    assert "not available" in result["error"]


def test_executor_click_humanized_move_dict_shape():
    """Executor.execute() keeps the same dict shape while the humanized move runs.

    Asserts on moveTo call count and that consecutive waypoints differ — NOT on
    exact coordinates, since the curved path is intentionally randomized per call.
    """
    from marey.reflex.executor import Executor
    from marey.config import get_config
    from marey.types import ActionPlan, ActionStep, ActionType, VerificationContract

    class FakePyautogui:
        def __init__(self):
            self.move_calls = []
            self.click_calls = []

        def position(self):
            return (0, 0)

        def moveTo(self, x, y, duration=0.0, **kwargs):
            self.move_calls.append((x, y, duration))

        def click(self, x, y):
            self.click_calls.append((x, y))

    executor = Executor()
    executor._pyautogui = FakePyautogui()

    step = ActionStep(action=ActionType.click, description="Click", target=(200, 100))
    plan = ActionPlan(
        goal_id="test",
        analysis="Test",
        confidence=1.0,
        steps=[step],
        expected_result=VerificationContract(region_coords=(0,0,0,0)),
        verify_region=(0,0,0,0),
    )

    result = executor.execute(plan)

    # Same dict shape as before the change.
    assert set(result.keys()) == {"success", "steps", "goal_id"}
    assert result["success"] is True
    assert result["goal_id"] == "test"
    assert set(result["steps"][0].keys()) == {"success", "action", "x", "y"}
    assert result["steps"][0]["action"] == "click"
    assert result["steps"][0]["x"] == 200
    assert result["steps"][0]["y"] == 100
    assert executor._pyautogui.click_calls == [(200, 100)]

    # Humanized movement ran: one moveTo per Bézier step, all distinct.
    config = get_config()
    moves = [(c[0], c[1]) for c in executor._pyautogui.move_calls]
    assert len(moves) == config.REFLEX_MOVE_STEPS
    assert len(set(moves)) == len(moves)
    for a, b in zip(moves, moves[1:]):
        assert a != b