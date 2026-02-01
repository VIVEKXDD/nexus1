# Dashboard Panel Enhancements for Phase 2

This file documents the new dashboard panels to be added alongside the existing ones.

## New Panels to Add

### 1. Error Fingerprinting Table

```python
# Shows top error codes and their frequency
st.subheader("🚨 Error Fingerprint (Top 5)")
if 'error_fingerprint' in metrics and metrics['error_fingerprint']:
    df_errors = pd.DataFrame(list(metrics['error_fingerprint'].items()),
                             columns=['Error Code', 'Count'])
    st.dataframe(df_errors, use_container_width=True)
```

### 2. Payment Method Fatigue

```python
# Shows success rate by payment method
st.subheader("💳 Payment Method Performance")
if 'method_fatigue' in metrics and metrics['method_fatigue']:
    methods = metrics['method_fatigue']
    cols = st.columns(len(methods))
    for i, (method, sr) in enumerate(methods.items()):
        color = "🟢" if sr > 95 else "🟡" if sr > 85 else "🔴"
        cols[i].metric(method, f"{sr:.0f}%", delta=f"{sr-95:.0f}%")
```

### 3. Latency Percentiles

```python
# P50, P95, P99 latency tracking
st.subheader("⏱️ Latency Percentiles")
latencies = metrics.get('latency_percentiles', {})
if latencies:
    cols = st.columns(4)
    cols[0].metric("P50", f"{latencies.get('p50', 0):.0f}ms")
    cols[1].metric("P95", f"{latencies.get('p95', 0):.0f}ms",
                   delta="-50ms" if latencies.get('p95', 0) < 500 else "+100ms")
    cols[2].metric("P99", f"{latencies.get('p99', 0):.0f}ms")
    cols[3].metric("Mean", f"{latencies.get('mean', 0):.0f}ms")
```

### 4. Decision Scoreboard

```python
# Shows evaluated actions with scores
st.subheader("⚖️ Decision Trade-offs")
decision = output.get('decision', {})
if decision and 'alternatives' in decision:
    # Primary action
    st.write(f"**Primary:** {decision['action']} (Score: {decision.get('primary_score', 0):.2f})")
    st.write(f"Confidence: {decision.get('confidence', 0):.0%}")
    st.write(f"Mode: {decision.get('mode', 'UNKNOWN')}")

    # Alternative actions
    if decision['alternatives']:
        st.write("**Alternatives:**")
        for alt in decision['alternatives']:
            st.write(f"  - {alt['name']}: {alt['score']:.2f}")
```

### 5. Action Execution Log

```python
# Real-time action execution with circuit breaker status
st.subheader("🚀 Active Interventions")
if 'action_history' in output and output['action_history']:
    last_action = output['action_history'][-1]
    if last_action.get('status') == 'EXECUTED':
        col1, col2, col3 = st.columns(3)
        col1.metric("Action", last_action.get('action'))
        col2.metric("Target", last_action.get('target')[:20])
        col3.metric("Circuit Breaker",
                   f"Armed ({last_action.get('circuit_breaker', {}).get('timeout_seconds', 0)}s)")

        # Reversibility info
        rollback = last_action.get('rollback_payload', {})
        if rollback:
            st.info(f"✓ Reversible: Can rollback in <1s. Reversal plan: {', '.join(rollback.get('rollback_steps', [])[:2])}")
```

### 6. Learning Effectiveness History

```python
# Track effectiveness of past actions
st.subheader("📊 Learning History (Last 10)")
if 'learning_history' in st.session_state:
    history = st.session_state['learning_history'][-10:]
    df_learning = pd.DataFrame(history)

    # Display with color coding
    def color_grade(grade):
        colors = {'A': '🟢', 'B': '🟡', 'C': '🟠', 'D': '🔴', 'F': '⚫'}
        return colors.get(grade, '❓')

    df_learning['grade'] = df_learning['grade'].apply(color_grade)
    st.dataframe(df_learning[['action', 'grade', 'sr_delta', 'effectiveness_score']],
                 use_container_width=True)
```

### 7. Retry Storm Indicator

```python
# Visual indicator of retry storm activity
st.subheader("🌪️ Retry Activity")
metrics = output.get('metrics', {})
retry_pct = metrics.get('retry_storm_percent', 0)
if retry_pct > 0:
    st.progress(min(retry_pct / 100, 1.0))
    st.write(f"{retry_pct:.1f}% of transactions have >2 retries")
else:
    st.success("No retry storm detected")
```

### 8. Volume Spike Alert

```python
# Alert on transaction volume anomalies
spike_factor = metrics.get('volume_spike_factor', 1.0)
if spike_factor > 1.5:
    st.warning(f"🚨 Volume spike: {spike_factor:.1f}x baseline")
elif spike_factor < 0.5:
    st.info(f"📉 Low volume: {spike_factor:.1f}x baseline")
```

## Integration Points

These panels should be added to `visualization/dashboard.py` in the `run_dashboard()` function, placed strategically:

1. After bank heatmap → Error Fingerprint + Method Fatigue tables
2. After main SR chart → Latency percentiles
3. Before incident log → Decision Scoreboard + Action Execution Log
4. After incident log → Learning History panel

## Streamlit Components Used

- `st.columns()` - Side-by-side metrics
- `st.metric()` - KPI displays
- `st.dataframe()` - Tabular data
- `st.progress()` - Progress indicators
- `st.info()` / `st.success()` / `st.warning()` - Alerts
- `st.expander()` - Collapsible sections (for detailed trade-offs)
