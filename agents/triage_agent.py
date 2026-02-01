from state import PaymentState
import logging

logger = logging.getLogger(__name__)

def triage_node(state: PaymentState):
    """
    Node: Triage
    Task: fast-path decision making.
    If Risk Score < 0.2, skip the expensive LLM Reasoning node.
    """
    risk_score = state.get('risk_score', 0.0)
    
    # Fast Path Logic
    if risk_score < 0.2:
        logger.info(f"🟢 [Triage] System Healthy (Risk={risk_score:.2f}). Skipping LLM.")
        return {
            "triage_status": "NORMAL",
            "hypotheses": [], # Clear hypotheses
            "agent_thoughts": [{
                "stage": "Triage",
                "message": f"🟢 Fast-Path: System Healthy (Risk {risk_score:.2f} < 0.2)",
                "data": {"path": "FAST_TRACK", "risk_score": risk_score}
            }]
        }
    
    # Slow Path Logic (Trigger LLM)
    logger.info(f"🔴 [Triage] Anomaly Detected (Risk={risk_score:.2f}). Engaging Reasoning Agent.")
    return {
        "triage_status": "CRITICAL",
        "agent_thoughts": [{
            "stage": "Triage",
            "message": f"🔴 Anomaly Detected. Routing to Reasoning Agent.",
            "data": {"path": "SLOW_TRACK", "risk_score": risk_score}
        }]
    }