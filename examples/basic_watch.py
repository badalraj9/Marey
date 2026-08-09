#!/usr/bin/env python
"""Basic watch example - observe screen changes."""
import asyncio
import time

from marey.lens.client import MareyClient


async def main():
    client = MareyClient(goal="watch", backend="cloud")
    
    print("[START]", flush=True)
    print("[INFO] 30s - move mouse or type to see changes", flush=True)
    print("-" * 40, flush=True)
    
    start_time = time.time()
    
    try:
        # Use stream() method
        stream = client.stream()
        
        async for delta in stream:
            elapsed = time.time() - start_time
            
            if len(delta.delta) == 0:
                print(".", end="", flush=True)
            else:
                print(f"\n[{elapsed:.1f}s] {len(delta.delta)} changes detected", flush=True)
                for r in delta.delta[:5]:
                    c = (r.content[:30] + "...") if r.content and len(r.content) > 30 else (r.content or "(empty)")
                    print(f"  - {c!r}", flush=True)
            
            if elapsed >= 30:
                print("\n[DONE] 30 seconds")
                break
                
    except Exception as e:
        print(f"\n[ERROR] {e}", flush=True)
        import traceback
        traceback.print_exc()
    finally:
        client.stop()
        print("[EXIT]")


if __name__ == "__main__":
    asyncio.run(main())