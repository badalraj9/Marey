"""Tests for mesh topology."""
import pytest
from marey.mesh import Node, NodeResult, MeshContext, MeshRouter, ExecutionEngine
import asyncio


class DummyNode(Node):
    """Test node implementation."""
    
    def __init__(self, node_id="dummy", result_value=None):
        super().__init__(node_id)
        self.result_value = result_value or {"processed": True}
    
    async def process(self, data, ctx):
        await asyncio.sleep(0.001)  # Simulate async work
        return NodeResult(
            node_id=self.node_id,
            data=self.result_value,
            confidence=0.9,
            metadata={"test": True},
        )


@pytest.mark.asyncio
async def test_node_creation():
    node = DummyNode()
    assert node.node_id == "dummy"
    assert node.should_process(None, MeshContext(frame_id="test"))


@pytest.mark.asyncio
async def test_node_process():
    node = DummyNode()
    ctx = MeshContext(frame_id="test")
    result = await node.process("input", ctx)
    assert result.node_id == "dummy"
    assert result.data == {"processed": True}
    assert result.confidence == 0.9


def test_mesh_context():
    ctx = MeshContext(frame_id="test", session_id="sess1")
    assert ctx.frame_id == "test"
    assert ctx.session_id == "sess1"
    assert ctx.step == 0
    assert ctx.visited_nodes == set()


def test_mesh_router_default_route():
    router = MeshRouter()
    router.set_default(["node1", "node2"])
    assert router.route(None) == ["node1", "node2"]


def test_mesh_router_content_type():
    router = MeshRouter()
    router.set_default(["default"])
    router.add_route("image", ["capture", "score"])
    router.add_route("text", ["ocr", "extract"])
    
    assert router.route(None, "image") == ["capture", "score"]
    assert router.route(None, "text") == ["ocr", "extract"]
    assert router.route(None) == ["default"]


def test_mesh_router_parallel():
    router = MeshRouter()
    router.add_route("image", ["capture", "score"])
    router.add_route("text", ["ocr", "extract"])
    
    nodes = router.parallel_route(None, ["image", "text"])
    assert "capture" in nodes
    assert "score" in nodes
    assert "ocr" in nodes
    assert "extract" in nodes


@pytest.mark.asyncio
async def test_execution_engine_single_node():
    engine = ExecutionEngine()
    engine.router.set_default(["test_node"])
    node = DummyNode("test_node")
    engine.register(node)
    
    ctx = MeshContext(frame_id="test")
    results = await engine.execute("input", ctx)
    
    assert "test_node" in results
    assert results["test_node"].node_id == "test_node"


@pytest.mark.asyncio
async def test_execution_engine_parallel():
    engine = ExecutionEngine()
    engine.router.set_default(["node1", "node2", "node3"])
    
    node1 = DummyNode("node1")
    node2 = DummyNode("node2", {"value": 2})
    node3 = DummyNode("node3", {"value": 3})
    
    engine.register(node1)
    engine.register(node2)
    engine.register(node3)
    
    ctx = MeshContext(frame_id="test")
    results = await engine.execute("input", ctx)
    
    assert len(results) == 3
    assert "node1" in results
    assert "node2" in results
    assert "node3" in results


@pytest.mark.asyncio
async def test_execution_engine_filter_by_should_process():
    class SelectiveNode(Node):
        def __init__(self, node_id, should_run):
            super().__init__(node_id)
            self.should_run = should_run
        
        def should_process(self, data, ctx):
            return self.should_run
        
        async def process(self, data, ctx):
            return NodeResult(node_id=self.node_id, data="ok")
    
    engine = ExecutionEngine()
    engine.router.set_default(["run", "skip"])
    
    node1 = SelectiveNode("run", True)
    node2 = SelectiveNode("skip", False)
    
    engine.register(node1)
    engine.register(node2)
    
    ctx = MeshContext(frame_id="test")
    results = await engine.execute("input", ctx)
    
    assert "run" in results
    assert "skip" not in results