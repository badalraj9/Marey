import cv2
import hashlib
import numpy as np

def compute_diff(frame1: np.ndarray, frame2: np.ndarray, threshold: int = 25) -> np.ndarray:
    """Compute absolute difference between two grayscale frames and apply threshold.
    Returns: Binary diff mask (uint8).
    """
    if frame1.shape != frame2.shape:
        raise ValueError("Frames must have the same shape to compute diff.")

    diff = cv2.absdiff(frame1, frame2)
    _, mask = cv2.threshold(diff, threshold, 255, cv2.THRESH_BINARY)
    return mask

def _hash_crop(crop: np.ndarray) -> str:
    """MD5 hash of the pixel data to detect content changes."""
    return hashlib.md5(crop.tobytes()).hexdigest()

def get_rois_from_diff(mask: np.ndarray,
                       full_frame: np.ndarray,
                       min_area: int = 500,
                       scale_factor: float = 1.0,
                       dilation_kernel: int = 15) -> list[tuple[int, int, int, int, str]]:
    """Extract bounding boxes from a binary mask.
    Returns: list of (x, y, w, h, pixel_hash) in FULL-RES coordinates.
    Each ROI includes the MD5 hash of its crop from full_frame.
    """
    kernel = np.ones((dilation_kernel, dilation_kernel), np.uint8)
    dilated = cv2.dilate(mask, kernel, iterations=1)
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    rois = []
    max_y, max_x = full_frame.shape[:2]
    for contour in contours:
        if cv2.contourArea(contour) >= min_area:
            x, y, w, h = cv2.boundingRect(contour)
            fx = int(x / scale_factor)
            fy = int(y / scale_factor)
            fw = int(w / scale_factor)
            fh = int(h / scale_factor)
            cx, cy = max(0, fx), max(0, fy)
            cw, ch = min(fw, max_x - cx), min(fh, max_y - cy)
            if cw <= 0 or ch <= 0:
                continue
            crop = full_frame[cy:cy+ch, cx:cx+cw]
            pixel_hash = _hash_crop(crop)
            rois.append((fx, fy, fw, fh, pixel_hash))

    return rois
