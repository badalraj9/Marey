from marey.types import Region
from marey.config import get_config

def enrich(region: Region) -> dict:
    """Enrich Region with accessibility metadata.
    Returns dict with role, label, precise_coords."""
    from marey.spine.enricher import AccessibilityEnricher
    enricher = AccessibilityEnricher()
    return enricher.enrich(region)

def enrich_batch(regions: list[Region]) -> list[dict]:
    """Enrich multiple regions efficiently."""
    from marey.spine.enricher import AccessibilityEnricher
    enricher = AccessibilityEnricher()
    return enricher.enrich_batch(regions)

__all__ = ["enrich", "enrich_batch"]