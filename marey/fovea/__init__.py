from marey.types import ROI, Region, ContentType

def extract(crop, roi: ROI) -> Region:
    """Auto-select extractor, run extraction, return Region.
    Never raises — returns Region with confidence=0.0 on total failure."""
    from marey.fovea.extractor import extract as _extract
    return _extract(crop, roi)

def extract_async(crop, roi: ROI, callback) -> None:
    """Submit extraction to thread pool. Calls callback on completion."""
    from marey.fovea.extractor import extract_async as _extract_async
    _extract_async(crop, roi, callback)

def preprocess(crop, content_type: ContentType):
    """Apply preprocessing pipeline appropriate for content type."""
    from marey.fovea.preprocessor import preprocess as _preprocess
    return _preprocess(crop, content_type)

def detect_content_type(crop) -> ContentType:
    """Heuristic detection of content type from pixel structure."""
    from marey.fovea.preprocessor import detect_content_type as _detect
    return _detect(crop)

__all__ = ["extract", "extract_async", "preprocess", "detect_content_type"]