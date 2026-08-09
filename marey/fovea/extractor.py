import numpy as np
import cv2
from concurrent.futures import ThreadPoolExecutor
from marey.types import ROI, Region, ContentType
from marey.fovea.preprocessor import preprocess, detect_content_type
from marey.config import get_config


def extract(crop: np.ndarray, roi: ROI) -> Region:
    """Auto-select extractor, run extraction, return Region.
    Never raises — returns Region with confidence=0.0 on total failure."""
    config = get_config()
    
    try:
        content_type = detect_content_type(crop)
        processed = preprocess(crop, content_type)
        
        if content_type == ContentType.text:
            text, conf = _extract_text(processed)
            return _build_region(roi, text, content_type, conf)
        
        elif content_type == ContentType.table:
            table, conf = _extract_table(processed)
            return _build_region(roi, str(table), content_type, conf)
        
        elif content_type == ContentType.image:
            return _build_region(roi, "[image]", content_type, 0.5)
        
        else:
            text, conf = _extract_text(processed)
            if conf < config.FOVEA_OCR_FALLBACK_THRESHOLD:
                return _build_region(roi, text, ContentType.unknown, conf)
            return _build_region(roi, text, ContentType.text, conf)
    
    except Exception:
        return _build_region(roi, "", ContentType.unknown, 0.0)


def extract_async(crop: np.ndarray, roi: ROI, callback) -> None:
    """Submit extraction to thread pool. Calls callback on completion."""
    config = get_config()
    
    executor = ThreadPoolExecutor(max_workers=config.FOVEA_EXECUTOR_THREADS)
    executor.submit(_extract_and_callback, crop, roi, callback)


def _extract_and_callback(crop: np.ndarray, roi: ROI, callback) -> None:
    result = extract(crop, roi)
    callback(result)


def _extract_text(crop: np.ndarray) -> tuple[str, float]:
    """Extract text using Tesseract."""
    try:
        import pytesseract
        
        config = get_config()
        custom_config = f"--psm {config.FOVEA_TESSERACT_PSM} --oem {config.FOVEA_TESSERACT_OEM}"
        
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        
        data = pytesseract.image_to_string(gray, config=custom_config)
        
        conf_data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
        confidences = [int(c) for c in conf_data['conf'] if c != -1]
        avg_conf = np.mean(confidences) / 100.0 if confidences else 0.0
        
        return data.strip(), avg_conf
    
    except Exception:
        return "", 0.0


def _extract_table(crop: np.ndarray) -> tuple[list, float]:
    """Extract table as 2D list."""
    try:
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if crop.ndim == 3 else crop
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (10, 1))
        vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 10))
        
        horizontal_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, horizontal_kernel)
        vertical_lines = cv2.morphologyEx(binary, cv2.MORPH_OPEN, vertical_kernel)
        
        table_structure = horizontal_lines + vertical_lines
        
        contours, _ = cv2.findContours(table_structure, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        cells = []
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if w > 10 and h > 10:
                cell_crop = gray[y:y+h, x:x+w]
                text, _ = _extract_text(cell_crop)
                cells.append(text)
        
        n_cols = max(1, int(np.sqrt(len(cells)))) if cells else 1
        table = [cells[i:i+n_cols] for i in range(0, len(cells), n_cols)]
        
        return table, 0.5
    
    except Exception:
        return [[]], 0.0


def _build_region(roi: ROI, content: str, content_type: ContentType, confidence: float) -> Region:
    from marey.types import Region as RegionCls
    
    return RegionCls(
        roi_id=roi.id,
        content=content,
        content_type=content_type,
        confidence=confidence,
        coords=roi.bbox,
        last_changed=roi.timestamp,
    )