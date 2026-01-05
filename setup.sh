#!/bin/bash
# Quick setup script for Nimbus Cloud Bot Monitor
# Updated for deployment on fresh Linux systems

# Don't exit on error for apt update (repository errors are common)
set +e

echo "=========================================="
echo "Nimbus Cloud Bot Monitor - Quick Setup"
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

# Install Python 3 and SQLite3
sudo apt install -y python3 python3-pip sqlite3

# Install Python packages via apt (system-wide, no virtualenv needed)
echo ""
echo "Installing Python packages via apt..."
sudo apt install -y python3-requests python3-schedule python3-openpyxl

# Verify installations
echo ""
echo "Verifying installations..."
python3 --version
python3 -c "import requests; import schedule; import openpyxl; print('✓ All Python packages verified')" || {
    echo "✗ Some packages failed to import. Trying pip3 as fallback..."
    pip3 install --user requests schedule openpyxl
}

echo ""
echo "Step 2: Creating database directory..."
echo "----------------------------------------"

# Create database directory
DB_DIR="/syed/nimbus_data_db"
if [ ! -d "$DB_DIR" ]; then
    echo "Creating database directory: $DB_DIR"
    sudo mkdir -p "$DB_DIR"
    sudo chown $USER:$USER "$DB_DIR" 2>/dev/null || sudo chown $(whoami):$(whoami) "$DB_DIR" 2>/dev/null || true
    sudo chmod 755 "$DB_DIR"
else
    echo "Database directory already exists: $DB_DIR"
fi

# Create reports directory
REPORT_DIR="reports"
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
        echo ""
        echo "⚠️  IMPORTANT: Please edit .env file with your configuration:"
        echo "   nano .env"
        echo ""
        echo "Required settings:"
        echo "  - NIMBUS_USER_TOKEN"
        echo "  - SENDER_EMAIL"
        echo "  - SENDER_PASSWORD (use Gmail App Password)"
        echo "  - RECIPIENT_EMAIL"
        echo ""
    else
        echo "Warning: config.example.env not found. Please create .env manually."
    fi
else
    echo ".env file already exists"
fi

echo ""
echo "Step 4: Setting file permissions..."
echo "----------------------------------------"

# Make scripts executable
chmod +x nimbus_bot_monitor.py
[ -f "reset_bot_time.py" ] && chmod +x reset_bot_time.py || true
[ -f "deploy.sh" ] && chmod +x deploy.sh || true
[ -f "install_service.sh" ] && chmod +x install_service.sh || true

echo ""
echo "=========================================="
echo "Setup complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo ""
echo "1. Configure environment variables:"
echo "   nano .env"
echo ""
echo "2. Test the monitor (optional):"
echo "   python3 nimbus_bot_monitor.py"
echo ""
echo "3. Install as systemd service (recommended for production):"
echo "   ./install_service.sh"
echo ""
echo "4. Or use the full deployment script:"
echo "   ./deploy.sh"
echo ""
