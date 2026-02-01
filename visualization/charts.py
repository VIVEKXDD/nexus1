import plotly.graph_objects as go

def plot_decision_tradeoff(success_gain, cost_increase):
    """
    Visualizes the Cost vs. Success Gain trade-off for the Decision Node.
    """
    fig = go.Figure(go.Bar(
        x=['Success Gain', 'Cost Increase'],
        y=[success_gain, -cost_increase],
        marker_color=['green', 'red']
    ))
    fig.update_layout(title_text='Intervention Trade-off Analysis')
    return fig