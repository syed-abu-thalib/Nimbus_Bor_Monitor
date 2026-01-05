#!/usr/bin/env python3
"""
Nimbus Cloud Bot Status Monitor - Main Entry Point
Continuously monitors bot status and sends email reports
"""

import logging
from config import load_config
from bot_monitor import BotMonitor
from utils import setup_logging

# Setup logging
logger = setup_logging('nimbus_monitor.log')


if __name__ == "__main__":
    try:
        config = load_config()
        monitor = BotMonitor(config)
        monitor.run()
    except KeyboardInterrupt:
        logger.info("Monitor stopped by user")
    except Exception as e:
        logger.error(f"Monitor failed: {str(e)}")
        raise
