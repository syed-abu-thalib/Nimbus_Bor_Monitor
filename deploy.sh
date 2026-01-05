#!/bin/bash
# Deployment script for Nimbus Cloud Bot Monitor
# Run this script on a new Linux PC to set up the monitoring system

# Don't exit on error for apt update (repository errors are common)
set +e

echo "=========================================="
echo "Nimbus Cloud Bot Monitor - Deployment"
echo "=========================================="
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Step 1: Installing system dependencies..."
echo "----------------------------------------"

# Update package list (continue even if some repositories fail)
echo "Updating package lists..."
sudo apt update 2>&1 | tee /tmp/apt_update.log

# Check if there are repository errors (but don't fail)
if grep -q "does not have a Release file" /tmp/apt_update.log; then
    echo ""
    echo "⚠️  Warning: Some repositories have errors (e.g., ROS repository)."
    echo "   This is usually safe to ignore. Continuing with installation..."
    echo ""
fi

# Re-enable exit on error for rest of script
set -e

# Install Python 3 and SQLite3 (usually pre-installed, but ensure they're there)
sudo apt install -y python3 python3-pip sqlite3

# Install Python packages via apt (system-wide, no virtualenv needed)
echo ""
echo "Installing Python packages via apt..."
sudo apt install -y python3-requests python3-schedule python3-openpyxl

# Verify installations
echo ""
echo "Verifying installations..."
python3 --version
python3 -c "import requests; import schedule; import openpyxl; print('All Python packages verified successfully')"

echo ""
echo "Step 2: Setting up directories..."
echo "----------------------------------------"

# Create database directory (from config or default)
DB_PATH="${DB_PATH:-/syed/nimbus_data_db}"
DB_DIR=$(dirname "$DB_PATH")

if [ ! -d "$DB_DIR" ]; then
    echo "Creating database directory: $DB_DIR"
    sudo mkdir -p "$DB_DIR"
    sudo chown $USER:$USER "$DB_DIR" 2>/dev/null || sudo chown $(whoami):$(whoami) "$DB_DIR" 2>/dev/null || true
    sudo chmod 755 "$DB_DIR"
else
    echo "Database directory already exists: $DB_DIR"
fi

# Create reports directory
REPORT_DIR="${REPORT_DIR:-reports}"
if [ ! -d "$REPORT_DIR" ]; then
    echo "Creating reports directory: $REPORT_DIR"
    mkdir -p "$REPORT_DIR"
    chmod 755 "$REPORT_DIR"
else
    echo "Reports directory already exists: $REPORT_DIR"
fi

echo ""
echo "Step 3: Setting up configuration..."
echo "----------------------------------------"

# Create .env file from example if it doesn't exist
if [ ! -f ".env" ]; then
    if [ -f "config.example.env" ]; then
        echo "Creating .env file from config.example.env..."
        cp config.example.env .env
        echo "Please edit .env file with your configuration:"
        echo "  nano .env"
    else
        echo "Warning: config.example.env not found. Please create .env manually."
    fi
else
    echo ".env file already exists"
fi

echo ""
echo "Step 4: Setting file permissions..."
echo "----------------------------------------"

# Make Python scripts executable
chmod +x nimbus_bot_monitor.py
chmod +x reset_bot_time.py 2>/dev/null || true

# Set permissions on Python modules
chmod 644 *.py

echo ""
echo "Step 5: Validating installation..."
echo "----------------------------------------"

# Test Python imports
echo "Testing Python module imports..."
python3 -c "
import sys
sys.path.insert(0, '.')
try:
    import config
    import utils
    import nimbus_api
    import database
    import email_reporter
    import weekly_reporter
    import bot_monitor
    print('✓ All modules imported successfully')
except ImportError as e:
    print(f'✗ Import error: {e}')
    sys.exit(1)
"

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "Deployment completed successfully!"
    echo "=========================================="
    echo ""
    echo "Next steps:"
    echo "1. Edit .env file with your configuration:"
    echo "   nano .env"
    echo ""
    echo "2. Install systemd service:"
    echo "   ./install_service.sh"
    echo ""
    echo "3. Or run manually to test:"
    echo "   python3 nimbus_bot_monitor.py"
    echo ""
else
    echo ""
    echo "=========================================="
    echo "Deployment completed with errors"
    echo "=========================================="
    echo "Please check the errors above and fix them."
    exit 1
fi

