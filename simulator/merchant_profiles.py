import random

# Mock database of merchant profiles
MERCHANT_DATABASE = {
    "m_001": {"tier": "VIP", "risk_score": 0.1, "category": "E-COMMERCE"},
    "m_042": {"tier": "STANDARD", "risk_score": 0.3, "category": "RETAIL"},
    "m_999": {"tier": "HIGH_RISK", "risk_score": 0.9, "category": "GAMING"}
}

def get_merchant_profile(merchant_id):
    """
    Fetches static profile data for a merchant.
    Defaults to STANDARD if unknown.
    """
    return MERCHANT_DATABASE.get(merchant_id, {
        "tier": "STANDARD", 
        "risk_score": 0.5, 
        "category": "UNKNOWN"
    })

def generate_merchant_id():
    """Generates a random merchant ID with weighted probability for VIPs."""
    # 10% chance of VIP (m_001), 5% High Risk (m_999), rest Standard
    rand = random.random()
    if rand > 0.90:
        return "m_001"
    elif rand > 0.85:
        return "m_999"
    else:
        return f"m_{random.randint(2, 100):03d}"