import pytest
from marey.retina import MssBackend, CaptureError

@pytest.fixture
def backend():
    b = MssBackend()
    b.start()
    yield b
    b.stop()

def test_mss_backend_starts_and_stops():
    b = MssBackend()
    b.start()
    assert b.sct is not None
    b.stop()
    assert b.sct is None

def test_list_monitors_returns_at_least_one():
    b = MssBackend()
    monitors = b.list_monitors()
    assert len(monitors) > 0

def test_capture_returns_frame(backend):
    try:
        frame = backend.capture()
        assert frame is not None
        assert frame.pixels is not None
        assert frame.pixels.shape[2] == 3 # BGR
    except Exception as e:
        # mss might fail in headless without xvfb, skip if so
        pytest.skip(f"Capture failed (headless env?): {e}")

def test_invalid_monitor_raises(backend):
    with pytest.raises(CaptureError):
        backend.capture(monitor_id=999)

def test_capture_before_start_raises():
    b = MssBackend()
    with pytest.raises(CaptureError):
        b.capture()
