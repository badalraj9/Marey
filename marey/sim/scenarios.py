import cv2
import numpy as np


def _blank(w: int, h: int) -> np.ndarray:
    """Solid light gray desktop."""
    return np.full((h, w, 3), (220, 220, 220), dtype=np.uint8)


def _rect(img: np.ndarray, x: int, y: int, w: int, h: int, color: tuple, thickness: int = -1):
    cv2.rectangle(img, (x, y), (x + w, y + h), color, thickness)


def _text(img: np.ndarray, text: str, x: int, y: int, size: float = 0.5, color: tuple = (0, 0, 0)):
    cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)


def _line(img: np.ndarray, x1: int, y1: int, x2: int, y2: int, color: tuple = (180, 180, 180)):
    cv2.line(img, (x1, y1), (x2, y2), color, 1)


def build_scene_registry() -> dict:
    """
    Returns dict of scene_name -> render function.
    Each render fn takes (w, h) -> np.ndarray BGR.
    """
    scenes = {}
    W, H = 1920, 1080

    def blank_desktop(w, h):
        return _blank(w, h)

    def button_appeared(w, h):
        img = _blank(w, h)
        _rect(img, 100, 100, 120, 40, (60, 140, 220))
        _text(img, "Save", 130, 125, 0.6, (255, 255, 255))
        return img

    def button_disappeared(w, h):
        return _blank(w, h)

    def text_changed(w, h):
        img = _blank(w, h)
        _text(img, "Loading...", 100, 200, 0.7, (100, 100, 100))
        return img

    def text_changed_new(w, h):
        img = _blank(w, h)
        _text(img, "Done!", 100, 200, 0.7, (0, 150, 0))
        return img

    def spinner_anim_1(w, h):
        img = _blank(w, h)
        for i in range(8):
            x = 400 + i * 20
            color = (200, 200, 200) if i % 2 == 0 else (100, 100, 100)
            _rect(img, x, 300, 12, 12, color)
        return img

    def spinner_anim_2(w, h):
        img = _blank(w, h)
        for i in range(8):
            x = 400 + i * 20
            color = (100, 100, 100) if i % 2 == 0 else (200, 200, 200)
            _rect(img, x, 300, 12, 12, color)
        return img

    def large_change(w, h):
        img = _blank(w, h)
        _rect(img, 0, 0, w, h, (240, 240, 245))
        _text(img, "New Page Loaded", w // 2 - 100, h // 2, 1.0, (0, 0, 200))
        return img

    def multi_roi_1(w, h):
        img = _blank(w, h)
        _text(img, "Email:", 100, 100, 0.6)
        _rect(img, 200, 85, 250, 30, (255, 255, 255))
        _text(img, "Password:", 100, 160, 0.6)
        _rect(img, 200, 145, 250, 30, (255, 255, 255))
        _rect(img, 200, 200, 80, 35, (60, 140, 220))
        _text(img, "Login", 212, 222, 0.5, (255, 255, 255))
        return img

    def multi_roi_2(w, h):
        img = _blank(w, h)
        _text(img, "Email:", 100, 100, 0.6)
        _rect(img, 200, 85, 250, 30, (200, 255, 200))
        _text(img, "user@example.com", 205, 103, 0.5, (0, 100, 0))
        _text(img, "Password:", 100, 160, 0.6)
        _rect(img, 200, 145, 250, 30, (200, 200, 255))
        _text(img, "••••••••", 205, 163, 0.5, (0, 0, 100))
        _rect(img, 200, 200, 80, 35, (60, 180, 60))
        _text(img, "Login", 212, 222, 0.5, (255, 255, 255))
        return img

    def cursor_moved(w, h):
        img = _blank(w, h)
        _text(img, "Hello World", 100, 100, 0.7, (0, 0, 0))
        _line(img, 210, 85, 210, 105, (0, 0, 0))
        return img

    scenes["blank_desktop"] = blank_desktop
    scenes["button_appeared"] = button_appeared
    scenes["button_disappeared"] = button_disappeared
    scenes["text_changed"] = text_changed
    scenes["text_changed_new"] = text_changed_new
    scenes["spinner_anim_1"] = spinner_anim_1
    scenes["spinner_anim_2"] = spinner_anim_2
    scenes["large_change"] = large_change
    scenes["multi_roi_1"] = multi_roi_1
    scenes["multi_roi_2"] = multi_roi_2
    scenes["cursor_moved"] = cursor_moved

    return scenes


scenes = build_scene_registry()


def render_scene(name: str, resolution: tuple[int, int] = (1920, 1080), scene_registry: dict | None = None) -> np.ndarray:
    """
    Render a named scene to a BGR numpy array.
    Falls back to blank_desktop if scene not found.
    """
    registry = scene_registry or scenes
    w, h = resolution
    fn = registry.get(name)
    if fn is None:
        fn = registry["blank_desktop"]
    return fn(w, h)


scenario_defs = {
    "button_appear_disappear": {
        "description": "A button appears then disappears. Tests sentinel + cortex.",
        "frames": ["blank_desktop", "button_appeared", "button_appeared", "button_appeared",
                   "button_disappeared", "button_disappeared", "button_disappeared"],
    },
    "text_update": {
        "description": "Text changes from 'Loading...' to 'Done!'. Tests fovea OCR diff.",
        "frames": ["text_changed", "text_changed_new", "text_changed_new", "text_changed_new"],
    },
    "spinner_suppression": {
        "description": "Spinner animation alternates. Cortex should suppress as noise.",
        "frames": ["spinner_anim_1", "spinner_anim_2", "spinner_anim_1", "spinner_anim_2",
                   "spinner_anim_1", "spinner_anim_2"],
    },
    "full_page_nav": {
        "description": "Full screen changes (like page navigation). Large diff test.",
        "frames": ["blank_desktop", "large_change", "large_change", "large_change"],
    },
    "form_fill": {
        "description": "Form fields get populated. Multi-ROI test.",
        "frames": ["multi_roi_1", "multi_roi_1", "multi_roi_2", "multi_roi_2"],
    },
    "cursor_blink": {
        "description": "Cursor moves in text. Small ROI test.",
        "frames": ["blank_desktop", "cursor_moved", "cursor_moved", "cursor_moved"],
    },
}


def get_scenario(name: str) -> dict | None:
    return scenario_defs.get(name)


__all__ = ["scenes", "scenario_defs", "render_scene", "get_scenario"]
