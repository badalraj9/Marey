"""Mesh node interface for parallel processing."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class NodeResult:
    """Result from a mesh node processing."""
    node_id: str
    data: Any
    confidence: float = 1.0
    metadata: dict = field(default_factory=dict)
    next_nodes: list[str] = field(default_factory=list)


@dataclass  
class MeshContext:
    """Shared context passed between mesh nodes."""
    frame_id: str
    step: int = 0
    visited_nodes: set = field(default_factory=set)
    results: dict = field(default_factory=dict)
    session_id: str | None = None

    def __post_init__(self):
        if isinstance(self.visited_nodes, list):
            self.visited_nodes = set(self.visited_nodes)


class Node(ABC):
    """Base class for mesh processing nodes."""
    
    def __init__(self, node_id: str | None = None):
        self.node_id = node_id or self.__class__.__name__.lower()
        self._next_nodes: list[str] = []
    
    @property
    def next_nodes(self) -> list[str]:
        return self._next_nodes
    
    @next_nodes.setter
    def next_nodes(self, nodes: list[str]):
        self._next_nodes = nodes
    
    @abstractmethod
    async def process(self, data: Any, ctx: MeshContext) -> NodeResult:
        """Process input data and return result."""
        pass
    
    def should_process(self, data: Any, ctx: MeshContext) -> bool:
        """Determine if this node should process given input."""
        return True