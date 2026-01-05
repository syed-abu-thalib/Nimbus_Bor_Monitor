<<<<<<< HEAD
# Nimbus Cloud Bot Status Monitor

A comprehensive Python application that continuously monitors bot status in Nimbus Cloud, stores historical data in SQLite database, and sends automated email reports with detailed statistics.

## Features

### Core Functionality
- **Continuous Monitoring**: Checks bot status at configurable intervals (default: 5 minutes)
- **Parallel Processing**: Uses multi-threading to process multiple bots simultaneously (10x faster)
- **Database Storage**: Stores complete bot status history in SQLite database
- **State Change Tracking**: Automatically tracks and records bot power on/off transitions

### Reporting Features
- **Daily Email Reports**: HTML table format with color-coded status
  - Bot name, status (Online/Offline), last online time, total online time (24h), offline since, agent version
  - Online bots listed first, sorted alphabetically
  - Status colors: Green for Online, Red for Offline

- **Weekly Reports**: Comprehensive statistics with Excel attachment
  - Text file report (`.txt`)
  - Excel file report (`.xlsx`) with formatted tables
  - Email with HTML table and Excel attachment
  - Includes: Bot name, status, total online time, offline since, agent version, power on count, power off count
  - Uses ALL historical data from database (not just the period)

### Performance Optimizations
- **Parallel Bot Processing**: Processes up to 10 bots concurrently
- **Efficient Database Queries**: Indexed tables for fast lookups
- **Smart State Tracking**: Only records state changes, reducing database size

## Installation

### Prerequisites
- Python 3.7+
- SQLite3
- Internet connection for API access

### Step 1: Install Dependencies

**Using apt (recommended for system packages):**
```bash
sudo apt install python3-requests python3-schedule python3-openpyxl
```

**Or using pip (if virtual environment is used):**
```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment

Copy the example configuration file:
```bash
cp config.example.env .env
```

Edit `.env` with your settings:
```env
# Nimbus Cloud API Configuration
NIMBUS_BASE_URL=https://api.cognimbus.com/apigateway
NIMBUS_USER_TOKEN=your_api_token_here

# Database Configuration
DB_PATH=/syed/nimbus_data_db/database.db

# Monitoring Configuration
CHECK_INTERVAL_MINUTES=5
WEEKLY_REPORT_INTERVAL_MINUTES=5  # 5 for testing, 10080 for weekly (7 days * 24 * 60)

# Report Configuration
REPORT_DIR=reports

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your_email@gmail.com
SENDER_PASSWORD=your_app_password_here  # Use Gmail App Password
RECIPIENT_EMAIL=recipient@example.com
```

### Step 3: Gmail Setup (if using Gmail)

1. Enable **2-Step Verification** on your Google account
2. Generate an **App Password**:
   - Go to Google Account → Security → App passwords
   - Select "Mail" and "Other (Custom name)"
   - Copy the 16-character password
3. Use this password in `SENDER_PASSWORD` (no spaces)

## Usage

### Run the Monitor

```bash
python3 nimbus_bot_monitor.py
```

The script will:
1. Authenticate with Nimbus Cloud API
2. Start checking bot statuses at configured intervals
3. Store data in SQLite database
4. Send email reports automatically

### Testing Mode vs Production Mode

**Testing Mode (default):**
- Status checks: Every 5 minutes
- Daily reports: Every 5 minutes
- Weekly reports: Every 5 minutes (uses all historical data)
- Set `WEEKLY_REPORT_INTERVAL_MINUTES=5` in `.env`

**Production Mode:**
- Status checks: Every 5 minutes (configurable)
- Daily reports: Every 5 minutes (configurable)
- Weekly reports: Every 7 days
- Set `WEEKLY_REPORT_INTERVAL_MINUTES=10080` in `.env` (7 days × 24 hours × 60 minutes)

## Project Structure

```
Nimbus_data_view/
├── nimbus_bot_monitor.py    # Main entry point
├── config.py                 # Configuration management
├── utils.py                  # Utility functions
├── nimbus_api.py             # Nimbus Cloud API client
├── database.py               # Database operations
├── email_reporter.py         # Email reporting
├── weekly_reporter.py        # Weekly report generation
├── bot_monitor.py            # Main monitoring logic
├── requirements.txt          # Python dependencies
├── config.example.env        # Example configuration
├── README.md                 # This file
├── reports/                  # Generated reports directory
└── nimbus_monitor.log        # Application logs
```

## Configuration

### Required Environment Variables

- `NIMBUS_USER_TOKEN`: Your Nimbus Cloud API token
- `SENDER_EMAIL`: Email address to send reports from
- `SENDER_PASSWORD`: Email password (use app password for Gmail)
- `RECIPIENT_EMAIL`: Email address to receive reports

### Optional Environment Variables

- `NIMBUS_BASE_URL`: Nimbus Cloud API base URL (default: `https://api.cognimbus.com/apigateway`)
- `DB_PATH`: Path to SQLite database (default: `/syed/nimbus_data_db/database.db`)
- `CHECK_INTERVAL_MINUTES`: Interval between status checks (default: `5`)
- `WEEKLY_REPORT_INTERVAL_MINUTES`: Weekly report interval (default: `5` for testing, `10080` for weekly)
- `REPORT_DIR`: Directory for report files (default: `reports`)
- `SMTP_SERVER`: SMTP server address (default: `smtp.gmail.com`)
- `SMTP_PORT`: SMTP server port (default: `587`)

## Database Schema

### bot_status_history
Stores historical status records for all bots:
- `id`: Primary key
- `robot_id`: Unique robot identifier
- `robot_name`: Robot name
- `is_online`: Online status (0 or 1)
- `last_time_seen`: Last seen timestamp
- `agent_version`: Agent version
- `timestamp`: Record timestamp
- **Index**: `(robot_id, timestamp)`

### bot_summary
Stores current status summary for quick lookups:
- `robot_id`: Primary key
- `robot_name`: Robot name
- `is_online`: Current online status
- `last_time_seen`: Last seen timestamp
- `agent_version`: Current agent version
- `last_updated`: Last update timestamp

### bot_state_changes
Tracks on/off state transitions:
- `id`: Primary key
- `robot_id`: Unique robot identifier
- `robot_name`: Robot name
- `previous_state`: Previous state (0=offline, 1=online)
- `new_state`: New state (0=offline, 1=online)
- `timestamp`: Transition timestamp
- **Index**: `(robot_id, timestamp)`

## Email Report Formats

### Daily Report
- **Format**: HTML table with plain text fallback
- **Columns**: Bot Name, Status, Last Online Time, Total Online Time (24h), Offline Since, Agent Version
- **Sorting**: Online bots first, then alphabetically by name
- **Frequency**: Every 5 minutes (configurable)

### Weekly Report
- **Format**: HTML table + Excel attachment
- **Columns**: Bot Name, Status, Total Online Time, Offline Since, Agent Version, Power On Count, Power Off Count
- **Files Generated**:
  - Text file: `reports/weekly_YYYYMMDD.txt`
  - Excel file: `reports/weekly_YYYYMMDD.xlsx`
- **Data**: Uses ALL historical data from database (not just the period)
- **Frequency**: Every 5 minutes (testing) or 7 days (production)

## Running as a Service

### systemd Service

1. Create service file `/etc/systemd/system/nimbus-monitor.service`:
```ini
[Unit]
Description=Nimbus Cloud Bot Monitor
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/Nimbus_data_view
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/python3 /path/to/Nimbus_data_view/nimbus_bot_monitor.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

2. Enable and start the service:
```bash
sudo systemctl enable nimbus-monitor
sudo systemctl start nimbus-monitor
```

3. Check status:
```bash
sudo systemctl status nimbus-monitor
```

4. View logs:
```bash
journalctl -u nimbus-monitor -f
```

## Logging

Logs are written to:
- **File**: `nimbus_monitor.log` (in project directory)
- **Console**: Standard output

Log levels:
- `INFO`: Normal operations
- `WARNING`: Non-critical issues
- `ERROR`: Errors that need attention
- `DEBUG`: Detailed debugging information

## Troubleshooting

### Email Not Sending
- **Gmail**: Ensure you're using an App Password, not your regular password
- **2-Step Verification**: Must be enabled for Gmail App Passwords
- **SMTP Settings**: Verify SMTP server and port are correct

### Database Issues
- **Permissions**: Ensure write permissions for database directory
- **Disk Space**: Check available disk space
- **Path**: Verify `DB_PATH` is correct and accessible

### API Authentication Failures
- **Token**: Verify `NIMBUS_USER_TOKEN` is correct
- **URL**: Check `NIMBUS_BASE_URL` is correct
- **Network**: Ensure internet connection is available

### Performance Issues
- **Parallel Processing**: Already optimized with 10 concurrent threads
- **Database Size**: Old data is preserved; reports use all historical data
- **API Rate Limits**: Monitor API response times

## Development

### Code Structure

The project is modularized for easy maintenance:

- **`utils.py`**: Utility functions (logging, formatting)
- **`config.py`**: Configuration loading and validation
- **`nimbus_api.py`**: API client with automatic token refresh
- **`database.py`**: Database operations and statistics
- **`email_reporter.py`**: Email generation and sending
- **`weekly_reporter.py`**: Weekly report file generation
- **`bot_monitor.py`**: Main monitoring orchestration
- **`nimbus_bot_monitor.py`**: Entry point

### Adding New Features

1. **New API Endpoints**: Add methods to `nimbus_api.py`
2. **New Database Tables**: Update `database.py` schema
3. **New Report Formats**: Extend `email_reporter.py` or `weekly_reporter.py`
4. **New Monitoring Logic**: Modify `bot_monitor.py`

### Testing

For testing, set `WEEKLY_REPORT_INTERVAL_MINUTES=5` to generate reports every 5 minutes.

## License

This project is proprietary software.

## Support

For issues or questions, check the logs in `nimbus_monitor.log` or contact the development team.
=======
# Nimbus_Bor_Monitor
Nimbus Cloud Bot Monitor  Automated monitoring system that tracks Nimbus Cloud bot statuses 24/7, stores historical data, and sends automated daily/weekly email reports with performance analytics.
>>>>>>> ad80259e0e935a4f60c071b39aa61670376755e0
