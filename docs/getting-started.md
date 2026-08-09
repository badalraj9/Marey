# Getting Started

Set up Marey, run your first screen watch, and drive the SDK.

## Requirements

| Thing | Why | How |
|---|---|---|
| **Python ≥ 3.11** | the codebase uses modern typing + `match` | install from python.org |
| **Tesseract OCR** | reads text off screen crops | `brew install tesseract` · `apt install tesseract-ocr` · `choco install tesseract` |
| **PyTorch** | optional CLIP salience scoring | installed automatically via pip |
| **An API key** | reasoning backend | OpenRouter (cloud) or LM Studio (local) — pick one |

## 1. Install

```bash
pip install -e .
```

This installs the package plus runtime deps (mss, opencv, numpy, pytesseract, pyautogui,
httpx, tenacity, structlog, torch, gradio, …). For dev/test tooling:

```bash
pip install -e ".[dev]"        # pytest + pytest-asyncio
pip install -e ".[easyocr]"    # optional multi-engine OCR
```

## 2. Configure

```bash
cp .env.example .env
```

Then open `.env` and set your reasoning backend:

```env
# ── Cloud reasoning (OpenRouter) ──
MAREY_OPENROUTER_API_KEY=sk-or-...          # from https://openrouter.ai/keys
MAREY_OPENROUTER_MODEL=openai/gpt-4o

# ── Or local reasoning (LM Studio on your LAN) ──
MAREY_LOCAL_VLM_URL=http://192.168.1.42:1234/v1
MAREY_LOCAL_VLM_MODEL=llama-3-8b-instruct

# ── Hybrid routing: fall back to cloud below this confidence ──
MAREY_HYBRID_THRESHOLD=0.85

# ── Optional PostgreSQL world model ──
MAREY_POSTGRES_DSN=postgresql://user:pass@localhost/marey   # skip for SQLite

# ── Capture backend ──
MAREY_RETINA_BACKEND=mss
```

Every knob has a sane default in `marey/config.py` — the `.env` file is just the control
panel. See [`config.md`](config.md) for the full tuning guide.

## 3. Download optional models

The ONNX salience scorer is gitignored and downloaded on demand:

```bash
python scripts/download_models.py
```

Skip it and `cortex` still works — the ONNX scorer just reports the default salience
threshold and the rules engine carries the load.

## 4. First watch

```bash
python examples/basic_watch.py
```

Watches your screen for 30 seconds and prints structured regions as they change — move
the mouse or type something to see it react.

For the live pipeline dashboard:

```bash
python gradio_test.py
```

## 5. Drive the SDK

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

## 6. Run the tests

```bash
pytest tests/ -v
```

The suite is split into three tiers — fast isolated unit tests (`tests/unit/`), an
end-to-end pipeline test (`tests/integration/`), and hardware-free simulation tests
(`tests/simulation/`). See [`testing.md`](testing.md) for the conventions.

## Troubleshooting

- **Tesseract not found** — pytesseract needs the binary on PATH; install per the table above.
- **No screen captured** — mss requires a desktop session; over SSH you'll want the
  simulation backend instead.
- **No API key / model errors** — `lobe` falls back to a no-op plan rather than crashing.
  Health checks in `marey/core/health.py` tell you which external service is missing.

## Next

- Read [`SKILL.md`](SKILL.md) to understand the pipeline.
- Read [`roadmap.md`](roadmap.md) to see what's built and what's coming.
- Head to [`development.md`](development.md) to start contributing.
