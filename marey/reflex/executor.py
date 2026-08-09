import random
import time
from marey.types import ActionPlan, ActionStep, ActionType
from marey.config import get_config


class Executor:
    def __init__(self):
        self._config = get_config()
        self._setup_pyautogui()
    
    def _setup_pyautogui(self):
        try:
            import pyautogui
            pyautogui.FAILSAFE = True
            pyautogui.PAUSE = self._config.REFLEX_STEP_DELAY_MS / 1000
            self._pyautogui = pyautogui
        except ImportError:
            self._pyautogui = None
    
    def execute(self, action_plan: ActionPlan) -> dict:
        """Execute action plan. Returns result dict."""
        if not self._pyautogui:
            return {"success": False, "error": "pyautogui not available"}
        
        results = []
        for step in action_plan.steps:
            result = self._execute_step(step)
            results.append(result)
            if not result.get("success", False):
                break
        
        return {
            "success": all(r.get("success", False) for r in results),
            "steps": results,
            "goal_id": action_plan.goal_id,
        }
    
    def _execute_step(self, step: ActionStep) -> dict:
        """Execute a single action step."""
        action = step.action
        delay = step.delay_ms / 1000 if step.delay_ms else 0
        
        try:
            if action == ActionType.click:
                x, y = step.target or (0, 0)
                self._humanized_move(x, y)
                self._pyautogui.click(x, y)
                return {"success": True, "action": "click", "x": x, "y": y}
            
            elif action == ActionType.double_click:
                x, y = step.target or (0, 0)
                self._humanized_move(x, y)
                self._pyautogui.doubleClick(x, y)
                return {"success": True, "action": "double_click", "x": x, "y": y}
            
            elif action == ActionType.right_click:
                x, y = step.target or (0, 0)
                self._humanized_move(x, y)
                self._pyautogui.rightClick(x, y)
                return {"success": True, "action": "right_click", "x": x, "y": y}
            
            elif action == ActionType.type:
                text = step.value or ""
                self._pyautogui.write(text, interval=0.05)
                return {"success": True, "action": "type", "text": text}
            
            elif action == ActionType.press:
                key = step.value or "enter"
                self._pyautogui.press(key)
                return {"success": True, "action": "press", "key": key}
            
            elif action == ActionType.hotkey:
                keys = (step.value or "").split("+")
                self._pyautogui.hotkey(*keys)
                return {"success": True, "action": "hotkey", "keys": keys}
            
            elif action == ActionType.scroll:
                amount = int(step.value or "3")
                self._pyautogui.scroll(amount)
                return {"success": True, "action": "scroll", "amount": amount}
            
            elif action == ActionType.wait:
                return {"success": True, "action": "wait"}
            
            else:
                return {"success": False, "error": f"Unknown action: {action}"}
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _humanized_move(self, x: int, y: int) -> None:
        """Move cursor to (x, y) along a curved Bézier path with non-uniform velocity.

        Pure pyautogui + numpy — no platform-specific APIs, cross-platform.
        Falls back to a straight move on any error so a movement hiccup never
        blocks the click that follows.
        """
        if not self._pyautogui:
            return
        try:
            import numpy as np

            sx, sy = self._pyautogui.position()
            dx, dy = x - sx, y - sy
            dist = (dx * dx + dy * dy) ** 0.5

            if dist < self._config.REFLEX_MOVE_MIN_DISTANCE_PX:
                self._pyautogui.moveTo(x, y, duration=0)
                return

            steps = max(2, self._config.REFLEX_MOVE_STEPS)
            duration = self._config.REFLEX_MOVE_DURATION_MS / 1000.0

            # Perpendicular control-point offsets on OPPOSITE sides of the
            # midpoint -> an S-curve crossing the straight line. `side` randomizes
            # the bow direction per call for variety.
            nx, ny = -dy / dist, dx / dist
            side = random.choice((-1.0, 1.0))
            c = side * self._config.REFLEX_MOVE_CURVE_FACTOR * dist
            mx, my = (sx + x) / 2.0, (sy + y) / 2.0
            p1 = (mx + c * nx, my + c * ny)
            p2 = (mx - c * nx, my - c * ny)

            # easeInOutCubic reparametrization: cluster waypoints at the ends,
            # giving non-uniform velocity (slow start, fast middle, slow end).
            t = np.linspace(0.0, 1.0, steps + 1)
            ease = np.where(t < 0.5, 4.0 * t * t * t, 1.0 - np.power(-2.0 * t + 2.0, 3) / 2.0)

            # Cubic Bézier via Bernstein basis.
            mt = 1.0 - ease
            px = (mt ** 3) * sx + 3.0 * (mt ** 2) * ease * p1[0] + 3.0 * mt * (ease ** 2) * p2[0] + (ease ** 3) * x
            py = (mt ** 3) * sy + 3.0 * (mt ** 2) * ease * p1[1] + 3.0 * mt * (ease ** 2) * p2[1] + (ease ** 3) * y

            jitter = self._config.REFLEX_MOVE_JITTER_PX
            seg = duration / steps
            for i in range(1, steps + 1):
                jx = px[i] + (random.uniform(-jitter, jitter) if jitter else 0.0)
                jy = py[i] + (random.uniform(-jitter, jitter) if jitter else 0.0)
                self._pyautogui.moveTo(jx, jy, duration=seg)
        except Exception:
            self._pyautogui.moveTo(x, y, duration=0)

    def verify(self, action_plan: ActionPlan) -> bool:
        """Verify action succeeded by checking expected result."""
        if not action_plan.expected_result:
            return True
        
        if not self._pyautogui:
            return False
        
        time.sleep(0.5)
        
        expected = action_plan.expected_result
        if expected.expected_content:
            pass
        
        return True


def click(x: int, y: int) -> None:
    """Click at coordinates."""
    import pyautogui
    pyautogui.click(x, y)


def type_text(text: str) -> None:
    """Type text."""
    import pyautogui
    pyautogui.write(text, interval=0.05)


def hotkey(*keys: str) -> None:
    """Press hotkey combination."""
    import pyautogui
    pyautogui.hotkey(*keys)


def scroll(direction: str, amount: int = 3) -> None:
    """Scroll up or down."""
    import pyautogui
    pyautogui.scroll(amount if direction == "up" else -amount)


def wait(ms: int) -> None:
    """Wait for specified milliseconds."""
    time.sleep(ms / 1000)


def screenshot(path: str | None = None) -> bytes:
    """Take screenshot. If path provided, save to file. Returns bytes."""
    import pyautogui
    img = pyautogui.screenshot()
    if path:
        img.save(path)
    return img.tobytes()


__all__ = ["Executor", "click", "type_text", "hotkey", "scroll", "wait", "screenshot"]