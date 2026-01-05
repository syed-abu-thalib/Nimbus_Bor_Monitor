-- SQL script to reset total online time for specific bots
-- Run with: sudo sqlite3 /syed/nimbus_data_db/database.db < reset_bot_times.sql

-- For HSRPRPL0002 and HSRPRPL0005
-- This will delete old history and create new records to set total online time to 2:53:52

-- Step 1: Get robot IDs
-- SELECT robot_id, robot_name FROM bot_summary WHERE robot_name IN ('HSRPRPL0002', 'HSRPRPL0005');

-- Step 2: Delete old history for these bots (keeping only the most recent record)
DELETE FROM bot_status_history 
WHERE robot_id IN (
    SELECT robot_id FROM bot_summary WHERE robot_name IN ('HSRPRPL0002', 'HSRPRPL0005')
)
AND timestamp NOT IN (
    SELECT MAX(timestamp) FROM bot_status_history 
    WHERE robot_id IN (
        SELECT robot_id FROM bot_summary WHERE robot_name IN ('HSRPRPL0002', 'HSRPRPL0005')
    )
    GROUP BY robot_id
);

-- Step 3: Delete state changes for these bots
DELETE FROM bot_state_changes 
WHERE robot_id IN (
    SELECT robot_id FROM bot_summary WHERE robot_name IN ('HSRPRPL0002', 'HSRPRPL0005')
);

-- Step 4: Insert new history records to set online time to 2:53:52 (10532 seconds)
-- For each bot, we'll insert a record 2:53:52 before the most recent record

-- For HSRPRPL0002
INSERT INTO bot_status_history (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp)
SELECT 
    robot_id,
    robot_name,
    1,
    last_time_seen,
    agent_version,
    datetime(MAX(timestamp), '-10532 seconds')
FROM bot_status_history
WHERE robot_id = (SELECT robot_id FROM bot_summary WHERE robot_name = 'HSRPRPL0002')
GROUP BY robot_id;

-- For HSRPRPL0005
INSERT INTO bot_status_history (robot_id, robot_name, is_online, last_time_seen, agent_version, timestamp)
SELECT 
    robot_id,
    robot_name,
    1,
    last_time_seen,
    agent_version,
    datetime(MAX(timestamp), '-10532 seconds')
FROM bot_status_history
WHERE robot_id = (SELECT robot_id FROM bot_summary WHERE robot_name = 'HSRPRPL0005')
GROUP BY robot_id;

-- Verify the changes
SELECT 
    robot_name,
    COUNT(*) as history_count,
    MIN(timestamp) as earliest,
    MAX(timestamp) as latest
FROM bot_status_history
WHERE robot_id IN (
    SELECT robot_id FROM bot_summary WHERE robot_name IN ('HSRPRPL0002', 'HSRPRPL0005')
)
GROUP BY robot_id, robot_name;

