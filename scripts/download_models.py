#!/usr/bin/env python
"""Download required ML models for Marey."""
import os
import sys

MODELS = {
    "efficientnet-lite4": {
        "url": "https://github.com/onnx/models/raw/main/validated/vision/classification/efficientnet-lite4/model/efficientnet-lite4-11.onnx",
        "dest": "marey/cortex/models/efficientnet-lite.onnx",
    },
}

def download(name, url, dest):
    import requests
    
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    
    if os.path.exists(dest):
        size = os.path.getsize(dest) / 1024 / 1024
        print(f"[SKIP] {name} already exists ({size:.1f} MB)")
        return
    
    print(f"[DOWNLOAD] {name} from {url}")
    r = requests.get(url, stream=True, timeout=120)
    r.raise_for_status()
    
    total = int(r.headers.get("content-length", 0))
    print(f"[SIZE] {total / 1024 / 1024:.1f} MB")
    
    downloaded = 0
    with open(dest, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
            downloaded += len(chunk)
            if total:
                print(f"\r  {downloaded * 100 // total}%", end="", flush=True)
    
    print(f"\n[SAVED] {dest}")
    actual = os.path.getsize(dest) / 1024 / 1024
    print(f"[VERIFY] {actual:.1f} MB")


def main():
    for name, spec in MODELS.items():
        download(name, spec["url"], spec["dest"])
    
    print("[DONE]")


if __name__ == "__main__":
    main()