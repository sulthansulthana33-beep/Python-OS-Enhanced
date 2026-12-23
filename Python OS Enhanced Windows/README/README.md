# Python OS Enhanced

A Windows-style desktop simulation built with Python and Tkinter, with a start menu, built-in apps and a boot sequence. It runs on top of Windows. It is not a separate operating system and does not replace Windows.

**Owned by:** Muhammed Sulthan N
**Website:** https://sulthansulthana33-beep.github.io/Python-OS-Enhanced/

## Contents

- [Requirements](#requirements)
- [Install and run](#install-and-run)
- [Features](#features)
- [Using the program](#using-the-program)
- [What is simulated](#what-is-simulated)
- [Safety and local data](#safety-and-local-data)
- [Project files](#project-files)
- [License](#license)

## Requirements

- Windows
- Python 3.9 or newer, installed with Tcl/Tk
- Pillow 9.1 or newer

## Install and run

Keep all the project files together in one folder, then double-click `run.bat`. On first launch it creates a virtual environment in `%LOCALAPPDATA%\TkinterOS\venv` and installs Pillow, which needs an internet connection.

To run it manually:

```
py -3 -m pip install -r requirements.txt
py -3 Python_OS_Enhanced.py
```

## Features

| App | What it does |
| --- | --- |
| Desktop and Start menu | Shortcuts, app search, clock and settings |
| App Store | Installs, runs and removes single-file Python apps |
| Music Player | Plays MP3, WAV and WMA with a playlist, seek bar and volume |
| Calculator, Notepad, Paint | Everyday tools |
| File Explorer | Browses the app's managed folders |
| Browser | Opens web addresses in your default Windows browser |
| Snake Game | Arrow keys or WASD, Esc to close |
| Project Shell | Built-in commands only; Windows commands are disabled |
| Task Manager | Simulated processes and performance graphs |
| Device Manager | Simulated hardware and Nswift drivers |
| Security Center | Diagnostics and, where available, Microsoft Defender scans |
| Local AI Assistant | Chat with a local Ollama model |
| Amazon (demo) | Practice marketplace with cart, orders and demo wallet |
| Nswift GPU Driver Installer | Demonstration driver installer and control panel |

## Using the program

**App Store.** Open it from the Start menu or type `start store` in Project Shell. Choose an app and click **Install**, then **Run**. The built-in catalog has Clock, Turtle Paint, Tower of Hanoi, Sorting Visualizer, Yin Yang, Forest and Byte Design, downloaded from Python's official GitHub repository and checked against a SHA-256 checksum. **Install from link** accepts an HTTPS link to a `.py` file.

**Music Player.** Open it from the Start menu or type `start music`. Click **Add** to choose songs.

**Boot Setup.** Sign in, then press **F2** while the desktop is booting. Here you can change startup, performance, security and display settings. The **Devices** tab adds or removes processors, display adapters, network adapters and other components. Device changes save immediately and appear in Device Manager. Task Manager shows the CPU, GPU and network adapter names.

**Recovery tools.** Press **F5** on the locked desktop, if your security profile allows it.

**Local AI Assistant.** Install [Ollama](https://ollama.com) and a model first. The app connects to `127.0.0.1:11434`.

## What is simulated

- Task Manager usage figures are generated sample values.
- Device Manager hardware is virtual. It does not read or change your PC's devices.
- Boot Setup CPU, GPU and Secure Boot settings affect only this project.
- Recovery volumes are virtual. Formatting them does not erase real drives.
- The marketplace does not sell anything or take payments. Do not enter real card details.
- The Nswift installer does not install real drivers.

## Safety and local data

Apps run with your normal Windows account permissions. This project is **not a security sandbox**, so only install App Store links from authors you trust.

Accounts, settings, installed apps and downloads are stored under `%LOCALAPPDATA%\TkinterOS`, separately for each Windows user. Local account passwords are stored as salted PBKDF2 hashes.

## Project files

| File or folder | Purpose |
| --- | --- |
| `Python_OS_Enhanced.py` | Main program |
| `App_Store.py` | App Store |
| `Music_Player.py` | Music Player |
| `Device_Manager.py` | Device Manager and saved hardware list |
| `Nswift_GPU_Driver_Installer.py` | Nswift installer demo |
| `run.bat` | Windows launcher and first-run setup |
| `requirements.txt` | Python packages |
| `assets/` | Desktop and app images |
| `Nswift GPU Drivers/` | Images for the Nswift demo |
| `game.py` | Game |
| `install_snake.bat` | Snake game installer script |

## License

MIT License
