import random

def apply_issuer_throttling(txn, bank="HDFC"):
    """Simulates a bank slowing down response times."""
    if txn['issuer_bank'] == bank:
        txn['latency_ms'] += random.randint(2000, 5000)
        if random.random() > 0.6:
            txn['status'] = 'FAILURE'
            txn['error_code'] = 'BANK_TIMEOUT'
    return txn

def apply_network_degradation(txn, network="VISA"):
    """Simulates a specific network failing (e.g., VISA is down)."""
    if txn['network'] == network:
        if random.random() > 0.4:
            txn['status'] = 'FAILURE'
            txn['error_code'] = 'NETWORK_ERROR'
    return txn

def apply_retry_storm(txn, baseline_traffic=50):
    """
    Simulates a 'Retry Storm': 
    High volume of transactions with retry_count > 0 and high failure rate.
    """
    # Simulate a 5x volume spike in failed retries
    if random.random() > 0.2:
        txn['retry_count'] = random.randint(3, 7)
        txn['status'] = 'FAILURE'
        txn['error_code'] = 'CONNECTION_REFUSED' # System is choked
        txn['latency_ms'] += random.randint(5000, 10000)
    return txn