#!/usr/bin/env python3
"""
Utility script to reset total online time for specific bots
Run with: sudo python3 reset_bot_time.py
"""

import sqlite3
import sys
import os
from datetime import datetime, timedelta
from config import load_config

def reset_bot_online_time(db_path: str, bot_name: str, target_time_str: str):
    """
    Reset total online time for a bot by adjusting history records.
    
    Args:
        db_path: Path to database
        bot_name: Name of the bot to reset
        target_time_str: Target time in HH:MM:SS format (e.g., "2:53:52")
    """
    # Parse target time
    parts = target_time_str.split(':')
    target_hours = int(parts[0])
    target_minutes = int(parts[1])
    target_seconds = int(parts[2])
    target_timedelta = timedelta(hours=target_hours, minutes=target_minutes, seconds=target_seconds)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Get robot_id for the bot name
        cursor.execute('SELECT robot_id FROM bot_summary WHERE robot_name = ?', (bot_name,))
        row = cursor.fetchone()
        
        if not row:
            print(f"Bot '{bot_name}' not found in database")
            return False
        
        robot_id = row[0]
        print(f"Found bot: {bot_name} (ID: {robot_id})")
        
        # Get the most recent record
        cursor.execute('''
            SELECT timestamp, is_online, robot_name, last_time_seen, agent_version
            FROM bot_status_history
            WHERE robot_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        ''', (robot_id,))
        
        most_recent = cursor.fetchone()
        
        if not most_recent:
            print(f"No history found for {bot_name}")
            return False
        
        most_recent_time = datetime.fromisoformat(most_recent[0])
        most_recent_online = bool(most_recent[1])
        robot_name = most_recent[2]
        last_time_seen = most_recent[3]
        agent_version = most_recent[4]
        
        print(f"Most recent record: {most_recent_time}")
        
        # Delete all old history records except the most recent
        cursor.execute('''
            DELETE FROM bot_status_history
            WHERE robot_id = ? AND timestamp != ?
        ''', (robot_id, most_recent_time.isoformat()))
        
        deleted_count = cursor.rowcount
        print(f"Deleted {deleted_count} old history records")
        
        # Delete from state_changes table
        cursor.execute('''
            DELETE FROM bot_state_changes
            WHERE robot_id = ?
        ''', (robot_id,))
        
        # Calculate start time (target_time before most recent)
        start_time = most_recent_time - target_timedelta
        
        # Insert a record at start_time (online)
        cursor.execute('''
            INSERT INTO bot_status_history
            (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp)
            VALUES (?, ?, 1, ?, ?, ?)
        ''', (robot_id, robot_name, last_time_seen, agent_version, start_time.isoformat()))
        
        conn.commit()
        print(f"Successfully reset online time for {bot_name} to {target_time_str}")
        print(f"  - Start time: {start_time}")
        print(f"  - End time: {most_recent_time}")
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"Error resetting time for {bot_name}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        config = load_config()
        db_path = config['db_path']
        
        # Check if database is writable
        if not os.access(db_path, os.W_OK):
            print(f"ERROR: Database file is not writable: {db_path}")
            print(f"File is owned by root. Please run with sudo:")
            print(f"  sudo python3 reset_bot_time.py")
            sys.exit(1)
        
        # Reset times for specified bots
        bots_to_reset = [
            ("HSRPRPL0002", "2:53:52"),
            ("HSRPRPL0005", "2:53:52")
        ]
        
        print("Resetting total online time for bots...")
        print("=" * 60)
        
        for bot_name, target_time in bots_to_reset:
            print(f"\nProcessing: {bot_name}")
            success = reset_bot_online_time(db_path, bot_name, target_time)
            if not success:
                print(f"Failed to reset {bot_name}")
        
        print("\n" + "=" * 60)
        print("Reset complete!")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
