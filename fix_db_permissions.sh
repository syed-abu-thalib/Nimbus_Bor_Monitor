#!/bin/bash
# Fix database permissions for Nimbus Bot Monitor service
# This script fixes the "readonly database" error by setting correct permissions

set -e

echo "=========================================="
echo "Fixing Database Permissions"
echo "=========================================="
echo ""

# Get the service user from the systemd service file
SERVICE_USER=$(grep "^User=" /etc/systemd/system/nimbus-monitor.service 2>/dev/null | cut -d'=' -f2 || echo "")

if [ -z "$SERVICE_USER" ]; then
    echo "ERROR: Could not determine service user from systemd service file"
    echo "Please check /etc/systemd/system/nimbus-monitor.service"
    exit 1
fi

echo "Service user: $SERVICE_USER"
echo ""

# Get database path from config or use default
DB_PATH="${DB_PATH:-/syed/nimbus_data_db/database.db}"
DB_DIR=$(dirname "$DB_PATH")

echo "Database directory: $DB_DIR"
echo "Database file: $DB_PATH"
echo ""

# Check if directory exists
if [ ! -d "$DB_DIR" ]; then
    echo "Creating database directory: $DB_DIR"
    sudo mkdir -p "$DB_DIR"
fi

# Check if database file exists
if [ -f "$DB_PATH" ]; then
    echo "Database file exists: $DB_PATH"
    CURRENT_OWNER=$(stat -c '%U:%G' "$DB_PATH" 2>/dev/null || stat -f '%Su:%Sg' "$DB_PATH" 2>/dev/null || echo "unknown")
    echo "Current owner: $CURRENT_OWNER"
else
    echo "Database file does not exist yet (will be created on first run)"
fi

echo ""
echo "Setting permissions..."

# Set ownership of directory and file to service user
echo "Changing ownership to $SERVICE_USER..."
sudo chown -R "$SERVICE_USER:$SERVICE_USER" "$DB_DIR"

# Set directory permissions (rwx for owner, rx for group/others)
echo "Setting directory permissions..."
sudo chmod 755 "$DB_DIR"

# Set database file permissions (rw for owner, r for group/others) if it exists
if [ -f "$DB_PATH" ]; then
    echo "Setting database file permissions..."
    sudo chmod 644 "$DB_PATH"
    # Also ensure the file is writable by owner
    sudo chmod u+w "$DB_PATH"
fi

# Verify permissions
echo ""
echo "Verifying permissions..."
if [ -d "$DB_DIR" ]; then
    DIR_PERMS=$(stat -c '%a %U:%G' "$DB_DIR" 2>/dev/null || stat -f '%OLp %Su:%Sg' "$DB_DIR" 2>/dev/null || echo "unknown")
    echo "Directory: $DIR_PERMS"
fi

if [ -f "$DB_PATH" ]; then
    FILE_PERMS=$(stat -c '%a %U:%G' "$DB_PATH" 2>/dev/null || stat -f '%OLp %Su:%Sg' "$DB_PATH" 2>/dev/null || echo "unknown")
    echo "Database file: $FILE_PERMS"
    
    # Test if service user can write
    if sudo -u "$SERVICE_USER" test -w "$DB_PATH"; then
        echo "✓ Service user can write to database file"
    else
        echo "✗ WARNING: Service user cannot write to database file"
    fi
else
    echo "Database file will be created on first run"
    # Test if service user can write to directory
    if sudo -u "$SERVICE_USER" test -w "$DB_DIR"; then
        echo "✓ Service user can write to database directory"
    else
        echo "✗ WARNING: Service user cannot write to database directory"
    fi
fi

echo ""
echo "=========================================="
echo "Permissions fixed!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Restart the service:"
echo "   sudo systemctl restart nimbus-monitor"
echo ""
echo "2. Check service status:"
echo "   sudo systemctl status nimbus-monitor"
echo ""
echo "3. Monitor logs for errors:"
echo "   sudo journalctl -u nimbus-monitor -f"
echo ""

