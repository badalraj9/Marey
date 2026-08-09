# marey/config.py
# Central configuration with python-dotenv loading.
# Priority: .env file < MAREY_* environment variables < code defaults.

from dataclasses import dataclass, field
import os

# Load .env file if present (silently skipped if missing or dotenv not installed)
try:
    from dotenv import load_dotenv
    load_dotenv(override=False)  # don't override already-set env vars
except ImportError:
    pass


@dataclass
class MareyConfig:

    # ── RETINA ────────────────────────────────────────────
    RETINA_BACKEND: str = "mss"
    RETINA_DEFAULT_MONITOR: int = 1

    # ── SENTINEL ──────────────────────────────────────────
    SENTINEL_SCALE: float = 0.15
    SENTINEL_DIFF_THRESHOLD: int = 25
    SENTINEL_MIN_ROI_AREA: int = 500
    SENTINEL_MAX_FPS: float = 30.0
    SENTINEL_IDLE_FPS: float = 2.0
    SENTINEL_IDLE_TIMEOUT_S: float = 5.0
    SENTINEL_DILATION_KERNEL: int = 15
    SENTINEL_STABILITY_FRAMES: int = 3

    # ── CORTEX ────────────────────────────────────────────
    CORTEX_SALIENCE_THRESHOLD: float = 0.35
    CORTEX_CLIP_MODEL: str = "ViT-B/32"
    CORTEX_ONNX_MODEL_PATH: str | None = "marey/cortex/models/efficientnet-lite.onnx"
    CORTEX_CLIP_QUERY: str = "important UI change requiring attention"

    # ── FOVEA ─────────────────────────────────────────────
    FOVEA_UPSCALE_FACTOR: int = 2
    FOVEA_TESSERACT_PSM: int = 6
    FOVEA_TESSERACT_OEM: int = 3
    FOVEA_OCR_FALLBACK_THRESHOLD: float = 0.60
    FOVEA_EXECUTOR_THREADS: int = 4
    FOVEA_EXTRACTION_TIMEOUT_MS: int = 500

    # ── ATLAS ─────────────────────────────────────────────
    # PostgreSQL DSN — loaded from MAREY_POSTGRES_DSN env var
    ATLAS_POSTGRES_DSN: str | None = None
    ATLAS_DB_PATH: str = ".marey/atlas.db"          # kept for legacy/SQLite fallback
    ATLAS_MIN_CONFIDENCE: float = 0.50
    REGION_HISTORY_CAP: int = 10
    RECONCILER_INTERVAL_S: float = 30.0
    ATLAS_DRIFT_THRESHOLD: float = 0.20

    # ── NERVE ─────────────────────────────────────────────
    NERVE_QUEUE_MAX_DEPTH: int = 256
    NERVE_STALENESS_TTL_MS: int = 500
    NERVE_WS_HOST: str = "127.0.0.1"
    NERVE_WS_PORT: int = 8765
    NERVE_WS_ENABLED: bool = True

    # ── SPINE ─────────────────────────────────────────────
    SPINE_ENABLED: bool = True
    SPINE_QUERY_TIMEOUT_MS: int = 50

    # ── IRIS ──────────────────────────────────────────────
    IRIS_BLACKLIST_APPS: list[str] = field(default_factory=lambda: [
        "1password", "bitwarden", "keepass", "keychain",
    ])
    IRIS_BLACKLIST_TITLES: list[str] = field(default_factory=lambda: [
        "password", "private browsing", "incognito",
    ])
    IRIS_AUDIT_LOG_PATH: str | None = ".marey/audit.log"
    IRIS_SECURE_PATTERNS: list[str] = field(default_factory=lambda: [
        r'\d{3}-\d{2}-\d{4}',   # SSN
        r'\d{16}',               # Credit card
        r'password', r'secret', r'api[_-]?key', r'token',
    ])

    # ── LOBE ──────────────────────────────────────────────
    LOBE_DEFAULT_BACKEND: str = "cloud"

    # OpenRouter (cloud vision model)
    LOBE_OPENROUTER_API_KEY: str | None = None
    LOBE_OPENROUTER_MODEL: str = "openai/gpt-4o"
    LOBE_OPENROUTER_MAX_TOKENS: int = 2048
    LOBE_TEMPERATURE: float = 0.7

    # Anthropic direct (optional, kept for compatibility)
    LOBE_ANTHROPIC_API_KEY: str | None = None
    LOBE_CLAUDE_MODEL: str = "claude-opus-4-5"
    LOBE_CLAUDE_MAX_TOKENS: int = 1024

    # Local VLM — LM Studio or Ollama (OpenAI-compatible API)
    LOBE_LOCAL_VLM_URL: str = "http://localhost:1234/v1"
    LOBE_LOCAL_VLM_MODEL: str = "llama-3-8b-instruct"

    # Hybrid routing threshold
    HYBRID_LOCAL_THRESHOLD: float = 0.85

    # Image size cap before sending to any vision model
    LOBE_MAX_IMAGE_DIM: int = 768

    # ── REFLEX ────────────────────────────────────────────
    REFLEX_STEP_DELAY_MS: int = 100
    REFLEX_PYAUTOGUI_PAUSE: float = 0.05
    REFLEX_VERIFICATION_TIMEOUT_MS: int = 5000
    REFLEX_MOVE_DURATION_MS: int = 120
    REFLEX_MOVE_STEPS: int = 24
    REFLEX_MOVE_CURVE_FACTOR: float = 0.20
    REFLEX_MOVE_JITTER_PX: float = 1.5
    REFLEX_MOVE_MIN_DISTANCE_PX: int = 8

    # ── BENCH ─────────────────────────────────────────────
    BENCH_RECORDINGS_DIR: str = ".marey/recordings"
    BENCH_BASELINE_POLL_S: float = 1.0


# ── Singleton accessor ────────────────────────────────────
_config: MareyConfig | None = None


def get_config(path: str | None = None) -> MareyConfig:
    """Return global config instance. Loads from .env + env vars."""
    global _config
    if _config is None:
        _config = MareyConfig()
        if path:
            _load_from_file(_config, path)
        _apply_env_overrides(_config)
    return _config


def reset_config() -> None:
    """Reset singleton — useful for testing."""
    global _config
    _config = None


def _apply_env_overrides(cfg: MareyConfig) -> None:
    """Apply MAREY_* environment variable overrides."""
    _str(cfg, "MAREY_RETINA_BACKEND",       "RETINA_BACKEND")
    _str(cfg, "MAREY_POSTGRES_DSN",          "ATLAS_POSTGRES_DSN")
    _str(cfg, "MAREY_OPENROUTER_API_KEY",    "LOBE_OPENROUTER_API_KEY")
    _str(cfg, "MAREY_OPENROUTER_MODEL",      "LOBE_OPENROUTER_MODEL")
    _str(cfg, "MAREY_LOCAL_VLM_URL",         "LOBE_LOCAL_VLM_URL")
    _str(cfg, "MAREY_LOCAL_VLM_MODEL",       "LOBE_LOCAL_VLM_MODEL")
    _float(cfg, "MAREY_HYBRID_THRESHOLD",    "HYBRID_LOCAL_THRESHOLD")
    _str(cfg, "MAREY_AUDIT_LOG_PATH",        "IRIS_AUDIT_LOG_PATH")
    _str(cfg, "MAREY_LOBE_BACKEND",          "LOBE_DEFAULT_BACKEND")

    # Legacy WebSocket public exposure override
    if os.environ.get("MAREY_WS_PUBLIC", "").lower() == "true":
        cfg.NERVE_WS_HOST = "0.0.0.0"


# ── Helpers ───────────────────────────────────────────────
def _str(cfg, env_key, attr, transform=None):
    val = os.environ.get(env_key)
    if val is not None:
        setattr(cfg, attr, transform(val) if transform else val)

def _int(cfg, env_key, attr):
    val = os.environ.get(env_key)
    if val is not None:
        try:
            setattr(cfg, attr, int(val))
        except ValueError:
            pass

def _float(cfg, env_key, attr):
    val = os.environ.get(env_key)
    if val is not None:
        try:
            setattr(cfg, attr, float(val))
        except ValueError:
            pass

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
        pass
