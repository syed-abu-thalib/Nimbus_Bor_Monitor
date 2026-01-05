#!/bin/bash
# Create deployment package for Nimbus Cloud Bot Monitor
# This script creates a tarball with all necessary files for deployment

set -e  # Exit on error

echo "=========================================="
echo "Creating Deployment Package"
echo "=========================================="
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Create temporary directory for packaging
PACKAGE_NAME="nimbus-bot-monitor"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
TEMP_DIR="/tmp/${PACKAGE_NAME}-${TIMESTAMP}"
PACKAGE_DIR="${TEMP_DIR}/${PACKAGE_NAME}"

echo "Step 1: Creating package structure..."
mkdir -p "$PACKAGE_DIR"

echo "Step 2: Copying essential files..."
echo "----------------------------------------"

# Copy Python modules
echo "  - Python modules..."
cp *.py "$PACKAGE_DIR/" 2>/dev/null || true

# Copy configuration files
echo "  - Configuration files..."
cp config.example.env "$PACKAGE_DIR/" 2>/dev/null || true
cp requirements.txt "$PACKAGE_DIR/" 2>/dev/null || true

# Copy scripts
echo "  - Deployment scripts..."
cp deploy.sh "$PACKAGE_DIR/" 2>/dev/null || true
cp setup.sh "$PACKAGE_DIR/" 2>/dev/null || true
cp install_service.sh "$PACKAGE_DIR/" 2>/dev/null || true
cp package_for_deployment.sh "$PACKAGE_DIR/" 2>/dev/null || true

# Copy systemd service file
echo "  - Systemd service file..."
cp nimbus-monitor.service "$PACKAGE_DIR/" 2>/dev/null || true

# Copy documentation
echo "  - Documentation..."
cp README.md "$PACKAGE_DIR/" 2>/dev/null || true
cp DEPLOYMENT.md "$PACKAGE_DIR/" 2>/dev/null || true
cp DOCUMENTATION.md "$PACKAGE_DIR/" 2>/dev/null || true
cp ARCHITECTURE.md "$PACKAGE_DIR/" 2>/dev/null || true

# Copy utility scripts
echo "  - Utility scripts..."
[ -f "reset_bot_time.py" ] && cp reset_bot_time.py "$PACKAGE_DIR/" || true
[ -f "reset_bot_times.sql" ] && cp reset_bot_times.sql "$PACKAGE_DIR/" || true

# Create reports directory (empty)
echo "  - Creating reports directory..."
mkdir -p "$PACKAGE_DIR/reports"
touch "$PACKAGE_DIR/reports/.gitkeep"

echo ""
echo "Step 3: Excluding unnecessary files..."
echo "----------------------------------------"
echo "  (Skipping logs, old reports, cache files)"

# Remove any accidentally copied unnecessary files
find "$PACKAGE_DIR" -name "*.log" -delete 2>/dev/null || true
find "$PACKAGE_DIR" -name "*.xlsx" -delete 2>/dev/null || true
find "$PACKAGE_DIR" -name "*.txt" -path "*/reports/*" -delete 2>/dev/null || true
find "$PACKAGE_DIR" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$PACKAGE_DIR" -name "*.pyc" -delete 2>/dev/null || true
find "$PACKAGE_DIR" -name ".env" -delete 2>/dev/null || true  # Don't include actual .env
find "$PACKAGE_DIR" -name "*.old" -delete 2>/dev/null || true

echo ""
echo "Step 4: Setting file permissions..."
echo "----------------------------------------"
chmod +x "$PACKAGE_DIR"/*.sh 2>/dev/null || true
chmod +x "$PACKAGE_DIR"/*.py 2>/dev/null || true
chmod 644 "$PACKAGE_DIR"/*.md 2>/dev/null || true
chmod 644 "$PACKAGE_DIR"/*.txt 2>/dev/null || true
chmod 644 "$PACKAGE_DIR"/*.service 2>/dev/null || true
chmod 644 "$PACKAGE_DIR"/*.env 2>/dev/null || true

echo ""
echo "Step 5: Creating tarball..."
echo "----------------------------------------"
cd "$TEMP_DIR"
TARBALL_NAME="${PACKAGE_NAME}-${TIMESTAMP}.tar.gz"
tar -czf "$TARBALL_NAME" "$PACKAGE_NAME"

# Move tarball to original directory
mv "$TARBALL_NAME" "$SCRIPT_DIR/"

echo ""
echo "Step 6: Creating checksum..."
echo "----------------------------------------"
cd "$SCRIPT_DIR"
sha256sum "$TARBALL_NAME" > "${TARBALL_NAME}.sha256"

echo ""
echo "Step 7: Cleaning up..."
echo "----------------------------------------"
rm -rf "$TEMP_DIR"

echo ""
echo "=========================================="
echo "Package created successfully!"
echo "=========================================="
echo ""
echo "Package: $TARBALL_NAME"
echo "Size: $(du -h "$TARBALL_NAME" | cut -f1)"
echo "Checksum: ${TARBALL_NAME}.sha256"
echo ""
echo "To deploy on new PC:"
echo "  1. Transfer $TARBALL_NAME to new PC"
echo "  2. Extract: tar -xzf $TARBALL_NAME"
echo "  3. Run: cd $PACKAGE_NAME && ./deploy.sh"
echo ""
echo "To verify package integrity:"
echo "  sha256sum -c ${TARBALL_NAME}.sha256"
echo ""

