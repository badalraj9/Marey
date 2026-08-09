import pytest
from marey.iris import is_blacklisted, is_secure, should_capture
from marey.types import Region, ContentType

def test_password_region_is_secure():
    """Region with 'password' content is marked secure."""
    region = Region(
        roi_id="test",
        content="Enter your password",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    assert is_secure(region) is True


def test_sensitive_pattern_is_secure():
    """Region with SSN pattern is marked secure."""
    region = Region(
        roi_id="test",
        content="SSN: 123-45-6789",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    assert is_secure(region) is True


def test_blacklisted_app_is_blocked():
    """Region containing blacklisted app name is blocked."""
    region = Region(
        roi_id="test",
        content="1PasswordVault",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    assert is_blacklisted(region) is True


def test_normal_region_should_capture():
    """Normal region should be captured."""
    region = Region(
        roi_id="test",
        content="Hello world",
        content_type=ContentType.text,
        confidence=0.9,
        coords=(10, 10, 100, 50),
        last_changed=0.0
    )
    
    assert should_capture(region) is True