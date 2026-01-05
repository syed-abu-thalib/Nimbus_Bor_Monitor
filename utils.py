"""
Utility functions for Nimbus Bot Monitor
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple
import logging
import os


def setup_logging(log_file: str = 'nimbus_monitor.log') -> logging.Logger:
    """
    Configure and return logger instance.
    
    Args:
        log_file: Path to log file
        
    Returns:
        Configured logger instance
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


def format_timestamp(timestamp_str: Optional[str]) -> Tuple[str, str]:
    """
    Format ISO timestamp into separate date and time strings.
    
    Args:
        timestamp_str: ISO format timestamp string (e.g., "2025-12-29T09:03:15.26Z")
        
    Returns:
        Tuple of (date_string, time_string) or ("Never", "Never") if invalid
    """
    if not timestamp_str:
        return ("Never", "Never")
    
    try:
        normalized = timestamp_str.replace('Z', '+00:00')
        dt_obj = datetime.fromisoformat(normalized)
        date_str = dt_obj.strftime('%Y-%m-%d')
        time_str_full = dt_obj.strftime('%H:%M:%S.%f')
        time_str = time_str_full[:-4]  # keep 2 decimal places for seconds
        return (date_str, time_str)
    except Exception:
        return (timestamp_str, "")


def format_timedelta(td: timedelta) -> str:
    """
    Format timedelta to show only time (HH:MM:SS), even if more than 24 hours.
    
    Args:
        td: timedelta object
        
    Returns:
        Formatted time string (e.g., "25:49:31" for 25 hours, 49 minutes, 31 seconds)
    """
    total_seconds = int(td.total_seconds())
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{hours}:{minutes:02d}:{seconds:02d}"

