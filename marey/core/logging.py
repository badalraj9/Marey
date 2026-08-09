# marey/core/logging.py
# Structured logging with structlog (real) or stdlib fallback.
# All modules should: from marey.core.logging import get_logger
# then: logger = get_logger(__name__)

import logging
import sys

try:
    import structlog
    STRUCTLOG_AVAILABLE = True
except ImportError:
    STRUCTLOG_AVAILABLE = False


def _configure_structlog():
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer() if sys.stderr.isatty()
            else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


def get_logger(name: str):
    """Return a structured logger for the given module name."""
    if STRUCTLOG_AVAILABLE:
        _configure_structlog()
        return structlog.get_logger(name)
    # Stdlib fallback
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
    )
    return logging.getLogger(name)


# Prometheus metrics — STUB (real implementation in Phase 5)
class _MetricsStub:
    """No-op metrics stub. Replace with prometheus_client in Phase 5."""
    def inc(self, *a, **kw): pass
    def observe(self, *a, **kw): pass
    def set(self, *a, **kw): pass
    def labels(self, **kw): return self
    def time(self): return _TimerContext()

class _TimerContext:
    def __enter__(self): return self
    def __exit__(self, *a): pass

class Metrics:
    capture_duration   = _MetricsStub()
    roi_detected       = _MetricsStub()
    action_executed    = _MetricsStub()
    reasoning_latency  = _MetricsStub()
    ocr_confidence     = _MetricsStub()
    db_commits         = _MetricsStub()

metrics = Metrics()
