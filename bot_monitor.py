"""
Main bot monitoring system
Orchestrates API calls, database operations, and reporting
"""

import schedule
import time
import logging
import os
from datetime import datetime, timedelta
from typing import Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import pytz

from nimbus_api import NimbusCloudAPI
from database import BotStatusDB
from email_reporter import EmailReporter
from weekly_reporter import WeeklyReportGenerator
from runtime_config import RuntimeConfigManager

logger = logging.getLogger(__name__)


class BotMonitor:
    """Main bot monitoring system"""
    
    def __init__(self, config: Dict):
        """
        Initialize bot monitor with configuration.
        
        Args:
            config: Configuration dictionary
            
        Raises:
            Exception: If API authentication fails
        """
        self.api = NimbusCloudAPI(
            config['nimbus_base_url'],
            config['nimbus_user_token']
        )
        self.db = BotStatusDB(config['db_path'])
        
        # Initialize runtime config manager for dynamic recipient updates
        self.runtime_config = RuntimeConfigManager()
        # Initialize runtime config file from environment config
        self.runtime_config.initialize_from_env_config(config)
        
        # Load initial recipients from runtime config (if available) or fallback to env config
        runtime_recipients = self.runtime_config.load_recipients()
        if any(runtime_recipients.values()):
            # Use runtime config if it has recipients
            daily_to = runtime_recipients['daily_report_to'] or config['daily_report_to']
            daily_cc = runtime_recipients['daily_report_cc'] or config['daily_report_cc']
            weekly_to = runtime_recipients['weekly_report_to'] or config['weekly_report_to']
            weekly_cc = runtime_recipients['weekly_report_cc'] or config['weekly_report_cc']
        else:
            # Fallback to env config
            daily_to = config['daily_report_to']
            daily_cc = config['daily_report_cc']
            weekly_to = config['weekly_report_to']
            weekly_cc = config['weekly_report_cc']
        
        self.email_reporter = EmailReporter(
            config['smtp_server'],
            config['smtp_port'],
            config['sender_email'],
            config['sender_password'],
            daily_report_to=daily_to,
            daily_report_cc=daily_cc,
            weekly_report_to=weekly_to,
            weekly_report_cc=weekly_cc
        )
        self.weekly_reporter = WeeklyReportGenerator(
            config.get('report_dir', 'reports')
        )
        self.check_interval = config.get('check_interval_minutes', 5)
        self.weekly_report_interval = config.get('weekly_report_interval_minutes', 5)
        
        # Load initial report settings from runtime config or env config
        runtime_settings = self.runtime_config.load_report_settings()
        self.daily_report_enabled = runtime_settings.get('daily_report_enabled', config.get('daily_report_enabled', True))
        self.weekly_report_enabled = runtime_settings.get('weekly_report_enabled', config.get('weekly_report_enabled', True))
        self.daily_report_time = runtime_settings.get('daily_report_time', config.get('daily_report_time', '10:00'))
        self.weekly_attach_txt = runtime_settings.get('weekly_attach_txt', True)
        self.weekly_attach_excel = runtime_settings.get('weekly_attach_excel', True)
        
        # Track scheduled jobs for rescheduling
        self.daily_report_job = None
        self.weekly_report_job = None
        
        # Track retry status for failed sends
        self.daily_report_failed = False
        self.weekly_report_failed = False
        
        # IST timezone for weekly reports (Friday 8 AM IST)
        try:
            import pytz
            self.ist_tz = pytz.timezone('Asia/Kolkata')
        except ImportError:
            logger.warning("pytz not available, using UTC for weekly reports. Install pytz for IST timezone support.")
            self.ist_tz = None
        
        # Authenticate
        if not self.api.login():
            raise Exception("Failed to authenticate with Nimbus Cloud API")
    
    def check_bot_statuses(self):
        """
        Check and update status of all bots.
        Uses parallel processing for improved performance.
        """
        logger.info("Checking bot statuses...")
        
        robots = self.api.get_robots()
        if not robots:
            logger.warning("No robots found or failed to fetch robots")
            return
        
        # Get available metrics to find agent version metric
        metrics = self.api.get_available_metrics()
        agent_sw_metric = None
        for metric in metrics:
            if metric.get('MetricName') == 'AgentSw':
                agent_sw_metric = metric.get('MetricType')
                break
        
        def process_robot(robot_data):
            """Process a single robot - used for parallel execution"""
            try:
                basic_data = robot_data.get('BasicData', {})
                robot_id = basic_data.get('Id')
                robot_name = basic_data.get('Name')
                is_online = robot_data.get('IsOnline', False)
                
                if not robot_id:
                    return None
                
                # Get detailed robot information
                robot_details = self.api.get_robot_details(robot_id)
                last_time_seen = None
                if robot_details:
                    last_time_seen = robot_details.get('LastTimeSeen')
                
                # Get agent version if available
                agent_version = None
                if agent_sw_metric and is_online:
                    metric_data = self.api.get_robot_metric(robot_id, agent_sw_metric)
                    if metric_data and metric_data.get('Metric'):
                        agent_version = str(metric_data['Metric'].get('Value', 'N/A'))
                
                # Save to database
                self.db.save_bot_status(
                    robot_id, robot_name, is_online, 
                    last_time_seen, agent_version
                )
                
                logger.info(f"Updated status for {robot_name}: {'Online' if is_online else 'Offline'}")
                return robot_name
                
            except Exception as e:
                logger.error(f"Error processing robot {robot_data.get('BasicData', {}).get('Name', 'Unknown')}: {str(e)}")
                return None
        
        # Process robots in parallel (max 10 concurrent threads)
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(process_robot, robot_data) for robot_data in robots]
            for future in as_completed(futures):
                future.result()  # Wait for completion and handle exceptions
    
    def reload_email_recipients(self):
        """Reload email recipients from runtime configuration file"""
        try:
            if self.runtime_config.has_changed():
                recipients = self.runtime_config.load_recipients()
                self.email_reporter.update_daily_recipients(
                    to_list=recipients['daily_report_to'],
                    cc_list=recipients['daily_report_cc']
                )
                self.email_reporter.update_weekly_recipients(
                    to_list=recipients['weekly_report_to'],
                    cc_list=recipients['weekly_report_cc']
                )
                logger.info("Reloaded email recipients from runtime configuration")
        except Exception as e:
            logger.error(f"Failed to reload email recipients: {e}")
    
    def reload_report_settings(self):
        """Reload report settings from runtime configuration file and reschedule if needed"""
        try:
            if self.runtime_config.has_changed():
                settings = self.runtime_config.load_report_settings()
                settings_changed = False
                
                # Check if daily report settings changed
                if settings.get('daily_report_enabled') != self.daily_report_enabled:
                    self.daily_report_enabled = settings.get('daily_report_enabled', True)
                    settings_changed = True
                    logger.info(f"Daily report enabled: {self.daily_report_enabled}")
                
                if settings.get('daily_report_time') != self.daily_report_time:
                    self.daily_report_time = settings.get('daily_report_time', '10:00')
                    settings_changed = True
                    logger.info(f"Daily report time updated to: {self.daily_report_time}")
                
                # Check if weekly report settings changed
                if settings.get('weekly_report_enabled') != self.weekly_report_enabled:
                    self.weekly_report_enabled = settings.get('weekly_report_enabled', True)
                    settings_changed = True
                    logger.info(f"Weekly report enabled: {self.weekly_report_enabled}")
                
                # Check if attachment settings changed
                if settings.get('weekly_attach_txt') != self.weekly_attach_txt:
                    self.weekly_attach_txt = settings.get('weekly_attach_txt', True)
                    settings_changed = True
                if settings.get('weekly_attach_excel') != self.weekly_attach_excel:
                    self.weekly_attach_excel = settings.get('weekly_attach_excel', True)
                    settings_changed = True
                
                # Reschedule jobs if settings changed
                if settings_changed:
                    self._reschedule_reports()
                    logger.info("Rescheduled reports based on updated settings")
        except Exception as e:
            logger.error(f"Failed to reload report settings: {e}")
    
    def _reschedule_reports(self):
        """Reschedule daily and weekly reports based on current settings"""
        # Clear existing report jobs by iterating and removing tagged jobs
        jobs_to_remove = []
        for job in schedule.jobs:
            if hasattr(job, 'tags') and ('daily_report' in job.tags or 'weekly_report' in job.tags):
                jobs_to_remove.append(job)
        
        for job in jobs_to_remove:
            schedule.cancel_job(job)
        
        # Schedule daily report if enabled
        if self.daily_report_enabled:
            try:
                hour, minute = self.daily_report_time.split(':')
                hour = int(hour)
                minute = int(minute)
                schedule.every().day.at(f"{hour:02d}:{minute:02d}").do(self.send_daily_report).tag('daily_report')
                logger.info(f"Rescheduled daily report at {hour:02d}:{minute:02d}")
            except Exception as e:
                logger.error(f"Failed to schedule daily report: {e}")
        
        # Schedule weekly report if enabled
        if self.weekly_report_enabled:
            schedule.every(self.weekly_report_interval).minutes.do(self.generate_weekly_report).tag('weekly_report')
            logger.info(f"Rescheduled weekly report every {self.weekly_report_interval} minutes")
    
    def send_daily_report(self, force_resend: bool = False):
        """
        Send daily email report with retry logic and DB tracking.
        
        Args:
            force_resend: If True, bypass "already sent" check
        """
        # Check if daily reports are enabled
        if not self.daily_report_enabled:
            logger.debug("Daily reports are disabled, skipping")
            return
        
        # Check if already sent today (unless force resend)
        today = datetime.now().strftime('%Y-%m-%d')
        if not force_resend and self.db.check_email_sent('daily', today):
            logger.info(f"Daily report already sent today ({today}), skipping")
            self.daily_report_failed = False  # Reset retry flag
            return
        
        # Reload recipients before sending to get latest configuration
        self.reload_email_recipients()
        
        logger.info("Generating daily report...")
        bots = self.db.get_all_bots_summary()
        if not bots:
            logger.warning("No bot data available for report")
            self.db.record_email_sent('daily', today, 'failed', 
                                    self.email_reporter.daily_report_to,
                                    self.email_reporter.daily_report_cc,
                                    error_message="No bot data available")
            self.daily_report_failed = True
            return
        
        # Try to send email
        try:
            success = self.email_reporter.send_report(bots, self.db)
            if success:
                # Record successful send
                self.db.record_email_sent('daily', today, 'success',
                                        self.email_reporter.daily_report_to,
                                        self.email_reporter.daily_report_cc)
                self.daily_report_failed = False
                logger.info(f"Daily report sent successfully for {today}")
            else:
                # Record failed send
                self.db.record_email_sent('daily', today, 'failed',
                                        self.email_reporter.daily_report_to,
                                        self.email_reporter.daily_report_cc,
                                        error_message="Email send returned False")
                self.daily_report_failed = True
                logger.warning(f"Daily report send failed for {today}, will retry")
        except Exception as e:
            # Record failed send
            error_msg = str(e)
            self.db.record_email_sent('daily', today, 'failed',
                                    self.email_reporter.daily_report_to,
                                    self.email_reporter.daily_report_cc,
                                    error_message=error_msg)
            self.daily_report_failed = True
            logger.error(f"Failed to send daily report: {error_msg}, will retry")
    
    def generate_weekly_report(self, force_resend: bool = False):
        """
        Generate weekly report (text and Excel) and send via email.
        Uses all historical data from database.
        
        Args:
            force_resend: If True, bypass "already sent" check
        """
        # Check if weekly reports are enabled
        if not self.weekly_report_enabled:
            logger.debug("Weekly reports are disabled, skipping")
            return
        
        # Get Friday date for this week (report date)
        now = datetime.now()
        if self.ist_tz:
            ist_now = datetime.now(self.ist_tz)
        else:
            ist_now = now
        
        # Find Friday of current week (or last Friday if today is before Friday)
        days_since_friday = (ist_now.weekday() - 4) % 7
        if days_since_friday == 0 and ist_now.hour < 8:
            # Before 8 AM on Friday, use last Friday
            friday_date = ist_now - timedelta(days=7)
        else:
            friday_date = ist_now - timedelta(days=days_since_friday)
        
        friday_date_str = friday_date.strftime('%Y-%m-%d')
        
        # Check if already sent this week (unless force resend)
        if not force_resend and self.db.check_email_sent('weekly', friday_date_str):
            logger.info(f"Weekly report already sent for week of {friday_date_str}, skipping")
            self.weekly_report_failed = False  # Reset retry flag
            return
        
        # Reload recipients and settings before sending
        self.reload_email_recipients()
        self.reload_report_settings()
        
        logger.info("Generating weekly report...")
        try:
            # Calculate report period
            end_date = datetime.now()
            if self.weekly_report_interval <= 10:  # Testing mode
                start_date = end_date - timedelta(minutes=self.weekly_report_interval)
                period_name = f"{self.weekly_report_interval} minutes"
            else:  # Production mode (weekly)
                start_date = end_date - timedelta(days=7)
                period_name = "7 days"
            
            # Get statistics (needed for email table)
            stats = self.db.get_weekly_statistics(start_date, end_date, use_all_data=True)
            
            # Generate reports - use ALL historical data
            text_file, excel_file = self.weekly_reporter.generate_weekly_report(
                self.db, start_date, end_date, use_all_data=True
            )
            
            logger.info(f"Weekly report generated for period: {period_name}")
            logger.info(f"Text report: {text_file}")
            if excel_file:
                logger.info(f"Excel report: {excel_file}")
            else:
                logger.warning("Excel file not generated (install python3-openpyxl to enable Excel reports)")
            
            # Determine attachments
            attachments = []
            if self.weekly_attach_txt and text_file:
                attachments.append(os.path.basename(text_file))
            if self.weekly_attach_excel and excel_file:
                attachments.append(os.path.basename(excel_file))
            
            # Send email with HTML table and optional attachments
            success = self.email_reporter.send_weekly_report_email(
                excel_file, start_date, end_date, stats,
                text_file_path=text_file,
                attach_txt=self.weekly_attach_txt,
                attach_excel=self.weekly_attach_excel
            )
            
            if success:
                # Record successful send
                self.db.record_email_sent('weekly', friday_date_str, 'success',
                                        self.email_reporter.weekly_report_to,
                                        self.email_reporter.weekly_report_cc,
                                        attachments=attachments)
                self.weekly_report_failed = False
                logger.info(f"Weekly report sent successfully for week of {friday_date_str}")
            else:
                # Record failed send
                self.db.record_email_sent('weekly', friday_date_str, 'failed',
                                        self.email_reporter.weekly_report_to,
                                        self.email_reporter.weekly_report_cc,
                                        attachments=attachments,
                                        error_message="Email send returned False")
                self.weekly_report_failed = True
                logger.warning(f"Weekly report send failed for week of {friday_date_str}, will retry")
                
        except Exception as e:
            # Record failed send
            error_msg = str(e)
            self.db.record_email_sent('weekly', friday_date_str, 'failed',
                                    self.email_reporter.weekly_report_to,
                                    self.email_reporter.weekly_report_cc,
                                    error_message=error_msg)
            self.weekly_report_failed = True
            logger.error(f"Failed to generate/send weekly report: {error_msg}, will retry")
    
    def run(self):
        """
        Start the monitoring system.
        Schedules periodic checks and reports.
        """
        logger.info("Starting Nimbus Cloud Bot Monitor...")
        
        # Schedule periodic status checks
        schedule.every(self.check_interval).minutes.do(self.check_bot_statuses)
        
        # Schedule periodic config reload (check every 5 minutes)
        schedule.every(5).minutes.do(self.reload_email_recipients)
        schedule.every(5).minutes.do(self.reload_report_settings)
        
        # Schedule daily reports at configured time if enabled
        if self.daily_report_enabled:
            try:
                hour, minute = self.daily_report_time.split(':')
                hour = int(hour)
                minute = int(minute)
                schedule.every().day.at(f"{hour:02d}:{minute:02d}").do(self.send_daily_report).tag('daily_report')
                logger.info(f"Daily reports scheduled at {hour:02d}:{minute:02d} (enabled: {self.daily_report_enabled})")
            except Exception as e:
                logger.error(f"Failed to schedule daily report: {e}")
        else:
            logger.info("Daily reports are disabled")
        
        # Schedule weekly reports if enabled (Friday 8 AM IST)
        if self.weekly_report_enabled:
            if self.ist_tz:
                # Convert 8 AM IST to system local time for scheduling
                # schedule library uses local time, so we need to convert IST to local
                # This works correctly even if AWS server is in UTC
                try:
                    # Get current time in IST
                    ist_now = datetime.now(self.ist_tz)
                    # Create Friday 8 AM IST (naive datetime first)
                    friday_8am_ist_naive = ist_now.replace(hour=8, minute=0, second=0, microsecond=0, tzinfo=None)
                    # Find next Friday
                    days_until_friday = (4 - ist_now.weekday()) % 7
                    if days_until_friday == 0 and ist_now.hour >= 8:
                        # If it's Friday and past 8 AM, schedule for next Friday
                        days_until_friday = 7
                    if days_until_friday > 0:
                        friday_8am_ist_naive += timedelta(days=days_until_friday)
                    
                    # Localize to IST timezone, then convert to system local time
                    friday_8am_ist = self.ist_tz.localize(friday_8am_ist_naive)
                    friday_8am_local = friday_8am_ist.astimezone().replace(tzinfo=None)
                    local_hour = friday_8am_local.hour
                    local_minute = friday_8am_local.minute
                    
                    # Schedule using local time equivalent of 8 AM IST
                    schedule.every().friday.at(f"{local_hour:02d}:{local_minute:02d}").do(self.generate_weekly_report).tag('weekly_report')
                    logger.info(f"Weekly reports scheduled for Friday 8:00 AM IST (enabled: {self.weekly_report_enabled}, local time: {local_hour:02d}:{local_minute:02d})")
                except Exception as e:
                    logger.error(f"Failed to schedule weekly report with IST timezone: {e}, falling back to interval")
                    schedule.every(self.weekly_report_interval).minutes.do(self.generate_weekly_report).tag('weekly_report')
            else:
                # Fallback: use interval if pytz not available
                schedule.every(self.weekly_report_interval).minutes.do(self.generate_weekly_report).tag('weekly_report')
                logger.warning(f"pytz not available, using interval-based weekly reports: {self.weekly_report_interval} minutes")
        else:
            logger.info("Weekly reports are disabled")
        
        # Schedule retry jobs for failed sends (every 15 minutes)
        schedule.every(15).minutes.do(self._retry_failed_reports).tag('retry_reports')
        
        # Initial check
        self.check_bot_statuses()
        
        # Check if we need to send reports on startup (if not already sent today/this week)
        if self.daily_report_enabled:
            today = datetime.now().strftime('%Y-%m-%d')
            if not self.db.check_email_sent('daily', today):
                # Check if it's past the scheduled time
                try:
                    hour, minute = self.daily_report_time.split(':')
                    hour = int(hour)
                    minute = int(minute)
                    now = datetime.now()
                    scheduled_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
                    if now >= scheduled_time:
                        logger.info("Daily report not sent today and past scheduled time, attempting to send...")
                        self.send_daily_report()
                except:
                    pass
        
        if self.weekly_report_enabled:
            # Check if weekly report needs to be sent (Friday 8 AM IST)
            if self.ist_tz:
                ist_now = datetime.now(self.ist_tz)
                if ist_now.weekday() == 4 and ist_now.hour >= 8:  # Friday, 8 AM or later
                    # Find Friday date
                    friday_date = ist_now.replace(hour=0, minute=0, second=0, microsecond=0)
                    friday_date_str = friday_date.strftime('%Y-%m-%d')
                    if not self.db.check_email_sent('weekly', friday_date_str):
                        logger.info("Weekly report not sent this week and it's Friday 8 AM+, attempting to send...")
                        self.generate_weekly_report()
        
        if self.weekly_report_interval <= 10:
            logger.info(f"Monitor started in TEST MODE: checking every 5 minutes, weekly reports every {self.weekly_report_interval} minutes.")
        else:
            logger.info(f"Monitor started in PRODUCTION MODE: checking every {self.check_interval} minutes, weekly reports on Friday 8 AM IST.")
        
        # Run scheduler
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def _retry_failed_reports(self):
        """Retry failed daily and weekly reports"""
        if self.daily_report_failed and self.daily_report_enabled:
            logger.info("Retrying failed daily report...")
            self.send_daily_report()
        
        if self.weekly_report_failed and self.weekly_report_enabled:
            logger.info("Retrying failed weekly report...")
            self.generate_weekly_report()

