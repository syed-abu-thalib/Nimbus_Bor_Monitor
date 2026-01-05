"""
Runtime configuration management for email recipients
Allows updating email recipients without restarting the application
"""

import json
import os
import logging
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class RuntimeConfigManager:
    """Manages runtime configuration for email recipients"""
    
    def __init__(self, config_file: str = 'email_recipients.json'):
        """
        Initialize runtime config manager.
        
        Args:
            config_file: Path to JSON configuration file for email recipients
        """
        self.config_file = config_file
        self.last_modified = None
        self._ensure_config_file_exists()
        self._load_last_modified()
    
    def _ensure_config_file_exists(self):
        """Create default config file if it doesn't exist"""
        if not os.path.exists(self.config_file):
            default_config = {
                "daily_report_to": [],
                "daily_report_cc": [],
                "weekly_report_to": [],
                "weekly_report_cc": [],
                "daily_report_enabled": True,
                "weekly_report_enabled": True,
                "daily_report_time": "10:00",
                "weekly_attach_txt": True,
                "weekly_attach_excel": True,
                "last_updated": datetime.now().isoformat()
            }
            self._save_config(default_config)
            logger.info(f"Created default runtime config file: {self.config_file}")
    
    def _load_last_modified(self):
        """Load the last modified timestamp of the config file"""
        try:
            if os.path.exists(self.config_file):
                self.last_modified = os.path.getmtime(self.config_file)
        except Exception as e:
            logger.warning(f"Could not load last modified time: {e}")
            self.last_modified = None
    
    def _save_config(self, config: Dict):
        """Save configuration to file"""
        try:
            config['last_updated'] = datetime.now().isoformat()
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            self._load_last_modified()
            logger.info(f"Saved runtime config to {self.config_file}")
        except Exception as e:
            logger.error(f"Failed to save runtime config: {e}")
            raise
    
    def load_recipients(self) -> Dict[str, List[str]]:
        """
        Load email recipients from configuration file.
        
        Returns:
            Dictionary with email recipient lists:
            {
                'daily_report_to': [...],
                'daily_report_cc': [...],
                'weekly_report_to': [...],
                'weekly_report_cc': [...]
            }
        """
        try:
            if not os.path.exists(self.config_file):
                logger.warning(f"Config file {self.config_file} does not exist, returning empty recipients")
                return {
                    'daily_report_to': [],
                    'daily_report_cc': [],
                    'weekly_report_to': [],
                    'weekly_report_cc': []
                }
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # Extract recipient lists, ensuring they're lists
            recipients = {
                'daily_report_to': self._parse_email_list(config.get('daily_report_to', [])),
                'daily_report_cc': self._parse_email_list(config.get('daily_report_cc', [])),
                'weekly_report_to': self._parse_email_list(config.get('weekly_report_to', [])),
                'weekly_report_cc': self._parse_email_list(config.get('weekly_report_cc', []))
            }
            
            logger.debug(f"Loaded recipients from {self.config_file}")
            return recipients
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file {self.config_file}: {e}")
            return {
                'daily_report_to': [],
                'daily_report_cc': [],
                'weekly_report_to': [],
                'weekly_report_cc': []
            }
        except Exception as e:
            logger.error(f"Failed to load runtime config: {e}")
            return {
                'daily_report_to': [],
                'daily_report_cc': [],
                'weekly_report_to': [],
                'weekly_report_cc': []
            }
    
    def load_report_settings(self) -> Dict[str, any]:
        """
        Load report settings from configuration file.
        
        Returns:
            Dictionary with report settings:
            {
                'daily_report_enabled': bool,
                'weekly_report_enabled': bool,
                'daily_report_time': str (HH:MM format)
            }
        """
        try:
            if not os.path.exists(self.config_file):
                logger.warning(f"Config file {self.config_file} does not exist, returning default settings")
                return {
                    'daily_report_enabled': True,
                    'weekly_report_enabled': True,
                    'daily_report_time': '10:00',
                    'weekly_attach_txt': True,
                    'weekly_attach_excel': True
                }
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # Extract report settings with defaults
            settings = {
                'daily_report_enabled': config.get('daily_report_enabled', True),
                'weekly_report_enabled': config.get('weekly_report_enabled', True),
                'daily_report_time': config.get('daily_report_time', '10:00'),
                'weekly_attach_txt': config.get('weekly_attach_txt', True),
                'weekly_attach_excel': config.get('weekly_attach_excel', True)
            }
            
            # Ensure boolean values
            if isinstance(settings['daily_report_enabled'], str):
                settings['daily_report_enabled'] = settings['daily_report_enabled'].lower() == 'true'
            if isinstance(settings['weekly_report_enabled'], str):
                settings['weekly_report_enabled'] = settings['weekly_report_enabled'].lower() == 'true'
            if isinstance(settings['weekly_attach_txt'], str):
                settings['weekly_attach_txt'] = settings['weekly_attach_txt'].lower() == 'true'
            if isinstance(settings['weekly_attach_excel'], str):
                settings['weekly_attach_excel'] = settings['weekly_attach_excel'].lower() == 'true'
            
            logger.debug(f"Loaded report settings from {self.config_file}")
            return settings
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file {self.config_file}: {e}")
            return {
                'daily_report_enabled': True,
                'weekly_report_enabled': True,
                'daily_report_time': '10:00',
                'weekly_attach_txt': True,
                'weekly_attach_excel': True
            }
        except Exception as e:
            logger.error(f"Failed to load report settings: {e}")
            return {
                'daily_report_enabled': True,
                'weekly_report_enabled': True,
                'daily_report_time': '10:00',
                'weekly_attach_txt': True,
                'weekly_attach_excel': True
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file {self.config_file}: {e}")
            return {
                'daily_report_to': [],
                'daily_report_cc': [],
                'weekly_report_to': [],
                'weekly_report_cc': []
            }
        except Exception as e:
            logger.error(f"Failed to load runtime config: {e}")
            return {
                'daily_report_to': [],
                'daily_report_cc': [],
                'weekly_report_to': [],
                'weekly_report_cc': []
            }
    
    def _parse_email_list(self, value) -> List[str]:
        """
        Parse email list from various formats (list, string, comma-separated string).
        
        Args:
            value: Can be a list, string, or comma-separated string
            
        Returns:
            List of email addresses
        """
        if isinstance(value, list):
            return [email.strip() for email in value if email.strip()]
        elif isinstance(value, str):
            if ',' in value:
                return [email.strip() for email in value.split(',') if email.strip()]
            elif value.strip():
                return [value.strip()]
            else:
                return []
        else:
            return []
    
    def save_recipients(self, daily_report_to: Optional[List[str]] = None,
                       daily_report_cc: Optional[List[str]] = None,
                       weekly_report_to: Optional[List[str]] = None,
                       weekly_report_cc: Optional[List[str]] = None):
        """
        Save email recipients to configuration file.
        Only updates specified fields, keeps others unchanged.
        
        Args:
            daily_report_to: Daily report TO recipients
            daily_report_cc: Daily report CC recipients
            weekly_report_to: Weekly report TO recipients
            weekly_report_cc: Weekly report CC recipients
        """
        try:
            # Load current config
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # Update only specified fields
            if daily_report_to is not None:
                config['daily_report_to'] = daily_report_to
            if daily_report_cc is not None:
                config['daily_report_cc'] = daily_report_cc
            if weekly_report_to is not None:
                config['weekly_report_to'] = weekly_report_to
            if weekly_report_cc is not None:
                config['weekly_report_cc'] = weekly_report_cc
            
            self._save_config(config)
            logger.info("Saved email recipients to runtime config")
            
        except Exception as e:
            logger.error(f"Failed to save recipients: {e}")
            raise
    
    def save_report_settings(self, daily_report_enabled: Optional[bool] = None,
                            weekly_report_enabled: Optional[bool] = None,
                            daily_report_time: Optional[str] = None,
                            weekly_attach_txt: Optional[bool] = None,
                            weekly_attach_excel: Optional[bool] = None):
        """
        Save report settings to configuration file.
        Only updates specified fields, keeps others unchanged.
        
        Args:
            daily_report_enabled: Enable/disable daily reports (True/False)
            weekly_report_enabled: Enable/disable weekly reports (True/False)
            daily_report_time: Daily report time in HH:MM format (e.g., "10:00")
            weekly_attach_txt: Attach text file to weekly reports (True/False)
            weekly_attach_excel: Attach Excel file to weekly reports (True/False)
        """
        try:
            # Validate daily_report_time format if provided
            if daily_report_time is not None:
                try:
                    hour, minute = daily_report_time.split(':')
                    if not (0 <= int(hour) <= 23) or not (0 <= int(minute) <= 59):
                        raise ValueError("daily_report_time must be in HH:MM format (00:00 to 23:59)")
                except (ValueError, AttributeError):
                    raise ValueError("daily_report_time must be in HH:MM format (e.g., 10:00)")
            
            # Load current config
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # Update only specified fields
            if daily_report_enabled is not None:
                config['daily_report_enabled'] = daily_report_enabled
            if weekly_report_enabled is not None:
                config['weekly_report_enabled'] = weekly_report_enabled
            if daily_report_time is not None:
                config['daily_report_time'] = daily_report_time
            if weekly_attach_txt is not None:
                config['weekly_attach_txt'] = weekly_attach_txt
            if weekly_attach_excel is not None:
                config['weekly_attach_excel'] = weekly_attach_excel
            
            self._save_config(config)
            logger.info("Saved report settings to runtime config")
            
        except Exception as e:
            logger.error(f"Failed to save report settings: {e}")
            raise
    
    def has_changed(self) -> bool:
        """
        Check if configuration file has been modified since last check.
        
        Returns:
            True if file has been modified, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            current_modified = os.path.getmtime(self.config_file)
            if self.last_modified is None or current_modified > self.last_modified:
                self.last_modified = current_modified
                return True
            return False
        except Exception as e:
            logger.warning(f"Could not check config file modification time: {e}")
            return False
    
    def initialize_from_env_config(self, env_config: Dict):
        """
        Initialize runtime config file from environment-based config.
        This is called once at startup to populate the runtime config file.
        
        Args:
            env_config: Configuration dictionary from load_config()
        """
        try:
            # Only initialize if file doesn't exist or is empty
            if not os.path.exists(self.config_file) or os.path.getsize(self.config_file) == 0:
                # Save recipients
                self.save_recipients(
                    daily_report_to=env_config.get('daily_report_to', []),
                    daily_report_cc=env_config.get('daily_report_cc', []),
                    weekly_report_to=env_config.get('weekly_report_to', []),
                    weekly_report_cc=env_config.get('weekly_report_cc', [])
                )
                # Save report settings
                self.save_report_settings(
                    daily_report_enabled=env_config.get('daily_report_enabled', True),
                    weekly_report_enabled=env_config.get('weekly_report_enabled', True),
                    daily_report_time=env_config.get('daily_report_time', '10:00'),
                    weekly_attach_txt=env_config.get('weekly_attach_txt', True),
                    weekly_attach_excel=env_config.get('weekly_attach_excel', True)
                )
                logger.info("Initialized runtime config from environment configuration")
            else:
                # Update report settings if they're missing in existing config
                try:
                    with open(self.config_file, 'r') as f:
                        config = json.load(f)
                    
                    needs_update = False
                    if 'daily_report_enabled' not in config:
                        config['daily_report_enabled'] = env_config.get('daily_report_enabled', True)
                        needs_update = True
                    if 'weekly_report_enabled' not in config:
                        config['weekly_report_enabled'] = env_config.get('weekly_report_enabled', True)
                        needs_update = True
                    if 'daily_report_time' not in config:
                        config['daily_report_time'] = env_config.get('daily_report_time', '10:00')
                        needs_update = True
                    if 'weekly_attach_txt' not in config:
                        config['weekly_attach_txt'] = env_config.get('weekly_attach_txt', True)
                        needs_update = True
                    if 'weekly_attach_excel' not in config:
                        config['weekly_attach_excel'] = env_config.get('weekly_attach_excel', True)
                        needs_update = True
                    
                    if needs_update:
                        self._save_config(config)
                        logger.info("Updated runtime config with missing report settings")
                except Exception as e:
                    logger.warning(f"Could not update existing config: {e}")
                
                logger.debug("Runtime config file already exists, skipping full initialization")
        except Exception as e:
            logger.error(f"Failed to initialize runtime config: {e}")

