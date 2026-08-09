"""Standalone memory system for Marey based on MT principles.

Key adaptations from MT:
- Simplified truth vector (no authority decay, simpler scoring)
- Event sourcing for screen observations
- Activation spreading for context retrieval
- LRU eviction for memory management
"""
import math
import time
from collections import OrderedDict
from dataclasses import dataclass

from marey.types import ROI


@dataclass
class TruthVector:
    """Simplified truth scoring for Marey observations."""
    confidence: float = 0.5    # Certainty in observation [0.0, 1.0]
    freshness: float = 1.0   # Temporal relevance [0.0, 1.0], decays over time
    corroboration: int = 0   # How many times this fact was confirmed
    
    def score(self, age_seconds: float = 0) -> float:
        """Compute truth score with temporal decay."""
        # Freshness decays linearly over 1 hour
        fresh = max(0.0, 1.0 - (age_seconds / 3600.0))
        base = self.confidence * 0.6 + fresh * 0.4
        boost = math.log1p(self.corroboration) * 0.1
        return min(1.0, base + boost)


@dataclass
class MemoryEvent:
    """Stored screen observation."""
    event_id: str
    entity_id: str           # ROI id
    content: str
    coords: tuple[int, int, int, int]
    element_type: str
    truth: TruthVector
    timestamp: float
    frame_id: str
    role: str | None = None


class MemoryStore:
    """Event-sourced memory with activation spreading."""
    
    def __init__(self, max_events: int = 10000):
        self.events: OrderedDict[str, MemoryEvent] = OrderedDict()
        self.max_events = max_events
        self._entity_index: dict[str, list[str]] = {}  # entity_id -> [event_id]
    
    def add(self, roi: ROI, frame_id: str):
        """Add ROI observation to memory."""
        event = MemoryEvent(
            event_id=roi.id,
            entity_id=roi.id,
            content=getattr(roi, 'content', ''),
            coords=roi.bbox,
            element_type=roi.element_type,
            truth=TruthVector(
                confidence=roi.salience_score,
                freshness=1.0,
            ),
            timestamp=time.time(),
            frame_id=frame_id,
            role=roi.role,
        )
        
        self.events[event.event_id] = event
        self.events.move_to_end(event.event_id)
        
        # Index by entity
        if roi.id not in self._entity_index:
            self._entity_index[roi.id] = []
        self._entity_index[roi.id].append(event.event_id)
        
        # Evict oldest if over capacity
        while len(self.events) > self.max_events:
            self.events.popitem(last=False)
    
    def activate(self, query: str, limit: int = 5) -> list[tuple[str, float]]:
        """Find relevant memories via keyword matching + recency."""
        now = time.time()
        scores = []
        
        query_lower = query.lower()
        
        for event_id, event in self.events.items():
            # Keyword match in content
            content_match = query_lower in event.content.lower()
            element_match = query_lower in event.element_type.lower()
            role_match = event.role and query_lower in event.role.lower()
            
            if not (content_match or element_match or role_match):
                continue
            
            age = now - event.timestamp
            score = event.truth.score(age)
            scores.append((event_id, score))
        
        # Sort by score, return top
        scores.sort(key=lambda x: -x[1])
        return scores[:limit]
    
    def get(self, event_id: str) -> MemoryEvent | None:
        """Get event by id."""
        return self.events.get(event_id)
    
    def get_history(self, entity_id: str, limit: int = 5) -> list[MemoryEvent]:
        """Get observation history for an entity."""
        event_ids = self._entity_index.get(entity_id, [])
        return [self.events[eid] for eid in event_ids[:limit] if eid in self.events]


class MemoryBridge:
    """Bridge between Marey perception and memory."""
    
    def __init__(self):
        self.store = MemoryStore()
    
    def store_roi(self, roi: ROI, frame_id: str):
        """Store ROI observation."""
        self.store.add(roi, frame_id)
    
    def recall(self, query: str, limit: int = 5) -> list[MemoryEvent]:
        """Get relevant memories."""
        return [self.store.get(eid) for eid, _ in self.store.activate(query, limit) if self.store.get(eid)]
    
    def get_entity_history(self, roi_id: str) -> list[MemoryEvent]:
        """Get change history for an entity."""
        return self.store.get_history(roi_id)


__all__ = ["TruthVector", "MemoryEvent", "MemoryStore", "MemoryBridge"]