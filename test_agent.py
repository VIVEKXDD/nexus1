#!/usr/bin/env python
"""Quick end-to-end test of agent loop."""

import asyncio
import sys
import os

# Fix for Windows Unicode encoding
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

from main import build_payops_graph
from simulator.transaction_generator import generate_transaction
from utils.state_persistence import initialize_state

async def test_loop():
    print('[TEST] Testing agent loop...')
    app = build_payops_graph()
    state = initialize_state()
    
    batch = [await generate_transaction() for _ in range(10)]
    state['current_transactions'] = batch
    
    print(f'[OK] Generated {len(batch)} transactions')
    
    output = await app.ainvoke(state)
    print(f'[OK] Agent loop completed')
    print(f'  - Global SR: {output["metrics"].get("global_success_rate", "N/A")}%')
    print(f'  - Action: {output["decision"].get("action", "NONE")}')
    print(f'  - Hypotheses: {len(output.get("hypotheses", []))}')
    print(f'  - Thoughts: {len(output.get("agent_thoughts", []))}')
    print('[SUCCESS] End-to-end test PASSED')

if __name__ == "__main__":
    asyncio.run(test_loop())
