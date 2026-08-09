# docs/dependencies.md — Marey Import Rules

These rules are absolute. A module that imports above its layer is wrong and must be fixed.

---

## The Dependency Graph

```
types/      ← imported by everyone. imports NOTHING.
    │
retina/     ← imports types/ only
    │
sentinel/   ← imports types/, retina/
    │
cortex/     ← imports types/ only (receives data via callback, not import)
    │
fovea/      ← imports types/, cortex/ (for ContentType enum only)
    │
atlas/      ← imports types/, fovea/ (for Region construction only)
    │
nerve/      ← imports types/, atlas/
    │
spine/      ← imports types/ only (enrichment data passed via dict, not typed import)
    │
iris/       ← imports types/ only
    │
lobe/       ← imports types/, atlas/, nerve/
    │
reflex/     ← imports types/, lobe/, nerve/
    │
lens/       ← imports everything (it is the integration layer)
```

---

## Explicit Allowed Imports Per Module

### types/
```python
# Allowed: standard library only
import dataclasses
import enum
import uuid
from datetime import datetime
from typing import Any
```

### retina/
```python
# Allowed
from marey.types import Frame, MonitorInfo
import mss
import numpy as np
import cv2
```

### sentinel/
```python
# Allowed
from marey.types import Frame, ROI, ChangeType
from marey.retina.base import CaptureBackend
import numpy as np
import cv2
import threading
from concurrent.futures import ThreadPoolExecutor
```

### cortex/
```python
# Allowed
from marey.types import ROI, ContentType
import numpy as np
import clip          # OpenAI CLIP
import onnxruntime   # for ONNX scorer
```

### fovea/
```python
# Allowed
from marey.types import ROI, Region, ContentType
import numpy as np
import cv2
import pytesseract
import easyocr
```

### atlas/
```python
# Allowed
from marey.types import Region, ROI
import sqlite3       # default store
import numpy as np   # for vector ops
```

### nerve/
```python
# Allowed
from marey.types import Region
from marey.types.events import MareyEvent  # and all event subclasses
from marey.atlas.model import WorldModel
import asyncio
import websockets
from collections import deque
```

### spine/
```python
# Allowed
from marey.types import ROI
# Platform-specific: import guarded by sys.platform checks
# Linux:   import pyatspi
# Windows: import comtypes / uiautomation
# macOS:   import AppKit / Accessibility
```

### iris/
```python
# Allowed
from marey.types import ROI, Region
from marey.types.events import PrivacyBlocked
import logging
```

### lobe/
```python
# Allowed
from marey.types import Region, ActionPlan, ActionStep, VerificationContract
from marey.types.events import MareyEvent
from marey.atlas.model import WorldModel
from marey.nerve.bus import EventBus
import anthropic     # Claude API backend
import httpx         # local VLM backend (Ollama API)
import base64
import asyncio
```

### reflex/
```python
# Allowed
from marey.types import ActionPlan, ActionStep, VerificationContract
from marey.types.events import ActionPlanExecuted, VerificationFailed
from marey.lobe.base import ReasoningBackend
from marey.nerve.bus import EventBus
from marey.retina.base import CaptureBackend
import pyautogui
import keyboard
import asyncio
```

### lens/
```python
# Allowed: everything
from marey.retina import ...
from marey.sentinel import ...
from marey.cortex import ...
from marey.fovea import ...
from marey.atlas import ...
from marey.nerve import ...
from marey.spine import ...
from marey.iris import ...
from marey.lobe import ...
from marey.reflex import ...
from marey.types import ...
from marey.config import ...
```

---

## Forbidden Imports — Never Do These

```python
# sentinel/ must NEVER import from:
from marey.cortex import ...    # FORBIDDEN
from marey.fovea import ...     # FORBIDDEN
from marey.atlas import ...     # FORBIDDEN
from marey.nerve import ...     # FORBIDDEN
from marey.lobe import ...      # FORBIDDEN
from marey.reflex import ...    # FORBIDDEN

# cortex/ must NEVER import from:
from marey.retina import ...    # FORBIDDEN (receives crops via callback)
from marey.sentinel import ...  # FORBIDDEN
from marey.fovea import ...     # FORBIDDEN
from marey.atlas import ...     # FORBIDDEN
from marey.nerve import ...     # FORBIDDEN

# fovea/ must NEVER import from:
from marey.atlas import ...     # FORBIDDEN
from marey.nerve import ...     # FORBIDDEN
from marey.lobe import ...      # FORBIDDEN

# spine/ must NEVER import from:
from marey.sentinel import ...  # FORBIDDEN
from marey.fovea import ...     # FORBIDDEN
from marey.atlas import ...     # FORBIDDEN
from marey.nerve import ...     # FORBIDDEN
from marey.lobe import ...      # FORBIDDEN
from marey.reflex import ...    # FORBIDDEN
# spine/ is a leaf node — it only receives calls, never initiates them

# iris/ must NEVER import from:
from marey.retina import ...    # FORBIDDEN
from marey.sentinel import ...  # FORBIDDEN
from marey.cortex import ...    # FORBIDDEN
from marey.fovea import ...     # FORBIDDEN
from marey.atlas import ...     # FORBIDDEN
from marey.nerve import ...     # FORBIDDEN (it emits events via callback injection)
from marey.lobe import ...      # FORBIDDEN
from marey.reflex import ...    # FORBIDDEN
```

---

## How Cross-Layer Communication Works

Since most layers cannot import each other, communication happens via:

**1. Callbacks (sentinel → cortex → fovea)**
```python
# sentinel passes ROIs to cortex via callback injected at construction
sentinel = SentinelLoop(
    capture_backend=backend,
    on_roi_detected=cortex_handler,   # cortex function passed as callback
)
```

**2. Event bus (anything → nerve → subscribers)**
```python
# Any module that needs to notify others publishes to nerve/
# nerve/ is the only module that fanouts events
bus.publish(RegionChanged(roi_id=..., delta=...))
```

**3. Direct construction-time injection (lens/ wires everything)**
```python
# lens/marey.py constructs and wires all modules
# This is the only place where cross-layer references are assembled
```

**4. Enrichment via dict (fovea → spine → atlas)**
```python
# fovea/ calls spine/ and gets back a plain dict
# No typed imports between them
hint: dict | None = spine_backend.query(roi.bbox)
atlas.commit(region, enrichment=hint)
```

---

## config.py Import Rule

`config.py` is at the root of the `marey/` package. Any module may import from it.

```python
from marey.config import MareyConfig
```

No module should hardcode values that belong in config.
