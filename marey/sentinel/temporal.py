from collections import deque
import numpy as np

class TemporalSmoother:
    def __init__(self, window_size: int = 5) -> None:
        self.window_size = window_size
        self._history: dict[str, deque[tuple[int, int, int, int]]] = {}

    def update(self, roi_hash: str, bbox: tuple[int, int, int, int]) -> bool:
        """Track bbox history for this roi_hash.
        Returns False if bbox is oscillating (animation detected) → suppress.
        Returns True if bbox is stable or moving linearly → propagate.
        """
        if roi_hash not in self._history:
            self._history[roi_hash] = deque(maxlen=self.window_size)

        self._history[roi_hash].append(bbox)

        if len(self._history[roi_hash]) < 3:
            return True

        history = list(self._history[roi_hash])

        centers = [(x + w // 2, y + h // 2) for x, y, w, h in history]

        cx_arr = np.array([c[0] for c in centers])
        cy_arr = np.array([c[1] for c in centers])

        if np.std(cx_arr) < 3 and np.std(cy_arr) < 3:
            return False

        if len(history) >= 4:
            if self._is_repeating_pattern(history):
                return False

        return True

    def _is_repeating_pattern(self, history: list[tuple[int, int, int, int]]) -> bool:
        """Detect if bbox sequence is repeating (animation/spinner pattern)."""
        if len(history) < 4:
            return False

        recent = history[-4:]
        n = len(recent)

        for step in range(1, n // 2 + 1):
            chunks = [recent[i:i + step] for i in range(0, n, step)]
            if len(chunks) < 2:
                continue

            all_equal = all(
                chunks[0] == chunks[j]
                for j in range(1, len(chunks))
            )
            if all_equal and len(chunks[0]) == step:
                return True

        return False

    def clear(self, roi_hash: str) -> None:
        """Clear history for a given roi_hash."""
        if roi_hash in self._history:
            del self._history[roi_hash]