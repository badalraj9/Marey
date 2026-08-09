# Marey — Roadmap

> From seed to production-ready screen automation framework.
> This document consolidates the former `PLAN.md`, `UPGRADE_PLAN.md`, and `UPDATE.md`.

---

## Executive Summary

**Current state:** A working seed — 15 modules, ~4k LOC, **77 passing tests**, and a full
perception → reasoning → action pipeline that runs end-to-end. The pipeline never sends
full screenshots to a model; it emits structured deltas.

**Target state:** Advanced, production-ready screen automation infrastructure any
frontier model can plug into as its eyes and hands.

**Estimated timeline:** 8 phases over ~12–16 weeks.

---

## Vision

Marey is a **sensory-motor cortex** for AI agents. Any frontier model (1T-param or
otherwise) plugs into Marey to perceive and act on a computer screen — without ever
receiving full screenshots, without burning model calls, and without OS-level escape.

**Marey is not the brain. Marey is the eyes and hands.**

## Design Tenets (immutable)

1. **No full screenshots to the LLM** — only structured deltas + optional tiny crops
2. **Sub-100ms latency** from pixel change to ROI delivery (feels human-instant)
3. **Zero silent data loss** — every meaningful pixel change must surface
4. **Deterministic coordinates** — click targets are pixel-accurate, frame-to-frame stable
5. **OS-level guardrails** — Marey never touches kernel, secure processes, or blacklisted windows
6. **Swappable brain** — no hard dependency on any particular model or reasoning backend

---

## Current State (Phase 0 — seed)

| Area | Status |
|---|---|
| Pixel capture (`retina`) | Working — full-res capture, no low-res mode |
| Change detection (`sentinel`) | Working — 30/2 FPS, 15% downscale, stability gate, temporal smoothing |
| Salience scoring (`cortex`) | Working — rules + ONNX + CLIP (optional) |
| OCR extraction (`fovea`) | Working — Tesseract, content-type detection |
| World model (`atlas`) | Working — SQLite, dual-backend for PostgreSQL |
| Event bus (`nerve`) | Working — in-memory pub/sub (Qdrant removed — decision) |
| Privacy (`iris`) | Working — pattern/blacklist filtering |
| Accessibility (`spine`) | Working — heuristic enrichment |
| Action executor (`reflex`) | Working — pyautogui + humanized Bézier movement; `verify()` is a stub |
| Mesh topology (`mesh`) | Infrastructure built (`Node`, `Router`, `ExecutionEngine`) — not wired into production pipeline |
| Reasoning (`lobe`) | Working — cloud (OpenRouter) / local (LM Studio) / hybrid |
| Protocol layer | **Not implemented** — all integration is via Python imports |
| Tests | 77 passing (unit + integration + simulation) |

---

## Phase 1 — Core Reliability

**Goal:** Marey is trustworthy. No dropped changes, no wrong coordinates, no silently broken actions.

- **1.1 Fix silent data loss**
  - Adaptive downscale (15% → 5–15% depending on content)
  - Tune `SENTINEL_MIN_ROI_AREA` per content-type
  - Crop MD5 hash collision detection in the stability gate (hash exists; finish wiring)
  - Low-res capture path in `retina` (don't grab full 1080p just to diff)
- **1.2 Implement 2-pass coordinate resolution**
  - Pass 1: sentinel ROI at low-res → approximate bbox
  - Pass 2: re-crop at full-res → refine bbox to pixel-perfect coordinates
  - Store `precise_coords` in Region; use for all action targeting
- **1.3 Replace all `__init__` stubs** — done
- **1.4 Frame-level health checks**
  - Capture failure or all-zero frame → log + retry + notify
  - Suspiciously large diff (90%+ pixels) → pause and re-evaluate
- **1.5 OS guardrails**
  - Blacklist secure desktop, UAC prompts, task manager, kernel debugger
  - Validate every action target against a dynamic deny-list before executing
  - Freeze all actions immediately if a secure desktop/UAC/screen lock is detected

## Phase 2 — Latency & Parallelism

**Goal:** Sub-100ms from pixel change to structured ROI.

- **2.1 Low-res capture pipeline** — `retina.capture_lowres(scale=0.1)`; sentinel diffs at
  low-res and only requests full-res for ROIs that pass salience
- **2.2 Wire mesh topology** — convert sentinel → cortex → fovea → spine → atlas into
  parallel mesh nodes; route ROIs by content type via `ExecutionEngine`
- **2.3 Skip stability gate for urgent ROIs** — high-confidence salient ROIs emit
  immediately; large changes (>25% of screen) drop stability frames to 1
- **2.4 OCR timeout & fallback** — hard cap per-ROI OCR at 100ms; dedicated process for OCR

## Phase 3 — Verification Loop

**Goal:** Every action is confirmed before the next one starts.

- **3.1 Implement proper `verify()`** (currently a stub returning `True`)
  - Capture ROI crop + hash before action; capture + compare after action
  - Return a structured diff ("expected 'Save' at (100,200), found at (100,200), label
    changed 'Saving…' → 'Saved' ✓")
  - Hash match ⇒ action had zero effect ⇒ flag failure
- **3.2 Before/after screenshot comparison in `reflex`** on non-idempotent actions,
  stored in `atlas` for traceability
- **3.3 Action plan validation** — every target within monitor bounds; no step targets a
  blacklisted window; no step types into a terminal as root

## Phase 4 — Protocol Layer

**Goal:** Any model, any framework, any language can plug into Marey.

- **4.1 MCP implementation** — Marey runs as a server (not just a library); exposes
  `perceive()`, `act()`, `verify()`, `stream()`, `recall()` over stdio (local) + WebSocket (remote)
- **4.2 Standard event schema** — every perception delta and action result is a typed JSON
  event; full schema documentation + OpenAPI spec
- **4.3 Remove hard dependency on `lobe/`** — perception-only mode; the protocol layer
  handles model integration instead of `marey.lobe.reasoner`

## Phase 5 — Hardening

**Goal:** Runs 24/7 without supervision.

- **5.1 Fallback hierarchy** — every stage has a degraded-mode fallback (OCR fails →
  unknown content type; capture fails → last known frame; atlas write fails → in-memory
  buffer + retry; model call fails → no-op plan)
- **5.2 Memory & leak protection** — enforce queue depth per source; atlas connection pool
  max; thread pool max for OCR/CLIP; periodic stale-region cleanup
- **5.3 Comprehensive tests** — fuzz sentinel with video feeds/blank screens/partial
  captures; integration test perception → action → verify → loop; latency test <100ms p95

---

## Phase 6 — Observability

- **6.1 Logging** — structured logs (levels, ISO timestamps, JSON rendering)
- **6.2 Metrics** — capture duration, ROI counts, action counts (Prometheus-style)
- **6.3 Tracing** — span per pipeline stage (capture → diff → score → extract → act)

## Phase 7 — Security & Privacy

- **7.1 Secret management** — API keys out of `.env` into OS keyring
- **7.2 Audit logging** — every sensitive operation logged with who/what/result
- **7.3 Privacy shield** — redact PII (SSN, cards, passwords) before processing;
  enforce blacklist policy on every region

## Phase 8 — Advanced Features

- **8.1 Multi-monitor support** — capture all/selected monitors
- **8.2 Session recording** — record frames to video for playback/analysis
- **8.3 Web UI dashboard** — FastAPI + live frame viewer + ROI overlay + settings
- **8.4 Plugin system** — `on_roi_detected`, `before_action`, `after_action` hooks

---

## Architecture Decisions

### Mesh topology (adopted — from former UPDATE.md)

Marey transitions from a strictly hierarchical pipeline to a **mesh topology** for
parallelism, feedback loops, and dynamic routing.

**Why mesh wins:** parallel CLIP scoring + OCR; action results feed back into perception
(active attention); content-type-based path selection; graceful degradation when nodes
fail; nodes can be duplicated without pipeline redesign.

**Trade-offs:** ~+20% code complexity for conditional routing; −30% debugging simplicity;
flexible extension points; the fixed linear flow is removed.

```
                    ┌─[capture]─┐
                    │          │
                    ▼          │
┌─inputs─┐    [change]      │
│ screens│    diff            │
│ cams   │    ┌─[OCR]─┐     │
└────────┘    │       │     │
              ▼       │     │
           ┌─[score]──┼─[extract]─┐
           │    │    ▼      │     │
           │    └──┬─[graph]┼─[store]─┐
           │       │       ▼         │
           │    ┌─[prune]          │
           │    │                  │
           │    ▼                  │
           │ [reason]             │
           │    │                 │
           │    ▼                 │
           └──[act] ◄─────────────┘
              ▲  │
              └──┘
            feedback
```

Status: `marey/mesh/` (Node, Router, Engine) built and tested. Not yet wired into the
production pipeline — that is Phase 2.2 above.

### Qdrant (removed — decision)

Qdrant was removed from the system in a cleanup pass. `nerve` is a pure in-memory pub/sub;
nothing in the codebase launched or depended on the bundled server. Former Qdrant items
(vector event store, connection pool, caching) are **dropped** unless a concrete need
reappears.

---

## Milestones

| Phase | What "done" looks like | Est. effort |
|---|---|---|
| P1 — Core Reliability | No stubs, no lost changes, 2-pass coords, OS guardrails | 1–2 weeks |
| P2 — Latency & Parallelism | <100ms p95 pixel→ROI, mesh wired | 1–2 weeks |
| P3 — Verification Loop | Every action verified, structured diff, rollback support | 1 week |
| P4 — Protocol Layer | MCP interface, any model plugs in without Python imports | 1–2 weeks |
| P5 — Hardening | 24/7 stability, 90%+ coverage, survival fallbacks | 1 week |
| P6–P8 — Observability/Security/Advanced | Dashboard, plugins, audit, multi-monitor | 4–8 weeks |

**Total:** ~10–16 weeks to production-ready Marey.

---

## Implementation Priority

| Priority | Module | Work | Effort |
|---|---|---|---|
| 1 | reflex | Real `verify()` (Phase 3) | 2 days |
| 2 | sentinel | Low-res capture + adaptive downscale | 3 days |
| 3 | fovea | 2-pass coordinate resolution | 3 days |
| 4 | mesh | Wire production pipeline (Phase 2.2) | 3 days |
| 5 | core | Error handling, retries, health | 2 days |
| 6 | lobe | OpenRouter vision prompts | 2 days |
| 7 | iris | Privacy, audit | 2 days |
| 8 | atlas | PostgreSQL + embedding search | 3 days |
| 9 | core | Metrics, logging, tracing | 3 days |
| 10 | dashboard | Web UI | 5 days |

---

## Out of Scope (for now)

- Agent integration / autonomous action loops (the brain decides, not Marey)
- Video playback analysis
- Cross-app deep accessibility APIs (COM/AT-SPI/AppKit)
- Voice input/output

---

## Next Steps

1. **Start Phase 1** — real `reflex.verify()`, low-res capture, 2-pass coords
2. **Add CI/CD** — GitHub Actions for the test suite
3. **Docs** — the `docs/` library is live; keep it in sync with code
4. **Community** — examples, templates, Discord
