import numpy as np
from marey.types import ROI
from marey.cortex.base import SalienceScorer
from marey.cortex.rules import apply_rules
from marey.config import get_config

try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
except ImportError:
    ONNX_AVAILABLE = False


class ONNXSalienceScorer(SalienceScorer):
    def __init__(self, model_path: str | None = None):
        self.config = get_config()
        self.model_path = model_path or self.config.CORTEX_ONNX_MODEL_PATH
        self._session = None

        if ONNX_AVAILABLE and self.model_path:
            try:
                self._session = ort.InferenceSession(
                    self.model_path,
                    providers=['CPUExecutionProvider']
                )
            except Exception:
                pass

    def score(self, crop: np.ndarray, roi: ROI) -> float:
        """
        Compute salience score.
        
        Pipeline:
        1. apply_rules() - fast heuristics filter known noise (spinners, clocks, solid)
        2. If rules inconclusive and ONNX model loaded - run inference
        3. Return max(ImageNet prob) clamped to [0.0, 1.0]
        
        NOTE: EfficientNet-Lite4 is an ImageNet classifier, NOT a salience model.
        It returns ~0.35 max prob for random noise (no confident class).
        For proper salience, either:
        - Fine-tune a dedicated salience model
        - Use CLIP-based scoring (cortex/clip_scorer.py)
        """
        rule_result = apply_rules(crop, roi)
        if rule_result is not None:
            return rule_result

        if self._session is None:
            return self.config.CORTEX_SALIENCE_THRESHOLD

        try:
            input_name = self._session.get_inputs()[0].name
            output_name = self._session.get_outputs()[0].name

            resized = self._preprocess(crop)
            input_data = resized[np.newaxis, :, :, :].astype(np.float32)

            result = self._session.run([output_name], {input_name: input_data})
            # Model outputs ImageNet class probs [1, 1000] - use max confidence
            score = float(result[0].max())

            return max(0.0, min(1.0, score))
        except Exception:
            return self.config.CORTEX_SALIENCE_THRESHOLD

    def batch_score(self, crops: list[np.ndarray], rois: list[ROI]) -> list[float]:
        if not crops:
            return []

        if self._session is None:
            threshold = self.config.CORTEX_SALIENCE_THRESHOLD
            return [threshold] * len(crops)

        results = []
        for crop, roi in zip(crops, rois):
            results.append(self.score(crop, roi))

        return results

    def _preprocess(self, crop: np.ndarray, target_size: tuple[int, int] = (224, 224)) -> np.ndarray:
        import cv2
        h, w = crop.shape[:2]
        target_h, target_w = target_size

        scale = min(target_w / w, target_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)

        resized = cv2.resize(crop, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        pad_w = target_w - new_w
        pad_h = target_h - new_h
        top = pad_h // 2
        left = pad_w // 2

        padded = np.zeros((target_h, target_w, 3), dtype=np.uint8)
        padded[top:top+new_h, left:left+new_w] = resized

        transposed = padded.transpose(2, 0, 1)
        normalized = transposed.astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406]).reshape(3, 1, 1)
        std = np.array([0.229, 0.224, 0.225]).reshape(3, 1, 1)
        normalized = (normalized - mean) / std

        return normalized