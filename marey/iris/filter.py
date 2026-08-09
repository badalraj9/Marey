import re
from datetime import datetime
from marey.types import Region
from marey.config import get_config

SECURE_PATTERNS = [
    r'\d{3}-\d{2}-\d{4}',  # SSN
    r'\d{16}',  # Credit card
    r'password',
    r'secret',
    r'api[_-]?key',
    r'token',
    r'Bearer\s+\w+',
    r'private[_-]?key',
]
BLACKLISTED_APPS = [
    "1Password",
    "LastPass",
    "Bitwarden",
    "KeePass",
    "Dashlane",
    "NordPass",
    "Enpass",
]


class PrivacyFilter:
    def __init__(self):
        config = get_config()
        self._blacklist = set(config.IRIS_BLACKLIST_APPS)
        self._secure_patterns = [re.compile(p, re.IGNORECASE) for p in config.IRIS_SECURE_PATTERNS]
        self._audit_log = []
    
    def is_blacklisted(self, region: Region) -> bool:
        """Check if region is blacklisted based on content."""
        content = (region.content or "").lower()
        
        for app in self._blacklist:
            if app.lower() in content:
                self._audit("block", region.id, f"blacklisted app: {app}")
                return True
        
        return False
    
    def is_secure(self, region: Region) -> bool:
        """Check if region contains sensitive data."""
        content = region.content or ""
        
        for pattern in self._secure_patterns:
            if pattern.search(content):
                self._audit("secure", region.id, "sensitive pattern matched")
                return True
        
        if region.label and "password" in region.label.lower():
            return True
        
        return False
    
    def should_capture(self, region: Region) -> bool:
        """Returns False if region should NOT be captured (privacy blocked)."""
        if self.is_blacklisted(region):
            return False
        
        if self.is_secure(region):
            region.is_secure = True
            return True
        
        return True
    
    def get_audit_log(self) -> list[dict]:
        """Return audit log of privacy decisions."""
        return self._audit_log.copy()
    
    def _audit(self, decision: str, region_id: str, reason: str):
        self._audit_log.append({
            "timestamp": datetime.now().isoformat(),
            "decision": decision,
            "region_id": region_id,
            "reason": reason,
        })


def is_blacklisted(region: Region) -> bool:
    """Check if region is blacklisted based on content or metadata."""
    pf = PrivacyFilter()
    return pf.is_blacklisted(region)


def is_secure(region: Region) -> bool:
    """Check if region contains sensitive data."""
    pf = PrivacyFilter()
    return pf.is_secure(region)


def should_capture(region: Region) -> bool:
    """Returns False if region should NOT be captured (privacy blocked)."""
    pf = PrivacyFilter()
    return pf.should_capture(region)


def get_audit_log() -> list[dict]:
    """Return audit log of privacy decisions."""
    pf = PrivacyFilter()
    return pf.get_audit_log()


__all__ = ["PrivacyFilter", "is_blacklisted", "is_secure", "should_capture", "get_audit_log"]