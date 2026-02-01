# --- Operational Boundaries ---

# LEVEL 1: AUTONOMOUS (Agent acts, then logs)
# - Adjusting retry backoff timers (within 100ms - 5000ms)
# - Minor traffic rerouting (under 10% of total volume)
# - Individual merchant alerts

# LEVEL 2: SEMI-AUTONOMOUS (Agent recommends, human approves)
# - Opening a 'Circuit Breaker' (dropping traffic)
# - Major traffic shifts (10% - 30% of total volume)
# - Switching to a secondary, more expensive PSP (Payment Service Provider)

# LEVEL 3: MANUAL ONLY (Agent escalates to Aryan)
# - Complete shutdown of a Payment Method (e.g., "Disable all UPI")
# - Rerouting >30% of global traffic
# - Any action impacting "High-Value" merchants (VIP list)