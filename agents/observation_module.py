from state import PaymentState
from utils.math_helpers import calculate_success_rate, calculate_z_score
import pandas as pd
import numpy as np
import logging
from sklearn.ensemble import IsolationForest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Mock historical data for training the ML model on startup ---
# In a real system, this would load from a database or CSV to establish "Normal" behavior
MOCK_HISTORY = pd.DataFrame({
    'latency_ms': np.random.normal(300, 50, 100),
    'status': np.random.choice(['SUCCESS', 'FAILURE'], 100, p=[0.9, 0.1])
})

# --- GLOBAL CACHE (Singleton Pattern) ---
# Prevents retraining the model on every single transaction batch
_MODEL_CACHE = {
    "clf": None,
    "is_fitted": False
}

def get_or_train_model():
    """Returns a singleton instance of the trained model to ensure efficiency."""
    if _MODEL_CACHE["is_fitted"]:
        return _MODEL_CACHE["clf"]
    
    # Train once on startup
    try:
        history_features = MOCK_HISTORY[['latency_ms']].copy()
        history_features['success'] = (MOCK_HISTORY['status'] == 'SUCCESS').astype(int)
        
        # Contamination=0.1 assumes ~10% of historical data might be anomalous
        clf = IsolationForest(contamination=0.1, random_state=42)
        clf.fit(history_features)
        
        _MODEL_CACHE["clf"] = clf
        _MODEL_CACHE["is_fitted"] = True
        logger.info("✅ [ML] IsolationForest trained on historical baseline.")
        return clf
    except Exception as e:
        logger.error(f"❌ [ML] Failed to train model: {e}")
        return None

def observation_node(state: PaymentState):
    """
    Node: Observation (Enhanced with ML)
    Task: Convert raw events into comprehensive metric snapshots.
    Outputs: Global SR, bank-level SR, latency, error fingerprints, retry storms, method fatigue.
    
    UPGRADE: Includes Proactive Forecasting AND Efficient Isolation Forest Anomaly Detection.
    """
    txns = state['current_transactions']
    if not txns:
        return {
            "metrics": {}, 
            "risk_score": 0.0, 
            "agent_thoughts": [{"stage": "Observation", "message": "No transactions", "data": {}}]
        }

    df = pd.DataFrame(txns)
    
    # 1. GLOBAL METRICS
    current_sr = calculate_success_rate(txns)
    
    # 2. BANK-LEVEL SUCCESS RATE BREAKDOWN
    bank_grouping = {}
    if not df.empty and 'issuer_bank' in df.columns:
        bank_grouping = df.groupby('issuer_bank').apply(
            lambda x: calculate_success_rate(x.to_dict('records')),
            include_groups=False 
        ).to_dict()
    
    # 3. PAYMENT METHOD FATIGUE
    method_fatigue = {}
    if not df.empty and 'payment_method' in df.columns:
        method_fatigue = df.groupby('payment_method').apply(
            lambda x: calculate_success_rate(x.to_dict('records')),
            include_groups=False
        ).to_dict()
    
    # 4. LATENCY PERCENTILES (P50, P95, P99)
    latency_percentiles = {}
    if not df.empty and 'latency_ms' in df.columns:
        latencies = pd.to_numeric(df['latency_ms'], errors='coerce').dropna()
        if len(latencies) > 0:
            latency_percentiles = {
                "p50": float(latencies.quantile(0.50)),
                "p95": float(latencies.quantile(0.95)),
                "p99": float(latencies.quantile(0.99)),
                "mean": float(latencies.mean()),
                "max": float(latencies.max())
            }
    
    # 5. ERROR CODE FINGERPRINTING (Top errors)
    error_fingerprint = {}
    if not df.empty and 'error_code' in df.columns:
        errors = df[df['status'] == 'FAILURE']['error_code']
        error_counts = errors.value_counts().to_dict()
        error_fingerprint = {
            error: count for error, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        }
    
    # 6. RETRY STORM DETECTION (transactions with retry_count > 2)
    retry_storm_indicator = 0
    high_retry_count = 0
    if not df.empty and 'retry_count' in df.columns:
        high_retries = df[df['retry_count'] > 2]
        high_retry_count = len(high_retries)
        retry_storm_indicator = (high_retry_count / len(df)) * 100 if len(df) > 0 else 0
    
    # 7. TRANSACTION VOLUME SPIKE DETECTION (vs baseline)
    volume_spike = 1.0  # Spike factor (1.0 = no spike, 2.0 = 2x baseline)
    baseline_volume = 50  # From test_agent.py batch size
    volume_spike = len(df) / baseline_volume if baseline_volume > 0 else 1.0
    
    # 8. STATISTICAL ANOMALY DETECTION (Z-Score)
    historical_mean_sr = 95.0 
    historical_std_sr = 2.0
    sr_z_score = abs(calculate_z_score(current_sr, historical_mean_sr, historical_std_sr))

    # --- NEW: 9. ML-BASED ANOMALY DETECTION (Isolation Forest) ---
    # Feature Engineering: Latency + Success (0/1)
    ml_anomaly_score = 0.0
    if not df.empty and 'latency_ms' in df.columns:
        try:
            # Prepare features for current batch
            features = df[['latency_ms']].copy()
            features['success'] = (df['status'] == 'SUCCESS').astype(int)
            
            # GET CACHED MODEL (Performance Optimization)
            clf = get_or_train_model()
            
            if clf:
                # Predict on current batch (-1 is anomaly, 1 is normal)
                df['anomaly'] = clf.predict(features) 
                anomaly_count = len(df[df['anomaly'] == -1])
                ml_anomaly_score = anomaly_count / len(df) # % of anomalous txns in this batch
        except Exception as e:
            logger.warning(f"ML Anomaly Detection failed: {e}")

    # 10. PROACTIVE FORECASTING (Trend Analysis)
    forecast_signal = "STABLE"
    predicted_sr = current_sr
    trend_delta = 0.0
    
    if len(df) > 10:
        # Split data into two halves to check trend
        mid = len(df) // 2
        first_half = df.iloc[:mid]
        second_half = df.iloc[mid:]
        
        # Calculate SR for both halves
        sr_1 = calculate_success_rate(first_half.to_dict('records'))
        sr_2 = calculate_success_rate(second_half.to_dict('records'))
        
        trend_delta = sr_2 - sr_1
        
        if trend_delta < -3.0: # Dropping fast
            forecast_signal = "RAPID_DECAY"
            predicted_sr = max(0, current_sr + trend_delta) # Simple linear projection
        elif trend_delta > 3.0: # Improving fast
            forecast_signal = "IMPROVING"
            predicted_sr = min(100, current_sr + trend_delta)
    
    # 11. COMPUTE RISK SCORE (weighted combination)
    risk_score = 0.0
    if sr_z_score > 2.5:
        risk_score += 0.3
    if retry_storm_indicator > 20:  # >20% high-retry transactions
        risk_score += 0.3
    if current_sr < 90:
        risk_score += 0.2
    if latency_percentiles.get('p95', 0) > 500:  # P95 latency > 500ms
        risk_score += 0.1
    if volume_spike > 1.5:  # Volume spike > 50%
        risk_score += 0.1
    if forecast_signal == "RAPID_DECAY": # Add risk if we are trending down
        risk_score += 0.2
    # NEW: ML Risk Factor
    if ml_anomaly_score > 0.15: # If >15% of batch is anomalous according to ML
        risk_score += 0.25
    
    # Normalize to 0-1
    risk_score = min(risk_score, 1.0)
    
    # Build metrics dict
    metrics = {
        "global_success_rate": current_sr,
        "bank_specific_sr": bank_grouping,
        "method_fatigue": method_fatigue,
        "latency_percentiles": latency_percentiles,
        "error_fingerprint": error_fingerprint,
        "retry_storm_percent": retry_storm_indicator,
        "high_retry_txn_count": high_retry_count,
        "volume_spike_factor": volume_spike,
        "sr_z_score": sr_z_score,
        "ml_anomaly_score": ml_anomaly_score, # NEW
        "total_volume": len(df),
        "risk_score_observation": risk_score,
        # Forecast Metrics
        "forecast_signal": forecast_signal,
        "predicted_sr_next_tick": predicted_sr,
        "trend_delta": trend_delta
    }
    
    # Build observation summary for thought log
    observation_summary = []
    
    if current_sr < 90:
        observation_summary.append(f"Critical: Global SR {current_sr:.1f}%")
    
    if forecast_signal != "STABLE":
        observation_summary.append(f"Trend: {forecast_signal} ({trend_delta:+.1f}%)")

    if retry_storm_indicator > 20:
        observation_summary.append(f"Retry storm: {retry_storm_indicator:.1f}% high-retry txns")
    
    if ml_anomaly_score > 0.15: # NEW
        observation_summary.append(f"ML Anomaly Alert: {ml_anomaly_score:.0%} anomalous txns")

    if len(bank_grouping) > 0:
        worst_bank = min(bank_grouping, key=bank_grouping.get)
        worst_sr = bank_grouping[worst_bank]
        if worst_sr < current_sr - 5:
            observation_summary.append(f"{worst_bank} degraded: {worst_sr:.1f}% SR")
    
    if len(error_fingerprint) > 0:
        top_error = list(error_fingerprint.keys())[0]
        top_count = error_fingerprint[top_error]
        observation_summary.append(f"Top error: {top_error} ({top_count}x)")
    
    if latency_percentiles.get('p95', 0) > 500:
        p95 = latency_percentiles['p95']
        observation_summary.append(f"Latency spike: P95={p95:.0f}ms")
    
    message = " | ".join(observation_summary) if observation_summary else f"System OK: SR={current_sr:.1f}%"
    
    # Extract failed transactions for detailed analysis
    failed_txns = [t for t in txns if t.get('status') == 'FAILURE']
    failed_details = []
    for i, txn in enumerate(failed_txns[:5]):  # Show top 5 failures
        bank = txn.get('issuer_bank', 'UNKNOWN')
        error = txn.get('error_code', 'UNKNOWN')
        latency = txn.get('latency_ms', 0)
        failed_details.append(f"Txn {i+1}: {bank} - {error} ({latency}ms)")
    
    # Log thought process for dashboard
    thought_log = {
        "stage": "Observation",
        "message": message,
        "data": {
            "global_sr": f"{current_sr:.1f}%",
            "z_score": f"{sr_z_score:.2f}",
            "risk": f"{risk_score:.2f}",
            "ml_anomaly_rate": f"{ml_anomaly_score:.0%}", # NEW
            "forecast": f"{forecast_signal} (Pred: {predicted_sr:.1f}%)",
            "banks": bank_grouping,
            "methods": method_fatigue,
            "retry_storm": f"{retry_storm_indicator:.1f}%",
            "errors": error_fingerprint,
            "latency_p95": f"{latency_percentiles.get('p95', 0):.0f}ms",
            "failed_transactions": failed_details,
            "total_failed": len(failed_txns)
        }
    }
    
    logger.info(f"[Observation] {message}")
    if failed_txns:
        logger.info(f"[Observation] Failed transactions: {len(failed_txns)} - {'; '.join(failed_details[:3])}")
    
    return {
        "metrics": metrics,
        "risk_score": risk_score,
        "agent_thoughts": [thought_log]
    }