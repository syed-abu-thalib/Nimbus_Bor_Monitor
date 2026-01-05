"""
Email reporting functionality
Handles sending daily and weekly reports via email
"""

import smtplib
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from utils import format_timestamp, format_timedelta
from database import BotStatusDB

logger = logging.getLogger(__name__)


class EmailReporter:
    """Email reporting functionality"""
    
    def __init__(self, smtp_server: str, smtp_port: int, 
                 sender_email: str, sender_password: str,
                 daily_report_to: List[str], daily_report_cc: List[str] = None,
                 weekly_report_to: List[str] = None, weekly_report_cc: List[str] = None):
        """
        Initialize email reporter.
        
        Args:
            smtp_server: SMTP server address
            smtp_port: SMTP server port
            sender_email: Email address to send from
            sender_password: Email password (use app password for Gmail)
            daily_report_to: List of email addresses for daily reports (TO)
            daily_report_cc: List of email addresses for daily reports (CC)
            weekly_report_to: List of email addresses for weekly reports (TO)
            weekly_report_cc: List of email addresses for weekly reports (CC)
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.daily_report_to = daily_report_to or []
        self.daily_report_cc = daily_report_cc or []
        self.weekly_report_to = weekly_report_to or daily_report_to or []
        self.weekly_report_cc = weekly_report_cc or []
    
    def update_daily_recipients(self, to_list: List[str] = None, cc_list: List[str] = None):
        """
        Update daily report recipients at runtime.
        
        Args:
            to_list: List of email addresses for daily reports (TO), None to keep current
            cc_list: List of email addresses for daily reports (CC), None to keep current
        """
        if to_list is not None:
            self.daily_report_to = to_list or []
            logger.info(f"Updated daily report TO recipients: {', '.join(self.daily_report_to)}")
        if cc_list is not None:
            self.daily_report_cc = cc_list or []
            logger.info(f"Updated daily report CC recipients: {', '.join(self.daily_report_cc)}")
    
    def update_weekly_recipients(self, to_list: List[str] = None, cc_list: List[str] = None):
        """
        Update weekly report recipients at runtime.
        
        Args:
            to_list: List of email addresses for weekly reports (TO), None to keep current
            cc_list: List of email addresses for weekly reports (CC), None to keep current
        """
        if to_list is not None:
            self.weekly_report_to = to_list or []
            logger.info(f"Updated weekly report TO recipients: {', '.join(self.weekly_report_to)}")
        if cc_list is not None:
            self.weekly_report_cc = cc_list or []
            logger.info(f"Updated weekly report CC recipients: {', '.join(self.weekly_report_cc)}")
    
    def get_recipients(self) -> Dict[str, List[str]]:
        """
        Get current recipient configuration.
        
        Returns:
            Dictionary with current recipients for daily and weekly reports
        """
        return {
            'daily_report_to': self.daily_report_to.copy(),
            'daily_report_cc': self.daily_report_cc.copy(),
            'weekly_report_to': self.weekly_report_to.copy(),
            'weekly_report_cc': self.weekly_report_cc.copy()
        }
    
    def send_report(self, bots_data: List[Dict], db: BotStatusDB) -> bool:
        """
        Send daily bot status report via email.
        
        Args:
            bots_data: List of bot summary dictionaries
            db: Database instance for calculations
            
        Returns:
            True if email sent successfully, False otherwise
        """
        # Check if there are any recipients configured
        if not self.daily_report_to and not self.daily_report_cc:
            logger.warning("No daily report recipients configured. Skipping daily email.")
            return False
        
        try:
            report_date = datetime.now()
            yesterday = report_date - timedelta(days=1)
            
            report_entries = []
            for bot in bots_data:
                robot_id = bot['robot_id']
                robot_name = bot['robot_name']
                is_online = bot['is_online']
                last_time_seen = bot['last_time_seen']
                last_online_time = bot.get('last_online_time')
                agent_version = bot['agent_version'] or "N/A"
                
                # Calculate total online time: Current Time - Last Online Time
                # Last Online Time = time when bot transitioned from offline to online
                # This is historical and persistent across restarts (only updates on state transitions)
                if is_online and last_online_time:
                    # Bot is currently online: Current Time - Last Online Time
                    # This shows how long the bot has been online since it came online
                    try:
                        last_online_dt = datetime.fromisoformat(last_online_time)
                        total_online = report_date - last_online_dt
                        total_online_str = format_timedelta(total_online)
                    except Exception:
                        total_online_str = "N/A"
                elif not is_online and last_online_time:
                    # Bot is offline: Last Offline Time - Last Online Time (from database)
                    try:
                        last_online_dt = datetime.fromisoformat(last_online_time)
                        last_offline_time = db.get_last_offline_time(robot_id)
                        if last_offline_time and last_offline_time > last_online_dt:
                            total_online = last_offline_time - last_online_dt
                            total_online_str = format_timedelta(total_online)
                        else:
                            # Fallback: use last_updated if available
                            total_online_str = "00:00:00"
                    except Exception:
                        total_online_str = "00:00:00"
                else:
                    # No last_online_time recorded
                    total_online_str = "00:00:00"
                
                # Get offline since
                offline_since = None
                if not is_online:
                    offline_since = db.get_offline_since(robot_id)
                    if offline_since:
                        offline_since_str = offline_since.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        offline_since_str = "Unknown"
                else:
                    offline_since_str = "N/A (Online)"
                
                last_seen_date, last_seen_time = format_timestamp(last_time_seen)
                
                report_entries.append({
                    'robot_id': robot_id,
                    'robot_name': robot_name,
                    'is_online': is_online,
                    'last_seen_date': last_seen_date,
                    'last_seen_time': last_seen_time,
                    'total_online_str': total_online_str,
                    'offline_since_str': offline_since_str,
                    'agent_version': agent_version
                })
            
            # Sort: online bots first, then by name
            sorted_entries = sorted(
                report_entries,
                key=lambda b: (not b['is_online'], str(b['robot_name']).lower())
            )
            
            # Build plain-text report
            text_lines = []
            for entry in sorted_entries:
                status = "Online" if entry['is_online'] else "Offline"
                text_lines.append(f"Bot Name: {entry['robot_name']}")
                text_lines.append(f"  Status: {status}")
                if entry['last_seen_date'] == "Never":
                    text_lines.append("  Last Online: Never")
                else:
                    text_lines.append(f"  Last Online Date: {entry['last_seen_date']}")
                    text_lines.append(f"  Last Online Time: {entry['last_seen_time']}")
                text_lines.append(f"  Total Online Time (24h): {entry['total_online_str']}")
                text_lines.append(f"  Offline Since: {entry['offline_since_str']}")
                text_lines.append(f"  Agent Version: {entry['agent_version']}")
                text_lines.append("-" * 80)
            
            report_text = "\n".join(text_lines)
            
            # Build HTML table
            rows_html = []
            for entry in sorted_entries:
                status_text = "Online" if entry['is_online'] else "Offline"
                status_color = "#008000" if entry['is_online'] else "#FF0000"
                
                if entry['last_seen_date'] == "Never":
                    last_seen_display = "Never"
                else:
                    last_seen_display = (
                        f"Date: {entry['last_seen_date']}<br>"
                        f"Time: {entry['last_seen_time']}"
                    )
                
                rows_html.append(
                    f"<tr>"
                    f"<td>{entry['robot_name']}</td>"
                    f"<td style='color: {status_color}; font-weight: bold;'>{status_text}</td>"
                    f"<td>{last_seen_display}</td>"
                    f"<td>{entry['total_online_str']}</td>"
                    f"<td>{entry['offline_since_str']}</td>"
                    f"<td>{entry['agent_version']}</td>"
                    f"</tr>"
                )
            
            table_html = (
                "<html><body>"
                f"<h3>Nimbus Cloud Bot Status Report - {report_date.strftime('%Y-%m-%d')}</h3>"
                "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse;'>"
                "<thead><tr>"
                "<th>Bot Name</th><th>Status</th><th>Last Online Time</th>"
                "<th>Total Online Time (24h)</th><th>Offline Since</th><th>Agent Version</th>"
                "</tr></thead><tbody>"
                + "".join(rows_html) +
                "</tbody></table></body></html>"
            )
            
            # Create and send email
            msg = MIMEMultipart("alternative")
            msg['From'] = self.sender_email
            msg['To'] = ', '.join(self.daily_report_to)
            if self.daily_report_cc:
                msg['Cc'] = ', '.join(self.daily_report_cc)
            msg['Subject'] = f"Nimbus Cloud Bot Status Report - {report_date.strftime('%Y-%m-%d')}"
            
            msg.attach(MIMEText(report_text, 'plain'))
            msg.attach(MIMEText(table_html, 'html'))
            
            # Combine TO and CC recipients for sending
            all_recipients = self.daily_report_to + self.daily_report_cc
            
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg, to_addrs=all_recipients)
            
            recipients_str = ', '.join(self.daily_report_to)
            if self.daily_report_cc:
                recipients_str += f" (CC: {', '.join(self.daily_report_cc)})"
            logger.info(f"Daily report sent successfully to {recipients_str}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email report: {str(e)}")
            return False
    
    def send_weekly_report_email(self, excel_file_path: str, start_date: datetime, 
                                end_date: datetime, stats: List[Dict],
                                text_file_path: str = None,
                                attach_txt: bool = True,
                                attach_excel: bool = True) -> bool:
        """
        Send weekly report email with HTML table and optional attachments.
        
        Args:
            excel_file_path: Path to Excel file to attach
            start_date: Start of report period
            end_date: End of report period
            stats: List of bot statistics dictionaries
            text_file_path: Path to text file to attach
            attach_txt: Whether to attach text file
            attach_excel: Whether to attach Excel file
            
        Returns:
            True if email sent successfully, False otherwise
        """
        # Check if there are any recipients configured
        if not self.weekly_report_to and not self.weekly_report_cc:
            logger.warning("No weekly report recipients configured. Skipping weekly email.")
            return False
        
        try:
            msg = MIMEMultipart("alternative")
            msg['From'] = self.sender_email
            msg['To'] = ', '.join(self.weekly_report_to)
            if self.weekly_report_cc:
                msg['Cc'] = ', '.join(self.weekly_report_cc)
            msg['Subject'] = f"Nimbus Cloud Weekly Bot Report - {end_date.strftime('%Y-%m-%d')}"
            
            # Sort: online bots first, then by name
            sorted_stats = sorted(
                stats,
                key=lambda b: (b['current_status'] != "Online", str(b['robot_name']).lower())
            )
            
            # Build plain text report
            text_lines = [
                "Nimbus Cloud Bot Weekly Status Report",
                "=" * 80,
                f"Report Period: {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "=" * 80,
                ""
            ]
            
            for bot in sorted_stats:
                text_lines.extend([
                    f"Bot Name: {bot['robot_name']}",
                    f"  Status: {bot['current_status']}",
                    f"  Total Online Time: {bot['total_online_time']}",
                    f"  Offline Since: {bot['offline_since_str']}",
                    f"  Agent Version: {bot['agent_version']}",
                    f"  Power On Count: {bot['power_on_count']}",
                    f"  Power Off Count: {bot['power_off_count']}",
                    "-" * 80
                ])
            
            report_text = "\n".join(text_lines)
            
            # Build HTML table
            rows_html = []
            for bot in sorted_stats:
                status_text = bot['current_status']
                status_color = "#008000" if status_text == "Online" else "#FF0000"
                
                rows_html.append(
                    f"<tr>"
                    f"<td>{bot['robot_name']}</td>"
                    f"<td style='color: {status_color}; font-weight: bold;'>{status_text}</td>"
                    f"<td>{bot['total_online_time']}</td>"
                    f"<td>{bot['offline_since_str']}</td>"
                    f"<td>{bot['agent_version']}</td>"
                    f"<td>{bot['power_on_count']}</td>"
                    f"<td>{bot['power_off_count']}</td>"
                    f"</tr>"
                )
            
            # Determine which attachments will be sent
            attachments_sent = []
            if attach_txt and text_file_path and os.path.exists(text_file_path):
                attachments_sent.append(os.path.basename(text_file_path))
            if attach_excel and excel_file_path and os.path.exists(excel_file_path):
                attachments_sent.append(os.path.basename(excel_file_path))
            
            # Build attachment note for HTML
            if attachments_sent:
                attachment_note = f"<p><em>Detailed report{'s are' if len(attachments_sent) > 1 else ' is'} attached: {', '.join(attachments_sent)}</em></p>"
            else:
                attachment_note = "<p><em>No attachments included.</em></p>"
            
            table_html = (
                "<html><body>"
                f"<h3>Nimbus Cloud Bot Weekly Status Report - {end_date.strftime('%Y-%m-%d')}</h3>"
                f"<p><strong>Report Period:</strong> {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}</p>"
                f"<p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>"
                "<table border='1' cellpadding='5' cellspacing='0' style='border-collapse: collapse; width: 100%;'>"
                "<thead><tr style='background-color: #366092; color: white;'>"
                "<th>Bot Name</th><th>Status</th><th>Total Online Time</th>"
                "<th>Offline Since</th><th>Agent Version</th>"
                "<th>Power On Count</th><th>Power Off Count</th>"
                "</tr></thead><tbody>"
                + "".join(rows_html) +
                "</tbody></table>"
                + attachment_note +
                "</body></html>"
            )
            
            msg.attach(MIMEText(report_text, 'plain'))
            msg.attach(MIMEText(table_html, 'html'))
            
            # Attach text file if requested and available
            if attach_txt and text_file_path and os.path.exists(text_file_path):
                try:
                    with open(text_file_path, 'rb') as attachment:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {os.path.basename(text_file_path)}'
                    )
                    msg.attach(part)
                    logger.info(f"Text file attached: {os.path.basename(text_file_path)}")
                except Exception as e:
                    logger.warning(f"Failed to attach text file: {e}")
            
            # Attach Excel file if requested and available
            if attach_excel and excel_file_path and os.path.exists(excel_file_path):
                try:
                    with open(excel_file_path, 'rb') as attachment:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {os.path.basename(excel_file_path)}'
                    )
                    msg.attach(part)
                    logger.info(f"Excel file attached: {os.path.basename(excel_file_path)}")
                except Exception as e:
                    logger.warning(f"Failed to attach Excel file: {e}")
            
            # Combine TO and CC recipients for sending
            all_recipients = self.weekly_report_to + self.weekly_report_cc
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg, to_addrs=all_recipients)
            
            recipients_str = ', '.join(self.weekly_report_to)
            if self.weekly_report_cc:
                recipients_str += f" (CC: {', '.join(self.weekly_report_cc)})"
            
            attachment_str = f" with attachments: {', '.join(attachments_sent)}" if attachments_sent else " (no attachments)"
            logger.info(f"Weekly report email sent successfully to {recipients_str}{attachment_str}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send weekly report email: {str(e)}")
            return False

