# marey/core/health.py
# Health checks for all external services.
# Returns structured dicts — safe to expose via Gradio or future dashboard.

import time
from marey.config import get_config


def check_postgres() -> dict:
    """Check PostgreSQL connectivity."""
    config = get_config()
    try:
        import psycopg2
        dsn = config.ATLAS_POSTGRES_DSN
        conn = psycopg2.connect(dsn, connect_timeout=3)
        conn.close()
        return {"status": "ok", "latency_ms": None}
    except ImportError:
        return {"status": "unavailable", "reason": "psycopg2 not installed"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}


def check_openrouter() -> dict:
    """Check OpenRouter API key is configured (does not make a live call)."""
    config = get_config()
    if not config.LOBE_OPENROUTER_API_KEY:
        return {"status": "unconfigured", "reason": "MAREY_OPENROUTER_API_KEY not set"}
    return {"status": "configured", "model": config.LOBE_OPENROUTER_MODEL}


def check_local_vlm() -> dict:
    """Check LM Studio / local VLM reachability."""
    config = get_config()
    try:
        import httpx
        t0 = time.time()
        r = httpx.get(
            f"{config.LOBE_LOCAL_VLM_URL.rstrip('/v1').rstrip('/')}/v1/models",
            timeout=3.0,
        )
        latency = round((time.time() - t0) * 1000, 1)
        if r.status_code == 200:
            models = [m.get("id", "?") for m in r.json().get("data", [])]
            return {"status": "ok", "latency_ms": latency, "models": models}
        return {"status": "error", "reason": f"HTTP {r.status_code}"}
    except ImportError:
        return {"status": "unavailable", "reason": "httpx not installed"}
    except Exception as e:
        return {"status": "error", "reason": str(e)}


def check_pyautogui() -> dict:
    """Check pyautogui is available."""
    try:
        import pyautogui
        return {"status": "ok"}
    except ImportError:
        return {"status": "unavailable", "reason": "pyautogui not installed"}


def check_clip() -> dict:
    """Check CLIP model availability."""
    try:
        import clip
        return {"status": "available"}
    except ImportError:
        return {"status": "unavailable", "reason": "clip not installed"}


def check_all() -> dict:
    """Run all health checks. Returns combined status dict."""
    results = {
        "postgres": check_postgres(),
        "openrouter": check_openrouter(),
        "local_vlm": check_local_vlm(),
        "pyautogui": check_pyautogui(),
        "clip": check_clip(),
    }
    all_ok = all(
        v.get("status") in ("ok", "configured", "available")
        for v in results.values()
    )
    results["overall"] = "healthy" if all_ok else "degraded"
    return results
