from config import MAX_TRAFFIC_SHIFT_PERCENT

def check_blast_radius(action_details, total_volume):
    """
    Ensures an intervention doesn't affect too much traffic at once.
    """
    affected_volume = action_details.get('volume', 0)
    impact_percent = (affected_volume / total_volume) * 100
    
    if impact_percent > MAX_TRAFFIC_SHIFT_PERCENT:
        return False, f"Impact ({impact_percent}%) exceeds safety limit of {MAX_TRAFFIC_SHIFT_PERCENT}%"
    return True, "Safe"

def validate_action(decision, state):
    """
    Final check before execution.
    """
    if decision['mode'] == 'RECOMMEND':
        return False, "Requires Human Approval"
    
    # Logic to prevent 'Flip-Flopping' (reverting and applying same action repeatedly)
    recent_actions = [a for a in state['action_history'][-5:] if a['action'] == decision['action']]
    if len(recent_actions) > 2:
        return False, "Action suppressed: Potential oscillation detected."
        
    return True, "Valid"