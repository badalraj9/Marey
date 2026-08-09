from marey.types import Region
from marey.config import get_config

def is_blacklisted(region: Region) -> bool:
    """Check if region is blacklisted based on content or metadata."""
    from marey.iris.filter import PrivacyFilter
    pf = PrivacyFilter()
    return pf.is_blacklisted(region)

def is_secure(region: Region) -> bool:
    """Check if region contains sensitive data."""
    from marey.iris.filter import PrivacyFilter
    pf = PrivacyFilter()
    return pf.is_secure(region)

def should_capture(region: Region) -> bool:
    """Returns False if region should NOT be captured (privacy blocked)."""
    from marey.iris.filter import PrivacyFilter
    pf = PrivacyFilter()
    return pf.should_capture(region)

def get_audit_log() -> list[dict]:
    """Return audit log of privacy decisions."""
    from marey.iris.filter import PrivacyFilter
    pf = PrivacyFilter()
    return pf.get_audit_log()

__all__ = ["is_blacklisted", "is_secure", "should_capture", "get_audit_log"]