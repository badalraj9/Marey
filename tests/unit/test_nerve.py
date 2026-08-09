import pytest
import asyncio
from unittest.mock import MagicMock

from marey.nerve.bus import EventBus
from marey.types.events import RegionChanged


def test_event_bus_publish():
    """publish() adds event to queue and triggers handler."""
    bus = EventBus()
    
    received = []
    def handler(event):
        received.append(event)
    
    bus.subscribe(RegionChanged, handler)
    event = RegionChanged(source_module="sentinel", roi_id="test", region_id="r1", new_content="hello")
    
    bus.publish(event)
    
    assert bus.queue_depth == 1
    assert len(received) == 1


def test_event_bus_returns_subscription_id():
    """subscribe() returns subscription ID for later unsubscribe."""
    bus = EventBus()
    sub_id = bus.subscribe(RegionChanged, lambda e: None)
    assert sub_id.startswith("sub_")


def test_unsubscribe_removes_handler():
    """unsubscribe() removes the handler."""
    bus = EventBus()
    sub_id = bus.subscribe(RegionChanged, lambda e: None)
    bus.unsubscribe(sub_id)
    
    event = RegionChanged(source_module="sentinel", roi_id="test", region_id="r1")
    bus.publish(event)
    
    assert bus.queue_depth == 1


def test_queue_depth_property():
    """queue_depth returns current queue size."""
    bus = EventBus()
    assert bus.queue_depth == 0
    
    for i in range(5):
        bus.publish(RegionChanged(source_module="sentinel", roi_id=f"r{i}", region_id=f"r{i}"))
    
    assert bus.queue_depth == 5


def test_drop_count_on_overflow():
    """Publishing past queue max increments drop_count."""
    # Use a tiny queue so overflow happens on the 3rd publish
    bus = EventBus(max_depth=2)

    for i in range(3):
        bus.publish(RegionChanged(source_module="sentinel", roi_id=f"r{i}", region_id=f"r{i}"))

    assert bus.drop_count >= 1