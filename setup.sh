#!/bin/bash
# ============================================================================
# RegressionLab - Setup Script for Unix/Mac
# ============================================================================
# This script sets up the development environment for RegressionLab
# ============================================================================

set -e  # Exit on error

# Change to project root directory (where this script lives)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "===================================="
echo "   RegressionLab Setup (Unix/Mac)"
echo "===================================="
echo ""

# Never change the system Python, install OS packages, or replace an existing venv.
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"

is_supported_python() {
    "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1
}

is_virtual_environment() {
    "$1" -c 'import pathlib, sys; raise SystemExit(0 if sys.prefix != sys.base_prefix and pathlib.Path(sys.prefix).resolve() == pathlib.Path(sys.argv[1]).resolve() else 1)' "$SCRIPT_DIR/.venv" >/dev/null 2>&1
}

echo "[1/8] Selecting Python..."
if [ -L .venv ]; then
    echo "ERROR: .venv is a symbolic link. Choose or create a project-local virtual environment manually."
    exit 1
fi
if [ -e .venv ]; then
    if [ ! -x "$VENV_PYTHON" ] || ! is_supported_python "$VENV_PYTHON" || ! is_virtual_environment "$VENV_PYTHON"; then
        echo "ERROR: Existing .venv is not a usable Python 3.12+ virtual environment."
        echo "Keep or rename it before creating a new environment; it has not been changed."
        exit 1
    fi
    PYTHON="$VENV_PYTHON"
    echo "      Reusing the existing .venv."
else
    PYTHON="${REGRESSIONLAB_PYTHON:-}"
    if [ -n "$PYTHON" ]; then
        if ! command -v "$PYTHON" >/dev/null 2>&1 || ! is_supported_python "$PYTHON"; then
            echo "ERROR: REGRESSIONLAB_PYTHON must name an installed Python 3.12+ executable."
            exit 1
        fi
    else
        for candidate in python3.14 python3 python3.15 python3.13 python3.12 python; do
            if command -v "$candidate" >/dev/null 2>&1 && is_supported_python "$candidate"; then
                PYTHON="$candidate"
                break
            fi
        done
        if [ -z "$PYTHON" ]; then
            echo "ERROR: Install Python 3.12 or newer (3.14 recommended), including venv support."
            echo "Install it using your system's supported method, then rerun this script."
            exit 1
        fi
    fi
fi
"$PYTHON" --version

echo ""
echo "[2/8] Checking tkinter (required for the desktop GUI)..."
if ! "$PYTHON" -c 'import tkinter' >/dev/null 2>&1; then
    echo "      WARNING: Tkinter is unavailable for this interpreter."
    echo "      Install the matching Tkinter package yourself before launching the desktop GUI."
else
    echo "      Tkinter available"
fi

echo ""
echo "[3/8] Creating virtual environment if needed..."
if [ ! -e .venv ] && [ ! -L .venv ]; then
    if ! "$PYTHON" -m venv .venv; then
        echo "ERROR: Virtual environment creation failed. Check this Python's venv/ensurepip support."
        exit 1
    fi
else
    echo "      Existing virtual environment preserved"
fi

echo ""
echo "[4/8] Verifying the isolated virtual environment..."
if [ -L .venv ] || [ ! -x "$VENV_PYTHON" ] || ! is_supported_python "$VENV_PYTHON" || ! is_virtual_environment "$VENV_PYTHON"; then
    echo "ERROR: .venv does not contain a usable Python 3.12+ virtual environment."
    exit 1
fi

echo ""
echo "[5/8] Upgrading pip inside .venv..."
"$VENV_PYTHON" -m pip install --upgrade pip

echo ""
echo "[6/8] Installing dependencies inside .venv..."
"$VENV_PYTHON" -m pip install -r requirements.txt
"$VENV_PYTHON" -m pip check

echo ""
echo "[7/8] Setting up environment file..."
if [ -f ".env" ]; then
    echo "      .env file already exists, skipping"
else
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "      .env file created from .env.example"
    else
        echo "      Warning: .env.example not found, skipping .env creation"
    fi
fi

echo ""
echo "[8/8] Creating desktop shortcut..."

# Determine desktop path based on OS
if [ -d "$HOME/Desktop" ]; then
    DESKTOP_DIR="$HOME/Desktop"
elif [ -d "$HOME/desktop" ]; then
    DESKTOP_DIR="$HOME/desktop"
elif [ -d "$HOME/Escritorio" ]; then
    DESKTOP_DIR="$HOME/Escritorio"
else
    DESKTOP_DIR="$HOME"
fi

DESKTOP_FILE="$DESKTOP_DIR/RegressionLab.desktop"
ICON_PATH="$SCRIPT_DIR/images/RegressionLab_icon_low_res.ico"

# Get version from .env (APP_VERSION) or pyproject.toml, default 1.0
APP_VER="$(grep -E '^APP_VERSION=' "$SCRIPT_DIR/.env" 2>/dev/null | cut -d '=' -f2 | tr -d '"')"
if [ -z "$APP_VER" ] && [ -f "$SCRIPT_DIR/pyproject.toml" ]; then
    APP_VER="$(grep -E '^version[[:space:]]*=' "$SCRIPT_DIR/pyproject.toml" | head -1 | sed -nE 's/^version[[:space:]]*=[[:space:]]*"([^"]*)".*/\1/p')"
fi
[ -z "$APP_VER" ] && APP_VER="1.0"

# Create .desktop file
cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=$APP_VER
Type=Application
Name=RegressionLab
Comment=RegressionLab - Quick Launch
Exec="$SCRIPT_DIR/bin/run.sh"
Path=$SCRIPT_DIR
Icon=$ICON_PATH
Terminal=true
Categories=Utility;Science;
EOF

# Make it executable
chmod +x "$DESKTOP_FILE"

if [ -f "$DESKTOP_FILE" ]; then
    echo "      Desktop shortcut created successfully at: $DESKTOP_FILE"
else
    echo "      Warning: Could not create desktop shortcut"
fi

echo ""
echo "===================================="
echo "   Setup Complete!"
echo "===================================="
echo ""
echo "To run RegressionLab:"
echo "  1. Activate the virtual environment: source .venv/bin/activate"
echo "  2. Run the program: ./bin/run.sh --dev"
echo ""
echo "Or simply use: ./bin/run.sh"
echo "Or double-click the desktop shortcut: RegressionLab.desktop"
echo ""
echo "To configure the application:"
echo "  1. Edit .env with your preferences (already created during setup)"
echo ""
