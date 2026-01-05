# Service Restart Checklist

## ✅ Ready to Restart

All updates have been implemented and tested. The service is ready to restart with:

### What Will Happen on Restart

1. **Service Initialization**
   - Loads configuration from `config.example.env`
   - Initializes runtime config file (`email_recipients.json`) if needed
   - Loads email recipients and report settings

2. **Report Scheduling**
   - Daily reports: Scheduled at configured time (default: 10:00 AM)
   - Weekly reports: Scheduled based on `WEEKLY_REPORT_INTERVAL_MINUTES`
   - Both can be enabled/disabled via runtime config

3. **Runtime Configuration**
   - Existing `email_recipients.json` will be preserved
   - Settings from `config.example.env` will be merged if missing
   - All runtime changes remain active

### Restart Command

```bash
sudo systemctl restart nimbus-monitor
```

### Verify After Restart

```bash
# Check service status
sudo systemctl status nimbus-monitor

# Check logs for initialization
sudo journalctl -u nimbus-monitor -n 50 --no-pager

# Verify configuration
python3 update_recipients.py --show
```

### Expected Log Messages

After restart, you should see:
- `"Starting Nimbus Cloud Bot Monitor..."`
- `"Daily reports scheduled at 10:00 (enabled: True)"` (if enabled)
- `"Weekly reports scheduled every X minutes (enabled: True)"` (if enabled)
- `"Reloaded email recipients from runtime configuration"` (if config exists)

### Important Notes

- ✅ **No data loss**: Database and runtime config are preserved
- ✅ **Backward compatible**: Works with existing configurations
- ✅ **Runtime settings preserved**: Changes made via `update_recipients.py` remain active
- ✅ **Automatic initialization**: Missing settings are added from `config.example.env`

### If Issues Occur

1. Check service logs: `sudo journalctl -u nimbus-monitor -f`
2. Verify config file: `python3 -m json.tool email_recipients.json`
3. Test config loading: `python3 update_recipients.py --show`
4. Check file permissions: Ensure service user can read/write `email_recipients.json`

