"""
Configuration management for Nimbus Bot Monitor
"""

import os
from typing import Dict, List


def load_env_file(filepath: str = '.env') -> None:
    """
    Load environment variables from .env file.
    
    Args:
        filepath: Path to .env file
    """
    if not os.path.exists(filepath):
        return
    
    with open(filepath, 'r') as f:
        for line in f:
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            # Parse KEY=VALUE format
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                
                # Remove inline comments (everything after # that's not in quotes)
                if '#' in value:
                    # Simple approach: find first # that's not inside quotes
                    quote_char = None
                    comment_pos = -1
                    i = 0
                    while i < len(value):
                        char = value[i]
                        if char in ('"', "'"):
                            # Check if escaped
                            if i == 0 or value[i-1] != '\\':
                                if quote_char is None:
                                    quote_char = char
                                elif quote_char == char:
                                    quote_char = None
                        elif char == '#' and quote_char is None:
                            comment_pos = i
                            break
                        i += 1
                    
                    if comment_pos >= 0:
                        value = value[:comment_pos].strip()
                
                # Only set if not already in environment
                if key and not os.getenv(key):
                    os.environ[key] = value


def parse_email_list(email_string: str) -> List[str]:
    """
    Parse comma-separated email list into a list of email addresses.
    
    Args:
        email_string: Comma-separated email addresses
        
    Returns:
        List of email addresses (stripped of whitespace)
    """
    if not email_string:
        return []
    return [email.strip() for email in email_string.split(',') if email.strip()]


def load_config() -> Dict:
    """
    Load configuration from environment variables or .env file.
    
    Returns:
        Dictionary containing all configuration values
        
    Raises:
        ValueError: If required configuration values are missing
    """
    # Try to load from .env file first
    # load_env_file('.env')
    load_env_file('config.example.env')
    
    config = {
        'nimbus_base_url': os.getenv('NIMBUS_BASE_URL', 'https://api.cognimbus.com/apigateway'),
        'nimbus_user_token': os.getenv('NIMBUS_USER_TOKEN', '08de0bc8-e665-417d-8027-f3978b482a52'),
        'db_path': os.getenv('DB_PATH', '/syed/nimbus_data_db/database.db'),
        'check_interval_minutes': int(os.getenv('CHECK_INTERVAL_MINUTES', '5')),
        'weekly_report_interval_minutes': int(os.getenv('WEEKLY_REPORT_INTERVAL_MINUTES', '5')),  # 5 for testing, 10080 for weekly
        'report_dir': os.getenv('REPORT_DIR', 'reports'),
        'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
        'smtp_port': int(os.getenv('SMTP_PORT', '587')),
        'sender_email': os.getenv('SENDER_EMAIL', ''),
        'sender_password': os.getenv('SENDER_PASSWORD', ''),
        # Daily report recipients
        'daily_report_to': parse_email_list(os.getenv('DAILY_REPORT_TO', '')),
        'daily_report_cc': parse_email_list(os.getenv('DAILY_REPORT_CC', '')),
        # Weekly report recipients
        'weekly_report_to': parse_email_list(os.getenv('WEEKLY_REPORT_TO', '')),
        'weekly_report_cc': parse_email_list(os.getenv('WEEKLY_REPORT_CC', '')),
        # Report settings
        'daily_report_enabled': os.getenv('DAILY_REPORT_ENABLED', 'true').lower() == 'true',
        'weekly_report_enabled': os.getenv('WEEKLY_REPORT_ENABLED', 'true').lower() == 'true',
        'daily_report_time': os.getenv('DAILY_REPORT_TIME', '10:00'),
    }
    
    # Backward compatibility: if old RECIPIENT_EMAIL is set, use it for both
    old_recipient = os.getenv('RECIPIENT_EMAIL', '')
    if old_recipient:
        if not config['daily_report_to']:
            config['daily_report_to'] = [old_recipient]
        if not config['weekly_report_to']:
            config['weekly_report_to'] = [old_recipient]
    
    # Validate required config
    if not config['nimbus_user_token']:
        raise ValueError("NIMBUS_USER_TOKEN environment variable is required")
    if not config['sender_email']:
        raise ValueError("SENDER_EMAIL environment variable is required")
    
    # Validate daily report time format (HH:MM)
    try:
        hour, minute = config['daily_report_time'].split(':')
        int(hour)
        int(minute)
        if not (0 <= int(hour) <= 23) or not (0 <= int(minute) <= 59):
            raise ValueError("DAILY_REPORT_TIME must be in HH:MM format (00:00 to 23:59)")
    except (ValueError, AttributeError):
        raise ValueError("DAILY_REPORT_TIME must be in HH:MM format (e.g., 10:00)")
    
    return config

