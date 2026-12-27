@echo off
setlocal DisableDelayedExpansion
REM ============================================================================
REM RegressionLab - Setup Script for Windows
REM ============================================================================
REM This script sets up the development environment for RegressionLab
REM ============================================================================

REM Change to project root directory (where this script lives)
cd /d "%~dp0"

echo.
echo ====================================
echo    RegressionLab Setup (Windows)
echo ====================================
echo.

REM Reuse an existing environment; never delete one or install into global Python.
set "VENV_PYTHON=%CD%\.venv\Scripts\python.exe"
echo [1/7] Selecting Python and creating a virtual environment if needed...
if exist .venv (
    if not exist "%VENV_PYTHON%" goto :bad_venv
    echo       Existing virtual environment preserved
) else (
    py -3.14 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1
    if not errorlevel 1 (
        py -3.14 -m venv .venv
    ) else (
        python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1
        if errorlevel 1 goto :missing_python
        python -m venv .venv
    )
    if errorlevel 1 goto :setup_failed
)

echo.
echo [2/7] Verifying the isolated virtual environment...
if not exist "%VENV_PYTHON%" goto :bad_venv
"%VENV_PYTHON%" -c "import pathlib, sys; raise SystemExit(0 if sys.version_info >= (3, 12) and sys.prefix != sys.base_prefix and pathlib.Path(sys.prefix).resolve() == pathlib.Path(sys.argv[1]).resolve() else 1)" "%CD%\.venv" >nul 2>&1
if errorlevel 1 goto :bad_venv
"%VENV_PYTHON%" --version
if errorlevel 1 goto :setup_failed

echo.
echo [3/7] Checking Tkinter for the desktop GUI...
"%VENV_PYTHON%" -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo       WARNING: Tkinter is unavailable. Install it for this Python before desktop use.
) else (
    echo       Tkinter available
)

echo.
echo [4/7] Upgrading pip inside .venv...
"%VENV_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto :setup_failed

echo.
echo [5/7] Installing dependencies inside .venv...
"%VENV_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto :setup_failed
"%VENV_PYTHON%" -m pip check
if errorlevel 1 goto :setup_failed

echo.
echo [6/7] Setting up environment file...
if exist .env (
    echo       .env file already exists, skipping
) else (
    if exist .env.example (
        copy .env.example .env >nul
        echo       .env file created from .env.example
    ) else (
        echo       Warning: .env.example not found, skipping .env creation
    )
)

echo.
echo [7/7] Creating desktop shortcut...
set "DESKTOP=%USERPROFILE%\Desktop"
set "SHORTCUT_NAME=RegressionLab.lnk"
set "SHORTCUT_PATH=%DESKTOP%\%SHORTCUT_NAME%"
set "TARGET_PATH=%~dp0bin\run.bat"
set "WORKING_DIR=%~dp0"
set "ICON_PATH=%~dp0images\RegressionLab_icon_low_res.ico"

REM Pass paths as environment data, not interpolated PowerShell code.
powershell -NoProfile -NonInteractive -Command "$ErrorActionPreference = 'Stop'; $WshShell = New-Object -ComObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut($env:SHORTCUT_PATH); $Shortcut.TargetPath = $env:TARGET_PATH; $Shortcut.WorkingDirectory = $env:WORKING_DIR; $Shortcut.IconLocation = $env:ICON_PATH; $Shortcut.Description = 'RegressionLab - Quick Launch'; $Shortcut.Save()" >nul 2>&1

if errorlevel 1 (
    echo       Warning: Could not create desktop shortcut
) else (
    echo       Desktop shortcut created successfully
)

echo.
echo ====================================
echo    Setup Complete!
echo ====================================
echo.
echo To run RegressionLab:
echo   1. Activate the virtual environment: .venv\Scripts\activate.bat
echo   2. Run the program: bin\run.bat
echo.
echo Or simply use: bin\run.bat
echo Or double-click the desktop shortcut: RegressionLab.lnk
echo.
echo To configure the application:
echo   1. Edit .env with your preferences (already created during setup)
echo.

pause
exit /b 0

:missing_python
echo ERROR: Install Python 3.12 or newer (3.14 recommended) from https://www.python.org/.
pause
exit /b 1

:bad_venv
echo ERROR: Existing .venv is not a usable Python 3.12+ virtual environment.
echo Keep or rename it before creating a new environment; it has not been changed.
pause
exit /b 1

:setup_failed
echo ERROR: Setup failed. Check the error shown above before trying again.
pause
exit /b 1
