import os
import sys
from datetime import datetime
import time
import json  # Required for handling human feedback

import asyncio
import random
import logging

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Make project importable
load_dotenv()
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import build_payops_graph
from simulator.transaction_generator import generate_transaction
from utils.state_persistence import load_latest_state, initialize_state, save_state_snapshot

st.set_page_config(page_title="Nexus | Agentic PayOps", page_icon="🛡️", layout="wide")

# Initialize session state
if "history" not in st.session_state:
    st.session_state.history = []
if "cycle_count" not in st.session_state:
    st.session_state.cycle_count = 0
if "smooth_sr" not in st.session_state:
    st.session_state.smooth_sr = 98.5
if "persisted_state" not in st.session_state:
    loaded = load_latest_state()
    st.session_state.persisted_state = initialize_state(loaded)
    if loaded:
        st.success("✓ Loaded previous state from disk")
if "incident_log" not in st.session_state:
    st.session_state.incident_log = []
if "learning_history" not in st.session_state:
    st.session_state.learning_history = []
if "decision_log" not in st.session_state:
    st.session_state.decision_log = []
if "action_log" not in st.session_state:
    st.session_state.action_log = []
if "last_batch_time" not in st.session_state:
    st.session_state.last_batch_time = 0
if "manual_process" not in st.session_state:
    st.session_state.manual_process = False
if "last_raw_sr" not in st.session_state:
    st.session_state.last_raw_sr = 100.0
if "last_z_score" not in st.session_state:
    st.session_state.last_z_score = 0.0
if "last_action" not in st.session_state:
    st.session_state.last_action = "NONE"
if "last_p95_latency" not in st.session_state:
    st.session_state.last_p95_latency = 0.0

# Sidebar controls
with st.sidebar:
    st.title("Nexus Ops")
    
    # Mode Selection
    mode = st.radio("Dashboard Mode", ["Manual Simulation", "Live Monitor"], index=0)
    st.session_state.dashboard_mode = mode
    
    st.markdown("---")
    st.subheader("Chaos")
    if st.button("Inject Outage"):
        st.session_state.chaos_active = "BANK_OUTAGE"
        st.session_state.chaos_target = random.choice(["HDFC", "ICICI", "SBI", "AXIS"])
    if st.button("Clear Chaos"):
        st.session_state.chaos_active = False
    
    st.markdown("---")
    if mode == "Manual Simulation":
        st.subheader("Demo Mode")
        demo_mode = st.selectbox("Scenario", ["Live Random", "Demo: Bank Outage", "Demo: Retry Storm", "Demo: Explainability Flow"] , index=0)
        st.caption("Use Demo modes to illustrate system behaviors for judges.")
        st.session_state.demo_mode = demo_mode
    else:
        st.info("📡 Live Monitor Active\nWatching 'state_snapshots'...")


# Build the agent graph at module level
try:
    agent_app = build_payops_graph()
except Exception as e:
    st.error(f"Failed to build graph: {e}")
    agent_app = None

# Main dashboard UI
st.title("Agentic Payment Operations")
if st.session_state.dashboard_mode == "Live Monitor":
    st.markdown("**📡 Live Observation Mode** — Watching system state in real-time.")
else:
    st.markdown("**🕹️ Manual Simulation Mode** — Control the simulation step-by-step.")

# --- HUMAN INTERVENTION WIDGET ---
# Checks if the latest decision requires approval
latest_decision = st.session_state.persisted_state.get('decision', {})
latest_decision['mode'] = 'RECOMMEND_ONLY'
if latest_decision.get('mode') == 'RECOMMEND_ONLY':
    st.warning(f"👮 **HUMAN INTERVENTION REQUIRED**")
    st.markdown(f"**Agent Proposal:** `{latest_decision.get('action')}` targeting `{latest_decision.get('target')}`")
    st.caption(f"Rationale: {latest_decision.get('rationale')}")
    
    col_app, col_rej = st.columns([1, 4])
    with col_app:
        if st.button("✅ Approve", key="btn_approve", use_container_width=True):
            feedback = {
                "approved": True, 
                "action": latest_decision.get('action'),
                "timestamp": time.time()
            }
            with open("human_feedback.json", "w") as f:
                json.dump(feedback, f)
            st.success("Approval sent! Executing in next cycle...")
            time.sleep(1)
            st.rerun()
            
    with col_rej:
        if st.button("🚫 Reject", key="btn_reject"):
             feedback = {"approved": False, "timestamp": time.time()}
             with open("human_feedback.json", "w") as f:
                json.dump(feedback, f)
             st.error("Rejection sent.")
             time.sleep(1)
             st.rerun()

# Layout: metrics at top (always visible)
k1, k2, k3, k4 = st.columns(4)
with k1:
    metric1 = st.empty()
with k2:
    metric2 = st.empty()
with k3:
    metric3 = st.empty()
with k4:
    metric4 = st.empty()

# Update metrics display with stored values
metric1.metric('Global Success Rate', f"{st.session_state.smooth_sr:.1f}%")
metric2.metric('P95 Latency', f"{st.session_state.last_p95_latency:.0f}ms")
metric3.metric('Anomaly Z', f"{st.session_state.last_z_score:.2f}")
metric4.metric('Active Action', st.session_state.last_action)

# Chart
main_chart = st.empty()

# Bank performance and thoughts
c_btm1, c_btm2 = st.columns([2, 1])
with c_btm1:
    st.subheader("🏦 Bank Performance Matrix")
    heatmap_spot = st.empty()
with c_btm2:
    st.subheader("🧠 Agent Thoughts")
    log_spot = st.empty()

# Audit log and learning panels
st.markdown("---")
st.subheader("📋 Decision & Action Audit Log")
audit_log_spot = st.empty()

st.markdown("---")
st.subheader("📚 Learning History & Effectiveness")
learning_panel_spot = st.empty()

# Control panel (Only visible in Manual Mode)
if st.session_state.dashboard_mode == "Manual Simulation":
    st.markdown("---")
    st.subheader("⚙️ Automation Control")
    col_process, col_demo, col_clear = st.columns([2, 2, 1])

    with col_process:
        if st.button("▶️ Process Next Batch", use_container_width=True, key='btn_process'):
            st.session_state.manual_process = True

    with col_clear:
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.decision_log = []
            st.session_state.learning_history = []
            st.session_state.history = []
            st.session_state.cycle_count = 0
            st.session_state.smooth_sr = 98.5
            st.session_state.persisted_state = initialize_state(load_latest_state())
            st.session_state.last_batch_time = time.time()
            st.rerun()

# --- LIVE MONITOR LOOP ---
if st.session_state.dashboard_mode == "Live Monitor":
    # Load the latest state from disk
    loaded_state = load_latest_state()
    if loaded_state:
        st.session_state.persisted_state = loaded_state
        
        # Update metrics from loaded state
        metrics = loaded_state.get('metrics', {})
        decision = loaded_state.get('decision', {})
        
        st.session_state.smooth_sr = metrics.get('global_success_rate', 0.0)
        st.session_state.last_p95_latency = metrics.get('latency_percentiles', {}).get('p95', 0)
        st.session_state.last_z_score = metrics.get('sr_z_score', 0.0)
        st.session_state.last_action = decision.get('action', 'NONE')
        
        # Update charts
        timestamp = datetime.now().strftime('%H:%M:%S')
        st.session_state.history.append({'Time': timestamp, 'Success Rate': st.session_state.smooth_sr})
        if len(st.session_state.history) > 40:
            st.session_state.history.pop(0)

        # Refresh UI elements immediately
        metric1.metric('Global Success Rate', f"{st.session_state.smooth_sr:.1f}%")
        metric2.metric('P95 Latency', f"{st.session_state.last_p95_latency:.0f}ms")
        metric3.metric('Anomaly Z', f"{st.session_state.last_z_score:.2f}")
        metric4.metric('Active Action', st.session_state.last_action)
        
        # Render Graphs & Logs
        bank_data = metrics.get('bank_specific_sr', {})
        if bank_data:
            df_bank = pd.DataFrame(list(bank_data.items()), columns=['Bank', 'Success Rate'])
            df_bank['Success Rate'] = pd.to_numeric(df_bank['Success Rate'], errors='coerce').fillna(0.0)
            heatmap_spot.dataframe(df_bank, use_container_width=True)
        else:
            heatmap_spot.info('No bank data')

        # Thoughts
        with log_spot.container():
            thoughts = loaded_state.get('agent_thoughts', [])
            if not thoughts:
                st.info('Agent is thinking...')
            for t in thoughts[-3:]:
                if isinstance(t, dict):
                    st.subheader(t.get('stage', 'Thought'))
                    st.write(t.get('message', ''))
                    data = t.get('data', {})
                    if 'failed_transactions' in data and data['failed_transactions']:
                        with st.expander(f"📌 Failed Txns ({data.get('total_failed', 0)})"):
                            for failed in data['failed_transactions']:
                                st.text(failed)
                else:
                    st.write(str(t))

        # Chart
        df_hist = pd.DataFrame(st.session_state.history)
        if not df_hist.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df_hist['Time'], y=df_hist['Success Rate'], mode='lines', line=dict(color='#00ff41')))
            fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
            main_chart.plotly_chart(fig, use_container_width=True)
        
        # --- FIX: SYNC LEARNING HISTORY FROM STATE ---
        # We extract 'action_history' from the loaded state and update the session variable
        if 'action_history' in loaded_state and loaded_state['action_history']:
            # Replace local history with the definitive history from the backend
            # Filter for entries that have 'grade' or 'effectiveness_score' to ensure they are learning entries
            raw_history = loaded_state['action_history']
            learning_only = [entry for entry in raw_history if 'grade' in entry or 'effectiveness_score' in entry]
            
            if learning_only:
                st.session_state.learning_history = learning_only

    time.sleep(2)  # Poll every 2 seconds
    st.rerun()


# --- MANUAL PROCESSING LOGIC ---
if st.session_state.get('manual_process', False) and agent_app and st.session_state.dashboard_mode == "Manual Simulation":
    st.session_state.cycle_count += 1
    
    # Generate batch based on scenario
    batch = []
    demo = st.session_state.demo_mode
    if demo == 'Live Random':
        # Create async context to generate transactions
        async def gen_random_batch():
            b = []
            for _ in range(20):
                txn = await generate_transaction()
                txn.setdefault('status', 'SUCCESS')
                txn.setdefault('latency_ms', random.randint(150, 400))
                if st.session_state.get('chaos_active') == 'BANK_OUTAGE' and txn.get('issuer_bank') == st.session_state.get('chaos_target'):
                    txn['status'] = 'FAILURE'
                    txn['error_code'] = 'BANK_TIMEOUT'
                    txn['latency_ms'] += random.randint(2000, 4000)
                b.append(txn)
            return b
        batch = asyncio.run(gen_random_batch())
    else:
        # Deterministic demo scenarios
        banks = ["HDFC", "ICICI", "SBI", "AXIS"]
        for i in range(20):
            issuer = banks[i % len(banks)]
            txn = {
                "txn_id": f"demo-{i}",
                "merchant_id": f"m_{i:03d}",
                "amount": 499,
                "currency": "INR",
                "retry_count": 0,
                "customer_id": f"demo_cust_{i}",
                "bin": "424242",
                "is_international": False,
                "terminal_id": "APP_SDK",
                "payment_method": "UPI",
                "issuer_bank": issuer,
                "network": "VISA",
                "phase": "AUTH",
                "timestamp": datetime.now().timestamp(),
                "latency_ms": 200
            }
            if demo == 'Demo: Bank Outage' and issuer == 'HDFC':
                txn['status'] = 'FAILURE'
                txn['error_code'] = 'BANK_TIMEOUT'
                txn['latency_ms'] = 2500
            elif demo == 'Demo: Retry Storm' and i % 5 == 0:
                txn['status'] = 'FAILURE'
                txn['retry_count'] = 3
                txn['error_code'] = 'RETRY_LIMIT'
                txn['latency_ms'] = 800
            elif demo == 'Demo: Explainability Flow' and i < 3:
                txn['status'] = 'FAILURE'
                txn['error_code'] = 'BANK_TIMEOUT'
                txn['latency_ms'] = 2200
            else:
                txn['status'] = 'SUCCESS'
            batch.append(txn)
    
    # Update last batch time
    st.session_state.last_batch_time = time.time()
    
    # Show progress indicator
    progress_placeholder = st.empty()
    progress_placeholder.info(f"🔄 Processing batch #{st.session_state.cycle_count}...")
    
    # Display transactions in real-time
    st.markdown("---")
    st.subheader(f"📊 Batch #{st.session_state.cycle_count} Transactions ({len(batch)} txns)")
    
    # Prepare transaction data for display
    txn_display_data = []
    for i, txn in enumerate(batch, 1):
        status_icon = "✅" if txn.get('status') == 'SUCCESS' else "❌"
        txn_display_data.append({
            "ID": f"{i:02d}",
            "Status": status_icon,
            "Bank": txn.get('issuer_bank', 'N/A'),
            "Amount": f"₹{txn.get('amount', 0)}",
            "Method": txn.get('payment_method', 'UPI'),
            "Latency": f"{txn.get('latency_ms', 0)}ms",
            "Error": txn.get('error_code', '—'),
            "Retries": txn.get('retry_count', 0)
        })
    
    df_txns = pd.DataFrame(txn_display_data)
    st.dataframe(df_txns, use_container_width=True, hide_index=True)
    
    # Run agent
    try:
        state_input = st.session_state.persisted_state.copy()
        state_input['current_transactions'] = batch
        output = asyncio.run(agent_app.ainvoke(state_input))
        st.session_state.persisted_state = output
        if st.session_state.cycle_count % 5 == 0:
            save_state_snapshot(output, st.session_state.cycle_count)
    except Exception as e:
        logger.exception('Agent invocation failed')
        st.error(f"⚠️ Agent error: {e}")
        output = {}
    
    # Log decision, reasoning, action
    decision = output.get('decision', {})
    action_history = output.get('action_history', [])
    reasoning = output.get('hypotheses', [])
    
    # Calculate batch statistics
    successful = sum(1 for t in batch if t.get('status') == 'SUCCESS')
    failed = len(batch) - successful
    batch_sr = (successful / len(batch)) * 100 if len(batch) > 0 else 0
    avg_latency = sum(t.get('latency_ms', 0) for t in batch) / len(batch) if len(batch) > 0 else 0
    
    # Display batch summary
    col_success, col_failed, col_sr, col_latency = st.columns(4)
    with col_success:
        st.metric("✅ Successful", successful)
    with col_failed:
        st.metric("❌ Failed", failed)
    with col_sr:
        st.metric("Success Rate", f"{batch_sr:.1f}%")
    with col_latency:
        st.metric("Avg Latency", f"{avg_latency:.0f}ms")
    
    log_entry = {
        "timestamp": datetime.now().strftime('%H:%M:%S'),
        "cycle": st.session_state.cycle_count,
        "transaction_count": len(batch),
        "decision_action": decision.get('action', 'NONE'),
        "decision_confidence": f"{decision.get('confidence', 0.0):.0%}",
        "decision_mode": decision.get('mode', 'STANDBY'),
        "reasoning_primary": reasoning[0].get('cause', 'N/A') if reasoning else 'N/A',
        "action_status": action_history[0].get('status', 'NONE') if action_history else 'NONE',
        "action_details": action_history[0].get('action', 'NONE') if action_history else 'NONE'
    }
    st.session_state.decision_log.append(log_entry)
    if len(st.session_state.decision_log) > 50:
        st.session_state.decision_log = st.session_state.decision_log[-50:]
    
    # Capture learning metrics (MANUAL MODE FIX)
    learning_added = False
    
    # 1. Try explicit learning_metrics key
    if 'learning_metrics' in output and isinstance(output['learning_metrics'], dict):
        learning_entry = output['learning_metrics'].copy()
        learning_entry['timestamp'] = datetime.now().strftime('%H:%M:%S')
        learning_entry['cycle'] = st.session_state.cycle_count
        learning_entry['action'] = learning_entry.get('action', decision.get('action', 'BASELINE'))
        st.session_state.learning_history.append(learning_entry)
        learning_added = True
    
    # 2. If not found, check action_history for graded items
    if not learning_added and action_history:
        for entry in action_history:
            if 'grade' in entry or 'effectiveness_score' in entry:
                # Ensure it has timestamps
                entry['timestamp'] = datetime.now().strftime('%H:%M:%S')
                entry['cycle'] = st.session_state.cycle_count
                st.session_state.learning_history.append(entry)
                learning_added = True

    if learning_added and len(st.session_state.learning_history) > 20:
        st.session_state.learning_history = st.session_state.learning_history[-20:]
    
    # Update metrics
    metrics = output.get('metrics', {})
    raw_sr = float(metrics.get('global_success_rate', 100.0))
    z_score = float(metrics.get('sr_z_score', 0.0))
    alpha = 0.3
    st.session_state.smooth_sr = (alpha * raw_sr) + ((1 - alpha) * st.session_state.smooth_sr)
    st.session_state.last_p95_latency = metrics.get('latency_percentiles', {}).get('p95', 0)
    st.session_state.last_z_score = z_score
    st.session_state.last_action = decision.get('action', 'NONE')
    st.session_state.last_raw_sr = raw_sr
    
    # Refresh metrics display
    metric1.metric('Global Success Rate', f"{st.session_state.smooth_sr:.1f}%")
    metric2.metric('P95 Latency', f"{st.session_state.last_p95_latency:.0f}ms")
    metric3.metric('Anomaly Z', f"{st.session_state.last_z_score:.2f}")
    metric4.metric('Active Action', st.session_state.last_action)
    
    # Chart
    timestamp = datetime.now().strftime('%H:%M:%S')
    st.session_state.history.append({'Time': timestamp, 'Success Rate': st.session_state.smooth_sr})
    if len(st.session_state.history) > 40:
        st.session_state.history.pop(0)
    df_hist = pd.DataFrame(st.session_state.history)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df_hist['Time'], y=df_hist['Success Rate'], mode='lines', line=dict(color='#00ff41')))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))
    main_chart.plotly_chart(fig, use_container_width=True)
    
    # Heatmap
    bank_data = metrics.get('bank_specific_sr', {})
    if bank_data:
        df_bank = pd.DataFrame(list(bank_data.items()), columns=['Bank', 'Success Rate'])
        df_bank['Success Rate'] = pd.to_numeric(df_bank['Success Rate'], errors='coerce').fillna(0.0)
        heatmap_spot.dataframe(df_bank, use_container_width=True)
    else:
        heatmap_spot.info('No bank data')
    
    # Thoughts
    with log_spot.container():
        thoughts = output.get('agent_thoughts', [])
        if not thoughts:
            st.info('Agent is listening...')
        for t in thoughts[-3:]:
            if isinstance(t, dict):
                st.subheader(t.get('stage', 'Thought'))
                st.write(t.get('message', ''))
                # Show transaction-level details if available
                data = t.get('data', {})
                if 'failed_transactions' in data and data['failed_transactions']:
                    with st.expander(f"📌 Failed Transactions ({data.get('total_failed', 0)})"):
                        for failed in data['failed_transactions']:
                            st.text(failed)
                if 'alternatives' in data and data['alternatives']:
                    with st.expander("🎯 Action Alternatives"):
                        st.text(f"Considered: {', '.join(data['alternatives'])}")
                        if 'explanation' in data:
                            st.caption(data['explanation'])
            else:
                st.write(str(t))
    
    # Reset manual process flag
    st.session_state.manual_process = False

# Display audit log
if st.session_state.decision_log:
    df_log = pd.DataFrame(st.session_state.decision_log[-20:])
    with audit_log_spot.container():
        st.dataframe(df_log.iloc[::-1], use_container_width=True, hide_index=True)
else:
    with audit_log_spot.container():
        if st.session_state.dashboard_mode == "Manual Simulation":
             st.info("ℹ️ Batches will appear here. Click '▶️ Process Next Batch' above to start.")
        else:
             st.info("ℹ️ Live logs are streaming...")

# Display learning panel
if st.session_state.learning_history and len(st.session_state.learning_history) > 0:
    df_learn = pd.DataFrame(st.session_state.learning_history[-15:])
    
    # Rename columns for display if needed
    if 'outcome' not in df_learn.columns and 'effectiveness_score' in df_learn.columns:
        df_learn['outcome'] = 'N/A'
    
    grade_colors = {'A': '🟢', 'B': '🟢', 'C': '🟡', 'D': '🔴', 'F': '🔴'}
    if 'grade' in df_learn.columns:
        df_learn['Grade'] = df_learn['grade'].apply(
            lambda x: f"{grade_colors.get(str(x), '❓')} {x}" if pd.notna(x) else '—'
        )
    
    # Select columns to display (in order of preference)
    display_cols = []
    possible_cols = ['timestamp', 'cycle', 'action', 'grade', 'Grade', 'effectiveness_score', 'outcome', 'confidence_adjustment', 'rollback_triggered']
    for col in possible_cols:
        if col in df_learn.columns:
            display_cols.append(col)
    
    with learning_panel_spot.container():
        if display_cols:
            # Remove duplicate grade columns if both exist
            if 'Grade' in display_cols and 'grade' in display_cols:
                display_cols.remove('grade')
            st.dataframe(
                df_learn[display_cols].iloc[::-1],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.write("**Learning History:**")
            st.dataframe(df_learn.iloc[::-1], use_container_width=True, hide_index=True)
else:
    with learning_panel_spot.container():
        st.info("ℹ️ Learning entries will appear after processing batches.")