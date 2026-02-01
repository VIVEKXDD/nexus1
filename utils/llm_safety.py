"""
LLM Safety Module
- Token budgeting and rate limiting
- Retry logic with exponential backoff
- Graceful fallback on LLM failure
- Cost tracking
"""

import os
import json
import time
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LLMBudgetManager:
    """Tracks token usage and enforces budgets."""
    
    def __init__(self, tokens_per_minute: int = 90000, tokens_per_day: int = 2000000):
        self.tokens_per_minute = tokens_per_minute
        self.tokens_per_day = tokens_per_day
        self.minute_window_start = time.time()
        self.day_window_start = datetime.now().date()
        self.tokens_used_minute = 0
        self.tokens_used_day = 0
        self.budget_file = ".llm_budget"
        self._load_budget()
    
    def _load_budget(self):
        """Load budget tracking from disk."""
        if os.path.exists(self.budget_file):
            try:
                with open(self.budget_file, 'r') as f:
                    data = json.load(f)
                    self.tokens_used_day = data.get('tokens_used_day', 0)
                    saved_date = data.get('date')
                    if saved_date != str(datetime.now().date()):
                        self.tokens_used_day = 0  # Reset on new day
            except Exception as e:
                logger.warning(f"Could not load budget file: {e}")
    
    def _save_budget(self):
        """Save budget tracking to disk."""
        try:
            with open(self.budget_file, 'w') as f:
                json.dump({
                    'tokens_used_day': self.tokens_used_day,
                    'date': str(datetime.now().date())
                }, f)
        except Exception as e:
            logger.warning(f"Could not save budget file: {e}")
    
    def check_minute_limit(self, estimated_tokens: int = 500) -> bool:
        """Check if we can make a call within minute limit."""
        now = time.time()
        if now - self.minute_window_start > 60:
            self.tokens_used_minute = 0
            self.minute_window_start = now
        
        return (self.tokens_used_minute + estimated_tokens) <= self.tokens_per_minute
    
    def check_day_limit(self, estimated_tokens: int = 500) -> bool:
        """Check if we can make a call within daily limit."""
        return (self.tokens_used_day + estimated_tokens) <= self.tokens_per_day
    
    def add_tokens(self, tokens_used: int):
        """Record token usage."""
        self.tokens_used_minute += tokens_used
        self.tokens_used_day += tokens_used
        self._save_budget()
        logger.info(f"LLM Tokens: +{tokens_used} | Minute: {self.tokens_used_minute}/{self.tokens_per_minute} | Day: {self.tokens_used_day}/{self.tokens_per_day}")
    
    def get_status(self) -> Dict[str, Any]:
        """Return current budget status."""
        return {
            'tokens_used_minute': self.tokens_used_minute,
            'tokens_per_minute': self.tokens_per_minute,
            'tokens_used_day': self.tokens_used_day,
            'tokens_per_day': self.tokens_per_day,
            'minute_percent': (self.tokens_used_minute / self.tokens_per_minute) * 100,
            'day_percent': (self.tokens_used_day / self.tokens_per_day) * 100,
        }


def retry_with_backoff(
    func, 
    max_retries: int = 3, 
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    max_delay: float = 30.0
):
    """
    Retry a function with exponential backoff.
    
    Args:
        func: Callable to retry
        max_retries: Maximum number of retries
        initial_delay: Starting delay in seconds
        backoff_factor: Multiplier for each retry
        max_delay: Maximum delay between retries
    
    Returns:
        Result of func() or None if all retries fail
    """
    delay = initial_delay
    last_error = None
    
    for attempt in range(max_retries + 1):
        try:
            logger.info(f"LLM Call attempt {attempt + 1}/{max_retries + 1}")
            result = func()
            logger.info(f"LLM Call succeeded on attempt {attempt + 1}")
            return result
        except Exception as e:
            last_error = e
            logger.warning(f"LLM Call attempt {attempt + 1} failed: {str(e)[:100]}")
            
            if attempt < max_retries:
                logger.info(f"Retrying in {delay:.1f} seconds...")
                time.sleep(delay)
                delay = min(delay * backoff_factor, max_delay)
            else:
                logger.error(f"LLM Call failed after {max_retries + 1} attempts")
    
    return None


def llm_fallback(
    primary_response: Optional[Dict],
    fallback_heuristic_func: callable,
    error_msg: str = ""
) -> Dict:
    """
    Safe fallback from LLM to heuristics.
    
    Args:
        primary_response: Response from LLM (None if failed)
        fallback_heuristic_func: Function to generate fallback response
        error_msg: Error message context
    
    Returns:
        Either LLM response or heuristic fallback
    """
    if primary_response is not None:
        return primary_response
    
    logger.warning(f"LLM failed ({error_msg}). Using heuristic fallback.")
    fallback_result = fallback_heuristic_func()
    fallback_result['fallback_mode'] = True
    fallback_result['fallback_reason'] = error_msg
    return fallback_result
