#!/bin/bash
# ============================================================================
# RegressionLab - Installation Script for Unix/Mac
# ============================================================================
# This script clones the repository and runs the setup automatically
# ============================================================================

set -e  # Exit on error

echo ""
echo "===================================="
echo "   RegressionLab Installation"
echo "===================================="
echo ""

# System software is a prerequisite; never install it on the user's behalf.
if ! command -v git >/dev/null 2>&1; then
    echo "ERROR: Git is not installed. Install it from https://git-scm.com/downloads"
    echo "Then run this script again."
    exit 1
fi

echo "[1/3] Git found:"
git --version

# Set repository URL
REPO_URL="https://github.com/DOKOS-TAYOS/RegressionLab.git"
REPO_NAME="regressionlab"

# Never delete or execute code from a pre-existing, unverified directory.
if [ -e "$REPO_NAME" ] || [ -L "$REPO_NAME" ]; then
    echo "ERROR: '$REPO_NAME' already exists and has not been changed."
    echo "For an existing RegressionLab checkout, review it and run ./setup.sh there."
    echo "For a new installation, run this script in another directory."
    exit 1
fi

echo ""
echo "[2/3] Cloning repository..."
if ! git clone "$REPO_URL" "$REPO_NAME"; then
    echo "ERROR: Failed to clone repository"
    echo "Please check your internet connection and try again"
    exit 1
fi

echo "      Repository cloned successfully"

# Change to repository directory
cd "$REPO_NAME" || {
    echo "ERROR: Failed to change to repository directory"
    exit 1
}

echo ""
echo "[3/3] Running setup..."
echo ""

# Make setup script executable
chmod +x setup.sh

# Run setup
./setup.sh

echo ""
echo "===================================="
echo "   Installation Complete!"
echo "===================================="
echo ""
echo "The RegressionLab repository has been cloned and set up."
echo "You can now run the application from: $(pwd)"
echo ""
