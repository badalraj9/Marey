import numpy as np
import cv2
from marey.types import ROI


def classify_element(crop: np.ndarray, roi: ROI) -> tuple[str, str | None]:
    """Classify ROI element type and semantic role.
    Returns (element_type, role) tuple."""
    if crop is None or crop.size == 0:
        return "unknown", None
    
    h, w = crop.shape[:2]
    area = w * h
    
    # Aspect ratio based classification
    aspect = w / h if h > 0 else 1.0
    
    # Text-like: high aspect ratio, moderate to high frequency content
    if aspect > 2.0 and _text_like_content(crop):
        return "text", None
    
    # Button: roughly square or rectangular, bounded region
    if 0.3 < aspect < 4.0 and area > 500:
        role = _detect_button_role(crop, roi)
        return "button", role
    
    # Input field: wider than tall, often with border
    if aspect > 1.5 and aspect < 10.0:
        return "input", None
    
    # Image: low frequency content
    if _is_image_like(crop):
        return "image", None
    
    return "unknown", None


def _text_like_content(crop: np.ndarray) -> bool:
    """Check if crop has text-like high frequency patterns."""
    gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop
    edges = cv2.Sobel(gray, cv2.CV_64F, 1, 1, ksize=3)
    edge_density = np.mean(np.abs(edges)) / 255.0
    return edge_density > 0.1


def _is_image_like(crop: np.ndarray) -> bool:
    """Check if crop has image-like low frequency content."""
    gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    return laplacian_var < 100


def _detect_button_role(crop: np.ndarray, roi: ROI) -> str | None:
    """Detect semantic role of a button from context."""
    # Placeholder: would use OCR text + position heuristics
    # "Sign In", "Submit", "OK", "Cancel", etc.
    text_indicators = ["sign", "login", "submit", "ok", "yes", "confirm"]
    # Would check extracted text against indicators
    return None

def apply_rules(crop: np.ndarray, roi: ROI) -> float | None:
    """Apply hardcoded suppression rules.
    Returns 0.0 if ROI is known noise.
    Returns None if rules are inconclusive — pass to scorer."""
    if crop is None or crop.size == 0:
        return 0.0

    h, w = crop.shape[:2]
    area = w * h

    if area < 100:
        return 0.0

    if _is_spinner_pattern(crop, w, h):
        return 0.0

    if _is_clock_pattern(crop, w, h):
        return 0.0

    if _is_solid_noisy(crop, w, h):
        return 0.0

    return None

def _is_spinner_pattern(crop: np.ndarray, w: int, h: int) -> bool:
    """Detect circular spinner/loader with low fill rate."""
    if w < 15 or h < 15:
        return False

    gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop
    
    nonzero = np.count_nonzero(gray)
    fill_ratio = nonzero / gray.size
    
    if fill_ratio < 0.25 and fill_ratio > 0.01:
        return True
    
    return False

def _is_clock_pattern(crop: np.ndarray, w: int, h: int) -> bool:
    """Detect clock/time display (square, low variance center)."""
    if w < 30 or h < 30:
        return False

    aspect = w / h
    if 0.8 < aspect < 1.2:
        gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop
        center = gray[h//4:3*h//4, w//4:3*w//4]
        if center.size > 0 and np.std(center) < 10 and np.mean(center) > 100:
            return True

    return False

def _is_solid_noisy(crop: np.ndarray, w: int, h: int) -> bool:
    """Detect solid color or noise-like regions."""
    if h < 3:
        return False

    gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop

    if np.std(gray) < 5:
        return True

    return False