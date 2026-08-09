# marey/core/exceptions.py
# Unified exception hierarchy for all Marey modules.


class MareyError(Exception):
    """Base exception for all Marey errors."""


class CaptureError(MareyError):
    """retina/ failed to capture a frame."""


class ExtractionError(MareyError):
    """fovea/ failed to extract content from a region."""


class ReasoningError(MareyError):
    """lobe/ failed to produce a valid ActionPlan."""


class ActionError(MareyError):
    """reflex/ failed to execute an action step."""


class AtlasError(MareyError):
    """atlas/ failed to read/write the world model."""


class NerveError(MareyError):
    """nerve/ event bus error."""


class ConfigError(MareyError):
    """Invalid or missing configuration."""
