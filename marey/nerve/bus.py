import asyncio
import time
from collections import deque
from typing import Callable
from marey.types.events import MareyEvent
from marey.config import get_config


class EventBus:
    def __init__(self, max_depth: int = 1000):
        config = get_config()
        self._handlers: dict = {}
        self._subscription_id = 0
        self._queue: deque[MareyEvent] = deque(maxlen=max_depth or config.NERVE_QUEUE_MAX_DEPTH)
        self._dropped = 0
        
    def publish(self, event: MareyEvent) -> None:
        if len(self._queue) >= self._queue.maxlen:
            self._dropped += 1
            return
        
        self._queue.append(event)
        
        event_type = type(event)
        for sub_id, handler in self._handlers.items():
            if handler[0] is event_type or handler[0] is MareyEvent:
                try:
                    handler[1](event)
                except Exception:
                    pass
    
    def subscribe(self, event_type: type[MareyEvent], handler: Callable[[MareyEvent], None]) -> str:
        sub_id = f"sub_{self._subscription_id}"
        self._subscription_id += 1
        self._handlers[sub_id] = (event_type, handler)
        return sub_id
    
    def unsubscribe(self, subscription_id: str) -> None:
        if subscription_id in self._handlers:
            del self._handlers[subscription_id]
    
    def on_pattern(self, pattern: str, handler: Callable, semantic: bool = False) -> str:
        sub_id = f"pattern_{self._subscription_id}"
        self._subscription_id += 1
        self._handlers[sub_id] = (MareyEvent, handler)
        return sub_id
    
    async def wait_until(self, condition: Callable[[MareyEvent], bool], timeout_ms: int) -> MareyEvent | None:
        start = time.time()
        
        while time.time() - start < timeout_ms / 1000:
            for event in self._queue:
                if condition(event):
                    return event
            await asyncio.sleep(0.01)
        
        return None
    
    @property
    def queue_depth(self) -> int:
        return len(self._queue)
    
    @property
    def drop_count(self) -> int:
        return self._dropped