import numpy as np
from marey.types import ROI, ContentType
from marey.cortex.base import SalienceScorer
from marey.cortex.rules import apply_rules
from marey.config import get_config

try:
    import clip
    CLIP_AVAILABLE = True
except ImportError:
    CLIP_AVAILABLE = False


class CLIPSalienceScorer(SalienceScorer):
    def __init__(self, model_name: str | None = None, query: str | None = None):
        self.config = get_config()
        self.model_name = model_name or self.config.CORTEX_CLIP_MODEL
        self.query = query or self.config.CORTEX_CLIP_QUERY
        self._model = None
        self._preprocess = None

        if CLIP_AVAILABLE:
            try:
                self._model, self._preprocess = clip.load(self.model_name)
            except Exception:
                pass

    def score(self, crop: np.ndarray, roi: ROI) -> float:
        rule_result = apply_rules(crop, roi)
        if rule_result is not None:
            return rule_result

        if self._model is None or self._preprocess is None:
            return self.config.CORTEX_SALIENCE_THRESHOLD

        try:
            import torch
            from torchvision.transforms import functional as F

            image = self._preprocess(crop).unsqueeze(0)
            text = clip.tokenize([self.query])

            with torch.no_grad():
                logits_per_image, _ = self._model(image, text)
                probs = logits_per_image.softmax(dim=-1)

            return float(probs[0][0])
        except Exception:
            return self.config.CORTEX_SALIENCE_THRESHOLD

    def batch_score(self, crops: list[np.ndarray], rois: list[ROI]) -> list[float]:
        if not crops:
            return []

        if self._model is None or self._preprocess is None:
            threshold = self.config.CORTEX_SALIENCE_THRESHOLD
            return [threshold] * len(crops)

        results = []
        for crop, roi in zip(crops, rois):
            results.append(self.score(crop, roi))

        return results