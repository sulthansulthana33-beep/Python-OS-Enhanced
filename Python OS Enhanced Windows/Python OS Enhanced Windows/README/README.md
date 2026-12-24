# Python OS Enhanced for Windows

Python OS Enhanced is a desktop simulation written in Python with Tkinter. It creates a Windows-style desktop and launches small apps in a full-screen window. It is an application running on Windows, not a separate operating system: it does not boot a computer, replace Windows, or control physical hardware settings.

## Requirements

- Windows with Python 3.9 or newer
- Tcl/Tk included with the Python installation
- Pillow 9.1 or newer (installed by the included launcher on first run)
- Internet access the first time, so the launcher can install Pillow

## Start the main app

1. Keep the whole `Python OS Enhanced Windows` folder together. Do not separate the Python file from `assets` or `Nswift GPU Drivers`.
2. Double-click `run.bat`.
3. On first launch, the script creates a private Python environment under `%LOCALAPPDATA%\TkinterOS\venv`, checks Tkinter, installs Pillow, and starts `Python OS Enhanced.py`.

The app stores its local account database, downloads, installed app files, store data, and settings under `%LOCALAPPDATA%\TkinterOS` for the current Windows user.

## Included features

- Desktop shell with start menu, shortcuts, clock, settings, and window controls
- Calculator, Notepad, paint canvas, file explorer, and an in-app Snake game
- Local app accounts and a built-in command panel with allowlisted commands
- Local AI connection for Ollama at `127.0.0.1` (Ollama and a model must be installed separately)
- Store and marketplace demonstration screens
- Security Center with app diagnostics and optional Windows Defender on-demand scan controls
- Device Manager view that reads the current Windows Plug and Play device list
- Nswift GPU installer interface demonstration
- Task Manager-style project status and firmware-style settings
- Optional helper files: `tkinter_os.py`, `game.py`, `install_snake.bat`, and `apps.json`

## Simulated features and limitations

Some screens are visual simulations. Task Manager CPU, memory, disk, network, GPU, and VRAM readings are synthetic. Firmware-style CPU/GPU profiles do not tune hardware. The recovery volumes are virtual and do not format Windows drives. The store and marketplace do not sell products or process payments; do not enter real payment details. The Nswift interface does not detect a GPU or download/install drivers.

The Device Manager reads Windows device information but does not modify devices. Defender actions use Microsoft Defender tools if available; this app is not an antivirus engine or a source of real-time protection. Apps launched by the project run with your normal Windows account permissions and are not sandboxed.

## Files

- `Python OS Enhanced.py` — entry point launched by `run.bat`
- `tkinter_os.py` — separate Python OS source file; the launcher does not run it
- `run.bat` — Windows setup and launcher
- `requirements.txt` — main app dependency (`Pillow`)
- `assets/` — wallpaper and interface images used by the main app
- `Nswift GPU Drivers/` — images and a standalone Nswift interface script
- `game.py` — separate 8-bit CPU simulator draft
- `install_snake.bat` — optional Pygame installer helper; the main app's Snake game uses Tkinter and does not need Pygame
- `apps.json` — app metadata file

## Issues found in a static review

These issues are in bundled extra files and are not required to launch the main app with `run.bat`:

- `game.py` currently cannot complete its sample run: its main block calls `CPU.run()`, and `load_program()` calls `execute_instruction()`, but those methods are not defined. It also refers to `self.register_A`, which is not initialized.
- `Nswift GPU Drivers/Nswift GPU Driver Installer.py` uses absolute image paths under `C:/Users/LEGION/OneDrive/Desktop/Nswift GPU Drivers/`. Those paths do not match this folder, so the standalone script will not find its background images on a typical install. It also imports `customtkinter`, which is not listed in the main `requirements.txt`.
- `apps.json` names `calculator.zip` and `notes.zip`, but those archive files are not included in this folder. The main launcher does not reference `apps.json`.

## Review performed

A non-executing syntax check passed for all four Python files, and `apps.json` parsed as valid JSON. The image files referenced through the main app's bundled-asset helper were present. This was a static review; the desktop GUI and Windows integrations were not launched as part of it.
