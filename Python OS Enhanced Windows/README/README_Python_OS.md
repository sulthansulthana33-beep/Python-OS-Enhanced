# Python OS Enhanced

Python OS Enhanced is a Windows desktop simulation built with Python and Tkinter. It provides a Windows-style desktop and a collection of small apps in one window. It is not a separate operating system and does not replace or boot instead of Windows.

## Requirements

- Windows (the included launcher and system integrations are Windows-specific)
- Python 3.9 or newer, installed with Tcl/Tk
- Pillow 9.1 or newer

The included `run.bat` checks Python and Tkinter, creates an app-specific virtual environment under `%LOCALAPPDATA%\TkinterOS\venv`, and installs Pillow from `requirements.txt` on the first launch. An internet connection is needed for that first dependency installation.

## Run

1. Keep `Python OS Enhanced.py`, `run.bat`, `requirements.txt`, `assets/`, and `Nswift GPU Drivers/` together in this folder.
2. Double-click `run.bat`.

To install the dependency manually instead, open Command Prompt in this folder and run:

```bat
py -3 -m pip install -r requirements.txt
py -3 "Python OS Enhanced.py"
```

## Included features

- Desktop shell with a start menu, shortcuts, clock, settings, and window controls
- Calculator, Notepad, paint canvas, file explorer, and a local command panel with built-in commands
- Local app accounts and settings stored in the current Windows user's app-data folder
- Task Manager-style project activity display
- Device Manager view that reads the Windows Plug and Play device list
- Security Center diagnostics and, when Windows PowerShell and Microsoft Defender are available, on-demand Defender scan actions
- Local AI connector for Ollama at `127.0.0.1`; Ollama and a model must be installed separately
- Store, marketplace, and checkout screens for demonstration
- Nswift GPU installer interface demo
- Virtual recovery volumes and firmware-style settings

## Key bindings

### Desktop (after sign-in)

| Keys | Action |
|---|---|
| Ctrl+R | Open Run |
| Ctrl+E | Open File Explorer |
| Ctrl+Shift+Z | Open the command panel |
| Ctrl+Shift+Esc or Ctrl+Shift+M | Open Task Manager (Windows may take Ctrl+Shift+Esc first) |
| Ctrl+Esc | Open the Start menu (Windows may take this first) |
| Ctrl+Alt+A | Open the Local AI Assistant |
| Ctrl+Q | Open Power Options |
| Alt+Q | Shut down Python OS |

### Boot, Boot Setup and sign-in

| Keys | Action |
|---|---|
| F2 | Open Boot Setup during boot (after signing in) |
| F10 | Boot Setup: save and continue |
| Esc | Boot Setup: discard and continue |
| F5 | Project recovery console (when enabled, from the locked desktop) |
| Enter | Sign in |

### Notepad

| Keys | Action |
|---|---|
| Ctrl+N | New file |
| Ctrl+O | Open file |
| Ctrl+S | Save |
| Ctrl+Shift+S | Save as |
| Ctrl+X / Ctrl+C / Ctrl+V | Cut / copy / paste |
| Ctrl+Z / Ctrl+Y | Undo / redo |

### Other windows

| Where | Keys | Action |
|---|---|---|
| Start menu | Enter / Esc | Open the search result / close the menu |
| Local AI Assistant | Enter or Ctrl+Enter | Send message |
| Command panel, Run and recovery console | Enter | Run the command |
| File Explorer | Enter | Open the selected item |
| Power Options | Enter | Confirm the choice |
| Task Manager | F5 | Refresh |
| Task Manager | Ctrl+Delete | End the simulated task |
| Snake | Arrow keys or WASD | Move |
| Snake | Esc | Close |
| Standalone GPU installer (first window) | Esc | Close |
| App Store (`tkinter_os.py` only) | Enter | Search or download the link |

## What is simulated

Several screens are demonstrations and do not report or change real system state:

- Task Manager CPU, memory, disk, network, GPU, and VRAM readings are synthetic sample values.
- Firmware-style CPU/GPU performance profiles and security settings only change this app's saved settings. They do not tune hardware, secure boot, or Windows security.
- Recovery volumes are virtual examples. Formatting them does not format a Windows drive or delete your files.
- The Store and marketplace are local demos. They do not sell products or process payments; do not enter real payment details.
- Nswift does not detect the GPU or download/install drivers.

The Device Manager reads present Windows devices but is read-only. Defender actions are on-demand scans through Windows' own tools, not a replacement antivirus. Apps launched by this project run with your normal Windows account permissions; the project is not a security sandbox.

## Local data

The app stores its account database, app files, downloads, store data, and settings under `%LOCALAPPDATA%\TkinterOS`. This folder is separate for each Windows account. Local app passwords are stored as salted PBKDF2 hashes.

## Project files

- `Python_OS_Enhanced.py` — application source
- `run.bat` — Windows launcher and first-run setup
- `requirements.txt` — Python package requirements
- `tkinter_os.py` — alternate version with an app store
- `game.py` — CPU simulator
- `install_snake.bat` — optional Snake game support
- `assets/` — desktop and app images
- `Nswift GPU Drivers/` — images used by the Nswift interface demo
- -'App_Store.py' - App store function
- 'Device_Manager.py'- Device Manager of the OS
- 

MIT License. See the `LICENSE` file.
