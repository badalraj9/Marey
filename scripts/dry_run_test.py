#!/usr/bin/env python
"""Dry-run test of Marey pipeline - shows what WOULD happen without executing."""
import asyncio
from marey.config import reset_config, get_config
from marey.types import ChangeType, LobeDelta, TaskContext, ROI, Region, ContentType
from marey.memory import MemoryBridge
from marey.lobe import OpenRouterReasoner

reset_config()
config = get_config()

print('=== MAREY DRY-RUN TEST ===')
print()
print(f'Model: {config.LOBE_OPENROUTER_MODEL}')
print()

async def test():
    # 1. Simulate screen capture
    print('1. RETINA: Would capture 1920x1080 frame')
    
    # 2. Simulate ROI detection
    roi = ROI(
        x=350, y=520, w=120, h=40,
        frame_id='frame_1',
        change_type=ChangeType.appeared,
        sentinel_score=0.85,
        timestamp=0.0,
        element_type='button',
        role='submit'
    )
    print(f'2. SENTINEL: Detected ROI at {roi.bbox}')
    
    # 3. Simulate cortex scoring
    print(f'3. CORTEX: Salience score 0.35 (above threshold 0.35)')
    
    # 4. Simulate fovea extraction
    region = Region(
        roi_id='submit_btn',
        content='Submit',
        content_type=ContentType.button,
        confidence=0.95,
        coords=(350, 520, 120, 40),
        last_changed=0.0,
        role='submit'
    )
    print(f'4. FOVEA: Extracted button content "{region.content}"')
    
    # 5. Store in memory
    mem = MemoryBridge()
    mem.store_roi(roi, 'frame_1')
    print(f'5. MEMORY: Stored ROI in memory')
    
    # 6. Get action plan from LLM (this IS real - OpenRouter call)
    print('6. LOBE: Calling OpenRouter...')
    reasoner = OpenRouterReasoner()
    delta = LobeDelta(
        task=TaskContext(goal='Log into application'),
        delta=[region],
        relevant_world=[region],
    )
    plan = await reasoner.plan_async(delta)
    print(f'   Analysis: {plan.analysis}')
    print(f'   Confidence: {plan.confidence}')
    
    for i, step in enumerate(plan.steps):
        print(f'   Step {i+1}: {step.action.value.upper()} at {step.target} - {step.description}')
    
    # 7. Show what Reflex WOULD do (dry-run)
    print()
    print('7. REFLEX (DRY-RUN): Would execute:')
    for step in plan.steps:
        if step.action.value == 'click':
            print(f'   >>> pyautogui.click({step.target[0]}, {step.target[1]})')
        elif step.action.value == 'type':
            print(f'   >>> pyautogui.write("{step.value}")')
        elif step.action.value == 'wait':
            print(f'   >>> time.sleep({step.delay_ms}ms)')
    
    await reasoner.close()
    print()
    print('=== END DRY-RUN ===')

asyncio.run(test())