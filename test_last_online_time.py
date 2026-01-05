#!/usr/bin/env python3
"""
Test script to verify last_online_time logic
Tests various scenarios to ensure last_online_time is updated correctly
"""

import sqlite3
import os
import tempfile
from datetime import datetime, timedelta
from database import BotStatusDB

def test_last_online_time_logic():
    """Test the last_online_time update logic"""
    
    # Create temporary database
    temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
    temp_db.close()
    db_path = temp_db.name
    
    try:
        db = BotStatusDB(db_path)
        robot_id = "TEST_ROBOT_001"
        robot_name = "TestBot"
        
        print("=" * 60)
        print("Testing last_online_time Logic")
        print("=" * 60)
        
        # Test 1: First time seeing bot, bot is online
        print("\n[Test 1] First time seeing bot, bot is ONLINE")
        db.save_bot_status(robot_id, robot_name, True, None, None)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        result = cursor.fetchone()
        conn.close()
        test1_time = result[0] if result else None
        print(f"  Result: last_online_time = {test1_time}")
        assert test1_time is not None, "FAIL: Should set last_online_time when bot first comes online"
        print("  ✓ PASS: last_online_time set correctly")
        
        # Test 2: Bot still online (should NOT update last_online_time)
        print("\n[Test 2] Bot still ONLINE (should keep original time)")
        import time
        time.sleep(1)  # Wait 1 second
        original_time = test1_time
        db.save_bot_status(robot_id, robot_name, True, None, None)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        result = cursor.fetchone()
        conn.close()
        test2_time = result[0] if result else None
        print(f"  Original: {original_time}")
        print(f"  Current:  {test2_time}")
        assert test2_time == original_time, f"FAIL: Should keep original time, got {test2_time}"
        print("  ✓ PASS: last_online_time preserved (not updated)")
        
        # Test 3: Bot goes offline (should keep last_online_time)
        print("\n[Test 3] Bot goes OFFLINE (should keep last_online_time)")
        db.save_bot_status(robot_id, robot_name, False, None, None)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        result = cursor.fetchone()
        conn.close()
        test3_time = result[0] if result else None
        print(f"  Result: last_online_time = {test3_time}")
        assert test3_time == original_time, f"FAIL: Should keep original time when offline"
        print("  ✓ PASS: last_online_time preserved when offline")
        
        # Test 4: Bot still offline (should keep last_online_time)
        print("\n[Test 4] Bot still OFFLINE (should keep last_online_time)")
        time.sleep(1)
        db.save_bot_status(robot_id, robot_name, False, None, None)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        result = cursor.fetchone()
        conn.close()
        test4_time = result[0] if result else None
        print(f"  Result: last_online_time = {test4_time}")
        assert test4_time == original_time, f"FAIL: Should keep original time"
        print("  ✓ PASS: last_online_time preserved")
        
        # Test 5: Bot comes back online (should UPDATE last_online_time)
        print("\n[Test 5] Bot comes back ONLINE (should UPDATE last_online_time)")
        time.sleep(1)
        db.save_bot_status(robot_id, robot_name, True, None, None)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        result = cursor.fetchone()
        conn.close()
        test5_time = result[0] if result else None
        print(f"  Previous: {original_time}")
        print(f"  New:      {test5_time}")
        assert test5_time != original_time, "FAIL: Should update last_online_time when bot comes back online"
        assert test5_time > original_time, "FAIL: New time should be later than original"
        print("  ✓ PASS: last_online_time updated when bot comes back online")
        
        # Test 6: Simulate restart - bot is online, service restarts
        print("\n[Test 6] Simulate RESTART - bot is online, service restarts")
        print("  (Creating new DB instance to simulate restart)")
        time.sleep(1)
        # Save current state
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        before_restart = cursor.fetchone()[0]
        conn.close()
        
        # Simulate restart by creating new DB instance (but same DB file)
        db2 = BotStatusDB(db_path)
        db2.save_bot_status(robot_id, robot_name, True, None, None)
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT last_online_time FROM bot_summary WHERE robot_id = ?', (robot_id,))
        after_restart = cursor.fetchone()[0]
        conn.close()
        
        print(f"  Before restart: {before_restart}")
        print(f"  After restart:  {after_restart}")
        assert after_restart == before_restart, "FAIL: Should preserve last_online_time across restart"
        print("  ✓ PASS: last_online_time preserved across restart")
        
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED! ✓")
        print("=" * 60)
        print("\nSummary:")
        print("- last_online_time is set when bot transitions offline->online")
        print("- last_online_time is preserved when bot stays online")
        print("- last_online_time is preserved when bot is offline")
        print("- last_online_time is preserved across service restarts")
        print("- last_online_time is updated when bot comes back online")
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # Cleanup
        if os.path.exists(db_path):
            os.unlink(db_path)
    
    return True

if __name__ == "__main__":
    success = test_last_online_time_logic()
    exit(0 if success else 1)

