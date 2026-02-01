import logging
import time
import json
import os
from brain.feedback_loop import log_outcome
from state import PaymentState

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- NEW: MEMORY FILE PATH ---
MEMORY_FILE = "brain/long_term_memory.json"

def learning_node(state: PaymentState):
    """
    Node: Learning (Enhanced with Semantic Evolution)
    Task: Evaluate outcomes, update policy weights, AND LEARN SEMANTIC FACTS.
    
    UPGRADE: 
    1. Dynamic Policy Learning (Numerical Weights)
    2. Semantic Knowledge Evolution (Writing Facts to Memory)
    """
    history = state.get('action_history', [])
    metrics = state.get('metrics', {})
    
    # 1. RETRIEVE CURRENT BRAIN (Weights)
    current_weights = state.get('policy_weights', {
        "success_rate": 0.5, "latency": 0.2, "cost": 0.2, "user_friction": 0.1
    })
    
    # If no action history, evaluate baseline
    if not history or len(history) == 0:
        current_sr = metrics.get('global_success_rate', 0.0)
        latency_p95 = metrics.get('latency_percentiles', {}).get('p95', 0)
        
        # Grade the current state
        health_score = 0.0
        if current_sr >= 95: grade = "A"; outcome = "EXCELLENT"; health_score=0.95
        elif current_sr >= 90: grade = "B"; outcome = "GOOD"; health_score=0.80
        elif current_sr >= 85: grade = "C"; outcome = "ACCEPTABLE"; health_score=0.65
        elif current_sr >= 70: grade = "D"; outcome = "POOR"; health_score=0.50
        else: grade = "F"; outcome = "CRITICAL"; health_score=0.25
        
        learning_entry = {
            "timestamp": time.time(),
            "action": "BASELINE_ASSESSMENT",
            "sr_after": current_sr,
            "grade": grade,
            "outcome": outcome,
            "effectiveness_score": health_score
        }
        
        thought_log = {
            "stage": "Learning",
            "message": f"Grade {grade}: Baseline SR {current_sr:.1f}%",
            "data": {"grade": grade, "sr": f"{current_sr:.1f}%"}
        }
        
        return {
            "agent_thoughts": [thought_log],
            "learning_metrics": {"grade": grade, "outcome": outcome},
            "policy_weights": current_weights
        }
    
    last_action = history[-1]
    
    # Only learn from executed actions
    if last_action.get('status') != 'EXECUTED':
        return {
            "agent_thoughts": [{
                "stage": "Learning", 
                "message": f"Monitoring (Action {last_action.get('status')})", 
                "data": {"status": last_action.get('status')}
            }],
            "policy_weights": current_weights
        }
    
    # 2. CALCULATE METRICS
    current_sr = metrics.get('global_success_rate', 0.0)
    latency_p95 = metrics.get('latency_percentiles', {}).get('p95', 0)
    latency_acceptable = latency_p95 < 600
    
    volume = metrics.get('total_volume', 1)
    cost_impact = volume * 0.001 
    
    # 3. SCORE EFFECTIVENESS
    action_name = last_action.get('action')
    sr_improved = current_sr > 90
    latency_ok = latency_acceptable or latency_p95 < 1000
    no_regression = current_sr > 50
    cost_reasonable = cost_impact < 100 
    
    score_components = [
        (1.0 if sr_improved else 0.0, "SR Improvement"),
        (0.75 if latency_ok else 0.25, "Latency Check"),
        (0.9 if no_regression else 0.3, "No Regression"),
        (0.85 if cost_reasonable else 0.5, "Cost Reasonable")
    ]
    
    effectiveness_score = sum(s[0] for s in score_components) / len(score_components)
    
    # Grade letter
    if effectiveness_score >= 0.9: grade = "A"; outcome = "EXCELLENT"
    elif effectiveness_score >= 0.75: grade = "B"; outcome = "GOOD"
    elif effectiveness_score >= 0.6: grade = "C"; outcome = "ACCEPTABLE"
    elif effectiveness_score >= 0.45: grade = "D"; outcome = "POOR"
    else: grade = "F"; outcome = "FAILURE"
    
    # 4. DYNAMIC POLICY UPDATE (Numerical Learning)
    new_weights = current_weights.copy()
    weight_update_msg = "Weights maintained"
    
    if grade in ['D', 'F']:
        weight_update_msg = "Weights adjusted for failure"
        if not latency_ok:
            new_weights['latency'] = min(0.5, new_weights.get('latency', 0.2) + 0.1)
            new_weights['success_rate'] = max(0.3, new_weights.get('success_rate', 0.5) - 0.05)
        elif not sr_improved:
            new_weights['success_rate'] = min(0.9, new_weights.get('success_rate', 0.5) + 0.1)
            new_weights['cost'] = max(0.0, new_weights.get('cost', 0.2) - 0.05)
            
    # 5. ROLLBACK CHECK
    needs_rollback = grade == 'F'
    if needs_rollback:
        logger.warning(f"[Learning] ROLLBACK TRIGGERED: Action {action_name} failed (Grade F)")
    
    # 6. CONFIDENCE ADJUSTMENT
    confidence_adj = 0
    if outcome == "EXCELLENT": confidence_adj = +0.15
    elif outcome == "GOOD": confidence_adj = +0.10
    elif outcome == "POOR": confidence_adj = -0.10
    elif outcome == "FAILURE": confidence_adj = -0.20
    confidence_adj = max(min(confidence_adj, 0.3), -0.3)
    
    # --- NEW: SEMANTIC KNOWLEDGE EVOLUTION (Gap 6) ---
    # Detect persistent issues to learn "Facts"
    target = last_action.get('target', 'UNKNOWN')
    
    # Logic: If we have targeted the SAME entity > 2 times recently, it's a chronic issue.
    recent_count = 0
    if history:
        for entry in history[-10:]: # Look at last 10 actions
            if entry.get('action') == action_name and entry.get('target') == target:
                recent_count += 1
    
    learned_fact = None
    if recent_count >= 3:
        fact_text = f"Learned Pattern: {target} requires {action_name} frequently due to chronic instability."
        
        # Load Memory
        memory_data = {}
        if os.path.exists(MEMORY_FILE):
            try:
                with open(MEMORY_FILE, 'r') as f:
                    memory_data = json.load(f)
            except Exception as e:
                logger.warning(f"Could not load memory file: {e}")
        
        # Write Fact
        # We try to update 'bank_heuristics' if possible, else general facts
        updated = False
        if "bank_heuristics" in memory_data and target in memory_data["bank_heuristics"]:
            bank_entry = memory_data["bank_heuristics"][target]
            if "known_issues" not in bank_entry:
                bank_entry["known_issues"] = []
            
            if f"Chronic {action_name}" not in bank_entry["known_issues"]:
                bank_entry["known_issues"].append(f"Chronic {action_name}")
                updated = True
                learned_fact = f"Updated {target} heuristics: Chronic {action_name}"
        else:
            # General facts
            if "general_facts" not in memory_data:
                memory_data["general_facts"] = []
            if fact_text not in memory_data["general_facts"]:
                memory_data["general_facts"].append(fact_text)
                updated = True
                learned_fact = fact_text
                
        if updated:
            try:
                with open(MEMORY_FILE, 'w') as f:
                    json.dump(memory_data, f, indent=4)
                logger.info(f"🧠 [Semantic Learning] Wrote to Memory: {learned_fact}")
            except Exception as e:
                logger.error(f"Failed to save semantic memory: {e}")

    # 7. LOG OUTPUT
    learning_entry = {
        "timestamp": time.time(),
        "action": action_name,
        "sr_after": current_sr,
        "grade": grade,
        "outcome": outcome,
        "confidence_adjustment": confidence_adj,
        "rollback_triggered": needs_rollback,
        "weights_snapshot": new_weights
    }
    
    log_outcome(action_name, target, outcome, 0, current_sr)
    
    thought_log = {
        "stage": "Learning",
        "message": f"Grade {grade}: {action_name}. {weight_update_msg}",
        "data": {
            "grade": grade,
            "new_weights": new_weights,
            "rollback": needs_rollback,
            "semantic_learning": learned_fact if learned_fact else "None"
        }
    }
    
    return {
        "action_history": [learning_entry],
        "rationale": f"Learning Grade {grade}. {learned_fact if learned_fact else ''}",
        "agent_thoughts": [thought_log],
        "learning_metrics": {
            "grade": grade,
            "outcome": outcome,
            "confidence_adjustment": confidence_adj,
            "rollback_triggered": needs_rollback
        },
        "policy_weights": new_weights
    }