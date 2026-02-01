from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from state import PaymentState
from utils.llm_safety import LLMBudgetManager, retry_with_backoff
import os
import json
import logging
import time 
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Initialize LLM (0 retries to fail fast if blocked)
llm = ChatOpenAI(model="gpt-4o", temperature=0, max_retries=0)
budget_manager = LLMBudgetManager(tokens_per_minute=90000, tokens_per_day=2000000)

_LAST_LLM_CALL_TIME = 0
_LLM_COOLDOWN_SECONDS = 40 

VECTOR_DB_MOCK = {
    "SBI": "Known Issue: SBI Gateway timeouts 1-2 PM IST.",
    "HDFC": "Context: HDFC 3DS requirement causes drops > 5000 INR.",
    "UPI": "Context: NPCI server load spikes.",
    "BANK_TIMEOUT": "Runbook: Check lease lines."
}

def retrieve_context(metrics):
    context = []
    banks = metrics.get('bank_specific_sr', {})
    for bank, sr in banks.items():
        if sr < 90 and bank in VECTOR_DB_MOCK:
            context.append(f"[RAG] {VECTOR_DB_MOCK[bank]}")
    errors = metrics.get('error_fingerprint', {})
    for error in errors:
        if error in VECTOR_DB_MOCK:
             context.append(f"[RAG] {VECTOR_DB_MOCK[error]}")
    return "\n".join(context) if context else "No context."

def heuristic_fallback(metrics, z_score, current_sr, reason="LLM unavailable"):
    """
    Smart Heuristics: Maps specific errors to specific recommendations.
    """
    hypotheses = []
    
    # Dynamic Recommendation Logic
    errors = metrics.get('error_fingerprint', {})
    top_error = list(errors.keys())[0] if errors else "UNKNOWN"
    
    recommendation = "Investigate"
    if "TIMEOUT" in top_error or "504" in top_error:
        recommendation = "CIRCUIT_BREAKER" # Stop waiting
    elif "RETRY" in top_error or "LIMIT" in top_error:
        recommendation = "RETRY_TUNING"    # Fix retries
    elif current_sr < 80:
        recommendation = "REROUTE_TRAFFIC" # General fix
    
    if current_sr < 85:
        hypotheses.append({
            "cause": f"Critical Failure ({top_error})",
            "confidence": 0.9,
            "evidence": [f"SR: {current_sr:.1f}%", f"Error: {top_error}"],
            "recommendation": recommendation
        })
    else:
        hypotheses.append({
            "cause": "Minor Degradation",
            "confidence": 0.6,
            "evidence": ["SR < 100%"],
            "recommendation": "Monitor"
        })
    
    return {
        "hypotheses": hypotheses,
        "rationale": f"Heuristic Analysis ({reason}) -> {recommendation}",
        "agent_thoughts": [{"stage": "Reasoning", "message": f"⚡ Heuristics: {recommendation}", "data": {"fallback": True}}]
    }

def reasoning_node_llm(state: PaymentState):
    global _LAST_LLM_CALL_TIME

    if state.get("triage_status") == "NORMAL":
        return {"hypotheses": [], "rationale": "Skipped", "agent_thoughts": []}

    metrics = state['metrics']
    z_score = metrics.get('sr_z_score', 0)
    current_sr = metrics.get('global_success_rate', 100)
    
    # 1. THROTTLE CHECK
    time_since_last = time.time() - _LAST_LLM_CALL_TIME
    if time_since_last < _LLM_COOLDOWN_SECONDS:
        return heuristic_fallback(metrics, z_score, current_sr, reason="Cooldown")

    # 2. BUDGET CHECK
    if not budget_manager.check_minute_limit(500):
        return heuristic_fallback(metrics, z_score, current_sr, reason="Budget Limit")

    rag_context = retrieve_context(metrics)
    
    # 3. LLM CALL
    try:
        logger.info(f"📞 Calling LLM (SR={current_sr:.1f}%)...")
        prompt = f"""Analyze metrics: {str(metrics)[:600]}. RAG: {rag_context}. 
        Output valid JSON with 'hypotheses' list (cause, confidence, evidence, recommendation)."""
        
        messages = [
            SystemMessage(content="You are Payment Ops AI. Return valid JSON only."),
            HumanMessage(content=prompt)
        ]
        
        response = llm.invoke(messages)
        
        # Success
        _LAST_LLM_CALL_TIME = time.time()
        budget_manager.add_tokens(500)
        
        content = response.content.replace('```json', '').replace('```', '').strip()
        data = json.loads(content)
        
        return {
            "hypotheses": data.get('hypotheses', []),
            "rationale": data.get('rationale', "LLM Analysis"),
            "agent_thoughts": [{
                "stage": "Reasoning", 
                "message": "✓ LLM Analysis Complete", 
                "data": {"rag": True}
            }]
        }

    except Exception as e:
        logger.error(f"LLM Error: {e}")
        return heuristic_fallback(metrics, z_score, current_sr, reason="LLM Error")