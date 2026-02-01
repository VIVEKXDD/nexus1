import asyncio
import time
import uuid
import random
import hashlib
from .error_patterns import apply_issuer_throttling

# Now accepts 'interventions' to react to the agent's actions
async def generate_transaction(interventions: dict = None):
    """Generates a single realistic payment event, respecting agent interventions."""
    if interventions is None:
        interventions = {}

    banks = ["HDFC", "ICICI", "SBI", "AXIS"]
    methods = ["UPI", "CARD"]
    networks = ["VISA", "RUPAY", "MASTERCARD"]
    terminals = ["APP_SDK", "WEB_BROWSER", "POS"]
    
    # 1. Base Logic
    cust_seed = random.randint(1, 1000)
    customer_hash = hashlib.sha256(str(cust_seed).encode()).hexdigest()[:10]
    base_latency = random.randint(100, 800)
    
    # --- 2. APPLY AGENT INTERVENTIONS (Closed Loop) ---
    # If agent played "REROUTE_TRAFFIC", add latency but fix failures
    if interventions.get("reroute_traffic", False):
        base_latency += 250  # The cost of rerouting
        success_boost = 0.15 # The benefit
    else:
        success_boost = 0.0

    # If agent played "CIRCUIT_BREAKER", drop traffic or force failures
    if interventions.get("circuit_breaker", False):
        # In a real system, this wouldn't generate a txn, or would generate a fast fail
        if random.random() < 0.5: # 50% load shedding
            return None 

    txn = {
        "txn_id": str(uuid.uuid4()),
        "merchant_id": f"m_{random.randint(1, 100):03d}",
        "amount": random.choice([99, 499, 1299, 5000]),
        "currency": "INR",
        "retry_count": 0,
        "customer_id": f"cust_{customer_hash}",
        "bin": "424242",
        "payment_method": random.choice(methods),
        "issuer_bank": random.choice(banks),
        "status": "SUCCESS", # Default
        "latency_ms": base_latency,
        "timestamp": time.time()
    }

    # 3. Determine Outcome (Simulate Real World Chaos)
    # Default failure rate is 10%
    failure_threshold = 0.10 
    
    # If agent rerouted, we LOWER the failure rate (Improve SR)
    failure_threshold = max(0.01, failure_threshold - success_boost)
    
    if random.random() < failure_threshold:
        txn['status'] = "FAILURE"
        txn['error_code'] = "TIMEOUT" if random.random() > 0.5 else "BANK_DECLINE"
        
    return txn

# --- RESTORED FUNCTION TO FIX IMPORT ERROR ---
async def transaction_stream(queue: asyncio.Queue):
    """Feeds the queue with transactions endlessly."""
    while True:
        # Pass empty interventions as default for the stream runner
        txn = await generate_transaction(interventions={})
        if txn: # Handle cases where circuit breaker returns None
            await queue.put(txn)
        await asyncio.sleep(0.1)