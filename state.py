# state.py
from typing import Annotated, List, Dict, Union, TypedDict, Any
import operator

class PaymentState(TypedDict):
    # The raw stream of transactions
    current_transactions: List[Dict]
    
    # Aggregated metrics 
    metrics: Dict[str, float]
    
    # Active hypotheses 
    hypotheses: List[Dict[str, Union[str, float]]]
    
    # The chosen action 
    decision: Dict[str, Any]
    
    # History of actions 
    action_history: Annotated[List[Dict], operator.add]
    
    # Agent thoughts (Fixed the previous crash here)
    agent_thoughts: Annotated[List[Dict[str, str]], operator.add]
    
    # Learning metrics
    learning_metrics: Dict[str, Any]
    
    # Safety score
    risk_score: float

    # --- NEW: Dynamic Brain (Learning) ---
    # The agent's current "personality" and priorities
    policy_weights: Dict[str, float] 
    
    # --- NEW: Simulation Control (Closed-Loop) ---
    # The agent's hands - this dictates how the simulator behaves next cycle
    active_interventions: Dict[str, Any]