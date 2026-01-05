#!/usr/bin/env python3
"""
Resend report script
Allows manually resending daily or weekly reports without restarting the service
Bypasses the "already sent" check in the database
"""

import sys
import argparse
import logging
from datetime import datetime, timedelta
from config import load_config
from bot_monitor import BotMonitor

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description='Resend daily or weekly reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Resend today's daily report
  python3 resend_report.py --daily
  
  # Resend this week's weekly report
  python3 resend_report.py --weekly
  
  # Resend both
  python3 resend_report.py --daily --weekly
        """
    )
    
    parser.add_argument('--daily', action='store_true',
                       help='Resend today\'s daily report')
    parser.add_argument('--weekly', action='store_true',
                       help='Resend this week\'s weekly report')
    
    args = parser.parse_args()
    
    if not args.daily and not args.weekly:
        parser.print_help()
        print("\nError: Specify --daily and/or --weekly to resend reports")
        sys.exit(1)
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize bot monitor
        monitor = BotMonitor(config)
        
        success = True
        
        if args.daily:
            print("\nResending daily report...")
            try:
                monitor.send_daily_report(force_resend=True)
                print("✓ Daily report resend initiated")
            except Exception as e:
                print(f"✗ Failed to resend daily report: {e}")
                logger.error(f"Failed to resend daily report: {e}")
                success = False
        
        if args.weekly:
            print("\nResending weekly report...")
            try:
                monitor.generate_weekly_report(force_resend=True)
                print("✓ Weekly report resend initiated")
            except Exception as e:
                print(f"✗ Failed to resend weekly report: {e}")
                logger.error(f"Failed to resend weekly report: {e}")
                success = False
        
        if success:
            print("\n✓ Resend operations completed successfully")
            print("Note: Check service logs to verify emails were sent")
        else:
            print("\n✗ Some resend operations failed. Check logs for details.")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        logger.error(f"Resend script failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

