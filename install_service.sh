#!/bin/bash
# Install systemd service for Nimbus Cloud Bot Monitor
# This script will install and enable the service to run on boot

set -e  # Exit on error

echo "=========================================="
echo "Installing Nimbus Monitor systemd Service"
echo "=========================================="
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Get current user
CURRENT_USER=$(whoami)
CURRENT_HOME=$(eval echo ~$CURRENT_USER)

# Detect the project directory (should be where this script is)
PROJECT_DIR="$SCRIPT_DIR"

echo "Detected configuration:"
echo "  User: $CURRENT_USER"
echo "  Home: $CURRENT_HOME"
echo "  Project Directory: $PROJECT_DIR"
echo ""

# Verify .env file exists
if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "ERROR: .env file not found in $PROJECT_DIR"
    echo "Please create .env file first by copying config.example.env:"
    echo "  cp config.example.env .env"
    echo "  nano .env"
    exit 1
fi

# Verify main script exists
if [ ! -f "$PROJECT_DIR/nimbus_bot_monitor.py" ]; then
    echo "ERROR: nimbus_bot_monitor.py not found in $PROJECT_DIR"
    exit 1
fi

# Create service file from template
echo "Creating systemd service file..."
SERVICE_FILE="/tmp/nimbus-monitor.service"

# Read template and replace placeholders
sed -e "s|PLACEHOLDER_USER|$CURRENT_USER|g" \
    -e "s|PLACEHOLDER_WORKDIR|$PROJECT_DIR|g" \
    "$PROJECT_DIR/nimbus-monitor.service" > "$SERVICE_FILE"

echo "Service file created: $SERVICE_FILE"
echo ""

# Copy service file to systemd directory
echo "Installing service to /etc/systemd/system/..."
sudo cp "$SERVICE_FILE" /etc/systemd/system/nimbus-monitor.service
sudo chmod 644 /etc/systemd/system/nimbus-monitor.service

# Clean up temp file
rm -f "$SERVICE_FILE"

echo "Service file installed successfully"
echo ""

# Reload systemd daemon
echo "Reloading systemd daemon..."
sudo systemctl daemon-reload

# Enable service (start on boot)
echo "Enabling service (start on boot)..."
sudo systemctl enable nimbus-monitor.service

# Start service
echo "Starting service..."
sudo systemctl start nimbus-monitor.service

# Wait a moment for service to start
sleep 2

# Check service status
echo ""
echo "Service status:"
echo "----------------------------------------"
sudo systemctl status nimbus-monitor.service --no-pager -l || true

echo ""
echo "=========================================="
echo "Service installed and started successfully!"
echo "=========================================="
echo ""
echo "Useful commands:"
echo "  Check status:    sudo systemctl status nimbus-monitor"
echo "  View logs:       sudo journalctl -u nimbus-monitor -f"
echo "  Stop service:    sudo systemctl stop nimbus-monitor"
echo "  Start service:   sudo systemctl start nimbus-monitor"
echo "  Restart service: sudo systemctl restart nimbus-monitor"
echo "  Disable service: sudo systemctl disable nimbus-monitor"
echo ""

