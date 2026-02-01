from langgraph.graph import StateGraph, END
from state import PaymentState

# Import Nodes
from agents.observation_module import observation_node
from agents.reasoning_llm import reasoning_node_llm
from agents.decision_module import decision_node
from agents.action_module import action_node
from agents.memory_module import learning_node

# NEW: Import Triage Agent (Gap 2: Efficiency)
# Ensure you have created agents/triage_agent.py as per the previous steps
try:
    from agents.triage_agent import triage_node
except ImportError:
    # Fallback if file missing during migration
    logging.warning("Triage agent not found, using direct path.")
    triage_node = None

from utils.state_persistence import save_state_snapshot, load_latest_state, initialize_state, cleanup_old_snapshots
import logging
import asyncio
import os
import json
from simulator.transaction_generator import generate_transaction

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def build_payops_graph():
    # 1. Initialize the Graph with our Shared State
    workflow = StateGraph(PaymentState)

    # 2. Add the Agent Nodes
    workflow.add_node("observe", observation_node)
    
    # Check if we have the triage node (Architecture Upgrade)
    if triage_node:
        workflow.add_node("triage", triage_node)
    
    workflow.add_node("reason", reasoning_node_llm)
    workflow.add_node("decide", decision_node)
    workflow.add_node("act", action_node)
    workflow.add_node("learn", learning_node)

    # 3. Define the Workflow
    workflow.set_entry_point("observe")
    
    if triage_node:
        # Edge: Observe -> Triage
        workflow.add_edge("observe", "triage")
        
        # CONDITIONAL EDGE: Fast Path vs Slow Path
        def triage_router(state):
            # If Triage says NORMAL, skip LLM reasoning and go straight to Decision (Standby)
            if state.get("triage_status") == "NORMAL":
                return "decide"
            # If CRITICAL, go to Reasoning (LLM)
            return "reason"

        workflow.add_conditional_edges(
            "triage",
            triage_router,
            {"decide": "decide", "reason": "reason"}
        )
    else:
        # Fallback to old path
        workflow.add_edge("observe", "reason")

    workflow.add_edge("reason", "decide")
    workflow.add_edge("decide", "act")
    workflow.add_edge("act", "learn")
    workflow.add_edge("learn", END)

    return workflow.compile()

# --- Execution Loop ---

async def run_agentic_loop():
    app = build_payops_graph()
    
    # Attempt to load previous state, fallback to fresh initialization
    loaded_state = load_latest_state()
    initial_state = initialize_state(loaded_state)
    
    # Ensure new state fields exist (for backward compatibility)
    if "policy_weights" not in initial_state:
        initial_state["policy_weights"] = {
            "success_rate": 0.5, "latency": 0.2, "cost": 0.2, "user_friction": 0.1
        }
    if "active_interventions" not in initial_state:
        initial_state["active_interventions"] = {}
        
    logger.info("🚀 Starting Agentic PayOps Manager (Closed-Loop & Triage Enabled)...")
    
    cycle_num = 0
    
    while True:
        try:
            cycle_num += 1
            
            # --- NEW: HUMAN-IN-THE-LOOP FEEDBACK (Gap 5) ---
            # Check for feedback file from Dashboard
            if os.path.exists("human_feedback.json"):
                try:
                    with open("human_feedback.json", "r") as f:
                        feedback = json.load(f)
                    
                    if feedback.get("approved"):
                        logger.info(f"👮 HUMAN INTERVENTION: Approved {feedback['action']}")
                        # Inject this into the state so Decision/Action nodes see it
                        initial_state["force_approval"] = True
                        initial_state["force_action"] = feedback['action']
                    elif feedback.get("approved") is False:
                        logger.info("👮 HUMAN INTERVENTION: Action Rejected")
                        initial_state["force_approval"] = False
                    
                    # Cleanup
                    os.remove("human_feedback.json")
                except Exception as e:
                    logger.error(f"Error processing human feedback: {e}")

            # --- CLOSED-LOOP SIMULATION ---
            # 1. Get the interventions active from the PREVIOUS cycle
            current_interventions = initial_state.get("active_interventions", {})
            
            # 2. Generate transactions that reflect those interventions
            batch = [await generate_transaction(current_interventions) for _ in range(50)]
            
            # 3. Prepare state for this cycle
            current_state = initial_state.copy()
            current_state["current_transactions"] = batch
            
            # 4. Run the Agentic Loop
            final_output = await app.ainvoke(current_state)
            
            # 5. Save state after successful cycle
            save_state_snapshot(final_output, cycle_num)
            
            # 6. Update initial_state for next cycle
            # Persist learned weights and active interventions
            initial_state = final_output
            
            # Clear one-time force flags
            if "force_approval" in initial_state:
                del initial_state["force_approval"]
            
            # Display Agent Thought Process
            rationale = final_output.get('rationale', 'Unknown')
            active_actions = [k for k, v in final_output.get("active_interventions", {}).items() if v]
            status_tag = f"[Active: {', '.join(active_actions)}]" if active_actions else "[Normal]"
            triage_tag = f"[{final_output.get('triage_status', 'N/A')}]"
            
            logger.info(f"[Cycle {cycle_num}] {triage_tag} {status_tag} {rationale}")
            
            # Cleanup old snapshots periodically
            if cycle_num % 100 == 0:
                cleanup_old_snapshots(keep_count=50)
            
            await asyncio.sleep(5)
        
        except KeyboardInterrupt:
            logger.info("🛑 Agent loop interrupted by user")
            break
        except Exception as e:
            logger.error(f"⚠️ Cycle {cycle_num} error: {e}")
            save_state_snapshot(initial_state, cycle_num)
            await asyncio.sleep(2)

if __name__ == "__main__":
    asyncio.run(run_agentic_loop())