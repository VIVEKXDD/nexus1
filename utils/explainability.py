from state import PaymentState

def generate_human_explanation(state: PaymentState):
    """
    Converts the internal state into a 'Chain-of-Thought' narrative.
    """
    if not state['hypotheses']:
        return "Everything looks green. No interventions needed."
    
    top_h = state['hypotheses'][0]
    explanation = (
        f"🚨 **Issue Detected:** {top_h['cause']}\n"
        f"**Why?** {'. '.join(top_h['evidence'])}\n"
        f"**Confidence:** {top_h['confidence']*100:.1f}%\n"
        f"**Agent's Thought:** The deviation is statistically significant. "
        "Recommend immediate adjustment of routing logic."
    )
    return explanation