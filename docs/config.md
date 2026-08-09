# docs/config.md — Marey Configuration Schema

All configuration lives in `marey/config.py` as a single `MareyConfig` dataclass. No magic numbers anywhere in module code. Every threshold, interval, and tunable value is here.

---

## Full Config Schema

```python
# marey/config.py
from dataclasses import dataclass, field
from marey.types import BackendType
import os

@dataclass
class MareyConfig:

    # ── RETINA ────────────────────────────────────────────
    # Primary capture backend: "mss" | "dxgi" | "xcb" | "cgwindow"
    RETINA_BACKEND: str = "mss"

    # Default monitor index for capture (1-indexed, matches mss convention)
    RETINA_DEFAULT_MONITOR: int = 1

    # ── SENTINEL ──────────────────────────────────────────
    # Resolution scale for sentinel (0.0–1.0). 0.15 = 15% of native res
    SENTINEL_SCALE: float = 0.15

    # Pixel diff threshold for absdiff (0–255). Below = noise, above = change
    SENTINEL_DIFF_THRESHOLD: int = 25

    # Minimum ROI area in sentinel-scaled pixels to propagate
    SENTINEL_MIN_ROI_AREA: int = 500

    # Maximum sentinel FPS when screen is active
    SENTINEL_MAX_FPS: float = 30.0

    # Minimum sentinel FPS when screen is idle (no changes for IDLE_TIMEOUT_S)
    SENTINEL_IDLE_FPS: float = 2.0

    # Seconds with no changes before sentinel drops to idle FPS
    SENTINEL_IDLE_TIMEOUT_S: float = 5.0

    # Dilation kernel size for merging nearby changed contours (pixels, sentinel-scaled)
    SENTINEL_DILATION_KERNEL: int = 15

    # Required consecutive changed frames before ROI propagates (temporal gate)
    SENTINEL_STABILITY_FRAMES: int = 3

    # ── CORTEX ────────────────────────────────────────────
    # Salience score threshold. Below = dropped, above = propagates to fovea/
    CORTEX_SALIENCE_THRESHOLD: float = 0.35

    # CLIP model name to use for zero-shot scoring
    CORTEX_CLIP_MODEL: str = "ViT-B/32"

    # ONNX model path for secondary salience scorer (None = disabled)
    CORTEX_ONNX_MODEL_PATH: str | None = None

    # Salience query prompt for CLIP zero-shot
    CORTEX_CLIP_QUERY: str = "important UI change requiring attention"

    # ── FOVEA ─────────────────────────────────────────────
    # Upscale factor for preprocessing before OCR
    FOVEA_UPSCALE_FACTOR: int = 2

    # Tesseract PSM mode for general text extraction
    FOVEA_TESSERACT_PSM: int = 6

    # Tesseract OEM mode
    FOVEA_TESSERACT_OEM: int = 3

    # Confidence threshold below which fovea escalates to vision model fallback
    FOVEA_OCR_FALLBACK_THRESHOLD: float = 0.60

    # Thread pool size for async extraction
    FOVEA_EXECUTOR_THREADS: int = 4

    # Max wait for extraction job before declaring stale (ms)
    FOVEA_EXTRACTION_TIMEOUT_MS: int = 500

    # ── ATLAS ─────────────────────────────────────────────
    # SQLite database path (relative to project root)
    ATLAS_DB_PATH: str = ".marey/atlas.db"

    # Minimum region confidence to commit to world model (below = flagged)
    ATLAS_MIN_CONFIDENCE: float = 0.50

    # Max region content history entries per region
    REGION_HISTORY_CAP: int = 10

    # Reconciler interval in seconds
    RECONCILER_INTERVAL_S: float = 30.0

    # Drift threshold: fraction of regions that must differ to trigger WorldModelDrift event
    ATLAS_DRIFT_THRESHOLD: float = 0.20

    # ── NERVE ─────────────────────────────────────────────
    # Maximum event queue depth before backpressure kicks in
    NERVE_QUEUE_MAX_DEPTH: int = 256

    # Event staleness TTL in milliseconds. Queued events older than this are dropped.
    NERVE_STALENESS_TTL_MS: int = 500

    # WebSocket host. Default localhost-only. Never change to 0.0.0.0 without explicit intent.
    NERVE_WS_HOST: str = "127.0.0.1"

    # WebSocket port
    NERVE_WS_PORT: int = 8765

    # Whether to start WebSocket server automatically on Marey.start()
    NERVE_WS_ENABLED: bool = True

    # ── SPINE ─────────────────────────────────────────────
    # Whether spine/ enrichment is enabled
    SPINE_ENABLED: bool = True

    # Max time to wait for accessibility query before timing out (ms)
    SPINE_QUERY_TIMEOUT_MS: int = 50

    # ── IRIS ──────────────────────────────────────────────
    # List of app names to blacklist (case-insensitive)
    IRIS_BLACKLIST_APPS: list[str] = field(default_factory=lambda: [
        "1password",
        "bitwarden",
        "keepass",
        "keychain",
    ])

    # List of window titles to blacklist (substring match, case-insensitive)
    IRIS_BLACKLIST_TITLES: list[str] = field(default_factory=lambda: [
        "password",
        "private browsing",
        "incognito",
    ])

    # Audit log path (None = disabled)
    IRIS_AUDIT_LOG_PATH: str | None = ".marey/audit.log"

    # ── LOBE ──────────────────────────────────────────────
    # Default reasoning backend: "claude_api" | "local_vlm" | "hybrid"
    LOBE_DEFAULT_BACKEND: BackendType = BackendType.hybrid

    # Claude API model for cloud backend
    LOBE_CLAUDE_MODEL: str = "claude-opus-4-5"

    # Claude API max tokens for reasoning response
    LOBE_CLAUDE_MAX_TOKENS: int = 1024

    # Local VLM endpoint (Ollama default)
    LOBE_LOCAL_VLM_URL: str = "http://localhost:11434/api/generate"

    # Local VLM model name
    LOBE_LOCAL_VLM_MODEL: str = "moondream"

    # Confidence threshold for hybrid routing.
    # Below = escalate to Claude API. Above = use local VLM result.
    HYBRID_LOCAL_THRESHOLD: float = 0.85

    # Max image dimension (px) when sending crop to reasoning backend.
    # Crops are resized to fit within this bound before API call.
    LOBE_MAX_IMAGE_DIM: int = 768

    # ── REFLEX ────────────────────────────────────────────
    # Delay between action steps in milliseconds
    REFLEX_STEP_DELAY_MS: int = 100

    # PyAutoGUI action pause (seconds). Applies between every pyautogui call.
    REFLEX_PYAUTOGUI_PAUSE: float = 0.05

    # Verification timeout in milliseconds (overrides VerificationContract default)
    REFLEX_VERIFICATION_TIMEOUT_MS: int = 5000

    # ── BENCH ─────────────────────────────────────────────
    # Directory for recorded sessions
    BENCH_RECORDINGS_DIR: str = ".marey/recordings"

    # Baseline agent poll interval in seconds (naive screenshot loop)
    BENCH_BASELINE_POLL_S: float = 1.0


# ── Singleton accessor ────────────────────────────────────
_config: MareyConfig | None = None

def get_config(path: str | None = None) -> MareyConfig:
    """Return global config instance. Loads from path if provided."""
    global _config
    if _config is None:
        _config = MareyConfig()
        if path:
            _load_from_file(_config, path)
        _apply_env_overrides(_config)
    return _config

def _apply_env_overrides(cfg: MareyConfig) -> None:
    """Apply MAREY_* environment variable overrides."""
    if val := os.environ.get("MAREY_WS_PUBLIC"):
        if val.lower() == "true":
            cfg.NERVE_WS_HOST = "0.0.0.0"

    if val := os.environ.get("MAREY_LOBE_BACKEND"):
        cfg.LOBE_DEFAULT_BACKEND = BackendType(val)

    if val := os.environ.get("MAREY_CLAUDE_MODEL"):
        cfg.LOBE_CLAUDE_MODEL = val

    if val := os.environ.get("MAREY_LOCAL_VLM_MODEL"):
        cfg.LOBE_LOCAL_VLM_MODEL = val

def _load_from_file(cfg: MareyConfig, path: str) -> None:
    """Load config overrides from a TOML file at path."""
    try:
        import tomllib
        with open(path, "rb") as f:
            data = tomllib.load(f)
        for key, value in data.get("marey", {}).items():
            if hasattr(cfg, key.upper()):
                setattr(cfg, key.upper(), value)
    except FileNotFoundError:
        pass  # config file is optional
```

---

## Environment Variable Overrides

| Variable | Effect |
|---|---|
| `MAREY_WS_PUBLIC=true` | Binds WebSocket to 0.0.0.0 (dangerous, use only in controlled env) |
| `MAREY_LOBE_BACKEND` | Override backend: `claude_api` / `local_vlm` / `hybrid` |
| `MAREY_CLAUDE_MODEL` | Override Claude model string |
| `MAREY_LOCAL_VLM_MODEL` | Override local VLM model name |
| `ANTHROPIC_API_KEY` | Required for claude_api backend |

---

## TOML Config File (Optional)

Place a `marey.toml` in project root:

```toml
[marey]
sentinel_scale = 0.15
sentinel_diff_threshold = 25
cortex_salience_threshold = 0.40
lobe_default_backend = "hybrid"
nerve_ws_enabled = true
iris_blacklist_apps = ["1password", "bitwarden", "signal"]
```

---

## Tuning Guide

**Too many false positives (extracting noise)**
- Increase `CORTEX_SALIENCE_THRESHOLD` (0.35 → 0.50)
- Increase `SENTINEL_STABILITY_FRAMES` (3 → 5)
- Increase `SENTINEL_MIN_ROI_AREA`

**Missing real changes**
- Decrease `CORTEX_SALIENCE_THRESHOLD` (0.35 → 0.20)
- Decrease `SENTINEL_DIFF_THRESHOLD` (25 → 15)
- Decrease `SENTINEL_STABILITY_FRAMES` (3 → 2)

**High CPU usage**
- Decrease `SENTINEL_MAX_FPS` (30 → 15)
- Increase `SENTINEL_SCALE` threshold before idle kicks in
- Decrease `FOVEA_EXECUTOR_THREADS`

**Slow agent response**
- Decrease `REFLEX_STEP_DELAY_MS`
- Switch `LOBE_DEFAULT_BACKEND` to `local_vlm`
- Decrease `FOVEA_EXTRACTION_TIMEOUT_MS`

**World model drift**
- Decrease `RECONCILER_INTERVAL_S` (30 → 10)
- Decrease `ATLAS_DRIFT_THRESHOLD` (0.20 → 0.10)
