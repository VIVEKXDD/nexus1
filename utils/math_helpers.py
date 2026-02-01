import numpy as np

def calculate_success_rate(transactions):
    if not transactions:
        return 0.0
    # Safe check for 'status' existence
    successes = sum(1 for t in transactions if t.get('status') == 'SUCCESS')
    return (successes / len(transactions)) * 100

def calculate_z_score(current_val, historical_mean, historical_std):
    """
    Standardizes the deviation. 
    Safe against DivisionByZero errors.
    """
    if historical_std == 0:
        return 0.0
    
    # Ensure inputs are floats
    try:
        val = float(current_val)
        mean = float(historical_mean)
        std = float(historical_std)
        return (val - mean) / std
    except (ValueError, TypeError):
        return 0.0

def calculate_latency_p95(transactions):
    if not transactions:
        return 0.0
    
    # Filter out None values which might occur during Chaos
    latencies = [t.get('latency_ms', 0) for t in transactions if t.get('latency_ms') is not None]
    
    if not latencies:
        return 0.0
        
    return float(np.percentile(latencies, 95))