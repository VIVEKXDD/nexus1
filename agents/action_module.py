import time
import logging
from state import PaymentState
from utils.guardrails import validate_action, check_blast_radius
from config import AUTO_ROLLBACK_TIMEOUT
from utils.gateway_api import PaymentGatewayInterface  # NEW: Tool Abstraction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- NEW: INSTANTIATE REAL-WORLD INTERFACE ---
# This object represents the connection to the actual payment processor API.
gateway = PaymentGatewayInterface()

def action_node(state: PaymentState):
    """
    Node: Action (Enhanced with Tool Interface)
    Task: Execute guarded, reversible interventions via External APIs 
          AND update the internal simulation to reflect those changes.
    """
    decision = state['decision']
    metrics = state['metrics']
    
    # Early exit if no action needed
    if decision.get('action') == "NONE" or decision.get('mode') == "RECOMMEND_ONLY":
        return {
            "action_history": [],
            "active_interventions": {}, # Explicitly clear interventions if nothing is happening
            "agent_thoughts": [{
                "stage": "Action",
                "message": "No autonomous action (RECOMMEND mode)",
                "data": {"status": "SKIPPED", "reason": decision.get('mode')}
            }]
        }
    
    # 1. PRE-ACTION SAFETY CHECKS
    is_valid, validation_msg = validate_action(decision, state)
    
    if not is_valid:
        logger.warning(f"[Action] BLOCKED: {validation_msg}")
        return {
            "action_history": [{
                "action": decision.get('action'),
                "target": decision.get('target'),
                "timestamp": time.time(),
                "status": "BLOCKED",
                "reason": validation_msg
            }],
            "active_interventions": {},
            "agent_thoughts": [{
                "stage": "Action",
                "message": f"BLOCKED: {validation_msg}",
                "data": {"status": "BLOCKED", "reason": validation_msg}
            }]
        }
    
    # 2. BLAST RADIUS CHECK
    is_safe, blast_msg = check_blast_radius(
        decision, 
        metrics.get('total_volume', 100)
    )
    
    if not is_safe:
        logger.warning(f"[Action] BLAST RADIUS CHECK FAILED: {blast_msg}")
        return {
            "action_history": [{
                "action": decision.get('action'),
                "target": decision.get('target'),
                "timestamp": time.time(),
                "status": "BLOCKED_BY_BLAST_RADIUS",
                "reason": blast_msg
            }],
            "active_interventions": {},
            "agent_thoughts": [{
                "stage": "Action",
                "message": f"BLOCKED: Blast radius exceeded. {blast_msg}",
                "data": {"status": "BLOCKED_BY_BLAST_RADIUS", "details": blast_msg}
            }]
        }
    
    # 3. EXECUTE ACTION VIA INTERFACE & UPDATE SIMULATOR
    action_name = decision.get('action')
    target = decision.get('target')
    active_interventions = {}
    interface_log = "Simulated Only"
    
    try:
        if action_name == "REROUTE_TRAFFIC":
            # A. Call External API (The "Tool")
            success = gateway.update_routing_weights(bank=target, weight=0)
            interface_log = "gateway.update_routing_weights(weight=0)"
            
            # B. Update Internal Simulator
            if success:
                active_interventions["reroute_traffic"] = True
            
        elif action_name == "CIRCUIT_BREAKER":
            # A. Call External API
            success = gateway.toggle_circuit_breaker(bank=target, status="OPEN")
            interface_log = "gateway.toggle_circuit_breaker(status='OPEN')"
            
            # B. Update Internal Simulator
            if success:
                active_interventions["circuit_breaker"] = True
            
        elif action_name == "RETRY_TUNING":
            # A. Call External API
            success = gateway.update_retry_policy(strategy="AGGRESSIVE")
            interface_log = "gateway.update_retry_policy(strategy='AGGRESSIVE')"
            
            # B. Update Internal Simulator
            if success:
                active_interventions["retry_tuning"] = True

    except Exception as e:
        logger.error(f"API Execution Failed: {e}")
        return {
            "action_history": [{
                "action": action_name,
                "status": "FAILED",
                "reason": f"API Error: {str(e)}"
            }],
            "active_interventions": {},
            "agent_thoughts": [{"stage": "Action", "message": "API Call Failed", "data": {"error": str(e)}}]
        }

    # 4. ARM CIRCUIT BREAKER (Safety Net)
    circuit_breaker_info = {
        "armed": True,
        "timeout_seconds": AUTO_ROLLBACK_TIMEOUT,
        "trigger_condition": "SR doesn't improve by 5% within timeout",
        "rollback_on_trigger": True
    }
    
    # 5. LOG EXECUTION
    confidence = decision.get('confidence', 0.0)
    
    intervention_log = {
        "action": action_name,
        "target": target,
        "confidence": confidence,
        "timestamp": time.time(),
        "status": "EXECUTED",
        "via_interface": interface_log, # Evidence of Tool Use
        "simulation_impact": active_interventions,
        "circuit_breaker": circuit_breaker_info,
        "rollback_payload": {"original_action": action_name, "can_rollback": True}
    }
    
    logger.info(f"[Action] EXECUTED {action_name} via {interface_log}")
    
    # 6. BUILD THOUGHT LOG
    thought_log = {
        "stage": "Action",
        "message": f"✓ {action_name} EXECUTED via API",
        "data": {
            "status": "EXECUTED",
            "action": action_name,
            "tool_call": interface_log,
            "sim_params": active_interventions,
            "circuit_breaker_armed": True
        }
    }
    
    return {
        "action_history": [intervention_log],
        # VITAL: This key tells the Main Loop to update the simulator
        "active_interventions": active_interventions, 
        "rationale": f"Executed {action_name} via Gateway Interface.",
        "agent_thoughts": [thought_log]
    }

def execute_storm_suppression(target):
    """
    Helper for specific intervention logic (Optional)
    """
    return {
        "action": "CIRCUIT_BREAKER_OPENED",
        "parameters": {"delay_ms": 5000, "drop_rate": 0.5}
    }