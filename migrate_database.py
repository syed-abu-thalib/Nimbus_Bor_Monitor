#!/usr/bin/env python3
"""
Database Migration and Merge Tool for Nimbus Bot Monitor

This script provides two functions:
1. Backup database - Create a backup of the current database
2. Merge databases - Combine data from old and new databases

Usage:
    # Backup current database
    python3 migrate_database.py backup /path/to/database.db /path/to/backup.db

    # Merge old database into new database
    python3 migrate_database.py merge /path/to/old_database.db /path/to/new_database.db

    # Copy database (replace new with old, preserving old data)
    python3 migrate_database.py copy /path/to/old_database.db /path/to/new_database.db
"""

import sqlite3
import sys
import os
import shutil
from datetime import datetime
from typing import Optional


def backup_database(source_path: str, backup_path: str) -> bool:
    """
    Create a backup of the database.
    
    Args:
        source_path: Path to source database
        backup_path: Path where backup will be saved
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if not os.path.exists(source_path):
            print(f"ERROR: Source database not found: {source_path}")
            return False
        
        # Create backup directory if needed
        backup_dir = os.path.dirname(backup_path)
        if backup_dir and not os.path.exists(backup_dir):
            os.makedirs(backup_dir, exist_ok=True)
        
        # Copy database file
        shutil.copy2(source_path, backup_path)
        print(f"✓ Backup created: {backup_path}")
        print(f"  Source size: {os.path.getsize(source_path)} bytes")
        print(f"  Backup size: {os.path.getsize(backup_path)} bytes")
        return True
    except Exception as e:
        print(f"ERROR: Failed to create backup: {e}")
        return False


def copy_database(source_path: str, dest_path: str) -> bool:
    """
    Copy database from source to destination (replaces destination).
    This preserves all old data.
    
    Args:
        source_path: Path to source (old) database
        dest_path: Path to destination (new) database
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if not os.path.exists(source_path):
            print(f"ERROR: Source database not found: {source_path}")
            return False
        
        # Create destination directory if needed
        dest_dir = os.path.dirname(dest_path)
        if dest_dir and not os.path.exists(dest_dir):
            os.makedirs(dest_dir, exist_ok=True)
        
        # Backup destination if it exists
        if os.path.exists(dest_path):
            backup_name = f"{dest_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(dest_path, backup_name)
            print(f"✓ Backed up existing database to: {backup_name}")
        
        # Copy source to destination
        shutil.copy2(source_path, dest_path)
        print(f"✓ Database copied: {source_path} -> {dest_path}")
        print(f"  Source size: {os.path.getsize(source_path)} bytes")
        print(f"  Destination size: {os.path.getsize(dest_path)} bytes")
        return True
    except Exception as e:
        print(f"ERROR: Failed to copy database: {e}")
        return False


def merge_databases(old_db_path: str, new_db_path: str) -> bool:
    """
    Merge data from old database into new database.
    This preserves both old and new data.
    
    Args:
        old_db_path: Path to old database (source of historical data)
        new_db_path: Path to new database (will be updated with merged data)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        if not os.path.exists(old_db_path):
            print(f"ERROR: Old database not found: {old_db_path}")
            return False
        
        if not os.path.exists(new_db_path):
            print(f"ERROR: New database not found: {new_db_path}")
            print("Creating new database...")
            # Create directory if needed
            new_db_dir = os.path.dirname(new_db_path)
            if new_db_dir and not os.path.exists(new_db_dir):
                os.makedirs(new_db_dir, exist_ok=True)
            # Create empty database
            conn = sqlite3.connect(new_db_path)
            conn.close()
        
        # Connect to both databases
        old_conn = sqlite3.connect(old_db_path)
        new_conn = sqlite3.connect(new_db_path)
        
        old_cursor = old_conn.cursor()
        new_cursor = new_conn.cursor()
        
        print("Merging databases...")
        print(f"  Old database: {old_db_path}")
        print(f"  New database: {new_db_path}")
        print()
        
        # Ensure schema exists in new database
        print("Ensuring schema exists in new database...")
        try:
            # Create tables if they don't exist
            new_cursor.execute('''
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
            
            new_cursor.execute('''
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
            
            # Add last_online_time column if it doesn't exist
            try:
                new_cursor.execute('ALTER TABLE bot_summary ADD COLUMN last_online_time TEXT')
            except sqlite3.OperationalError:
                pass  # Column already exists
            
            new_cursor.execute('''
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
            
            new_cursor.execute('''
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
            
            new_conn.commit()
            print("  Schema created/verified")
        except Exception as e:
            print(f"  Warning: Schema creation issue: {e}")
        
        print()
        
        # 1. Merge bot_status_history
        print("Merging bot_status_history...")
        old_cursor.execute("SELECT COUNT(*) FROM bot_status_history")
        old_count = old_cursor.fetchone()[0]
        
        old_cursor.execute("SELECT robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp FROM bot_status_history")
        merged_count = 0
        skipped_count = 0
        
        for row in old_cursor.fetchall():
            robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp = row
            try:
                # Use INSERT OR IGNORE to skip duplicates (same robot_id + timestamp)
                new_cursor.execute('''
                    INSERT OR IGNORE INTO bot_status_history 
                    (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp))
                merged_count += 1
            except sqlite3.OperationalError:
                # Table might not exist yet, will be created by BotStatusDB
                pass
            except Exception as e:
                skipped_count += 1
        
        print(f"  Merged {merged_count} records, skipped {skipped_count} duplicates")
        
        # 2. Merge bot_summary (keep most recent for each robot_id)
        print("Merging bot_summary...")
        old_cursor.execute("SELECT COUNT(*) FROM bot_summary")
        old_summary_count = old_cursor.fetchone()[0]
        
        old_cursor.execute("SELECT robot_id, robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated FROM bot_summary")
        merged_summary_count = 0
        
        for row in old_cursor.fetchall():
            robot_id, robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated = row
            try:
                # Check if robot exists in new database
                new_cursor.execute("SELECT last_updated FROM bot_summary WHERE robot_id = ?", (robot_id,))
                existing = new_cursor.fetchone()
                
                if existing:
                    # Keep the most recent one
                    existing_updated = existing[0]
                    if last_updated > existing_updated:
                        # Old database has more recent data
                        new_cursor.execute('''
                            UPDATE bot_summary SET
                                robot_name = ?, is_online = ?, last_time_seen = ?,
                                last_online_time = ?, agent_version = ?, last_updated = ?
                            WHERE robot_id = ?
                        ''', (robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated, robot_id))
                        merged_summary_count += 1
                else:
                    # Insert new robot
                    new_cursor.execute('''
                        INSERT INTO bot_summary 
                        (robot_id, robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (robot_id, robot_name, is_online, last_time_seen, last_online_time, agent_version, last_updated))
                    merged_summary_count += 1
            except sqlite3.OperationalError:
                # Table might not exist yet
                pass
        
        print(f"  Merged {merged_summary_count} summary records")
        
        # 3. Merge bot_state_changes
        print("Merging bot_state_changes...")
        old_cursor.execute("SELECT COUNT(*) FROM bot_state_changes")
        old_state_count = old_cursor.fetchone()[0]
        
        old_cursor.execute("SELECT robot_id, robot_name, previous_state, new_state, timestamp FROM bot_state_changes")
        merged_state_count = 0
        
        for row in old_cursor.fetchall():
            robot_id, robot_name, previous_state, new_state, timestamp = row
            try:
                new_cursor.execute('''
                    INSERT OR IGNORE INTO bot_state_changes 
                    (robot_id, robot_name, previous_state, new_state, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (robot_id, robot_name, previous_state, new_state, timestamp))
                merged_state_count += 1
            except sqlite3.OperationalError:
                pass
        
        print(f"  Merged {merged_state_count} state change records")
        
        # 4. Merge email_send_history
        print("Merging email_send_history...")
        old_cursor.execute("SELECT COUNT(*) FROM email_send_history")
        old_email_count = old_cursor.fetchone()[0]
        
        old_cursor.execute("SELECT report_type, report_date, sent_at, status, recipients_to, recipients_cc, attachments, error_message FROM email_send_history")
        merged_email_count = 0
        
        for row in old_cursor.fetchall():
            report_type, report_date, sent_at, status, recipients_to, recipients_cc, attachments, error_message = row
            try:
                new_cursor.execute('''
                    INSERT OR IGNORE INTO email_send_history 
                    (report_type, report_date, sent_at, status, recipients_to, recipients_cc, attachments, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (report_type, report_date, sent_at, status, recipients_to, recipients_cc, attachments, error_message))
                merged_email_count += 1
            except sqlite3.OperationalError:
                pass
        
        print(f"  Merged {merged_email_count} email history records")
        
        # Commit changes
        new_conn.commit()
        
        # Get final counts
        new_cursor.execute("SELECT COUNT(*) FROM bot_status_history")
        final_history_count = new_cursor.fetchone()[0]
        new_cursor.execute("SELECT COUNT(*) FROM bot_summary")
        final_summary_count = new_cursor.fetchone()[0]
        
        old_conn.close()
        new_conn.close()
        
        print()
        print("=" * 50)
        print("Merge completed successfully!")
        print("=" * 50)
        print(f"Final counts in merged database:")
        print(f"  bot_status_history: {final_history_count} records")
        print(f"  bot_summary: {final_summary_count} records")
        print(f"  bot_state_changes: {merged_state_count} records")
        print(f"  email_send_history: {merged_email_count} records")
        
        return True
        
    except Exception as e:
        print(f"ERROR: Failed to merge databases: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == "backup":
        if len(sys.argv) != 4:
            print("Usage: python3 migrate_database.py backup <source_db> <backup_db>")
            sys.exit(1)
        success = backup_database(sys.argv[2], sys.argv[3])
        sys.exit(0 if success else 1)
    
    elif command == "copy":
        if len(sys.argv) != 4:
            print("Usage: python3 migrate_database.py copy <old_db> <new_db>")
            print("  This replaces new_db with old_db (preserves old data, loses new data)")
            sys.exit(1)
        success = copy_database(sys.argv[2], sys.argv[3])
        sys.exit(0 if success else 1)
    
    elif command == "merge":
        if len(sys.argv) != 4:
            print("Usage: python3 migrate_database.py merge <old_db> <new_db>")
            print("  This merges old_db data into new_db (preserves both old and new data)")
            sys.exit(1)
        success = merge_databases(sys.argv[2], sys.argv[3])
        sys.exit(0 if success else 1)
    
    else:
        print(f"Unknown command: {command}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()

