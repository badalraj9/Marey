import cv2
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

def get_rois_from_diff(mask: np.ndarray,
                       min_area: int = 500,
                       scale_factor: float = 1.0,
                       dilation_kernel: int = 15) -> list[tuple[int, int, int, int]]:
    """Extract bounding boxes from a binary mask.
    Returns: list of (x, y, w, h) in FULL-RES coordinates (mask coords / scale_factor).
    """
    kernel = np.ones((dilation_kernel, dilation_kernel), np.uint8)
    dilated = cv2.dilate(mask, kernel, iterations=1)
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    rois = []
    for contour in contours:
        if cv2.contourArea(contour) >= min_area:
            x, y, w, h = cv2.boundingRect(contour)
            # Scale coordinates back up to full native resolution
            fx = int(x / scale_factor)
            fy = int(y / scale_factor)
            fw = int(w / scale_factor)
            fh = int(h / scale_factor)
            rois.append((fx, fy, fw, fh))

    return rois
