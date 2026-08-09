# Development

How Marey is organized, how to extend it, and how to keep it healthy.

## Project layout

```
marey/                   # the package
├── retina/              raw pixel capture (mss)
├── sentinel/            change detection loop (adaptive FPS, stability gate, temporal smoothing)
├── cortex/              salience scoring (rules → ONNX → CLIP)
├── fovea/               OCR + extraction (Tesseract)
├── atlas/               world model (SQLite / PostgreSQL)
├── nerve/               event bus (in-memory pub/sub)
├── spine/               accessibility enrichment
├── iris/                privacy filtering (always-on)
├── lobe/                reasoning backends (cloud + local + hybrid)
├── reflex/              action execution (pyautogui + humanized Bézier movement)
├── lens/                public SDK (MareyClient)
├── mesh/                parallel mesh orchestration (built, not yet wired into the pipeline)
├── memory/              event-sourced memory store
├── sim/                 simulation backend + ActionLogger (hardware-free testing)
├── types/               shared dataclasses + validation
└── core/                logging, health checks, retries, exceptions

tests/
├── unit/                13 files — one per module, fast, isolated
├── integration/         end-to-end pipeline test
└── simulation/          full pipeline via sim/ (no real screen)

docs/                    this spec library — the source of truth
scripts/                 dev utilities (download models, dry-run, docx extraction)
examples/                runnable demos (basic_watch.py)
```

## Spec-first workflow

The `docs/` directory is the **spec**. Code implements the docs, not the other way around.

1. **Read `docs/SKILL.md`** before writing any code — it contains the architecture
   invariants (e.g., "no full screenshots to the LLM", "coordinates come from 2-pass
   resolution").
2. **Check `docs/interfaces.md`** for the exact ABCs and method signatures you must match.
3. **Obey `docs/dependencies.md`** — the import DAG is law. A module that imports above
   its layer is a bug.
4. **Config values live in `marey/config.py`** — zero magic numbers in module code. Every
   tunable knob is a `MareyConfig` field, read via `get_config()`.
5. **Types live in `marey/types/`** — shared dataclasses with `__post_init__` validation.

## Adding a module

1. Create `marey/<name>/` with `__init__.py` re-exporting the public API.
2. Follow the existing pattern: lazy imports for heavy deps (torch, pyautogui, pytesseract)
   guarded by try/except, so the module degrades gracefully when a dep is missing.
3. Add your ABC/method signatures to `docs/interfaces.md` and any new types to
   `docs/types.md` — docs first.
4. Add `tests/unit/test_<name>.py` — one test file per module, hermetic (no live screen,
   no real API calls). Use fakes/mocks, like `tests/unit/test_reflex.py` fakes pyautogui.
5. Run `pytest tests/ -q` and make sure the whole suite stays green.

## Testing conventions

- `tests/unit/` — fast, isolated, hermetic. One file per module.
- `tests/integration/` — the full pipeline, still mocked at the edges.
- `tests/simulation/` — uses `sim/` + `ActionLogger` (the drop-in executor replacement)
  so the complete flow runs with zero hardware.
- Never touch a live screen/mouse in tests. `sim/action_logger.py` exists precisely so
  you don't have to.
- Run: `pytest tests/ -q`. 77 tests currently pass.

## Linting

Code style is enforced by `ruff`:

```bash
ruff check marey/ tests/
```

## Removed developer scripts (log)

Four ad-hoc lobe/debug scripts were deleted in a cleanup pass because they duplicated
capabilities already covered by unit tests (`tests/unit/test_lobe.py`, `tests/unit/test_lens.py`)
and `marey/lobe/reasoner.py`. Logged here so they can be re-created quickly if needed:

| Deleted script | What it did | How to re-create |
|---|---|---|
| `scripts/test_openrouter.py` | CLI smoke test for `OpenRouterReasoner` — took `api_key` + `model` args, built a test `Region`/`LobeDelta`, called `reasoner.plan()`, printed the `ActionPlan` steps | Rebuild from `tests/unit/test_lobe.py` + `marey/lobe/reasoner.py` |
| `scripts/test_fallback.py` | Cleared `MAREY_OPENROUTER_API_KEY`, reset config, and verified `reason()`/`plan()` degrade gracefully without a key | Rebuild from `marey/lobe/reasoner.py` fallback path |
| `scripts/test_client.py` | Smoke test for `MareyClient` — memory bridge `store_roi`/`recall`, `reasoner.plan_async` | Rebuild from `tests/unit/test_lens.py` + `tests/unit/test_lobe.py` |
| `scripts/debug_openrouter.py` | Raw `httpx` POST to OpenRouter showing the exact prompt/response, then printed raw + parsed plan | Rebuild from the `_call()` method in `marey/lobe/reasoner.py` |

If you re-create any of these, prefer adding the assertion to the relevant `tests/unit/`
file instead of a script — a failing script tells no one in CI.
