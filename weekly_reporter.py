"""
Weekly report generation
Generates text and Excel reports for weekly bot statistics
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Tuple

from database import BotStatusDB

logger = logging.getLogger(__name__)


class WeeklyReportGenerator:
    """Generate weekly reports in text and Excel formats"""
    
    def __init__(self, report_dir: str = "reports"):
        """
        Initialize weekly report generator.
        
        Args:
            report_dir: Directory to save reports
        """
        self.report_dir = report_dir
        os.makedirs(self.report_dir, exist_ok=True)
    
    def generate_weekly_report(self, db: BotStatusDB, start_date: datetime, 
                               end_date: datetime, use_all_data: bool = True) -> Tuple[str, str]:
        """
        Generate weekly report and return paths to text and Excel files.
        
        Args:
            db: Database instance
            start_date: Start of report period (for display)
            end_date: End of report period (for display)
            use_all_data: If True, include ALL historical data from database
            
        Returns:
            Tuple of (text_file_path, excel_file_path)
        """
        stats = db.get_weekly_statistics(start_date, end_date, use_all_data=use_all_data)
        
        # Sort: online bots first, then by bot name (ascending)
        stats = sorted(
            stats,
            key=lambda x: (x['current_status'] != "Online", str(x['robot_name']).lower())
        )
        
        # Generate reports
        text_file = self._generate_text_report(stats, start_date, end_date)
        excel_file = self._generate_excel_report(stats, start_date, end_date)
        
        return text_file, excel_file
    
    def _generate_text_report(self, stats: List[Dict], start_date: datetime, 
                             end_date: datetime) -> str:
        """
        Generate text file report.
        
        Args:
            stats: List of bot statistics dictionaries
            start_date: Start of report period
            end_date: End of report period
            
        Returns:
            Path to generated text file
        """
        filename = f"weekly_{end_date.strftime('%Y%m%d')}.txt"
        filepath = os.path.join(self.report_dir, filename)
        
        with open(filepath, 'w') as f:
            f.write("=" * 80 + "\n")
            f.write("NIMBUS CLOUD BOT WEEKLY STATUS REPORT\n")
            f.write("=" * 80 + "\n")
            f.write(f"Report Period: {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")
            
            for bot in stats:
                f.write(f"Bot Name: {bot['robot_name']}\n")
                f.write(f"  Status: {bot['current_status']}\n")
                f.write(f"  Total Online Time: {bot['total_online_time']}\n")
                f.write(f"  Offline Since: {bot['offline_since_str']}\n")
                f.write(f"  Agent Version: {bot['agent_version']}\n")
                f.write(f"  Power On Count: {bot['power_on_count']}\n")
                f.write(f"  Power Off Count: {bot['power_off_count']}\n")
                
                # Optional session journal: list each online session with on/off times and duration
                sessions = bot.get('sessions') or []
                if sessions:
                    f.write("  Sessions:\n")
                    for idx, session in enumerate(sessions, 1):
                        start = session.get('start', 'N/A')
                        end = session.get('end', 'N/A')
                        duration = session.get('duration', 'N/A')
                        f.write(f"    {idx}. ON: {start}  OFF: {end}  Session Time: {duration}\n")
                
                f.write("-" * 80 + "\n")
        
        logger.info(f"Text report generated: {filepath}")
        return filepath
    
    def _generate_excel_report(self, stats: List[Dict], start_date: datetime, 
                               end_date: datetime) -> str:
        """
        Generate Excel file report.
        
        Args:
            stats: List of bot statistics dictionaries
            start_date: Start of report period
            end_date: End of report period
            
        Returns:
            Path to generated Excel file, or empty string if failed
        """
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            
            filename = f"weekly_{end_date.strftime('%Y%m%d')}.xlsx"
            filepath = os.path.join(self.report_dir, filename)
            
            wb = Workbook()
            ws = wb.active
            ws.title = "Weekly Bot Status"
            
            # Header style
            header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")
            
            # Headers
            headers = [
                "Bot Name", "Status", "Total Online Time",
                "Offline Since", "Agent Version", "Power On Count", "Power Off Count"
            ]
            ws.append(headers)
            
            # Style header row
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Add data rows
            for bot in stats:
                row = [
                    bot['robot_name'],
                    bot['current_status'],
                    bot['total_online_time'],
                    bot['offline_since_str'],
                    bot['agent_version'],
                    bot['power_on_count'],
                    bot['power_off_count']
                ]
                ws.append(row)
                
                # Color status cells
                status_cell = ws.cell(row=ws.max_row, column=2)
                if bot['current_status'] == "Online":
                    status_cell.fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")
                else:
                    status_cell.fill = PatternFill(start_color="FFB6C1", end_color="FFB6C1", fill_type="solid")
            
            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                ws.column_dimensions[column_letter].width = adjusted_width
            
            # Add summary info
            ws.insert_rows(1, 3)
            ws['A1'] = "NIMBUS CLOUD BOT WEEKLY STATUS REPORT"
            ws['A1'].font = Font(bold=True, size=14)
            ws['A2'] = f"Report Period: {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}"
            ws['A3'] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            wb.save(filepath)
            logger.info(f"Excel report generated: {filepath}")
            return filepath
            
        except ImportError:
            logger.warning("openpyxl not available, skipping Excel report generation")
            return ""
        except Exception as e:
            logger.error(f"Failed to generate Excel report: {str(e)}")
            return ""

