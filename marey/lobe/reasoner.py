import json
import base64
import asyncio

from marey.types import ActionPlan, ActionStep, VerificationContract, ActionType, LobeDelta
from marey.config import get_config
from marey.core.retries import retry_api

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False


# ─────────────────────────────────────────────────────────────────────────────
# OpenRouter Reasoner (cloud vision model)
# ─────────────────────────────────────────────────────────────────────────────

class OpenRouterReasoner:
    """
    Cloud reasoning via OpenRouter.
    Supports vision (image_url) when context contains 'image' key.
    Decorated with retry_api — 3 attempts with exponential backoff.
    """

    def __init__(self, model: str | None = None):
        config = get_config()
        self.model = model or config.LOBE_OPENROUTER_MODEL
        self.api_key = config.LOBE_OPENROUTER_API_KEY
        self.max_tokens = config.LOBE_OPENROUTER_MAX_TOKENS
        self.temperature = config.LOBE_TEMPERATURE
        self.base_url = "https://openrouter.ai/api/v1"
        self._client: httpx.AsyncClient | None = None

        if HTTPX_AVAILABLE and self.api_key:
            self._client = httpx.AsyncClient(timeout=30.0)

    def reason(self, prompt: str, context: dict) -> ActionPlan:
        if not self._client:
            return _local_fallback(prompt)
        try:
            return asyncio.run(self.reason_async(prompt, context))
        except Exception as e:
            return _local_fallback(prompt, error=str(e))

    async def reason_async(self, prompt: str, context: dict) -> ActionPlan:
        if not self._client:
            return _local_fallback(prompt)
        try:
            return await self._call(prompt, context)
        except Exception as e:
            return _local_fallback(prompt, error=str(e))

    async def plan_async(self, delta: LobeDelta) -> ActionPlan:
        prompt = self._build_prompt(delta)
        return await self.reason_async(prompt, {"delta": delta})

    def plan(self, delta: LobeDelta) -> ActionPlan:
        prompt = self._build_prompt(delta)
        return self.reason(prompt, {"delta": delta})

    def _build_prompt(self, delta: LobeDelta) -> str:
        task = delta.task
        
        completed = "\n".join(
            f"  ✓ {s.action.value} — {s.description}"
            for s in task.completed_steps
        ) or "  (none yet)"
        
        failed = "\n".join(
            f"  ✗ {s.action.value} — {s.description} | reason: {reason}"
            for s, reason in task.failed_steps
        ) or "  (none)"
        
        delta_desc = "\n".join(
            f"  [{r.content_type.value}] {r.content!r} "
            f"role={r.role or 'unknown'} "
            f"at {r.action_coords}"
            for r in delta.delta
        ) or "  (no changes this cycle)"
        
        world_desc = "\n".join(
            f"  [{r.content_type.value}] id={r.id} {r.content!r} "
            f"role={r.role or 'unknown'} "
            f"coords={r.action_coords} "
            f"confidence={r.confidence:.2f}"
            for r in delta.relevant_world
        ) or "  (empty)"
        
        replan = f" (replan #{task.replan_count})" if task.replan_count else ""
        
        return f"""TASK{replan}: {task.goal}

COMPLETED STEPS:
{completed}

FAILED STEPS:
{failed}

WHAT JUST CHANGED (delta):
{delta_desc}

CURRENT RELEVANT SCREEN STATE:
{world_desc}

Respond with JSON only:
{{
  "analysis": "brief reasoning",
  "steps": [
    {{"action": "click|type|scroll|hotkey|wait", "target_id": "region_id or null", "value": "text if type/hotkey", "delay_ms": 0, "description": "human readable"}}
  ],
  "confidence": 0.0-1.0,
  "expected_result": "what should be true after execution",
  "verify_region_id": "region_id to watch for verification or null"
}}
"""

    def _parse_action_plan(self, response: str, delta: LobeDelta) -> ActionPlan:
        text = response.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            data = json.loads(text)
            analysis = data.get("analysis", "")
            confidence = float(data.get("confidence", 0.7))

            steps = []
            for step_data in data.get("steps", []):
                action_str = step_data.get("action", "wait")
                target_id = step_data.get("target_id")
                value = step_data.get("value", "")
                delay_ms = int(step_data.get("delay_ms", 0))
                description = step_data.get("description", f"{action_str} on {target_id}")

                target_coords: tuple[int, int] | None = None
                if target_id:
                    for r in delta.relevant_world + delta.delta:
                        if r.id == target_id:
                            cx = r.action_coords[0] + r.action_coords[2] // 2
                            cy = r.action_coords[1] + r.action_coords[3] // 2
                            target_coords = (cx, cy)
                            break

                action_type = (
                    ActionType(action_str)
                    if action_str in [a.value for a in ActionType]
                    else ActionType.wait
                )
                steps.append(ActionStep(
                    action=action_type,
                    description=description,
                    target=target_coords,
                    value=value,
                    delay_ms=delay_ms,
                ))

            verify_region = (0, 0, 0, 0)
            verify_region_id = data.get("verify_region_id")
            if verify_region_id:
                for r in delta.relevant_world + delta.delta:
                    if r.id == verify_region_id:
                        verify_region = r.action_coords
                        break

            expected_result = VerificationContract(
                region_coords=verify_region,
                expected_content=data.get("expected_result"),
            )

            return ActionPlan(
                goal_id=data.get("goal_id", "model"),
                analysis=analysis[:300],
                confidence=confidence,
                steps=steps,
                expected_result=expected_result,
                verify_region=verify_region,
            )
        except (json.JSONDecodeError, ValueError, KeyError):
            return OpenRouterReasoner._parse_error(response)

    @staticmethod
    def _parse_error(response: str) -> ActionPlan:
        return ActionPlan(
            goal_id="parse_error",
            analysis=response[:300],
            confidence=0.0,
            steps=[ActionStep(action=ActionType.wait, description="JSON parse failed")],
            expected_result=VerificationContract(region_coords=(0, 0, 0, 0)),
            verify_region=(0, 0, 0, 0),
        )

    def reason_batch(self, prompts: list[str], contexts: list[dict]) -> list[ActionPlan]:
        return [self.reason(p, c) for p, c in zip(prompts, contexts)]

    def verify(self, action_plan: ActionPlan, expected: str) -> bool:
        return action_plan.goal_id == expected

    @retry_api
    async def _call(self, prompt: str, context: dict) -> ActionPlan:
        delta: LobeDelta = context.get("delta")
        messages = self._build_messages(prompt, delta)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://marey.ai",
            "X-Title": "Marey",
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        response = await self._client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_action_plan(content, delta)

    def _build_messages(self, prompt: str, delta: LobeDelta | None = None) -> list[dict]:
        content_parts: list = [{"type": "text", "text": prompt}]

        if delta and delta.screenshot_crop:
            b64 = base64.b64encode(delta.screenshot_crop).decode()
            image_url = f"data:image/png;base64,{b64}"
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": image_url, "detail": "high"},
            })

        return [{"role": "user", "content": content_parts}]

    async def close(self):
        if self._client:
            await self._client.aclose()


# ─────────────────────────────────────────────────────────────────────────────
# LM Studio Reasoner (local, OpenAI-compatible API)
# ─────────────────────────────────────────────────────────────────────────────

class LocalReasoner:
    """
    Local VLM via LM Studio (or any OpenAI-compatible server).
    Endpoint: MAREY_LOCAL_VLM_URL (default: http://localhost:1234/v1)
    Model:    MAREY_LOCAL_VLM_MODEL
    """

    def __init__(self, model: str | None = None, base_url: str | None = None):
        config = get_config()
        self.base_url = (base_url or config.LOBE_LOCAL_VLM_URL).rstrip("/")
        self.model = model or config.LOBE_LOCAL_VLM_MODEL
        self._client: httpx.AsyncClient | None = None

        if HTTPX_AVAILABLE:
            self._client = httpx.AsyncClient(timeout=60.0)

    def reason(self, prompt: str, context: dict) -> ActionPlan:
        if not self._client:
            return _local_fallback(prompt, reason="httpx not installed")
        try:
            return asyncio.run(self.reason_async(prompt, context))
        except Exception as e:
            return _local_fallback(prompt, error=str(e))

    async def reason_async(self, prompt: str, context: dict) -> ActionPlan:
        if not self._client:
            return _local_fallback(prompt, reason="httpx not installed")
        try:
            return await self._call(prompt, context)
        except Exception as e:
            return _local_fallback(prompt, error=str(e))

    def plan(self, delta: LobeDelta) -> ActionPlan:
        prompt = self._build_prompt(delta)
        return self.reason(prompt, {"delta": delta})

    def _build_prompt(self, delta: LobeDelta) -> str:
        task = delta.task
        
        completed = "\n".join(
            f"  ✓ {s.action.value} — {s.description}"
            for s in task.completed_steps
        ) or "  (none yet)"
        
        failed = "\n".join(
            f"  ✗ {s.action.value} — {s.description} | reason: {reason}"
            for s, reason in task.failed_steps
        ) or "  (none)"
        
        delta_desc = "\n".join(
            f"  [{r.content_type.value}] {r.content!r} "
            f"role={r.role or 'unknown'} "
            f"at {r.action_coords}"
            for r in delta.delta
        ) or "  (no changes this cycle)"
        
        world_desc = "\n".join(
            f"  [{r.content_type.value}] id={r.id} {r.content!r} "
            f"role={r.role or 'unknown'} "
            f"coords={r.action_coords} "
            f"confidence={r.confidence:.2f}"
            for r in delta.relevant_world
        ) or "  (empty)"
        
        replan = f" (replan #{task.replan_count})" if task.replan_count else ""
        
        return f"""TASK{replan}: {task.goal}

COMPLETED STEPS:
{completed}

FAILED STEPS:
{failed}

WHAT JUST CHANGED (delta):
{delta_desc}

CURRENT RELEVANT SCREEN STATE:
{world_desc}

Respond with JSON only:
{{
  "analysis": "brief reasoning",
  "steps": [
    {{"action": "click|type|scroll|hotkey|wait", "target_id": "region_id or null", "value": "text if type/hotkey", "delay_ms": 0, "description": "human readable"}}
  ],
  "confidence": 0.0-1.0,
  "expected_result": "what should be true after execution",
  "verify_region_id": "region_id to watch for verification or null"
}}
"""

    def _parse_action_plan(self, response: str, delta: LobeDelta) -> ActionPlan:
        text = response.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            data = json.loads(text)
            analysis = data.get("analysis", "")
            confidence = float(data.get("confidence", 0.7))

            steps = []
            for step_data in data.get("steps", []):
                action_str = step_data.get("action", "wait")
                target_id = step_data.get("target_id")
                value = step_data.get("value", "")
                delay_ms = int(step_data.get("delay_ms", 0))
                description = step_data.get("description", f"{action_str} on {target_id}")

                target_coords: tuple[int, int] | None = None
                if target_id:
                    for r in delta.relevant_world + delta.delta:
                        if r.id == target_id:
                            cx = r.action_coords[0] + r.action_coords[2] // 2
                            cy = r.action_coords[1] + r.action_coords[3] // 2
                            target_coords = (cx, cy)
                            break

                action_type = (
                    ActionType(action_str)
                    if action_str in [a.value for a in ActionType]
                    else ActionType.wait
                )
                steps.append(ActionStep(
                    action=action_type,
                    description=description,
                    target=target_coords,
                    value=value,
                    delay_ms=delay_ms,
                ))

            verify_region = (0, 0, 0, 0)
            verify_region_id = data.get("verify_region_id")
            if verify_region_id:
                for r in delta.relevant_world + delta.delta:
                    if r.id == verify_region_id:
                        verify_region = r.action_coords
                        break

            expected_result = VerificationContract(
                region_coords=verify_region,
                expected_content=data.get("expected_result"),
            )

            return ActionPlan(
                goal_id=data.get("goal_id", "model"),
                analysis=analysis[:300],
                confidence=confidence,
                steps=steps,
                expected_result=expected_result,
                verify_region=verify_region,
            )
        except (json.JSONDecodeError, ValueError, KeyError):
            return ActionPlan(
                goal_id="parse_error",
                analysis=response[:300],
                confidence=0.0,
                steps=[ActionStep(action=ActionType.wait, description="JSON parse failed")],
                expected_result=VerificationContract(region_coords=(0, 0, 0, 0)),
                verify_region=(0, 0, 0, 0),
            )

    def reason_batch(self, prompts: list[str], contexts: list[dict]) -> list[ActionPlan]:
        return [self.reason(p, c) for p, c in zip(prompts, contexts)]

    def verify(self, action_plan: ActionPlan, expected: str) -> bool:
        return action_plan.goal_id == expected

    @retry_api
    async def _call(self, prompt: str, context: dict) -> ActionPlan:
        delta: LobeDelta = context.get("delta")
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 512,
        }
        response = await self._client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return self._parse_action_plan(content, delta)

    async def close(self):
        if self._client:
            await self._client.aclose()

    def is_reachable(self) -> bool:
        try:
            import httpx as _httpx
            r = _httpx.get(f"{self.base_url}/models", timeout=2.0)
            return r.status_code == 200
        except Exception:
            return False


# ─────────────────────────────────────────────────────────────────────────────
# Shared fallback (used by all reasoners on connection / parse failure)
# ─────────────────────────────────────────────────────────────────────────────

def _local_fallback(prompt: str = "", error: str = "", reason: str = "") -> ActionPlan:
    """Return a safe no-op ActionPlan when no backend is reachable."""
    detail = error or reason or "no backend available"
    return ActionPlan(
        goal_id="fallback",
        analysis=detail[:300],
        confidence=0.0,
        steps=[ActionStep(action=ActionType.wait, description=f"fallback: {detail[:100]}")],
        expected_result=VerificationContract(region_coords=(0, 0, 0, 0)),
        verify_region=(0, 0, 0, 0),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Hybrid Reasoner — local first, cloud escalation
# ─────────────────────────────────────────────────────────────────────────────

class HybridReasoner:
    """
    Routes to LocalReasoner first. Escalates to OpenRouterReasoner if local
    confidence < HYBRID_LOCAL_THRESHOLD.
    """

    def __init__(self):
        self._local = LocalReasoner()
        self._cloud = OpenRouterReasoner()
        self._config = get_config()

    def reason(self, prompt: str, context: dict) -> ActionPlan:
        local_plan = self._local.reason(prompt, context)
        if local_plan.confidence >= self._config.HYBRID_LOCAL_THRESHOLD:
            return local_plan
        return self._cloud.reason(prompt, context)

    async def reason_async(self, prompt: str, context: dict) -> ActionPlan:
        local_plan = await self._local.reason_async(prompt, context)
        if local_plan.confidence >= self._config.HYBRID_LOCAL_THRESHOLD:
            return local_plan
        return await self._cloud.reason_async(prompt, context)

    def plan(self, delta: LobeDelta) -> ActionPlan:
        local_plan = self._local.plan(delta)
        if local_plan.confidence >= self._config.HYBRID_LOCAL_THRESHOLD:
            return local_plan
        return self._cloud.plan(delta)

    async def close(self):
        await self._local.close()
        await self._cloud.close()


# ─────────────────────────────────────────────────────────────────────────────
# Module-level convenience functions
# ─────────────────────────────────────────────────────────────────────────────

def _get_reasoner():
    config = get_config()
    backend = config.LOBE_DEFAULT_BACKEND
    if backend == "cloud":
        return OpenRouterReasoner()
    if backend == "hybrid":
        return HybridReasoner()
    return LocalReasoner()


def reason(prompt: str, context: dict) -> ActionPlan:
    return _get_reasoner().reason(prompt, context)


def plan(delta: LobeDelta) -> ActionPlan:
    return _get_reasoner().plan(delta)


__all__ = [
    "reason", "plan",
    "OpenRouterReasoner", "LocalReasoner", "HybridReasoner",
    "_local_fallback",
]