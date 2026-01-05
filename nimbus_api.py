"""
Nimbus Cloud API Client
Handles all API interactions with Nimbus Cloud
"""

import requests
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class NimbusCloudAPI:
    """Client for Nimbus Cloud API"""
    
    def __init__(self, base_url: str, user_token: str):
        """
        Initialize Nimbus Cloud API client.
        
        Args:
            base_url: Base URL for Nimbus Cloud API
            user_token: User authentication token
        """
        self.base_url = base_url.rstrip('/')
        self.user_token = user_token
        self.bearer_token = None
        
    def login(self) -> bool:
        """
        Authenticate and get bearer token.
        
        Returns:
            True if authentication successful, False otherwise
        """
        try:
            url = f"{self.base_url}/login"
            payload = {"usertoken": self.user_token}
            response = requests.post(
                url, 
                json=payload,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            response.raise_for_status()
            
            # Extract bearer token from response
            bearer_token = response.text
            self.bearer_token = bearer_token
            
            if self.bearer_token:
                logger.info("Successfully authenticated with Nimbus Cloud")
                return True
            else:
                logger.error("Failed to get bearer token from login response")
                return False
                
        except Exception as e:
            logger.error(f"Login failed: {str(e)}")
            return False
    
    def _get_headers(self) -> Dict[str, str]:
        """
        Get headers with bearer token.
        
        Returns:
            Dictionary with Authorization header
            
        Raises:
            ValueError: If not authenticated
        """
        if not self.bearer_token:
            raise ValueError("Not authenticated. Call login() first.")
        return {"Authorization": f"bearer {self.bearer_token}"}
    
    def get_robots(self) -> List[Dict]:
        """
        Get list of all robots.
        
        Returns:
            List of robot data dictionaries
        """
        try:
            url = f"{self.base_url}/robots"
            response = requests.get(url, headers=self._get_headers())
            if response.status_code == 401:
                # Token expired, re-authenticate
                logger.warning("Token expired, re-authenticating...")
                if self.login():
                    response = requests.get(url, headers=self._get_headers())
                else:
                    return []
            response.raise_for_status()
            data = response.json()
            return data.get("RobotDataList", [])
        except Exception as e:
            logger.error(f"Failed to get robots: {str(e)}")
            return []
    
    def get_robot_details(self, robot_id: str) -> Optional[Dict]:
        """
        Get detailed information for a specific robot.
        
        Args:
            robot_id: Unique robot identifier
            
        Returns:
            Robot details dictionary or None if failed
        """
        try:
            url = f"{self.base_url}/robot/{robot_id}"
            response = requests.get(url, headers=self._get_headers())
            if response.status_code == 401:
                # Token expired, re-authenticate
                logger.warning("Token expired, re-authenticating...")
                if self.login():
                    response = requests.get(url, headers=self._get_headers())
                else:
                    return None
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get robot details for {robot_id}: {str(e)}")
            return None
    
    def get_available_metrics(self) -> List[Dict]:
        """
        Get list of all available metrics.
        
        Returns:
            List of available metrics
        """
        try:
            url = f"{self.base_url}/robots/metrics"
            response = requests.get(url, headers=self._get_headers())
            if response.status_code == 401:
                # Token expired, re-authenticate
                logger.warning("Token expired, re-authenticating...")
                if self.login():
                    response = requests.get(url, headers=self._get_headers())
                else:
                    return []
            response.raise_for_status()
            data = response.json()
            return data.get("Metrics", [])
        except Exception as e:
            logger.error(f"Failed to get metrics: {str(e)}")
            return []
    
    def get_robot_metric(self, robot_id: str, metric_type: int) -> Optional[Dict]:
        """
        Get specific metric for a robot.
        
        Args:
            robot_id: Unique robot identifier
            metric_type: Metric type identifier
            
        Returns:
            Metric data dictionary or None if failed
        """
        try:
            url = f"{self.base_url}/robot/{robot_id}/metric/{metric_type}"
            response = requests.get(url, headers=self._get_headers())
            if response.status_code == 401:
                # Token expired, re-authenticate
                logger.warning("Token expired, re-authenticating...")
                if self.login():
                    response = requests.get(url, headers=self._get_headers())
                else:
                    return None
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get metric {metric_type} for robot {robot_id}: {str(e)}")
            return None

