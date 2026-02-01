import logging
import json
from datetime import datetime

class AgentLogger:
    def __init__(self, name="PayOpsAgent"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        # Create console handler
        if not self.logger.handlers:
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            ch.setFormatter(formatter)
            self.logger.addHandler(ch)

    def log_event(self, stage, message, data=None):
        """
        Structured logging for the Agentic Loop.
        stage: 'Observe', 'Reason', 'Decide', 'Act', 'Learn'
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "stage": stage,
            "message": message,
            "data": data or {}
        }
        # In production, this would go to ELK/Datadog. 
        # For now, we print a clean string for the console/Streamlit.
        self.logger.info(f"[{stage.upper()}] {message}")
        return entry

# Singleton instance
payops_logger = AgentLogger()