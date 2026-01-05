#!/usr/bin/env python3
"""
Helper script to update email recipients at runtime
This script allows you to modify email recipients without restarting the monitoring service
"""

import json
import sys
import argparse
from runtime_config import RuntimeConfigManager


def main():
    parser = argparse.ArgumentParser(
        description='Update email recipients and report settings for daily and weekly reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Update daily report TO recipients
  python3 update_recipients.py --daily-to "user1@example.com,user2@example.com"
  
  # Update weekly report CC recipients
  python3 update_recipients.py --weekly-cc "manager@example.com"
  
  # Enable/disable daily reports
  python3 update_recipients.py --enable-daily
  python3 update_recipients.py --disable-daily
  
  # Enable/disable weekly reports
  python3 update_recipients.py --enable-weekly
  python3 update_recipients.py --disable-weekly
  
  # Set daily report time (24-hour format)
  python3 update_recipients.py --daily-time "14:30"
  
  # View current configuration
  python3 update_recipients.py --show
  
  # Clear all recipients
  python3 update_recipients.py --clear
        """
    )
    
    parser.add_argument('--config-file', '-f', default='email_recipients.json',
                       help='Path to email recipients configuration file (default: email_recipients.json)')
    
    parser.add_argument('--daily-to', type=str,
                       help='Comma-separated list of email addresses for daily reports (TO)')
    parser.add_argument('--daily-cc', type=str,
                       help='Comma-separated list of email addresses for daily reports (CC)')
    parser.add_argument('--weekly-to', type=str,
                       help='Comma-separated list of email addresses for weekly reports (TO)')
    parser.add_argument('--weekly-cc', type=str,
                       help='Comma-separated list of email addresses for weekly reports (CC)')
    
    parser.add_argument('--enable-daily', action='store_true',
                       help='Enable daily reports')
    parser.add_argument('--disable-daily', action='store_true',
                       help='Disable daily reports')
    parser.add_argument('--enable-weekly', action='store_true',
                       help='Enable weekly reports')
    parser.add_argument('--disable-weekly', action='store_true',
                       help='Disable weekly reports')
    parser.add_argument('--daily-time', type=str,
                       help='Set daily report time in HH:MM format (24-hour, e.g., 10:00 for 10 AM)')
    parser.add_argument('--weekly-attach-txt', action='store_true',
                       help='Attach text file to weekly reports')
    parser.add_argument('--weekly-no-attach-txt', action='store_true',
                       help='Do not attach text file to weekly reports')
    parser.add_argument('--weekly-attach-excel', action='store_true',
                       help='Attach Excel file to weekly reports')
    parser.add_argument('--weekly-no-attach-excel', action='store_true',
                       help='Do not attach Excel file to weekly reports')
    
    parser.add_argument('--show', action='store_true',
                       help='Show current configuration (recipients and settings)')
    parser.add_argument('--clear', action='store_true',
                       help='Clear all recipients')
    
    args = parser.parse_args()
    
    config_manager = RuntimeConfigManager(config_file=args.config_file)
    
    if args.show:
        # Show current configuration
        recipients = config_manager.load_recipients()
        settings = config_manager.load_report_settings()
        print("\nCurrent Configuration:")
        print("=" * 60)
        print("Email Recipients:")
        print(f"  Daily Report TO:  {', '.join(recipients['daily_report_to']) or '(none)'}")
        print(f"  Daily Report CC:  {', '.join(recipients['daily_report_cc']) or '(none)'}")
        print(f"  Weekly Report TO: {', '.join(recipients['weekly_report_to']) or '(none)'}")
        print(f"  Weekly Report CC: {', '.join(recipients['weekly_report_cc']) or '(none)'}")
        print("\nReport Settings:")
        print(f"  Daily Report Enabled:  {settings['daily_report_enabled']}")
        print(f"  Daily Report Time:      {settings['daily_report_time']}")
        print(f"  Weekly Report Enabled:  {settings['weekly_report_enabled']}")
        print(f"  Weekly Attach TXT:     {settings.get('weekly_attach_txt', True)}")
        print(f"  Weekly Attach Excel:    {settings.get('weekly_attach_excel', True)}")
        print("=" * 60)
        return
    
    if args.clear:
        # Clear all recipients
        config_manager.save_recipients(
            daily_report_to=[],
            daily_report_cc=[],
            weekly_report_to=[],
            weekly_report_cc=[]
        )
        print("All recipients cleared successfully.")
        print("Note: The monitoring service will reload this configuration within 5 minutes.")
        return
    
    # Parse email lists
    daily_to = None
    daily_cc = None
    weekly_to = None
    weekly_cc = None
    
    if args.daily_to:
        daily_to = [email.strip() for email in args.daily_to.split(',') if email.strip()]
    if args.daily_cc:
        daily_cc = [email.strip() for email in args.daily_cc.split(',') if email.strip()]
    if args.weekly_to:
        weekly_to = [email.strip() for email in args.weekly_to.split(',') if email.strip()]
    if args.weekly_cc:
        weekly_cc = [email.strip() for email in args.weekly_cc.split(',') if email.strip()]
    
    # Parse report settings
    daily_enabled = None
    weekly_enabled = None
    daily_time = None
    weekly_attach_txt = None
    weekly_attach_excel = None
    
    if args.enable_daily:
        daily_enabled = True
    elif args.disable_daily:
        daily_enabled = False
    
    if args.enable_weekly:
        weekly_enabled = True
    elif args.disable_weekly:
        weekly_enabled = False
    
    if args.daily_time:
        daily_time = args.daily_time
    
    if args.weekly_attach_txt:
        weekly_attach_txt = True
    elif args.weekly_no_attach_txt:
        weekly_attach_txt = False
    
    if args.weekly_attach_excel:
        weekly_attach_excel = True
    elif args.weekly_no_attach_excel:
        weekly_attach_excel = False
    
    # Check if any updates are specified
    has_recipient_updates = any([daily_to is not None, daily_cc is not None, weekly_to is not None, weekly_cc is not None])
    has_setting_updates = any([daily_enabled is not None, weekly_enabled is not None, daily_time is not None,
                              weekly_attach_txt is not None, weekly_attach_excel is not None])
    
    if not has_recipient_updates and not has_setting_updates:
        parser.print_help()
        print("\nError: No updates specified. Use --show to view current configuration.")
        sys.exit(1)
    
    # Save updates
    try:
        updated_items = []
        
        # Save recipients if specified
        if has_recipient_updates:
            config_manager.save_recipients(
                daily_report_to=daily_to,
                daily_report_cc=daily_cc,
                weekly_report_to=weekly_to,
                weekly_report_cc=weekly_cc
            )
            updated_items.append("recipients")
        
        # Save report settings if specified
        if has_setting_updates:
            config_manager.save_report_settings(
                daily_report_enabled=daily_enabled,
                weekly_report_enabled=weekly_enabled,
                daily_report_time=daily_time,
                weekly_attach_txt=weekly_attach_txt,
                weekly_attach_excel=weekly_attach_excel
            )
            updated_items.append("report settings")
        
        print(f"Configuration updated successfully ({', '.join(updated_items)})!")
        print("\nUpdated Configuration:")
        recipients = config_manager.load_recipients()
        settings = config_manager.load_report_settings()
        print("Email Recipients:")
        print(f"  Daily Report TO:  {', '.join(recipients['daily_report_to']) or '(none)'}")
        print(f"  Daily Report CC:  {', '.join(recipients['daily_report_cc']) or '(none)'}")
        print(f"  Weekly Report TO: {', '.join(recipients['weekly_report_to']) or '(none)'}")
        print(f"  Weekly Report CC: {', '.join(recipients['weekly_report_cc']) or '(none)'}")
        print("\nReport Settings:")
        print(f"  Daily Report Enabled:  {settings['daily_report_enabled']}")
        print(f"  Daily Report Time:      {settings['daily_report_time']}")
        print(f"  Weekly Report Enabled:  {settings['weekly_report_enabled']}")
        print("\nNote: The monitoring service will reload this configuration within 5 minutes.")
        print("      Changes will take effect on the next scheduled email report.")
        
    except Exception as e:
        print(f"Error updating configuration: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

