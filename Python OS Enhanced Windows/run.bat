@echo off
setlocal
cd /d "%~dp0"

if not defined LOCALAPPDATA set "LOCALAPPDATA=%USERPROFILE%\AppData\Local"
set "APP_DATA=%LOCALAPPDATA%\TkinterOS"
set "VENV_DIR=%APP_DATA%\venv"
set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"

where py >nul 2>nul
if errorlevel 1 (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3.9 or newer was not found.
        echo Install Python for Windows with the Tcl/Tk feature, then run this file again.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=python"
) else (
    set "PYTHON_CMD=py -3"
)

if not exist "%APP_DATA%" mkdir "%APP_DATA%"
if not exist "%VENV_PYTHON%" (
    echo Preparing Tkinter OS for this Windows account...
    %PYTHON_CMD% -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo Could not create the app's private Python environment.
        pause
        exit /b 1
    )
)

"%VENV_PYTHON%" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 (
    echo Python 3.9 or newer is required. Install a newer Python version and run again.
    pause
    exit /b 1
)

"%VENV_PYTHON%" -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo Tkinter is missing from this Python installation.
    echo Reinstall Python and include Tcl/Tk, then run this file again.
    pause
    exit /b 1
)

"%VENV_PYTHON%" -c "from PIL import Image; assert hasattr(Image, 'Resampling')" >nul 2>nul
if errorlevel 1 (
    echo Installing the required image library. An internet connection is needed the first time.
    "%VENV_PYTHON%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 (
        echo Dependency installation failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

"%VENV_PYTHON%" "%~dp0Python OS Enhanced.py"
if errorlevel 1 (
    echo Tkinter OS closed with an error. The message is shown above.
    pause
)
