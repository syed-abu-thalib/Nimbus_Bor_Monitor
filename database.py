"""
Database operations for bot status tracking
Handles SQLite database interactions
"""

import sqlite3
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from utils import format_timestamp, format_timedelta

logger = logging.getLogger(__name__)


class BotStatusDB:
    """Database operations for bot status tracking"""
    
    def __init__(self, db_path: str):
        """
        Initialize database connection and schema.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_db_directory()
        self._init_database()
    
    def _ensure_db_directory(self):
        """Create database directory if it doesn't exist"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            logger.info(f"Created database directory: {db_dir}")
        else:
            logger.debug(f"Database directory already exists: {db_dir}")
    
    def _init_database(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Bot status history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                robot_id TEXT NOT NULL,
                robot_name TEXT NOT NULL,
                is_online INTEGER NOT NULL,
                last_time_seen TEXT,
                agent_version TEXT,
                timestamp TEXT NOT NULL,
                UNIQUE(robot_id, timestamp)
            )
        ''')
        
        # Bot summary table for quick lookups
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_summary (
                robot_id TEXT PRIMARY KEY,
                robot_name TEXT NOT NULL,
                is_online INTEGER NOT NULL,
                last_time_seen TEXT,
                last_online_time TEXT,
                agent_version TEXT,
                last_updated TEXT NOT NULL
            )
        ''')
        
        # Add last_online_time column if it doesn't exist (for existing databases)
        try:
            cursor.execute('ALTER TABLE bot_summary ADD COLUMN last_online_time TEXT')
        except sqlite3.OperationalError:
            pass  # Column already exists
        
        # State changes table to track on/off transitions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_state_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                robot_id TEXT NOT NULL,
                robot_name TEXT NOT NULL,
                previous_state INTEGER NOT NULL,
                new_state INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                UNIQUE(robot_id, timestamp)
            )
        ''')
        
        # Create indexes
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_robot_id_timestamp 
            ON bot_status_history(robot_id, timestamp)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_state_changes_robot_timestamp 
            ON bot_state_changes(robot_id, timestamp)
        ''')
        
        # Email send history table to track sent emails
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS email_send_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                report_type TEXT NOT NULL,
                report_date TEXT NOT NULL,
                sent_at TEXT NOT NULL,
                status TEXT NOT NULL,
                recipients_to TEXT,
                recipients_cc TEXT,
                attachments TEXT,
                error_message TEXT,
                UNIQUE(report_type, report_date, status)
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_email_send_type_date 
            ON email_send_history(report_type, report_date)
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
    
    def save_bot_status(self, robot_id: str, robot_name: str, is_online: bool, 
                       last_time_seen: Optional[str], agent_version: Optional[str]):
        """
        Save bot status to database and track state changes.
        
        Args:
            robot_id: Unique robot identifier
            robot_name: Robot name
            is_online: Online status (True/False)
            last_time_seen: Last seen timestamp
            agent_version: Agent version string
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        try:
            # Get previous state from summary
            cursor.execute('SELECT is_online, last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
            prev_row = cursor.fetchone()
            previous_state = prev_row[0] if prev_row else None
            prev_last_online_time = prev_row[1] if prev_row and prev_row[1] else None
            
            # Determine last_online_time based on state transitions
            # Only update when bot transitions from offline to online (or first time online)
            # This makes last_online_time historical and persistent across restarts
            current_state = 1 if is_online else 0
            state_changed = previous_state is not None and previous_state != current_state
            
            if is_online:
                if previous_state is None or previous_state == 0:
                    # Bot just came online (first time or transition from offline to online)
                    last_online_time = timestamp
                    logger.info(f"Bot {robot_name} came online at {timestamp} - updating last_online_time")
                else:
                    # Bot was already online - keep the original last_online_time (historical)
                    last_online_time = prev_last_online_time
            else:
                # Bot is offline - keep previous last_online_time (or None if never online)
                last_online_time = prev_last_online_time
            
            # Insert into history
            cursor.execute('''
                INSERT OR REPLACE INTO bot_status_history 
                (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (robot_id, robot_name, 1 if is_online else 0, last_time_seen, 
                  agent_version, timestamp))
            
            # Update summary
            cursor.execute('''
                INSERT OR REPLACE INTO bot_summary 
                (robot_id, robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (robot_id, robot_name, 1 if is_online else 0, last_time_seen, 
                  last_online_time, agent_version, timestamp))
            
            # Track state change if status changed
            if state_changed:
                cursor.execute('''
                    INSERT INTO bot_state_changes 
                    (robot_id, robot_name, previous_state, new_state, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (robot_id, robot_name, previous_state, current_state, timestamp))
                logger.info(f"State change detected for {robot_name}: {'Online' if previous_state else 'Offline'} -> {'Online' if is_online else 'Offline'}")
            
            conn.commit()
            logger.debug(f"Saved status for bot {robot_name} ({robot_id})")
        except Exception as e:
            logger.error(f"Failed to save bot status: {str(e)}")
            conn.rollback()
        finally:
            conn.close()
    
    def get_all_bots_summary(self) -> List[Dict]:
        """
        Get current summary of all bots.
        
        Returns:
            List of bot summary dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM bot_summary ORDER BY robot_name')
        rows = cursor.fetchall()
        
        bots = []
        for row in rows:
            # sqlite3.Row doesn't have .get(), use try/except or check keys
            last_online_time = None
            try:
                # Try to access the column (may not exist in old databases)
                if 'last_online_time' in row.keys():
                    last_online_time = row['last_online_time']
            except (KeyError, IndexError):
                pass  # Column doesn't exist, use None
            
            bots.append({
                'robot_id': row['robot_id'],
                'robot_name': row['robot_name'],
                'is_online': bool(row['is_online']),
                'last_time_seen': row['last_time_seen'],
                'last_online_time': last_online_time,
                'agent_version': row['agent_version'],
                'last_updated': row['last_updated']
            })
        
        conn.close()
        return bots
    
    def calculate_online_time(self, robot_id: str, start_date: datetime, 
                             end_date: datetime) -> timedelta:
        """
        Calculate total online time for a robot in the given period.
        
        Args:
            robot_id: Unique robot identifier
            start_date: Start of time period
            end_date: End of time period
            
        Returns:
            Total online time as timedelta
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp, is_online 
            FROM bot_status_history 
            WHERE robot_id = ? AND timestamp >= ? AND timestamp <= ?
            ORDER BY timestamp
        ''', (robot_id, start_date.isoformat(), end_date.isoformat()))
        
        rows = cursor.fetchall()
        conn.close()
        
        if not rows:
            return timedelta(0)
        
        total_online = timedelta(0)
        prev_time = start_date
        prev_online = False
        
        for row in rows:
            current_time = datetime.fromisoformat(row[0])
            is_online = bool(row[1])
            
            if prev_online:
                total_online += current_time - prev_time
            
            prev_time = current_time
            prev_online = is_online
        
        # Handle time until end_date
        if prev_online:
            total_online += end_date - prev_time
        
        return total_online
    
    def get_offline_since(self, robot_id: str) -> Optional[datetime]:
        """
        Get when the bot went offline (last online timestamp).
        
        Args:
            robot_id: Unique robot identifier
            
        Returns:
            Datetime of last online status or None
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT timestamp FROM bot_status_history 
            WHERE robot_id = ? AND is_online = 1
            ORDER BY timestamp DESC
            LIMIT 1
        ''', (robot_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return datetime.fromisoformat(row[0])
        return None
    
    def get_last_offline_time(self, robot_id: str) -> Optional[datetime]:
        """
        Get when the bot last went offline (timestamp of most recent offline record).
        
        Args:
            robot_id: Unique robot identifier
            
        Returns:
            Datetime when bot last went offline, or None if never offline
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get the most recent offline record (when it went offline)
        cursor.execute('''
            SELECT timestamp FROM bot_status_history 
            WHERE robot_id = ? AND is_online = 0
            ORDER BY timestamp DESC
            LIMIT 1
        ''', (robot_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return datetime.fromisoformat(row[0])
        return None
    
    def get_weekly_statistics(self, start_date: datetime, end_date: datetime, 
                             use_all_data: bool = False) -> List[Dict]:
        """
        Get weekly statistics for all bots including on/off counts and durations.
        
        Args:
            start_date: Start of period (used for report period display)
            end_date: End of period (used for report period display)
            use_all_data: If True, query ALL historical data regardless of period
            
        Returns:
            List of bot statistics dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get all unique bots
        cursor.execute('SELECT DISTINCT robot_id, robot_name FROM bot_summary ORDER BY robot_name')
        bots = cursor.fetchall()
        
        results = []
        
        for robot_id, robot_name in bots:
            # Get status history - use all data if requested, otherwise filter by period
            if use_all_data:
                cursor.execute('''
                    SELECT timestamp, is_online
                    FROM bot_status_history
                    WHERE robot_id = ?
                    ORDER BY timestamp
                ''', (robot_id,))
            else:
                cursor.execute('''
                    SELECT timestamp, is_online
                    FROM bot_status_history
                    WHERE robot_id = ? AND timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp
                ''', (robot_id, start_date.isoformat(), end_date.isoformat()))
            
            history = cursor.fetchall()
            
            # Calculate power on/off counts from history
            power_on_count = 0
            power_off_count = 0
            # Session journal: list of (start, end, duration) for each online session
            sessions = []
            
            if history:
                prev_online = None
                # Determine initial previous state for counting transitions
                for row in history:
                    current_online = bool(row[1])
                    if prev_online is not None:
                        if not prev_online and current_online:
                            power_on_count += 1
                        elif prev_online and not current_online:
                            power_off_count += 1
                    prev_online = current_online
            
            # Calculate total online and offline time
            total_online = timedelta(0)
            total_offline = timedelta(0)
            
            if history:
                first_time = datetime.fromisoformat(history[0][0])
                prev_time = first_time if use_all_data else max(start_date, first_time)
                prev_online = bool(history[0][1])
                
                # For session journal, track when a bot goes online and offline
                session_start = None
                if prev_online:
                    # Bot already online at the first record
                    session_start = prev_time
                
                for row in history:
                    current_time = datetime.fromisoformat(row[0])
                    is_online = bool(row[1])
                    
                    if use_all_data or (current_time >= start_date and current_time <= end_date):
                        time_diff = current_time - prev_time
                        if time_diff.total_seconds() > 0:
                            if prev_online:
                                total_online += time_diff
                            else:
                                total_offline += time_diff
                    
                    # Session boundaries for journal
                    if not prev_online and is_online:
                        # Transition: offline -> online
                        session_start = current_time
                    elif prev_online and not is_online and session_start is not None:
                        # Transition: online -> offline, close session
                        session_end = current_time
                        duration = session_end - session_start
                        sessions.append({
                            'start': session_start,
                            'end': session_end,
                            'duration': duration
                        })
                        session_start = None
                    
                    prev_time = current_time
                    prev_online = is_online
                
                # Handle time from last record to end of period / now
                if use_all_data:
                    tail_end = datetime.now()
                else:
                    tail_end = end_date
                
                if tail_end > prev_time:
                    time_diff = tail_end - prev_time
                    if prev_online:
                        total_online += time_diff
                    else:
                        total_offline += time_diff
                
                # If bot is still online at the end of the period, close the session to tail_end
                if prev_online and session_start is not None:
                    session_end = tail_end
                    duration = session_end - session_start
                    sessions.append({
                        'start': session_start,
                        'end': session_end,
                        'duration': duration
                    })
            else:
                cursor.execute('SELECT is_online FROM bot_summary WHERE robot_id = ?', (robot_id,))
                row = cursor.fetchone()
                if row:
                    is_online = bool(row[0])
                    if is_online:
                        total_online = end_date - start_date
                    else:
                        total_offline = end_date - start_date
            
            # Format durations (for historical calculation - keeping for power on/off counts)
            total_offline_str = format_timedelta(total_offline)
            
            # Get current status and additional info
            cursor.execute('SELECT is_online, last_time_seen, last_online_time, agent_version FROM bot_summary WHERE robot_id = ?', (robot_id,))
            row = cursor.fetchone()
            current_status = "Online" if (row and bool(row[0])) else "Offline"
            last_time_seen = row[1] if row else None
            last_online_time = row[2] if row else None
            agent_version = row[3] if row else None
            
            # Calculate total online time: Current Time - Last Online Time
            if current_status == "Online" and last_online_time:
                # Bot is currently online: Current Time - Last Online Time
                try:
                    last_online_dt = datetime.fromisoformat(last_online_time)
                    total_online = end_date - last_online_dt
                except Exception:
                    total_online = timedelta(0)
            elif current_status == "Offline" and last_online_time:
                # Bot is offline: Last Offline Time - Last Online Time (from database)
                try:
                    last_online_dt = datetime.fromisoformat(last_online_time)
                    last_offline_time = self.get_last_offline_time(robot_id)
                    if last_offline_time and last_offline_time > last_online_dt:
                        total_online = last_offline_time - last_online_dt
                    else:
                        total_online = timedelta(0)
                except Exception:
                    total_online = timedelta(0)
            else:
                # No last_online_time recorded
                total_online = timedelta(0)
            
            total_online_str = format_timedelta(total_online)
            
            # Format last time seen
            last_seen_date, last_seen_time = format_timestamp(last_time_seen)
            
            # Get offline since if offline
            offline_since_str = "N/A (Online)"
            if not (row and bool(row[0])):
                offline_since = self.get_offline_since(robot_id)
                if offline_since:
                    offline_since_str = offline_since.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    offline_since_str = "Unknown"
            
            # Format agent version
            agent_version_str = agent_version if agent_version else "N/A"
            if isinstance(agent_version_str, str) and agent_version_str.startswith('{'):
                try:
                    import json
                    agent_dict = json.loads(agent_version_str)
                    agent_version_str = str(agent_dict)
                except:
                    pass
            
            # Convert session journal to serializable format (strings)
            session_entries = []
            for s in sessions:
                try:
                    start_str = s['start'].strftime('%Y-%m-%d %H:%M:%S')
                    end_str = s['end'].strftime('%Y-%m-%d %H:%M:%S') if s['end'] else 'ONGOING'
                    duration_str = format_timedelta(s['duration'])
                    session_entries.append({
                        'start': start_str,
                        'end': end_str,
                        'duration': duration_str
                    })
                except Exception:
                    continue
            
            results.append({
                'robot_id': robot_id,
                'robot_name': robot_name,
                'current_status': current_status,
                'last_time_seen': last_time_seen,
                'last_seen_date': last_seen_date,
                'last_seen_time': last_seen_time,
                'power_on_count': power_on_count,
                'power_off_count': power_off_count,
                'total_online_time': total_online_str,
                'total_offline_time': total_offline_str,
                'offline_since_str': offline_since_str,
                'agent_version': agent_version_str,
                'total_online_seconds': total_online.total_seconds(),
                'total_offline_seconds': total_offline.total_seconds(),
                'sessions': session_entries
            })
        
        conn.close()
        return results
    
    def check_email_sent(self, report_type: str, report_date: str) -> bool:
        """
        Check if email was successfully sent for a given report type and date.
        
        Args:
            report_type: 'daily' or 'weekly'
            report_date: Date string in YYYY-MM-DD format
            
        Returns:
            True if email was successfully sent, False otherwise
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*) FROM email_send_history 
            WHERE report_type = ? AND report_date = ? AND status = 'success'
        ''', (report_type, report_date))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count > 0
    
    def record_email_sent(self, report_type: str, report_date: str, 
                         status: str, recipients_to: List[str] = None,
                         recipients_cc: List[str] = None, 
                         attachments: List[str] = None,
                         error_message: str = None):
        """
        Record email send attempt in database.
        
        Args:
            report_type: 'daily' or 'weekly'
            report_date: Date string in YYYY-MM-DD format
            status: 'success' or 'failed'
            recipients_to: List of TO recipients
            recipients_cc: List of CC recipients
            attachments: List of attachment filenames
            error_message: Error message if status is 'failed'
        """
        import json
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        try:
            # Convert lists to JSON strings
            recipients_to_json = json.dumps(recipients_to or [])
            recipients_cc_json = json.dumps(recipients_cc or [])
            attachments_json = json.dumps(attachments or [])
            
            # Insert or update (if same type/date/status exists, update timestamp)
            cursor.execute('''
                INSERT OR REPLACE INTO email_send_history 
                (report_type, report_date, sent_at, status, recipients_to, 
                 recipients_cc, attachments, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (report_type, report_date, timestamp, status, 
                  recipients_to_json, recipients_cc_json, attachments_json, error_message))
            
            conn.commit()
            logger.info(f"Recorded email send: {report_type} for {report_date} - {status}")
        except Exception as e:
            logger.error(f"Failed to record email send: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def get_email_history(self, report_type: str = None, limit: int = 50) -> List[Dict]:
        """
        Get email send history.
        
        Args:
            report_type: Filter by 'daily' or 'weekly' (None for all)
            limit: Maximum number of records to return
            
        Returns:
            List of email history dictionaries
        """
        import json
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if report_type:
            cursor.execute('''
                SELECT * FROM email_send_history 
                WHERE report_type = ?
                ORDER BY sent_at DESC
                LIMIT ?
            ''', (report_type, limit))
        else:
            cursor.execute('''
                SELECT * FROM email_send_history 
                ORDER BY sent_at DESC
                LIMIT ?
            ''', (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        
        history = []
        for row in rows:
            history.append({
                'id': row['id'],
                'report_type': row['report_type'],
                'report_date': row['report_date'],
                'sent_at': row['sent_at'],
                'status': row['status'],
                'recipients_to': json.loads(row['recipients_to'] or '[]'),
                'recipients_cc': json.loads(row['recipients_cc'] or '[]'),
                'attachments': json.loads(row['attachments'] or '[]'),
                'error_message': row['error_message']
            })
        
        return history

