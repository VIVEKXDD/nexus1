def log_outcome(action, target, outcome, sr_before, sr_after):
    """
    Logs the outcome of an action for learning purposes.
    """
    print(f"Action: {action}, Target: {target}, Outcome: {outcome}, SR Before: {sr_before}, SR After: {sr_after}")

def get_recent_performance():
    """
    Retrieves recent performance metrics for analysis.
    """
    return {"success_rate": 0.95, "latency": 120}