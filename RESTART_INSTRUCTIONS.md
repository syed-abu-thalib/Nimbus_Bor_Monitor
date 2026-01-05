# Restart Instructions for Runtime Email Configuration

## Initial Setup: Restart Service to Load New Code

**Yes, you need to restart the service ONCE** to load the new runtime configuration code. After this initial restart, you can change email recipients without restarting again.

## Steps to Restart the Service

### If running as systemd service:

```bash
# Check current status
sudo systemctl status nimbus-monitor

# Restart the service
sudo systemctl restart nimbus-monitor

# Verify it's running with new code
sudo systemctl status nimbus-monitor

# Check logs to confirm runtime config is loaded
sudo journalctl -u nimbus-monitor -f --no-pager | tail -20
```

### If running manually (not as service):

```bash
# Stop the current process (Ctrl+C or kill the process)
# Then start it again:
python3 nimbus_bot_monitor.py
```

## What Happens After Restart

1. **Service starts** with the new runtime configuration code
2. **Creates `email_recipients.json`** automatically from your environment configuration
3. **Begins monitoring** and checking for recipient changes every 5 minutes
4. **Reloads recipients** before sending each email

## After Initial Restart

Once the service is running with the new code, you can:

- ✅ Update recipients using: `python3 update_recipients.py --daily-to "new@email.com"`
- ✅ Edit `email_recipients.json` directly
- ✅ Changes take effect automatically (within 5 minutes or on next email)
- ❌ **NO need to restart** the service again

## Verify Runtime Config is Working

After restarting, check the logs for confirmation:

```bash
# Check if runtime config file was created
ls -la email_recipients.json

# View current recipients
python3 update_recipients.py --show

# Check service logs for "Reloaded email recipients" messages
sudo journalctl -u nimbus-monitor -f | grep -i "recipient"
```

## Quick Test

1. Restart service: `sudo systemctl restart nimbus-monitor`
2. Wait a few seconds for startup
3. Check recipients: `python3 update_recipients.py --show`
4. Update a recipient: `python3 update_recipients.py --daily-to "test@example.com"`
5. Verify change: `python3 update_recipients.py --show`
6. Check logs: `sudo journalctl -u nimbus-monitor -f` (should see reload message within 5 minutes)

