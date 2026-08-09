from marey.types import ActionPlan, ActionStep, ActionType


class ActionLogger:
    """
    Records actions instead of executing them.
    Drop-in replacement for reflex.Executor — same interface, no pyautogui.
    """

    def __init__(self):
        self._log: list[dict] = []
        self._plan_log: list[ActionPlan] = []

    def execute(self, action_plan: ActionPlan) -> dict:
        self._plan_log.append(action_plan)
        results = []
        for step in action_plan.steps:
            result = self._log_step(step)
            results.append(result)
        return {
            "success": all(r.get("success", False) for r in results),
            "steps": results,
            "goal_id": action_plan.goal_id,
            "simulated": True,
        }

    def _log_step(self, step: ActionStep) -> dict:
        entry = {
            "action": step.action.value,
            "target": step.target,
            "value": step.value,
            "delay_ms": step.delay_ms,
            "description": step.description,
            "success": True,
            "simulated": True,
        }
        self._log.append(entry)
        return entry

    def verify(self, action_plan: ActionPlan) -> bool:
        return True

    @property
    def action_log(self) -> list[dict]:
        return list(self._log)

    @property
    def plan_log(self) -> list[ActionPlan]:
        return list(self._plan_log)

    def clear(self) -> None:
        self._log.clear()
        self._plan_log.clear()

    def __len__(self) -> int:
        return len(self._log)
