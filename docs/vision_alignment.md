# Marey: Vision vs. upgrade roadmap — Alignment Report

## TL;DR
The upgrade roadmap ([`roadmap.md`](roadmap.md)) is **broadly aligned** with the original architecture doc but has **3 significant divergences** and **4 gaps** that need resolving before we build.

---

## ✅ Perfect Alignment

| Original Doc | upgrade roadmap | Status |
|---|---|---|
| Hierarchical perception pipeline (retina → sentinel → cortex → fovea → atlas → nerve → lobe → reflex) | Final architecture diagram matches exactly | ✅ |
| CLIP zero-shot salience scoring (ViT-B/32) | Phase 2.1 CLIP integration | ✅ |
| Tesseract → EasyOCR fallback chain | Phase 2.2 Multi-engine OCR | ✅ |
| OpenRouter/Claude + local VLM hybrid reasoning | Phase 1.1 + lobe/reasoner.py | ✅ |
| PostgreSQL (production world model) | Phase 1.2 Atlas schema | ✅ |
| Qdrant event bus | ~~Phase 1.3 Nerve~~ | ❌ removed — `nerve` is in-memory only |
| Privacy/blacklist (iris/) | Phase 6.3 | ✅ |
| Audit log | Phase 6.2 | ✅ |
| Tenacity retries | Phase 3.1 | ✅ |
| Structured logging | Phase 5.1 | ✅ |

---

## 🔴 Divergence 1 — Storage: roadmap uses pgvector, original doc says SQLite-first

**Original doc (Section 9, Technology Stack):**
> World model store: **SQLite (default) → pgvector (production)**

**upgrade roadmap (Phase 1.2):**
> `CREATE TABLE regions (..., embedding VECTOR(1536), ...)` — **jumps straight to pgvector**

**Current code (`atlas/model.py`):**
> Uses plain `psycopg2` against PostgreSQL, no pgvector, no SQLite. **Neither matches either doc perfectly.**

**Verdict:** The original doc's SQLite-first is the smarter MVP path. You already have PostgreSQL running (confirmed earlier). The right move is:
- **Keep PostgreSQL** (already connected, don't add SQLite now)
- **Drop the `VECTOR(1536)` column** for now — the `query()` is a LIKE search and that's fine
- **Add pgvector later** only when you need semantic search (Phase 2 or later)

---

## 🔴 Divergence 2 — LocalReasoner: upgrade roadmap stubs it, original doc specifies LLaVA/Qwen2-VL via Ollama

**Original doc:**
> Vision fallback: Claude API → **LLaVA / Qwen2-VL via Ollama**

**upgrade roadmap (Phase 2.3):**
> `LocalReasoner` exists but is a stub returning `confidence=0.0`

**Your actual setup:**
> LM Studio on a separate LAN PC — which serves an OpenAI-compatible API

**Verdict:** The `LocalReasoner` needs to become a real `LMStudioReasoner` pointing to `http://<LAN_IP>:1234/v1`. Config key `LOBE_LOCAL_VLM_URL` already exists. Just needs:
1. LM Studio IP added to `.env`
2. LocalReasoner rewritten to use OpenAI-compatible `/chat/completions`

---

## 🔴 Divergence 3 — upgrade roadmap adds Redis, original doc never mentions it

**Original doc:** No Redis. Event backpressure handled by bounded asyncio queue in nerve/.

**upgrade roadmap (Phase 4.1):** Adds Redis as a third data store for caching.

**Verdict:** Redis is not in the original vision and adds a third service dependency. Decision aligned with your answer: **use `lru_cache` in-process now, Redis as a stub architecture only.** This matches the original doc's spirit.

---

## 🟡 Gap 1 — `bench/` module: In original doc, completely missing from upgrade roadmap

**Original doc** has a full `bench/` section:
- `recorder.py` — records real screen sessions
- `replayer.py` — headless replay
- `baseline.py` — naive screenshot loop for benchmarking
- `metrics.py` — token/latency/accuracy tracking

**upgrade roadmap:** No mention of bench/ at all.

**Verdict:** The whole point of Marey's value proposition is **"90-95% fewer model calls."** You can't prove that without bench/. This should be Phase 8, after the core pipeline is running.

---

## 🟡 Gap 2 — `fovea/ocr/` subdirectory: Original doc has it, code doesn't

**Original doc (Section 8, Repository Structure):**
```
fovea/
└── ocr/    # tesseract + easyocr wrappers
```

**Current code:** `fovea/extractor.py` handles OCR inline with `_extract_text()`. No `ocr/` subdirectory.

**Verdict:** Minor structural gap. When we add EasyOCR in Phase 2.2, we should create `fovea/ocr/` with `tesseract.py` and `easyocr.py` to match the original structure.

---

## 🟡 Gap 3 — `examples/` directory: In original doc, missing entirely

**Original doc:**
```
examples/
├── basic_watch.py
├── form_agent.py
├── ide_agent.py
└── hybrid_reasoning.py
```

**Current repo:** No `examples/` directory.

**Verdict:** These are the primary proof-of-concept demos. `form_agent.py` in particular is what makes the system tangible. Should be built alongside or right after Phase 1.

---

## 🟡 Gap 4 — WebSocket export from nerve/: Architecture doc specifies it, upgrade plan skips it

**Original doc:**
> nerve/: Event Bus → typed events, pub-sub, **WebSocket export**

**Current `bus.py`:** Has `NERVE_WS_HOST` and `NERVE_WS_PORT` in config, but no actual WebSocket server in `bus.py`.

**Verdict:** The WebSocket server is how external agents (and the Gradio/dashboard UI) subscribe to events in real-time. Needs to be built when we add the dashboard/Gradio UI.

---

## 📋 Revised Build Order (What the Plan Should Say)

| Phase | What | Why |
|---|---|---|
| 1 | `.env` setup, fix atlas creds, wire LM Studio, Tenacity retries | Foundation must be clean |
| 2 | CLIP real on GPU, fovea/ocr/ split, EasyOCR (cheap-first) | Intelligence layer |
| 3 | nerve/ WebSocket server, Gradio test UI | Make it observable |
| 4 | `lru_cache` caching, async pipeline audit | Performance |
| 5 | `structlog` real + Prometheus/OTLP stubs | Observability |
| 6 | `examples/` directory (basic_watch, form_agent) | Prove the value prop |
| 7 | `bench/` harness | Prove the 90-95% claim |
| 8 | Full dashboard, plugin system | Advanced |

---

## Bottom Line

The roadmap is **architecturally sound** and matches the original vision's intent. The 3 divergences are:
1. **pgvector too early** → drop for now ✅ (already agreed)
2. **LocalReasoner is a stub** → needs LM Studio wiring ✅ (agreed)
3. **Redis not in original vision** → `lru_cache` only for now ✅ (agreed)

The 4 gaps (bench/, fovea/ocr/, examples/, WebSocket) are **legitimate missing pieces from the original doc** that the upgrade plan missed. They should be phased in.

**Confidence: The original vision and upgrade plan are compatible. No fundamental conflicts. Safe to build.**
