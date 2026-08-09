import numpy as np
import cv2
from marey.types import ContentType
from marey.config import get_config

def preprocess(crop: np.ndarray, content_type: ContentType) -> np.ndarray:
    """Apply preprocessing pipeline appropriate for content type.
    - text: adaptive threshold + 2x upscale
    - table: grid detection preprocessing
    - image: contrast normalization
    - unknown: adaptive threshold default"""
    
    if crop is None or crop.size == 0:
        return crop
    
    if content_type == ContentType.text:
        return _preprocess_text(crop)
    elif content_type == ContentType.table:
        return _preprocess_table(crop)
    elif content_type == ContentType.image:
        return _preprocess_image(crop)
    else:
        return _preprocess_default(crop)

def _preprocess_text(crop: np.ndarray) -> np.ndarray:
    """Text preprocessing: grayscale + adaptive threshold + upscale."""
    config = get_config()
    upscale = config.FOVEA_UPSCALE_FACTOR
    
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    
    enhanced = cv2.resize(gray, None, fx=upscale, fy=upscale, interpolation=cv2.INTER_CUBIC)
    
    thresh = cv2.adaptiveThreshold(
        enhanced, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    
    return thresh

def _preprocess_table(crop: np.ndarray) -> np.ndarray:
    """Table preprocessing: enhance grid lines."""
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    laplacian = cv2.Laplacian(blurred, cv2.CV_64F)
    laplacian = np.uint8(np.absolute(laplacian))
    
    _, thresh = cv2.threshold(laplacian, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    return thresh

def _preprocess_image(crop: np.ndarray) -> np.ndarray:
    """Image preprocessing: contrast normalization."""
    lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB) if crop.ndim == 3 else crop
    
    if crop.ndim == 3:
        l, a, b = cv2.split(lab)
        l = cv2.equalizeHist(l)
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
    else:
        enhanced = cv2.equalizeHist(crop)
    
    return enhanced

def _preprocess_default(crop: np.ndarray) -> np.ndarray:
    """Default: grayscale + light normalization."""
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
    
    normalized = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    
    return normalized

def detect_content_type(crop: np.ndarray) -> ContentType:
    """Heuristic detection of content type from pixel structure."""
    if crop is None or crop.size == 0:
        return ContentType.unknown
    
    h, w = crop.shape[:2]
    
    gray = np.mean(crop, axis=2) if crop.ndim == 3 else crop
    
    high_freq = _estimate_high_freq(gray)
    aspect_ratio = w / h if h > 0 else 1.0
    
    if _has_grid_lines(gray):
        return ContentType.table
    
    if high_freq > 0.15 and aspect_ratio > 2.0:
        return ContentType.text
    
    if high_freq < 0.05:
        return ContentType.image
    
    return ContentType.unknown

def _estimate_high_freq(gray: np.ndarray) -> float:
    """Estimate high frequency content (text/edges)."""
    import numpy as np
    
    sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    magnitude = np.sqrt(sobelx**2 + sobely**2)
    
    return float(np.mean(magnitude) / 255.0)

def _has_grid_lines(gray: np.ndarray) -> bool:
    """Detect if image has horizontal/vertical grid lines (table)."""
    h, w = gray.shape
    
    if h < 20 or w < 20:
        return False
    
    horizontal = cv2.resize(gray, (100, 10))
    horizontal_mean = np.mean(horizontal, axis=1)
    horizontal_variance = np.var(horizontal_mean)
    
    vertical = cv2.resize(gray, (10, 100))
    vertical_mean = np.mean(vertical, axis=0)
    vertical_variance = np.var(vertical_mean)
    
    if horizontal_variance > 50 or vertical_variance > 50:
        return True
    
    return False