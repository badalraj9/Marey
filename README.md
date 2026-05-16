<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://socialify.git.ci/marey/marey/image?description=1&font=Inter&forks=1&issues=1&logo=https%3A%2F%2Fraw.githubusercontent.com%2Fmarey%2Fmarey%2Fmain%2Fassets%2Flogo.svg&name=1&pattern=Solid&pulls=1&stargazers=1&theme=Dark">
  <img alt="Marey" src="https://socialify.git.ci/marey/marey/image?description=1&font=Inter&forks=1&issues=1&logo=https%3A%2F%2Fraw.githubusercontent.com%2Fmarey%2Fmarey%2Fmain%2Fassets%2Flogo.svg&name=1&pattern=Solid&pulls=1&stargazers=1&theme=Light">
</picture>

<br>

<div align="center">

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=flat)](http://makeapullrequest.com)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230?style=flat)](https://github.com/astral-sh/ruff)

<br>

**Give your AI agents eyes — without burning through model calls.**

</div>

---

## What is this sorcery?

Marey is a **perceptual infrastructure layer** for AI agents that need to see and control a computer screen. Instead of the usual brute-force approach — snap a full screenshot every 500ms, shove it into GPT-4V, repeat until your wallet cries — Marey uses a **biologically-inspired vision pipeline** modeled on the human eye:

- 🧠 **retina** — raw pixel capture (like your photoreceptors)
- 👀 **sentinel** — peripheral vision, only shouts when something moves
- 🎯 **cortex** — "is this worth looking at?" (spinner? clock? **boring.** )
- 🔍 **fovea** — actually read the text (Tesseract goes brrr)
- 🗺️ **atlas** — builds a mental model of the screen
- 🧠 **lobe** — thinks about what to do (cloud or local LLM)
- 🦾 **reflex** — clicks, types, scrolls

**Result:** 90–95% fewer model calls vs. naive screenshot loops. Your API budget stays intact. Your agent stops hallucinating tooltips.

---

## The Pipeline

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
                              │   rules → CLIP→ONNX  │  discards irrelvant ROIs
                              └──────────┬──────────┘
                                         │ salient ROIs
                              ┌──────────┴──────────┐
                              │       FOVEA          │  2-pass coordinate resolution
                              │  (high-res extract)  │  Tesseract OCR extraction
                              │   text · table · img │  falls back to VLM if <60%
                              └──────────┬──────────┘
                                         │ extracted content
                    ┌────────────────────┼────────────────────┐
                    │                    │                    │
         ┌──────────┴──────────┐  ┌──────┴──────┐  ┌────────┴────────┐
         │       SPINE         │  │    ATLAS    │  │     IRIS       │
         │ (a11y enrichment)   │  │ world model │  │ privacy filter │
         └──────────┬──────────┘  │ SQLite/PG   │  │ always-on audit │
                    │             └──────┬──────┘  └────────┬────────┘
                    │                    │                  │
                    └────────────────────┼──────────────────┘
                                         │ enriched, filtered regions
                              ┌──────────┴──────────┐
                              │        LOBE          │  OpenRouter / LM Studio
                              │  (reasoning engine)  │  never sees full screenshots
                              │  cloud · local · hybrid  │  returns ActionPlan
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
                          ╚═══════════════════════════════════╝

                 ┌──────────────────────────────────────────┐
                 │            Supporting Cast                 │
                 │  ┌────────┐ ┌───────┐ ┌────────┐          │
                 │  │ NERVE  │ │ MESH  │ │ MEMORY │          │
                 │  │events→ │ │parallel│ │ context│          │
                 │  │pub/sub │ │router │ │ store  │          │
                 │  └────────┘ └───────┘ └────────┘          │
                 │  ┌────────┐ ┌───────┐ ┌────────┐          │
                 │  │ LENS   │ │ TYPES │ │ CORE   │          │
                 │  │public  │ │shared │ │logging │          │
                 │  │ SDK    │ │types  │ │health, │          │
                 │  │        │ │       │ │retries │          │
                 │  └────────┘ └───────┘ └────────┘          │
                 └──────────────────────────────────────────┘
```

---

## The Numbers

| Approach | Full screenshots per minute | Model cost / hour | Average latency |
|---|---|---|---|
| **Naive loop** | 120 (every 500ms) | 💸💸💸 | ~800ms per call |
| **Marey** | ~6–12 (only deltas) | 💸 | ~150ms per ROI |
| **Savings** | **90–95%** | **~90%** | **~5x faster** |

---

## 🚀 Quick start

```bash
# Clone, install, configure
pip install -e .
cp .env.example .env   # go fill in your API keys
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

Want to see it in action? Run `python gradio_test.py` for the test dashboard, or check out [`examples/basic_watch.py`](examples/basic_watch.py) for a 30-second screen watch demo.

---

## Requirements

| Thing | Why |
|---|---|
| **Python ≥ 3.11** | because `match` statements are beautiful |
| **Tesseract OCR** | reads text off screens (install via `brew`/`apt`/`choco`) |
| **PyTorch** | powers CLIP salience scoring |
| **An API key** | OpenRouter (cloud) or LM Studio (local) — pick your poison |

---

## 🎛️ Configuration

Every tunable knob lives in `marey/config.py`. **Zero magic numbers in module code.** The `.env` file is your control panel:

```env
# ── Cloud reasoning ──
MAREY_OPENROUTER_API_KEY=sk-or-...    # from https://openrouter.ai/keys
MAREY_OPENROUTER_MODEL=openai/gpt-4o

# ── Or local reasoning ──
MAREY_LOCAL_VLM_URL=http://192.168.1.42:1234/v1
MAREY_LOCAL_VLM_MODEL=llama-3-8b-instruct
MAREY_HYBRID_THRESHOLD=0.85           # fall back to cloud below this

# ── Database ──
MAREY_POSTGRES_DSN=postgresql://user:pass@localhost/marey  # skip for SQLite

# ── Vector DB ──
MAREY_QDRANT_HOST=localhost
MAREY_QDRANT_PORT=6333

# ── Screen capture ──
MAREY_RETINA_BACKEND=mss              # mss | dxgi | xcb | cgwindow
```

See [`.env.example`](.env.example) for everything.

---

## 📚 The Library

| Doc | What's inside |
|---|---|
| [`SKILL.md`](SKILL.md) | The architecture bible — read this before coding |
| [`types.md`](types.md) | All shared types with validation rules |
| [`interfaces.md`](interfaces.md) | Every ABC, every method signature |
| [`dependencies.md`](dependencies.md) | Who can import what (strict DAG) |
| [`config.md`](config.md) | Tuning guide for every parameter |
| [`testing.md`](testing.md) | How to test each module |
| [`UPDATE.md`](UPDATE.md) | Mesh topology upgrade announcement |
| [`UPGRADE_PLAN.md`](UPGRADE_PLAN.md) | 8-phase production readiness plan |

---

## 🧪 Testing

```bash
pytest tests/ -v
```

Each module has dedicated unit tests in `tests/unit/`. The full end-to-end pipeline is tested in `tests/integration/test_pipeline.py`.

---

## 🗂️ Anatomy of the codebase

```
marey/                   # the good stuff
├── retina/              raw pixel capture (mss)
├── sentinel/            change detection loop (adaptive FPS)
├── cortex/              salience scoring (rules → CLIP → ONNX)
├── fovea/               OCR + extraction (Tesseract)
├── atlas/               world model (SQLite / PostgreSQL)
├── nerve/               event bus (bounded queue, pub/sub)
├── spine/               accessibility enrichment
├── iris/                privacy filtering (always-on)
├── lobe/                reasoning backends (cloud + local + hybrid)
├── reflex/              action execution (pyautogui)
├── lens/                public SDK (MareyClient)
├── mesh/                parallel mesh orchestration
├── memory/              event-sourced memory store
├── types/               shared dataclasses + validation
└── core/                logging, health checks, retries

tests/                   👮 quality assurance
├── unit/                13 test files — one per module
└── integration/         end-to-end pipeline test

examples/                🎬 get started here
scripts/                 🔧 dev utilities
```

---

## 🧠 Why "Marey"?

Named after **Étienne-Jules Marey**, the 19th-century physiologist who invented chronophotography — the first technique to capture motion as a series of frames. He gave static pictures the ability to *see movement*. Same vibe.

---

## License

MIT — go build something cool.

<hr>
<div align="center">

**Star ⭐ the repo if you want AI agents to stop burning money on full screenshots.**

</div>
