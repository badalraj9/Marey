<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://socialify.git.ci/marey/marey/image?description=1&font=Inter&forks=1&issues=1&logo=https%3A%2F%2Fraw.githubusercontent.com%2Fmarey%2Fmarey%2Fmain%2Fassets%2Flogo.svg&name=1&pattern=Solid&pulls=1&stargazers=1&theme=Dark">
  <img alt="Marey" src="https://socialify.git.ci/marey/marey/image?description=1&font=Inter&forks=1&issues=1&logo=https%3A%2F%2Fraw.githubusercontent.com%2Fmarey%2Fmarey%2Fmain%2Fassets%2Flogo.svg&name=1&pattern=Solid&pulls=1&stargazers=1&theme=Light">
</picture>

<br>

<div align="center">

# Give your AI agents eyes — without burning through model calls.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-77%20passing-green?style=flat)](https://github.com/marey/marey)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230?style=flat)](https://github.com/astral-sh/ruff)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat)](LICENSE)

**Marey is a perceptual infrastructure layer for AI agents — a biologically-inspired
vision pipeline that turns your screen into structured data, and your cursor into a
precision instrument.**

</div>

---

## The problem

The naive way to give an agent eyes: snap a full screenshot every 500ms, shove it into
a vision model, repeat until your wallet cries.

- 💸 **Model calls burn money** — every full screenshot is a full inference
- 🐌 **Every call is ~800ms** of latency before the agent even *sees*
- 🤡 **It hallucinates tooltips** — the model reads UI text it was never meant to parse
- 🔓 **It ships your entire screen** to a third party, every single frame

## The Marey way

Marey models its pipeline on the **human eye**. It only looks closely when something is
actually worth looking at — and it only sends a model the *few pixels that changed*, not
the whole screen.

- 🧠 **retina** — raw pixel capture (your photoreceptors)
- 👀 **sentinel** — peripheral vision; only shouts when something *moves*
- 🎯 **cortex** — "is this worth looking at?" (spinner? clock? **boring.**)
- 🔍 **fovea** — actually read the text (Tesseract goes brrr)
- 🗺️ **atlas** — builds a mental model of the screen
- 🧠 **lobe** — thinks about what to do (cloud or local LLM)
- 🦾 **reflex** — clicks, types, scrolls, with humanized cursor movement

**Result: 90–95% fewer model calls than naive screenshot loops. Your API budget stays
intact. Your agent stops hallucinating tooltips.**

| Approach | Full screenshots / min | Model cost / hour | Latency |
|---|---|---|---|
| **Naive loop** | 120 (every 500ms) | 💸💸💸 | ~800ms / call |
| **Marey** | ~6–12 (deltas only) | 💸 | ~150ms / ROI |
| **Savings** | **90–95%** | **~90%** | **~5x faster** |

---

## How it works

```
          ╔═══════════════════════════════════╗
          ║         THE PHYSICAL WORLD        ║
          ║      (whatever's on your screen)  ║
          ╚══════════════╦════════════════════╝
                         ║
              ┌──────────┴──────────┐
              │       RETINA         │  captures pixels
              │   (mss, 60fps raw)   │  via MSS backend
              └──────────┬──────────┘
                         │ raw Frame
              ┌──────────┴──────────┐
              │      SENTINEL        │  downsamples to 15%
              │  (peripheral vision)  │  computes pixel diffs
              │  adaptive FPS: 30/2   │  temporal stability gate
              └──────────┬──────────┘
                         │ ROIs (regions that changed)
              ┌──────────┴──────────┐
              │       CORTEX         │  suppresses noise (<2ms)
              │  (salience scoring)  │  CLIP zero-shot scoring
              │   rules → CLIP→ONNX  │  discards irrelevant ROIs
              └──────────┬──────────┘
                         │ salient ROIs
              ┌──────────┴──────────┐
              │       FOVEA          │  2-pass coordinate resolution
              │  (high-res extract)  │  Tesseract OCR extraction
              │   text · table · img │  falls back to VLM if <60%
              └──────────┬──────────┘
                         │ extracted content
                   ┌──────┴──────┐
                   │    ATLAS    │
                   │ world model │  SQLite / PostgreSQL
                   └──────┬──────┘
                         │ enriched, filtered regions
              ┌──────────┴──────────┐
              │        LOBE          │  OpenRouter / LM Studio
              │  (reasoning engine)  │  never sees full screenshots
              │  cloud · local · hybrid │  returns ActionPlan
              └──────────┬──────────┘
                         │ ActionPlan
              ┌──────────┴──────────┐
              │       REFLEX         │  click, type, scroll
              │  (action executor)   │  pyautogui + verification
              └──────────┬──────────┘
                         │
          ╔══════════════╩═══════════════════╗
          ║         THE PHYSICAL WORLD        ║
          ║      (stuff happens on screen)    ║
          ╚══════════════════════════════════╝
```

Supporting cast: **nerve** (event bus) · **mesh** (parallel routing) · **memory**
(context store) · **spine** (a11y enrichment) · **iris** (privacy shield) · **lens**
(public SDK) · **sim** (hardware-free testing).

---

## Quick start

```bash
# Install, configure
pip install -e .
cp .env.example .env   # add your OpenRouter key (or LM Studio URL)
```

```python
import asyncio
from marey.lens.client import MareyClient

async def main():
    client = MareyClient(goal="watch", backend="cloud")
    async for delta in client.stream():
        print(f"👀 {len(delta.delta)} things changed on screen")
        # delta has crops, text, positions — your agent's turn
    client.stop()

asyncio.run(main())
```

Want to see it move? `python gradio_test.py` opens the live pipeline dashboard, or run
`python examples/basic_watch.py` for a 30-second screen watch. Full setup in
[`docs/getting-started.md`](docs/getting-started.md).

---

## Why you'll trust it

- **No full screenshots ever reach a model** — only structured deltas + tiny crops.
  Privacy-first by construction, with `iris` redaction on top.
- **Deterministic coordinates** — 2-pass resolution means clicks land pixel-perfect,
  frame after frame.
- **Humanized actions** — `reflex` moves the cursor along curved Bézier paths with
  non-uniform velocity, so automation doesn't scream "bot".
- **Swappable brain** — cloud (OpenRouter), local (LM Studio), or hybrid. No lock-in.
- **Degrades gracefully** — every stage has a fallback; a missing model, camera, or DB
  never crashes the loop.

---

## Requirements

| Thing | Why |
|---|---|
| **Python ≥ 3.11** | because `match` statements are beautiful |
| **Tesseract OCR** | reads text off screens (install via `brew`/`apt`/`choco`) |
| **An API key** | OpenRouter (cloud) or LM Studio (local) — pick your poison |

---

## Documentation

| Doc | What's inside |
|---|---|
| [`docs/SKILL.md`](docs/SKILL.md) | The architecture bible — read this before coding |
| [`docs/getting-started.md`](docs/getting-started.md) | Setup, .env, first watch, SDK |
| [`docs/types.md`](docs/types.md) | All shared types with validation rules |
| [`docs/interfaces.md`](docs/interfaces.md) | Every ABC, every method signature |
| [`docs/dependencies.md`](docs/dependencies.md) | Who can import what (strict DAG) |
| [`docs/config.md`](docs/config.md) | Tuning guide for every parameter |
| [`docs/testing.md`](docs/testing.md) | How to test each module |
| [`docs/roadmap.md`](docs/roadmap.md) | What's built, what's next |
| [`docs/development.md`](docs/development.md) | Contribute — layout, workflow, conventions |

## Testing

```bash
pytest tests/ -v
```

77 tests, three tiers: fast isolated unit tests, an end-to-end pipeline test, and
hardware-free simulation — so the whole loop is verifiable without touching a real screen.

---

## Anatomy of the codebase

```
marey/                   # the good stuff
├── retina/    pixel capture (mss)          ├── lobe/    reasoning (cloud/local/hybrid)
├── sentinel/  change detection             ├── reflex/  action execution (pyautogui)
├── cortex/    salience scoring             ├── lens/    public SDK (MareyClient)
├── fovea/     OCR extraction               ├── mesh/    parallel mesh orchestration
├── atlas/     world model                  ├── memory/  context store
├── nerve/     event bus                    ├── sim/     hardware-free simulation
├── spine/     a11y enrichment              ├── types/   shared dataclasses
└── iris/      privacy filtering            └── core/    logging, health, retries

docs/                    the spec library (source of truth)
tests/                   unit · integration · simulation
examples/                runnable demos (basic_watch.py)
scripts/                 dev utilities (download_models.py, dry_run_test.py, …)
```

---

## 🧠 Why "Marey"?

Named after **Étienne-Jules Marey**, the 19th-century physiologist who invented
chronophotography — the first technique to capture motion as a series of frames. He gave
static pictures the ability to *see movement*. Same vibe.

---

## License

MIT — go build something cool.

<hr>
<div align="center">

**Star ⭐ the repo if you want AI agents to stop burning money on full screenshots.**

</div>
