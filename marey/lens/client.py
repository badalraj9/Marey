import asyncio
import time
from typing import Callable, AsyncGenerator
import cv2

from marey.config import get_config
from marey.types import TaskContext, LobeDelta, Region, ROI
from marey.atlas.model import WorldModel
from marey.nerve.bus import EventBus
from marey.memory import MemoryBridge


class MareyClient:
    def __init__(self, goal: str, backend: str = "cloud", db_path: str = "marey.db"):
        self.goal = goal
        self._task = TaskContext(goal=goal)
        self._world = WorldModel(db_path=db_path)
        self._bus = EventBus()
        self._reasoner = _init_reasoner(backend)
        self._memory = MemoryBridge()
        self._running = False
        self._loop = None

    async def run(self):
        """Run with automatic action execution."""
        from marey.retina.mss_backend import MssBackend
        from marey.sentinel.loop import SentinelLoop
        from marey.cortex.onnx_scorer import ONNXSalienceScorer
        from marey.fovea.extractor import extract as fovea_extract
        from marey.spine.enricher import enrich as spine_enrich
        from marey.iris.filter import should_capture as iris_should_capture
        from marey.reflex.executor import Executor

        retina = MssBackend()
        scorer = ONNXSalienceScorer()
        executor = Executor()

        def on_rois(rois: list[ROI], frame):
            asyncio.create_task(
                self._process_rois(rois, frame, scorer, fovea_extract, spine_enrich, iris_should_capture, executor)
            )

        sentinel = SentinelLoop(capture_backend=retina, on_roi_detected=on_rois)
        self._running = True

        # Run sentinel in async loop
        try:
            await sentinel.run_async()
        finally:
            sentinel.stop()

    async def _process_rois(self, rois: list[ROI], frame, scorer, fovea_extract, spine_enrich, iris_should_capture, executor):
        if not rois:
            return

        img = frame.pixels if hasattr(frame, 'pixels') else frame

        salient_rois = []
        for roi in rois:
            crop = img[roi.y:roi.y+roi.h, roi.x:roi.x+roi.w]
            score = scorer.score(crop, roi)
            roi.salience_score = score
            if score >= get_config().CORTEX_SALIENCE_THRESHOLD:
                salient_rois.append((crop, roi))
                self._memory.store_roi(roi, frame.id)

        if not salient_rois:
            return

        regions = []
        for crop, roi in salient_rois:
            region = fovea_extract(crop, roi)
            regions.append(region)

        regions = [r for r in regions if iris_should_capture(r)]
        if not regions:
            return

        for region in regions:
            enrichment = spine_enrich(region)
            self._world.commit(region, enrichment)

        since = time.time() - 1.0
        changed = self._world.delta(since)
        if not changed:
            return

        relevant = self._world.query(self.goal, top_k=10)
        crop = _crop_changed_regions(frame, changed)

        lobe_delta = LobeDelta(
            task=self._task,
            delta=changed,
            relevant_world=relevant,
            screenshot_crop=crop,
        )

        plan = await self._reasoner.plan_async(lobe_delta) if hasattr(self._reasoner, 'plan_async') else self._reasoner.plan(lobe_delta)
        result = executor.execute(plan)

        if result.get("success"):
            self._task.completed_steps.extend(plan.steps)
        else:
            self._task.failed_steps.append((plan.steps[-1], result.get("reason", "unknown")))
            self._task.replan_count += 1

        self._bus.publish(_make_event("ActionPlanExecuted", task=self._task, plan=plan, result=result))

    async def stream(self) -> AsyncGenerator[LobeDelta, None]:
        """Stream mode - observe without executing actions."""
        from marey.retina.mss_backend import MssBackend
        from marey.sentinel.loop import SentinelLoop
        from marey.cortex.onnx_scorer import ONNXSalienceScorer
        from marey.fovea.extractor import extract as fovea_extract
        from marey.spine.enricher import enrich as spine_enrich
        from marey.iris.filter import should_capture as iris_should_capture

        retina = MssBackend()
        scorer = ONNXSalienceScorer()
        
        delta_queue: asyncio.Queue[LobeDelta | None] = asyncio.Queue(maxsize=10)
        
        def on_rois_callback(rois, frame):
            print(f"[SENTINEL] {len(rois)} ROIs -> pipeline", flush=True)
            task = asyncio.create_task(
                self._on_rois_stream(rois, frame, scorer, fovea_extract, spine_enrich, iris_should_capture, delta_queue)
            )
            # Surface any silent exceptions from the async task
            def _on_task_done(t):
                if not t.cancelled() and t.exception():
                    import traceback
                    print(f"[ROI TASK ERROR] {t.exception()}", flush=True)
                    traceback.print_exception(type(t.exception()), t.exception(), t.exception().__traceback__)
            task.add_done_callback(_on_task_done)
        
        sentinel = SentinelLoop(capture_backend=retina, on_roi_detected=on_rois_callback)
        self._running = True
        await sentinel.start()

        # Run sentinel in background while we wait for results
        sentinel_task = asyncio.create_task(sentinel.run_async())
        
        while self._running:
            try:
                delta = await asyncio.wait_for(delta_queue.get(), timeout=2.0)
                if delta is not None:
                    yield delta
            except asyncio.TimeoutError:
                pass  # Nothing new — sentinel is idle, that's fine
            except Exception as e:
                import logging
                logging.getLogger(__name__).error("stream() loop error: %s", e, exc_info=True)
                print(f"[STREAM ERROR] {e}", flush=True)
                break
        
        sentinel_task.cancel()
        try:
            await sentinel_task
        except asyncio.CancelledError:
            pass
        
        sentinel.stop()
    
    async def _on_rois_stream(self, rois, frame, scorer, fovea_extract, spine_enrich, iris_should_capture, delta_queue):
        if not rois:
            return

        img = frame.pixels if hasattr(frame, 'pixels') else frame

        salient_rois = []
        for roi in rois:
            crop = img[roi.y:roi.y+roi.h, roi.x:roi.x+roi.w]
            score = scorer.score(crop, roi)
            if score >= get_config().CORTEX_SALIENCE_THRESHOLD:
                salient_rois.append((crop, roi))
                self._memory.store_roi(roi, frame.id)

        print(f"  cortex: {len(salient_rois)}/{len(rois)} passed salience", flush=True)
        if not salient_rois:
            return

        regions = []
        for crop, roi in salient_rois:
            region = fovea_extract(crop, roi)
            regions.append(region)

        regions = [r for r in regions if iris_should_capture(r)]
        print(f"  iris: {len(regions)} passed filter", flush=True)
        if not regions:
            return

        for region in regions:
            enrichment = spine_enrich(region)
            self._world.commit(region, enrichment)

        since = time.time() - 1.0
        changed = self._world.delta(since)
        if not changed:
            return

        relevant = self._world.query(self.goal, top_k=10)
        crop = _crop_changed_regions(frame, changed)

        lobe_delta = LobeDelta(
            task=self._task,
            delta=changed,
            relevant_world=relevant,
            screenshot_crop=crop,
        )

        try:
            delta_queue.put_nowait(lobe_delta)
        except asyncio.QueueFull:
            pass

    async def wait_until(self, condition: Callable, timeout_ms: int):
        return await self._bus.wait_until(condition, timeout_ms)

    def stop(self):
        self._running = False
        if self._world:
            self._world.close()

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def world_model(self):
        return self._world

    @property
    def event_bus(self):
        return self._bus

    @property
    def memory_bridge(self):
        return self._memory

    def recall(self, query: str, limit: int = 5) -> list:
        """Recall relevant memories by query."""
        return self._memory.recall(query, limit)


def _init_reasoner(backend: str):
    from marey.lobe.reasoner import OpenRouterReasoner, LocalReasoner
    if backend == "cloud":
        return OpenRouterReasoner()
    return LocalReasoner()


def _crop_changed_regions(frame, regions: list[Region]) -> bytes | None:
    if not regions:
        return None

    xs = [r.coords[0] for r in regions]
    ys = [r.coords[1] for r in regions]
    x1 = min(xs)
    y1 = min(ys)
    x2 = max(r.coords[0] + r.coords[2] for r in regions)
    y2 = max(r.coords[1] + r.coords[3] for r in regions)

    if hasattr(frame, 'pixels'):
        img = frame.pixels
    else:
        img = frame

    crop = img[y1:y2, x1:x2]
    _, buf = cv2.imencode(".png", crop)
    return buf.tobytes()


def _make_event(event_type: str, **kwargs):
    from marey.types.events import ActionPlanExecuted
    return ActionPlanExecuted(
        goal_id=kwargs.get("task", {}).goal if "task" in kwargs else "",
        plan_id=kwargs.get("plan", {}).id if "plan" in kwargs else "",
        steps_executed=len(kwargs.get("plan", {}).steps) if "plan" in kwargs else 0,
    )


def create_client(goal: str, backend: str = "cloud") -> MareyClient:
    return MareyClient(goal=goal, backend=backend)


__all__ = ["MareyClient", "create_client"]