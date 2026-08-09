"""Dynamic routing for mesh processing paths."""
from typing import Any


class MeshRouter:
    """Selects processing paths based on content type and context."""
    
    def __init__(self):
        self._routes: dict[str, list[str]] = {}
        self._default_route: list[str] = []
    
    def add_route(self, content_type: str, nodes: list[str]):
        """Register a processing path for a content type."""
        self._routes[content_type] = nodes
    
    def set_default(self, nodes: list[str]):
        """Set default processing path."""
        self._default_route = nodes
    
    def route(self, data: Any, content_type: str | None = None) -> list[str]:
        """Get processing nodes for given input."""
        if content_type and content_type in self._routes:
            return self._routes[content_type]
        return self._default_route.copy()
    
    def parallel_route(self, data: Any, content_types: list[str]) -> list[str]:
        """Get all nodes that should run in parallel based on content types."""
        nodes = set()
        for ct in content_types:
            if ct in self._routes:
                nodes.update(self._routes[ct])
        return list(nodes)