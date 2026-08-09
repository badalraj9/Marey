from abc import ABC, abstractmethod
from marey.types import Region

class Enricher(ABC):

    @abstractmethod
    def enrich(self, region: Region) -> dict:
        """Return accessibility metadata dict."""
        ...
    
    @abstractmethod
    def enrich_batch(self, regions: list[Region]) -> list[dict]:
        """Enrich multiple regions."""