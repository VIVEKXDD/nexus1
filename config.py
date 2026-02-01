# Monitoring Windows
WINDOW_SIZE_SECONDS = 60  # Short window for anomaly detection
BASELINE_WINDOW_MINUTES = 15 

# Statistical Thresholds
Z_SCORE_THRESHOLD = 2.5   # Standard deviations before flagging an anomaly
CONFIDENCE_THRESHOLD = 0.7 # Minimum confidence required for autonomous action

# Business Logic Weights (The Trade-off Balancer)
WEIGHTS = {
    "success_rate": 0.5,
    "latency": 0.2,
    "cost": 0.2,
    "user_friction": 0.1
}

# Safety Guardrails
MAX_TRAFFIC_SHIFT_PERCENT = 20.0 # Never reroute more than 20% without approval
AUTO_ROLLBACK_TIMEOUT = 30       # Seconds to wait before reverting if SR doesn't improve

# Payment Constants
PAYMENT_METHODS = ["UPI", "CARD", "WALLET"]
NETWORKS = ["VISA", "RUPAY", "UPI"]