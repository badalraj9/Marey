"""
gradio_test.py — Marey full-pipeline test UI
Run:  python gradio_test.py
Opens a local Gradio UI to test each module independently.

Tabs:
  1. System Health   — check all external services
  2. Reasoner        — test OpenRouter / LM Studio with a text prompt
  3. Vision          — send a screenshot crop to a vision model
  4. World Model     — inspect/query the PostgreSQL atlas
  5. Event Bus       — publish a test event, watch queue depth
"""

import sys
import json
import time

try:
    import gradio as gr
    GRADIO_AVAILABLE = True
except ImportError:
    print("Gradio not installed. Run: pip install gradio")
    sys.exit(1)

# ── Health tab ────────────────────────────────────────────────────────────────

def run_health_check():
    from marey.core.health import check_all
    result = check_all()
    lines = []
    overall = result.pop("overall", "unknown")
    icon = "✅" if overall == "healthy" else "⚠️"
    lines.append(f"{icon} Overall: **{overall.upper()}**\n")
    for service, info in result.items():
        status = info.get("status", "?")
        emoji = {"ok": "✅", "configured": "✅", "available": "✅",
                 "error": "❌", "unavailable": "⚪", "unconfigured": "⚠️"}.get(status, "❓")
        detail = ""
        if "latency_ms" in info and info["latency_ms"]:
            detail += f" ({info['latency_ms']}ms)"
        if "reason" in info:
            detail += f" — {info['reason']}"
        if "model" in info:
            detail += f" — model: {info['model']}"
        if "models" in info:
            detail += f" — loaded: {', '.join(info['models'][:3])}"
        lines.append(f"{emoji} **{service}**: {status}{detail}")
    return "\n".join(lines)


# ── Reasoner tab ──────────────────────────────────────────────────────────────

def test_reasoner(prompt: str, backend: str) -> str:
    if not prompt.strip():
        return "⚠️ Enter a prompt first."
    try:
        from marey.config import get_config
        from marey.lobe.reasoner import OpenRouterReasoner, LocalReasoner, HybridReasoner

        t0 = time.time()
        if backend == "OpenRouter (cloud)":
            cfg = get_config()
            if not cfg.LOBE_OPENROUTER_API_KEY:
                return "❌ MAREY_OPENROUTER_API_KEY not set in .env"
            r = OpenRouterReasoner()
        elif backend == "LM Studio (local)":
            r = LocalReasoner()
        else:
            r = HybridReasoner()

        plan = r.reason(prompt, {})
        elapsed = round((time.time() - t0) * 1000)

        lines = [
            f"✅ **ActionPlan** ({elapsed}ms)\n",
            f"- goal_id: `{plan.goal_id}`",
            f"- confidence: `{plan.confidence:.2f}`",
            f"- analysis: {plan.analysis[:200]}",
            f"- steps: {len(plan.steps)}",
        ]
        for i, step in enumerate(plan.steps):
            lines.append(f"  {i+1}. `{step.action.value}` — {step.description}")
        return "\n".join(lines)
    except Exception as e:
        return f"❌ Error: {e}"


# ── Vision tab ────────────────────────────────────────────────────────────────

def test_vision(image, goal: str) -> str:
    if image is None:
        return "⚠️ Upload a screenshot or crop first."
    if not goal.strip():
        goal = "What UI element is this? What action should be taken?"
    try:
        import numpy as np
        from marey.lobe.reasoner import OpenRouterReasoner
        from marey.config import get_config

        cfg = get_config()
        if not cfg.LOBE_OPENROUTER_API_KEY:
            return "❌ MAREY_OPENROUTER_API_KEY not set in .env — vision requires cloud model"

        t0 = time.time()
        r = OpenRouterReasoner()
        # image from Gradio is a numpy array
        plan = r.reason(goal, {"image": image})
        elapsed = round((time.time() - t0) * 1000)

        return (
            f"✅ **Vision response** ({elapsed}ms)\n\n"
            f"confidence: `{plan.confidence:.2f}`\n\n"
            f"{plan.analysis}"
        )
    except Exception as e:
        return f"❌ Error: {e}"


# ── World Model tab ───────────────────────────────────────────────────────────

def query_world_model(query: str) -> str:
    try:
        from marey.atlas.model import WorldModel
        wm = WorldModel()
        if query.strip():
            regions = wm.query(query, top_k=10)
        else:
            snapshot = wm.snapshot()
            regions = list(snapshot.values())[:20]

        if not regions:
            return "📭 No regions found. Run Marey on a screen first."

        lines = [f"📦 **{len(regions)} region(s)**\n"]
        for r in regions:
            lines.append(
                f"- `{r.id[:12]}…` | {r.content_type.value} | "
                f"conf={r.confidence:.2f} | `{(r.content or '')[:60]}`"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"❌ Atlas error: {e}"


def reset_world_model() -> str:
    try:
        from marey.atlas.model import WorldModel
        wm = WorldModel()
        wm.reset()
        return "🗑️ World model cleared."
    except Exception as e:
        return f"❌ {e}"


# ── Event Bus tab ─────────────────────────────────────────────────────────────

def test_event_bus(event_type: str) -> str:
    try:
        from marey.nerve.bus import EventBus
        from marey.types.events import MareyEvent
        import uuid

        bus = EventBus()
        event = MareyEvent(
            id=str(uuid.uuid4()),
            source_module="gradio_test",
            timestamp=time.time(),
        )
        bus.publish(event)
        return (
            f"✅ Published `{type(event).__name__}`\n"
            f"Queue depth: `{bus.queue_depth}`"
        )
    except Exception as e:
        return f"❌ {e}"


# ── Build UI ──────────────────────────────────────────────────────────────────

def build_ui():
    with gr.Blocks(
        title="Marey — Pipeline Tester",
        theme=gr.themes.Soft(primary_hue="indigo"),
    ) as app:
        gr.Markdown(
            "# 🔬 Marey — Pipeline Test Dashboard\n"
            "_Perceptual Infrastructure for AI Agents_"
        )

        with gr.Tabs():
            # ── Tab 1: Health
            with gr.Tab("🏥 System Health"):
                gr.Markdown("Check connectivity to all external services.")
                health_out = gr.Markdown()
                gr.Button("Run Health Check", variant="primary").click(
                    run_health_check, outputs=health_out
                )

            # ── Tab 2: Reasoner
            with gr.Tab("🧠 Reasoner"):
                gr.Markdown("Test text-based reasoning with any backend.")
                with gr.Row():
                    prompt_in = gr.Textbox(
                        label="Prompt",
                        placeholder='e.g. "There is a Submit button at (100,200). Goal: submit the form."',
                        lines=4,
                    )
                    backend_in = gr.Radio(
                        choices=["OpenRouter (cloud)", "LM Studio (local)", "Hybrid"],
                        value="Hybrid",
                        label="Backend",
                    )
                reason_out = gr.Markdown()
                gr.Button("Reason", variant="primary").click(
                    test_reasoner,
                    inputs=[prompt_in, backend_in],
                    outputs=reason_out,
                )

            # ── Tab 3: Vision
            with gr.Tab("👁️ Vision"):
                gr.Markdown("Send a screenshot crop to the vision model.")
                with gr.Row():
                    img_in = gr.Image(label="Screenshot / Crop", type="numpy")
                    goal_in = gr.Textbox(
                        label="Goal",
                        placeholder="What should the agent do with this UI?",
                        lines=3,
                    )
                vision_out = gr.Markdown()
                gr.Button("Analyse", variant="primary").click(
                    test_vision,
                    inputs=[img_in, goal_in],
                    outputs=vision_out,
                )

            # ── Tab 4: World Model
            with gr.Tab("🗺️ World Model"):
                gr.Markdown("Inspect the PostgreSQL atlas.")
                query_in = gr.Textbox(
                    label="Search (leave blank for snapshot)",
                    placeholder="e.g. Submit, password, button…",
                )
                atlas_out = gr.Markdown()
                with gr.Row():
                    gr.Button("Query", variant="primary").click(
                        query_world_model, inputs=query_in, outputs=atlas_out
                    )
                    gr.Button("Reset Atlas", variant="stop").click(
                        reset_world_model, outputs=atlas_out
                    )

            # ── Tab 5: Event Bus
            with gr.Tab("⚡ Event Bus"):
                gr.Markdown("Publish a test event to nerve/ and check Qdrant connectivity.")
                bus_out = gr.Markdown()
                gr.Button("Publish Test Event", variant="primary").click(
                    test_event_bus,
                    inputs=gr.Textbox(value="MareyEvent", visible=False),
                    outputs=bus_out,
                )

        gr.Markdown(
            "\n---\n_Marey v0.2 — Phase 1 complete. "
            "Configure services in `.env` at project root._"
        )

    return app


if __name__ == "__main__":
    print("Starting Marey test UI…")
    print("Configure your .env file before testing external services.\n")
    app = build_ui()
    app.launch(server_name="127.0.0.1", server_port=7860, share=False)
