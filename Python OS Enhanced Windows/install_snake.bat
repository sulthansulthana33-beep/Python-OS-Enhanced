@echo off
setlocal
if not defined LOCALAPPDATA set "LOCALAPPDATA=%USERPROFILE%\AppData\Local"
set "VENV_PYTHON=%LOCALAPPDATA%\TkinterOS\venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" (
    echo Run run.bat once first so the app can prepare its private Python environment.
    pause
    exit /b 1
)

"%VENV_PYTHON%" -m pip install pygame
if errorlevel 1 (
    echo Could not install the optional Snake game dependency.
    pause
    exit /b 1
)
echo Snake game support is ready. Restart Tkinter OS if it is open.
pause
