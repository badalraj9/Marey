# marey/core/retries.py
# Tenacity-based retry decorators for all external calls.
# Usage:
#   @retry_api
#   def call_openrouter(...): ...
#
#   @retry_db
#   def commit_region(...): ...

import logging

try:
    from tenacity import (
        retry,
        stop_after_attempt,
        wait_exponential,
        retry_if_exception_type,
        before_sleep_log,
    )
    TENACITY_AVAILABLE = True
except ImportError:
    TENACITY_AVAILABLE = False

logger = logging.getLogger(__name__)


def _noop_decorator(fn):
    """Fallback when tenacity is not installed — calls function directly."""
    return fn


if TENACITY_AVAILABLE:
    # For OpenRouter / LM Studio / any HTTP API call
    retry_api = retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )

    # For PostgreSQL / Qdrant — tighter, faster
    retry_db = retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=5),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )

    # For short operations that should fail fast (e.g. health checks)
    retry_fast = retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.2, min=0.2, max=2),
        reraise=True,
    )

else:
    retry_api = _noop_decorator
    retry_db = _noop_decorator
    retry_fast = _noop_decorator
