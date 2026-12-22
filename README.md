# Python-OS
This python OS will only work on windows . This is a OS simulator created using python by Muhammed Sulthan. 
# Tkinter OS for other Windows PCs

This folder is a portable source bundle. It removes paths tied to one Windows user and keeps writable app data in the current user's local app-data folder.

## Start the app

1. Install Python 3.9 or newer for Windows, including Tcl/Tk (Tkinter).
2. Copy or extract the complete `TkinterOS_Portable` folder to a location you can write to, such as Documents.
3. Double-click `run.bat`.

The first launch creates a private Python environment under `%LOCALAPPDATA%\TkinterOS` and installs Pillow. An internet connection is needed for that first dependency install. Later launches use the installed copy.

App data, including local accounts, downloads, products, and settings, is saved separately for each Windows user under `%LOCALAPPDATA%\TkinterOS`. When you move the app to a different PC, that PC starts with its own local data.

## Optional features

- The Snake game needs Pygame. Run `install_snake.bat` once after the first successful launch.
- The Local AI Assistant needs Ollama installed and running on that same PC, with a model downloaded there.
- A preset icon set and desktop wallpaper are included in `assets`. Replace those PNGs to customize the look; built-in color fallbacks remain available.
- Browser and app-store features use the internet. Defender tools depend on Microsoft Defender and Windows PowerShell being available.

## If Windows blocks launch

Confirm Python is installed and includes Tcl/Tk, then try `run.bat` again. If the first launch cannot install Pillow, connect to the internet and retry. The app's virtual environment and local data live in `%LOCALAPPDATA%\TkinterOS`; the source folder can be copied to another writable location or PC.

## Some features are underdevelopment
There are some feature, options and functions are still underdevelopment and that all functions that exists in the code may not give an expected result.
