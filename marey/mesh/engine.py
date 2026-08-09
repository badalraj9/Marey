"""Async engine for orchestrating mesh node execution."""
import asyncio
from typing import Any
from .node import Node, NodeResult, MeshContext
from .router import MeshRouter


class ExecutionEngine:
    """Orchestrates parallel node execution with feedback support."""
    
    def __init__(self, router: MeshRouter | None = None):
        self.nodes: dict[str, Node] = {}
        self.router = router or MeshRouter()
    
    def register(self, node: Node):
        """Register a node with the engine."""
        self.nodes[node.node_id] = node
    
    def route(self, content_type: str, nodes: list[str]):
        """Add a routing rule."""
        self.router.add_route(content_type, nodes)
    
    async def execute(
        self,
        data: Any,
        ctx: MeshContext | None = None,
        content_type: str | None = None,
    ) -> dict[str, NodeResult]:
        """Execute nodes in parallel based on routing rules."""
        ctx = ctx or MeshContext(frame_id=str(0))
        node_names = self.router.route(data, content_type)
        
        # Filter to only registered nodes that should process
        tasks = []
        valid_nodes = []
        for name in node_names:
            if name in self.nodes:
                node = self.nodes[name]
                if node.should_process(data, ctx):
                    valid_nodes.append(node)
                    tasks.append(node.process(data, ctx))
        
        if not tasks:
            return {}
        
        results_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        results = {}
        for node, result in zip(valid_nodes, results_list):
            if isinstance(result, Exception):
                results[node.node_id] = NodeResult(
                    node_id=node.node_id,
                    data=None,
                    confidence=0.0,
                    metadata={"error": str(result)},
                )
            else:
                results[node.node_id] = result
                ctx.results[node.node_id] = result
        
        return results
    
    async def execute_with_feedback(
        self,
        data: Any,
        ctx: MeshContext,
        feedback_node: str,
        feedback_data: Any,
    ) -> dict[str, NodeResult]:
        """Execute with feedback loop from previous action."""
        # First run the feedback node
        if feedback_node in self.nodes:
            feedback_result = await self.nodes[feedback_node].process(feedback_data, ctx)
            
            # Use feedback to influence next routing
            content_type = feedback_result.metadata.get("content_type", "default")
            return await self.execute(data, ctx, content_type)
        
        return await self.execute(data, ctx)