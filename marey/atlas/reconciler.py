import time
import threading
from marey.atlas.model import WorldModel
from marey.retina.base import CaptureBackend
from marey.config import get_config


class Reconciler:
    def __init__(self, world_model: WorldModel, capture_backend: CaptureBackend):
        self.world_model = world_model
        self.capture_backend = capture_backend
        self.config = get_config()
        self._running = False
        self._thread: threading.Thread | None = None
    
    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
    
    def stop(self) -> None:
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
    
    def reconcile_now(self) -> dict:
        start = time.time()
        snapshot = self.world_model.snapshot()
        drift_count = 0
        
        for region_id, region in snapshot.items():
            if region.is_flagged:
                drift_count += 1
        
        elapsed_ms = (time.time() - start) * 1000
        return {
            'drift_count': drift_count,
            'corrected_regions': [],
            'elapsed_ms': elapsed_ms
        }
    
    def _loop(self):
        while self._running:
            time.sleep(self.config.RECONCILER_INTERVAL_S)
            if self._running:
                self.reconcile_now()