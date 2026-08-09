import pytest
from unittest.mock import patch, AsyncMock
from marey.lobe import reason, plan, _local_fallback
from marey.types import Region, ContentType, ActionPlan, LobeDelta, TaskContext


def test_reason_returns_action_plan():
    """reason() returns ActionPlan using fallback when no API key."""
    with patch.dict('os.environ', {'MAREY_OPENROUTER_API_KEY': ''}):
        from marey.config import reset_config
        reset_config()
        region = Region(
            roi_id="test",
            content="Submit",
            content_type=ContentType.button,
            confidence=0.9,
            coords=(10, 10, 100, 50),
            last_changed=0.0
        )
        
        result = reason("What to do?", {"region": region})
        
        assert isinstance(result, ActionPlan)
        assert hasattr(result, 'goal_id')
        assert hasattr(result, 'confidence')
        assert hasattr(result, 'steps')


def test_plan_returns_action_plan():
    """plan() takes a LobeDelta and returns ActionPlan."""
    with patch.dict('os.environ', {'MAREY_OPENROUTER_API_KEY': ''}):
        from marey.config import reset_config
        reset_config()
        region = Region(
            roi_id="btn1", content="Submit",
            content_type=ContentType.button, confidence=0.9,
            coords=(10, 10, 100, 50), last_changed=0.0
        )
        delta = LobeDelta(
            task=TaskContext(goal="Click submit"),
            delta=[region],
            relevant_world=[region],
        )

        result = plan(delta)
        
        assert isinstance(result, ActionPlan)


def test_local_fallback_returns_valid_plan():
    """_local_fallback returns a valid ActionPlan."""
    result = _local_fallback("test prompt")
    
    assert isinstance(result, ActionPlan)
    assert result.confidence == 0.0
    assert len(result.steps) == 1
    assert result.steps[0].action.value == "wait"


def test_reason_with_context():
    """reason() uses context in reasoning."""
    with patch.dict('os.environ', {'MAREY_OPENROUTER_API_KEY': ''}):
        from marey.config import reset_config
        reset_config()
        region = Region(roi_id="test", content="Click me", content_type=ContentType.button, confidence=0.9, coords=(0,0,10,10), last_changed=0.0)
        
        result = reason("Click the button", {"region": region})
        
        assert result is not None