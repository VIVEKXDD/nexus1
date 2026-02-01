# Phase 2: Quick Start Guide

## 🚀 Run the System

### Terminal 1: Start the Dashboard

```bash
cd payment_ops_multiagent-main
streamlit run visualization/dashboard.py
```

Then open: http://localhost:8501

### What You'll See

1. **Top Metrics:** Global Success Rate, P95 Latency, Anomaly Score, Active Intervention
2. **Bank Heatmap:** Color-coded SR by bank
3. **Error Fingerprint:** Top 5 error codes by frequency
4. **Method Fatigue:** SR breakdown by payment method
5. **Latency Panel:** P50/P95/P99 percentiles
6. **Decision Scoreboard:** Primary action vs alternatives with trade-off scores
7. **Action Log:** Active interventions with circuit breaker status
8. **Learning History:** Last 10 actions graded A-F
9. **Chain-of-Thought:** All 5 reasoning stages expandable

---

## 🔍 Understanding the 5-Stage Reasoning Loop

### Stage 1️⃣: Observation (Blue)

```
Extract 8 signals from payment stream:
  ├─ Bank-level SR breakdown
  ├─ Payment method fatigue
  ├─ Latency percentiles (P50/P95/P99)
  ├─ Error code fingerprinting
  ├─ Retry storm detection (>20%)
  ├─ Volume spike detection (>1.5x)
  ├─ Z-score anomaly
  └─ Weighted risk score (0-1)
```

### Stage 2️⃣: Reasoning (Yellow)

```
LLM generates 2-4 hypotheses with evidence:
  ├─ Primary hypothesis + confidence %
  ├─ Secondary hypothesis + confidence %
  └─ Evidence for each hypothesis
```

### Stage 3️⃣: Decision (Red)

```
Evaluate 4 action alternatives:
  ├─ CIRCUIT_BREAKER (fail fast)
  ├─ REROUTE_TRAFFIC (use backup)
  ├─ RETRY_TUNING (retry more)
  └─ NOTIFY_OPS (manual intervention)

Score each by: SR gain - latency impact - cost - user friction

Select best action → AUTONOMOUS or RECOMMEND_ONLY mode
```

### Stage 4️⃣: Action (Green)

```
Execute with safety checks:
  ├─ Pre-execution validation
  ├─ Blast radius check (<10%)
  ├─ Circuit breaker armed (if applicable)
  └─ Reversibility verified
```

### Stage 5️⃣: Learning (Purple)

```
Score effectiveness A-F based on:
  ├─ SR improvement
  ├─ Latency acceptability
  ├─ No regression
  └─ Reasonable cost

Adjust confidence based on grade:
  ├─ Grade A: +0.15
  ├─ Grade B: +0.10
  ├─ Grade C: +0.00
  ├─ Grade D: -0.10
  └─ Grade F: -0.20
```

---

## 🎮 Interacting with the System

### Sidebar Controls

- **Chaos Active:** Select BANK_OUTAGE, RETRY_STORM, or NONE
- **Chaos Target:** Choose which bank to fail
- **Save State:** Snapshot current agent state
- **Load State:** Restore previous state
- **Auto-scroll:** Enable/disable log scrolling

### What to Watch For

#### ✅ Success Scenario

```
[Observation] SR dropped from 95% → 40%
[Reasoning] LLM identifies: "SBI gateway timeout"
[Decision] Selects: CIRCUIT_BREAKER
[Action] Executes with 30s auto-rollback armed
[Learning] Grades effectiveness: A (SR +15%)
```

#### ⚠️ Recovery Scenario

```
[Observation] SR remains low after 30s
[Decision] Auto-rollback triggered (circuit breaker timeout)
[Action] Reverts to original routing
[Observation] SR recovers to 90%+
[Learning] Decides different action needed for future
```

#### 🔄 Escalation Scenario

```
[Decision] Mode: RECOMMEND_ONLY (not AUTONOMOUS)
Reason: Blast radius 22% (exceeds 10% threshold)
Dashboard shows: "Awaiting Operator Approval"
→ In Phase 3, operator can click "Approve" button
```

---

## 📊 Dashboard Panels Explained

### Panel: Decision Trade-Off Scoreboard

Shows why the agent picked CIRCUIT_BREAKER over REROUTE_TRAFFIC:

```
CIRCUIT_BREAKER
├─ SR Improvement: +12%
├─ Latency Impact: 0ms
├─ Cost Impact: 0%
└─ Score: 0.59

vs REROUTE_TRAFFIC
├─ SR Improvement: +15%
├─ Latency Impact: +80ms  ← Problem!
├─ Cost Impact: +2%
└─ Score: 0.48
```

**Why CB won:** Trade-off formula penalizes latency impact more than potential SR gain.

### Panel: Learning History

Track how system adapts:

```
10:05:45 | CB     | +12% | 🟢 A | SUCCESS
10:03:20 | RETRY  | +2%  | 🟡 C | NEUTRAL
10:01:00 | REROUTE| -5%  | 🔴 D | FAILED
```

**Read as:** "Tried REROUTE 5 minutes ago, made things worse (F grade). Tried RETRY, neutral (C grade). Now trying CB and it's working great (A grade)."

### Panel: Retry Storm Indicator

```
Retry Activity: 28.5%
[████████████████████     ] Alert: >20%
```

**Means:** 28.5% of transactions are being retried, which indicates transient failures (not permanent).

---

## 🛡️ Safety Features Built-In

### Circuit Breaker Auto-Rollback

```
T=0s:   Action activated (CB armed)
T=15s:  SR starts improving ✓ (keep it)
T=25s:  SR still improving ✓ (keep it)
T=30s:  Still improving? → Disarm gracefully
        OR
        SR degrading? → Auto-rollback to original
```

### Blast Radius Protection

Before executing any action:

```
% Affected = (affected_banks / total_banks +
              affected_methods / total_methods) / 2

If % > 10%: Mode → RECOMMEND_ONLY (wait for approval)
If % ≤ 10%: Mode → AUTONOMOUS (execute immediately)
```

### LLM Budget Enforcement

```
Per-minute limit:  500 / 90,000 tokens
Per-day limit:     2,500 / 2,000,000 tokens

When limit reached:
├─ LLM calls blocked
├─ System falls back to heuristic hypotheses
└─ Dashboard shows: "LLM Budget Exhausted"
```

---

## 🔧 Customization

### Adjust Decision Thresholds

File: [agents/decision_module.py](agents/decision_module.py)

```python
# Change confidence threshold for AUTONOMOUS mode
AUTONOMOUS_CONFIDENCE_THRESHOLD = 0.70  # Default: 70%

# Change blast radius limit
MAX_SAFE_BLAST_RADIUS = 0.10  # Default: 10%

# Change trade-off weights
WEIGHTS = {
    'sr_improvement': 0.5,      # 50% weight to SR gain
    'latency_impact': 0.2,      # 20% weight to latency
    'cost_impact': 0.2,         # 20% weight to cost
    'user_friction': 0.1        # 10% weight to friction
}
```

### Adjust Learning Grades

File: [agents/memory_module.py](agents/memory_module.py)

```python
# Grade thresholds
GRADE_THRESHOLDS = {
    'A': 0.90,   # Excellent
    'B': 0.75,   # Good
    'C': 0.60,   # Neutral
    'D': 0.45,   # Poor
    'F': 0.00    # Failure
}

# Confidence adjustments
CONFIDENCE_ADJUSTMENTS = {
    'A': +0.15,
    'B': +0.10,
    'C': +0.00,
    'D': -0.10,
    'F': -0.20
}
```

### Adjust Circuit Breaker Timeout

File: [config.py](config.py)

```python
AUTO_ROLLBACK_TIMEOUT = 30  # seconds (default)
```

---

## 📈 Sample Scenarios

### Scenario 1: Single Bank Failure

```
SBI suddenly returns 0% success rate
→ Observation: "SBI degraded: 0% SR"
→ Reasoning: "SBI gateway timeout likely"
→ Decision: "CIRCUIT_BREAKER (safe blast radius 20%)"
→ Action: "Route SBI traffic to backup for 30s"
→ Learning: "Worked! SR recovered +15%"
```

### Scenario 2: Cascading Failure

```
Multiple banks failing, retries increasing
→ Observation: "Retry storm 40% (>20% threshold)"
→ Reasoning: "Network congestion between processor and banks"
→ Decision: "REROUTE_TRAFFIC (add 80ms latency)"
→ Action: "Activate backup network link"
→ Learning: "Trade-off: +5% SR but +100ms latency overall"
```

### Scenario 3: Soft Degradation

```
Success rate declining gradually from 98% → 85%
→ Observation: "SR trending down, no spike yet"
→ Reasoning: "Possible resource exhaustion"
→ Decision: "RETRY_TUNING (low-risk test)"
→ Action: "Increase retry budget by 20%"
→ Learning: "Helped +3%, confidence in retry tuning increases"
```

---

## 🚨 Debugging

### LLM Failure?

Check logs:

```python
# In dashboard, look for:
INFO:utils.llm_safety:LLM Call attempt 1/3  # If you see 2/3 or 3/3, retries happening
INFO:utils.llm_safety:LLM Budget Exhausted   # Hit daily limit
INFO:agents.reasoning_llm:Fallback mode      # Using heuristic instead
```

### Decision Unexpected?

Check decision panel:

```
Primary: NOTIFY_OPS (seems wrong?)
Reason: "Blast radius 35% (exceeds 10% limit)"
→ Action is too risky, waiting for human approval
```

### Action Not Executing?

Check action log:

```
Status: BLOCKED
Reason: "Action reversibility verification failed"
→ Can't guarantee rollback, system rejected for safety
```

---

## 📚 Architecture Summary

```
Transaction Stream
    ↓
[Observation Module] → Extract 8 signals
    ↓
[LLM Reasoning] → Generate hypotheses with evidence
    ↓
[Decision Module] → Evaluate 4 alternatives with trade-off scoring
    ↓
[Action Module] → Execute with safety checks & circuit breaker
    ↓
[Learning Module] → Grade effectiveness & adjust confidence
    ↓
[Feedback Loop] → Store in persistent memory
    ↓
[Dashboard] → Visualize all 5 stages for operators
    ↓
State Snapshot (for crash recovery)
```

---

## 🎯 Key Metrics to Monitor

| Metric       | Good   | Warning   | Critical |
| ------------ | ------ | --------- | -------- |
| Global SR    | >95%   | 85-95%    | <85%     |
| P95 Latency  | <300ms | 300-500ms | >500ms   |
| Z-Score      | <2.0   | 2.0-3.0   | >3.0     |
| Retry %      | <10%   | 10-20%    | >20%     |
| Action Grade | A/B    | C         | D/F      |

When you see ⚠️ **Warning** level: System will evaluate actions automatically.
When you see 🔴 **Critical** level: System will take AUTONOMOUS action or escalate.

---

## 💡 Tips for Operations

1. **Watch Chain-of-Thought:** Expand each stage to understand _why_ agent chose an action
2. **Monitor Learning History:** Look for patterns (e.g., "RETRY_TUNING always gets F grades" = recalibrate)
3. **Verify Blast Radius:** Before approving, check % of customers affected
4. **Check Circuit Breaker Status:** Green = armed and ready, Red = triggered/rolled back
5. **Review Error Fingerprint:** Which errors are most common? (Usually guides next fix)

---

## 🔗 Related Documentation

- [PHASE2_IMPLEMENTATION_COMPLETE.md](PHASE2_IMPLEMENTATION_COMPLETE.md) - Full technical details
- [PHASE1_SUMMARY.md](PHASE1_SUMMARY.md) - Foundation (LLM safety, state persistence)
- [README.md](README.md) - Project overview
- [agents/observation_module.py](agents/observation_module.py) - Signal extraction code
- [agents/decision_module.py](agents/decision_module.py) - Trade-off scoring code

---

**Ready to run!** Start the dashboard and watch the agent think in real-time. 🚀
