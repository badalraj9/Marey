import re
from marey.types import Region, ContentType

BUTTON_KEYWORDS = {"button", "submit", "cancel", "ok", "save", "delete", "edit", "close", "confirm", "apply", "reset"}
INPUT_KEYWORDS = {"input", "search", "email", "password", "username", "phone", "text", "submit"}
LINK_KEYWORDS = {"link", "click", "here", "learn more", "read more", "view all"}
HEADING_KEYWORDS = {"heading", "h1", "h2", "h3", "title", "header"}
CHECKBOX_KEYWORDS = {"checkbox", "check", "agree", "terms", "conditions", "newsletter"}
RADIO_KEYWORDS = {"radio", "option", "select", "choose"}
MODAL_KEYWORDS = {"modal", "dialog", "popup", "alert", "confirm", "warning", "error"}


class AccessibilityEnricher:
    def __init__(self):
        self._cache = {}
    
    def enrich(self, region: Region) -> dict:
        """Enrich Region with accessibility metadata."""
        role = self._get_role(region)
        label = self._get_label(region)
        description = self._get_description(region)
        
        return {
            "role": role,
            "label": label,
            "description": description,
            "precise_coords": region.coords,
        }
    
    def enrich_batch(self, regions: list[Region]) -> list[dict]:
        """Enrich multiple regions."""
        return [self.enrich(r) for r in regions]
    
    def _get_role(self, region: Region) -> str:
        """Determine ARIA role from ROI content."""
        content = region.content.lower() if region.content else ""
        
        if any(kw in content for kw in BUTTON_KEYWORDS):
            return "button"
        
        if any(kw in content for kw in INPUT_KEYWORDS):
            if "password" in content:
                return "passwordbox"
            return "textbox"
        
        if any(kw in content for kw in LINK_KEYWORDS):
            return "link"
        
        if any(kw in content for kw in HEADING_KEYWORDS):
            return "heading"
        
        if any(kw in content for kw in CHECKBOX_KEYWORDS):
            return "checkbox"
        
        if any(kw in content for kw in RADIO_KEYWORDS):
            return "radio"
        
        if any(kw in content for kw in MODAL_KEYWORDS):
            return "dialog"
        
        if region.content_type == ContentType.button:
            return "button"
        
        if region.content_type == ContentType.text:
            return "paragraph"
        
        return "region"
    
    def _get_label(self, region: Region) -> str:
        """Generate accessible label."""
        if region.label:
            return region.label
        
        content = region.content.strip() if region.content else ""
        content = re.sub(r'\s+', ' ', content)
        content = content[:50]
        return content
    
    def _get_description(self, region: Region) -> str:
        """Generate full description."""
        role = self._get_role(region)
        content = region.content.strip() if region.content else ""
        
        description = f"{role}: {content}" if content else role
        return description


from marey.config import get_config


def enrich(region: Region) -> dict:
    """Enrich Region with accessibility metadata."""
    config = get_config()
    enricher = AccessibilityEnricher()
    return enricher.enrich(region)


def enrich_batch(regions: list[Region]) -> list[dict]:
    """Enrich multiple regions efficiently."""
    enricher = AccessibilityEnricher()
    return enricher.enrich_batch(regions)