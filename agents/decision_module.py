from state import PaymentState
from config import CONFIDENCE_THRESHOLD
from utils.guardrails import check_blast_radius
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- CONFIG ---
MAX_ACCEPTABLE_COST_INCREASE = 0.15 
MIN_SR_GAIN_FOR_HIGH_COST = 0.10
MIN_SCORE_THRESHOLD = 0.0  # Zero threshold to ensure crisis actions always pass

def decision_node(state: PaymentState):
    """
    Node: Decision (Enhanced with Anti-Stagnation Logic)
    Task: Evaluate trade-offs. IN CRISIS, FORCE ACTION. 
          If previous action failed to fix crisis, force variation.
    """
    if state.get("triage_status") == "NORMAL":
        return {
            "decision": {
                "action": "NONE",
                "mode": "STANDBY",
                "rationale": "Skipped by Triage (System Healthy)"
            },
            "agent_thoughts": []
        }

    hypotheses = state.get('hypotheses', [])
    metrics = state.get('metrics', {})
    
    if not hypotheses:
        decision = {
            "action": "NONE",
            "confidence": 0.0,
            "mode": "STANDBY",
            "rationale": "No anomalies detected"
        }
        return {"decision": decision, "agent_thoughts": [{"stage": "Decision", "message": "No hypotheses", "data": decision}]}

    top_h = hypotheses[0]
    confidence = top_h.get('confidence', 0.0)
    cause = top_h.get('cause', 'UNKNOWN_ANOMALY')

    # 1. DETECT CONTEXT
    current_sr = metrics.get('global_success_rate', 100)
    operational_mode = "NORMAL"
    
    weights = {"success_rate": 0.5, "latency": 0.2, "cost": 0.2, "user_friction": 0.1}

    if metrics.get('total_volume', 0) > 80: 
        operational_mode = "HIGH_TRAFFIC_PEAK"
        weights = {"success_rate": 0.8, "latency": 0.1, "cost": 0.05, "user_friction": 0.05}
    elif current_sr < 85:
        operational_mode = "CRISIS_RECOVERY"
        weights = {"success_rate": 1.0, "latency": 0.0, "cost": 0.0, "user_friction": 0.0}

    # 2. DEFINE ACTIONS (With Crisis Boost)
    base_boost = 0.5 if operational_mode == "CRISIS_RECOVERY" else 0.0
    
    actions = [
        {
            "name": "REROUTE_TRAFFIC",
            "sr_improvement": 0.20 + base_boost,
            "latency_impact": 0.25,
            "cost_impact": 0.06,
            "user_friction": 0.01,
            "reversible": True
        },
        {
            "name": "RETRY_TUNING",
            "sr_improvement": 0.12 + base_boost, 
            "latency_impact": 0.30,
            "cost_impact": 0.005,
            "user_friction": 0.0,
            "reversible": True
        },
        {
            "name": "CIRCUIT_BREAKER",
            "sr_improvement": 0.18 + base_boost,
            "latency_impact": -0.10,
            "cost_impact": -0.10,
            "user_friction": 0.30,
            "reversible": True
        },
        {
            "name": "NOTIFY_OPS",
            "sr_improvement": 0.0,
            "latency_impact": 0.0,
            "cost_impact": 0.0,
            "user_friction": 0.0,
            "reversible": True
        }
    ]
    
    # 3. SCORE ACTIONS
    scored_actions = []
    
    # Retrieve history to detect stagnation
    action_history = state.get('action_history', [])
    last_action_name = action_history[-1].get('action') if action_history else None

    for action in actions:
        score = (
            action['sr_improvement'] * weights['success_rate'] +
            action['latency_impact'] * weights['latency'] * (-1) + 
            action['cost_impact'] * weights['cost'] * (-1) +
            action['user_friction'] * weights['user_friction'] * (-1)
        )
        
        # --- THE INSANITY RULE (Anti-Stagnation) ---
        # If we just tried this action and we are still in crisis, IT DIDN'T WORK.
        # Apply a heavy penalty (0.3x score) to force the system to try the next best option.
        if action['name'] == last_action_name and operational_mode == "CRISIS_RECOVERY":
            score *= 0.3 
            logger.info(f"📉 Penalizing {action['name']} (Repeated action in Crisis) to force variation.")

        # In Normal mode, enforce cost constraints
        if operational_mode != "CRISIS_RECOVERY":
            if action['cost_impact'] > MAX_ACCEPTABLE_COST_INCREASE:
                if action['sr_improvement'] < MIN_SR_GAIN_FOR_HIGH_COST:
                    continue 

        scored_actions.append({**action, "score": max(0, score)})
    
    # Fallback
    if not scored_actions:
        scored_actions = [{"name": "NOTIFY_OPS", "score": 0.0, "reversible": True}]

    # Sort by score
    scored_actions.sort(key=lambda x: x['score'], reverse=True)
    primary_action = scored_actions[0]
    
    # 4. DETERMINE EXECUTION MODE
    mode = "AUTONOMOUS"
    requires_approval = False
    
    if operational_mode == "NORMAL" and primary_action['name'] != "NOTIFY_OPS":
        if confidence < CONFIDENCE_THRESHOLD:
            mode = "RECOMMEND_ONLY"
            requires_approval = True
    
    # Check blast radius
    is_safe, blast_msg = check_blast_radius(
        {"action": primary_action['name'], "target": cause},
        metrics.get('total_volume', 100)
    )
    
    if not is_safe and primary_action['name'] != "NOTIFY_OPS":
        mode = "RECOMMEND_ONLY"
        requires_approval = True
    
    # 5. BUILD OUTPUT
    decision = {
        "action": primary_action['name'],
        "target": cause,
        "confidence": confidence,
        "mode": mode,
        "requires_approval": requires_approval,
        "rationale": f"Mode: {operational_mode}. Primary: {primary_action['name']} (Score: {primary_action['score']:.2f})",
        "alternatives": [{"name": a['name'], "score": a['score']} for a in scored_actions[1:3]]
    }
    
    logger.info(f"[Decision] {decision['rationale']}")
    
    return {
        "decision": decision,
        "agent_thoughts": [{
            "stage": "Decision",
            "message": f"{mode}: {decision['action']}",
            "data": {
                "scores": {a['name']: f"{a['score']:.2f}" for a in scored_actions},
                "operational_mode": operational_mode,
                "stagnation_penalty_applied": primary_action['name'] != last_action_name if last_action_name else False
            }
        }]
    }