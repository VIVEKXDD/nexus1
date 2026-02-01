# 🛡️ Agentic PayOps Manager: Real-Time Payment Intelligence

**Problem:** Payment operations teams usually react to failures *after* they happen.
**Solution:** An autonomous, multi-agent system built on LangGraph that **Observes** payment streams, **Reasons** about failure patterns, and **Acts** to protect revenue using safe, reversible interventions.

## 🚀 Key Features
- **Agentic Loop:** Continuous Observe → Reason → Decide → Act → Learn cycle.
- **Probabilistic Reasoning:** Moves beyond rules. Uses Bayesian-style evidence weighting and Z-Scores to handle uncertainty.
- **Guardrails & Safety:** Built-in Blast Radius calculations and automatic rollbacks to prevent "AI hallucination" in financial routing.
- **Human-in-the-Loop:** Toggle between fully autonomous mode and recommendation mode for high-risk decisions.

## 🧠 System Architecture
The system is orchestrated using **LangGraph**, where each agent is a stateful node:

1. **Observation Agent:** Ingests raw JSON logs and computes sliding-window statistics.
2. **Reasoning Agent:** Assigns confidence scores to root-cause hypotheses (e.g., Issuer Downtime vs. Network Latency).
3. **Decision Agent:** Evaluates business trade-offs (Success Rate gain vs. Rerouting Cost).
4. **Action Agent:** Executes interventions (Retry tuning/Rerouting) within safety boundaries.
5. **Learning Agent:** Performs post-intervention analysis to update future confidence scores.



## 🛠️ Tech Stack
- **Orchestration:** LangGraph (Stateful Multi-Agent Workflow)
- **Data Engine:** Pandas, NumPy (Windowed Analytics)
- **Simulation:** Asyncio (High-throughput Event Stream)
- **UI/UX:** Streamlit (Real-time Operator Dashboard)
- **Logic:** Python 3.11+

## 📊 The Math Behind the Magic
- **Anomaly Detection:** We use $Z = \frac{x - \mu}{\sigma}$ to detect statistically significant deviations in success rates.
- **Confidence Updates:** Hypotheses are weighted using a learning rate $\alpha$ to ensure the system adapts to new bank behaviors over time.

## ⚖️ Ethical & Operational Boundaries

To ensure the agent does not introduce new risks to the financial ecosystem, we have implemented a **Tiered Autonomy Model**:

1. **Blast Radius Control:** No autonomous action can impact more than 20% of global traffic. Anything beyond this requires an OTP or Manual Approval from Aryan.
2. **Cost-Sensitivity:** If a rerouting decision increases transaction costs by >5% (e.g., switching from a low-cost bank to a high-cost backup), the agent prioritizes "Recommendation Mode" over "Auto-Execution."
3. **Anti-Oscillation (Safety):** The agent tracks its own `action_history`. If it detects it is reverting its own decisions within a 5-minute window (flip-flopping), it self-disables and alerts the Ops team.
4. **Deterministic Rollbacks:** Every action is atomic. If the Success Rate (SR) does not improve by at least 5% within 60 seconds of an intervention, the agent triggers a mandatory `REVERT` to the last known stable configuration.

## 🏃 Quick Start
1. Clone the repo.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the dashboard: `streamlit run visualization/dashboard.py`