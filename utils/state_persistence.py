"""
State Persistence Module
- Save agent state after each cycle
- Load state on restart
- Enable crash recovery
"""

import json
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

STATE_FILE = "state_snapshots/.latest_state.json"
STATE_HISTORY_DIR = "state_snapshots/"

def ensure_snapshot_dir():
    """Create state snapshot directory if it doesn't exist."""
    os.makedirs(STATE_HISTORY_DIR, exist_ok=True)


def serialize_state(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Serialize PaymentState for JSON storage.
    Converts non-serializable types to strings.
    """
    serialized = {}
    
    for key, value in state.items():
        if key == 'current_transactions':
            # Keep transactions as-is (list of dicts)
            serialized[key] = value
        elif key in ['metrics', 'decision', 'risk_score', 'hypotheses', 'rationale', 'agent_thoughts', 'action_history']:
            # These are already JSON-serializable or lists
            serialized[key] = value
        else:
            # Fallback: convert to string
            serialized[key] = str(value)
    
    return serialized


def save_state_snapshot(state: Dict[str, Any], cycle_num: int = None) -> str:
    """
    Save current state to disk.
    
    Args:
        state: The PaymentState to save
        cycle_num: Optional cycle number for history tracking
    
    Returns:
        Path to saved file
    """
    ensure_snapshot_dir()
    
    try:
        serialized_state = serialize_state(state)
        
        # Add metadata
        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'cycle': cycle_num,
            'state': serialized_state
        }
        
        # Save latest
        with open(STATE_FILE, 'w') as f:
            json.dump(snapshot, f, indent=2, default=str)
        
        # Save to history if cycle number provided
        if cycle_num is not None:
            history_file = os.path.join(STATE_HISTORY_DIR, f"state_cycle_{cycle_num:06d}.json")
            with open(history_file, 'w') as f:
                json.dump(snapshot, f, indent=2, default=str)
            logger.info(f"State saved: {history_file}")
        else:
            logger.info(f"State snapshot saved: {STATE_FILE}")
        
        return STATE_FILE
    except Exception as e:
        logger.error(f"Failed to save state: {e}")
        return None


def load_latest_state() -> Optional[Dict[str, Any]]:
    """
    Load the latest state snapshot.
    
    Returns:
        The saved PaymentState or None if not found
    """
    if not os.path.exists(STATE_FILE):
        logger.info("No saved state found. Starting fresh.")
        return None
    
    try:
        with open(STATE_FILE, 'r') as f:
            snapshot = json.load(f)
        
        state = snapshot.get('state', {})
        timestamp = snapshot.get('timestamp')
        cycle = snapshot.get('cycle')
        
        logger.info(f"Loaded state from {timestamp} (cycle {cycle})")
        return state
    except Exception as e:
        logger.error(f"Failed to load state: {e}")
        return None


def initialize_state(loaded_state: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Initialize PaymentState with optional loading from disk.
    
    Args:
        loaded_state: Previously loaded state (optional)
    
    Returns:
        Initialized PaymentState
    """
    if loaded_state is not None:
        return {
            "current_transactions": loaded_state.get("current_transactions", []),
            "metrics": loaded_state.get("metrics", {}),
            "hypotheses": loaded_state.get("hypotheses", []),
            "decision": loaded_state.get("decision", {}),
            "action_history": loaded_state.get("action_history", []),
            "agent_thoughts": loaded_state.get("agent_thoughts", []),
            "risk_score": loaded_state.get("risk_score", 0.0),
            "rationale": loaded_state.get("rationale", "Initializing..."),
        }
    else:
        return {
            "current_transactions": [],
            "metrics": {},
            "hypotheses": [],
            "decision": {},
            "action_history": [],
            "agent_thoughts": [],
            "risk_score": 0.0,
            "rationale": "Initializing Agent...",
        }


def list_state_snapshots(limit: int = 10) -> list:
    """
    List recent state snapshots.
    
    Args:
        limit: Maximum number of snapshots to return
    
    Returns:
        List of snapshot file paths (most recent first)
    """
    ensure_snapshot_dir()
    
    try:
        files = [f for f in os.listdir(STATE_HISTORY_DIR) if f.startswith("state_cycle_")]
        files.sort(reverse=True)
        return [os.path.join(STATE_HISTORY_DIR, f) for f in files[:limit]]
    except Exception as e:
        logger.error(f"Failed to list snapshots: {e}")
        return []


def cleanup_old_snapshots(keep_count: int = 50):
    """
    Remove old state snapshots, keeping only the most recent.
    
    Args:
        keep_count: Number of recent snapshots to keep
    """
    ensure_snapshot_dir()
    
    try:
        files = [f for f in os.listdir(STATE_HISTORY_DIR) if f.startswith("state_cycle_")]
        files.sort(reverse=True)
        
        to_delete = files[keep_count:]
        for f in to_delete:
            os.remove(os.path.join(STATE_HISTORY_DIR, f))
        
        if to_delete:
            logger.info(f"Cleaned up {len(to_delete)} old state snapshots")
    except Exception as e:
        logger.error(f"Failed to cleanup snapshots: {e}")
