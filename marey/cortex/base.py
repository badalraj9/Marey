from abc import ABC, abstractmethod
from marey.types import ROI
import numpy as np

class SalienceScorer(ABC):

    @abstractmethod
    def score(self, crop: np.ndarray, roi: ROI) -> float:
        """Return salience score in range [0.0, 1.0].
        Must complete in under 2ms on CPU."""
        ...

    @abstractmethod
    def batch_score(self, crops: list[np.ndarray], rois: list[ROI]) -> list[float]:
        """Score multiple ROIs. More efficient than calling score() in a loop."""
        ...