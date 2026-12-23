import json
import os
import random
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

PROJECT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))

# Nswift GPU Driver Installer - integrated Tkinter OS application.
# All driver installation stages below are a visual simulation only.
NSWIFT_GPU_DATABASE = {
    "BlueForce": ["BlueForce AGX 190", "BlueForce AGX 180", "BlueForce AGX 170",
                  "BlueForce AGX 160", "BlueForce AGX 150"],
    "Quadro": ["Quadro Q9000", "Quadro Q8000", "Quadro Q7000", "Quadro Q6000"],
    "AGX Pro": ["AGX Pro 9900", "AGX Pro 9800", "AGX Pro 9700", "AGX Pro 9600"],
    "Titan": ["Titan X90", "Titan X80", "Titan X70"],
    "W series":["W1000","W2000","W3000"]
}
NSWIFT_ASSETS_DIRECTORY = os.path.join(PROJECT_DIRECTORY, "Nswift GPU Drivers")
NSWIFT_MAIN_BACKGROUND = os.path.join(NSWIFT_ASSETS_DIRECTORY, "Nswift_logo.png")
NSWIFT_INSTALL_BACKGROUND = os.path.join(NSWIFT_ASSETS_DIRECTORY, "2nd_image.png")
_nswift_state = {"selection": None, "installation": None}


# Control panel (all readings are simulated)
# Mode: (GPU load %, temperature C, core clock MHz, fan %)
MODES = {"Quiet": (25, 48, 1350, 30), "Balanced": (45, 60, 1900, 50),
         "Performance": (70, 72, 2500, 75)}
SETTINGS = {"mode": "Balanced", "auto_fan": True, "fan": 50,
            "resolution": "1920 x 1080", "refresh": "144 Hz", "vsync": True}


def build_control_panel(page, series, model, on_back):
    dark, card = "#101820", "#1b2733"
    text = {"bg": dark, "fg": "white", "font": ("Arial", 13)}
    toggle = {**text, "selectcolor": card, "activebackground": dark,
              "activeforeground": "white"}

    sidebar = tk.Frame(page, bg=card)
    sidebar.place(x=0, y=0, width=180, relheight=1)
    tk.Label(sidebar, text="Nswift", bg=card, fg="#00BFFF",
             font=("Arial", 22, "bold")).pack(pady=(20, 25))
    tabs = {}

    def show(name):
        for tab in tabs.values():
            tab.place_forget()
        tabs[name].place(x=205, y=20, width=565, height=550)

    for name in ("Dashboard", "Performance", "Display", "Driver info"):
        tabs[name] = tk.Frame(page, bg=dark)
        tk.Label(tabs[name], text=name, bg=dark, fg="white",
                 font=("Arial", 22, "bold")).pack(anchor="w", pady=(0, 20))
        ttk.Button(sidebar, text=name, command=lambda n=name: show(n)).pack(
            fill="x", padx=12, pady=4)
    ttk.Button(sidebar, text="Close", command=on_back).pack(
        side="bottom", fill="x", padx=12, pady=20)

    # Dashboard
    meters = []
    for _ in range(4):
        reading = tk.Label(tabs["Dashboard"], **text)
        reading.pack(anchor="w")
        bar = ttk.Progressbar(tabs["Dashboard"], maximum=100)
        bar.pack(fill="x", pady=(5, 22))
        meters.append((reading, bar))
    tk.Label(tabs["Dashboard"], text="Simulated readings, not from your hardware.",
             bg=dark, fg="gray").pack(anchor="w")

    # Performance
    mode = tk.StringVar(page, SETTINGS["mode"])
    for name in MODES:
        tk.Radiobutton(tabs["Performance"], text=name, value=name, variable=mode,
                       command=lambda: SETTINGS.update(mode=mode.get()),
                       **toggle).pack(anchor="w")
    auto = tk.BooleanVar(page, SETTINGS["auto_fan"])
    slider = tk.Scale(tabs["Performance"], from_=20, to=100, orient="horizontal",
                      label="Manual fan speed (%)", bg=dark, fg="white",
                      highlightthickness=0,
                      command=lambda v: SETTINGS.update(fan=int(float(v))))
    slider.set(SETTINGS["fan"])

    def set_auto():
        SETTINGS["auto_fan"] = auto.get()
        slider.configure(state="disabled" if auto.get() else "normal")

    tk.Checkbutton(tabs["Performance"], text="Automatic fan control",
                   variable=auto, command=set_auto, **toggle).pack(
                       anchor="w", pady=(20, 10))
    slider.pack(fill="x")
    set_auto()

    # Display
    for title, key, values in (
            ("Resolution", "resolution",
             ["1280 x 720", "1920 x 1080", "2560 x 1440", "3840 x 2160"]),
            ("Refresh rate", "refresh", ["60 Hz", "120 Hz", "144 Hz", "240 Hz"])):
        tk.Label(tabs["Display"], text=title, **text).pack(anchor="w")
        box = ttk.Combobox(tabs["Display"], values=values, state="readonly")
        box.set(SETTINGS[key])
        box.bind("<<ComboboxSelected>>",
                 lambda _e, b=box, k=key: SETTINGS.update({k: b.get()}))
        box.pack(anchor="w", pady=(5, 20))
    vsync = tk.BooleanVar(page, SETTINGS["vsync"])
    tk.Checkbutton(tabs["Display"], text="Vertical sync", variable=vsync,
                   command=lambda: SETTINGS.update(vsync=vsync.get()),
                   **toggle).pack(anchor="w")

    # Driver info
    tk.Label(tabs["Driver info"], justify="left", text=(
        f"GPU series: {series}\n\nGPU model: Nswift {model}\n\n"
        "Driver version: 1.0.0 (simulated)\n\n"
        "Status: Installation simulation completed"), **text).pack(anchor="w")

    def update():
        if not page.winfo_exists():
            return
        load, temp, clock, fan = MODES[SETTINGS["mode"]]
        load += random.randint(-5, 5)
        temp += random.randint(-2, 2)
        clock += random.randint(-40, 40)
        if not SETTINGS["auto_fan"]:
            temp -= round((SETTINGS["fan"] - fan) * 0.2)
            fan = SETTINGS["fan"]
        readings = ((f"GPU load: {load}%", load),
                    (f"Temperature: {temp} \u00b0C", temp),
                    (f"Core clock: {clock} MHz", clock / 30),
                    (f"Fan speed: {fan}%", fan))
        for (reading, bar), (words, value) in zip(meters, readings):
            reading.configure(text=words)
            bar.configure(value=value)
        page.after(1000, update)

    show("Dashboard")
    update()


STATE_FILE = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "TkinterOS", "nswift_driver.json")


def installed_driver():
    """Return the saved (series, model), or None if nothing is installed."""
    try:
        with open(STATE_FILE, encoding="utf-8") as file:
            data = json.load(file)
        return data["series"], data["model"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save_driver(series, model):
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as file:
            json.dump({"series": series, "model": model}, file)
    except OSError as error:
        print(f"Nswift could not save the driver: {error}")


_control_panel = {"frame": None}


def close_control_panel():
    frame, _control_panel["frame"] = _control_panel["frame"], None
    if frame is not None:
        try:
            frame.destroy()
        except tk.TclError:
            pass


def open_control_panel(root, on_close=None):
    driver = installed_driver()
    if driver is None:
        return
    close_control_panel()
    frame = tk.Frame(root, bg="#101820", highlightbackground="#59718d",
                     highlightthickness=2)
    frame.place(relx=0.5, rely=0.5, anchor="center", width=800, height=600)
    _control_panel["frame"] = frame

    def close():
        close_control_panel()
        if on_close:
            on_close()

    build_control_panel(frame, *driver, close)
    frame.lift()


def close_nswift_installer():
    """Close the embedded installer without changing the desktop state."""
    panel = _nswift_state.get("selection")
    _nswift_state["selection"] = None
    _nswift_state["installation"] = None
    if panel is not None:
        try:
            if panel.winfo_exists():
                panel.destroy()
        except tk.TclError:
            pass


def open_nswift_installer(root, on_exit=None):
    """Show Nswift as a panel inside Tkinter OS; never minimize the OS window."""
    existing = _nswift_state.get("selection")
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.lift()
                return
        except tk.TclError:
            pass

    w, h = 800, 600
    panel = tk.Frame(root, width=w, height=h, bg="#101820",
                     highlightbackground="#59718d", highlightthickness=2)
    panel.place(relx=0.5, rely=0.5, anchor="center", width=w, height=h)
    panel.lift()
    _nswift_state["selection"] = panel
    pages = {}
    jobs = {"progress": None}

    def add_background(page, path):
        try:
            with Image.open(path) as source:
                image = source.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image, master=root)
            label = tk.Label(page, image=photo, bd=0)
            label.image = photo
            label.place(x=0, y=0, width=w, height=h)
        except (OSError, ValueError) as exc:
            print(f"Nswift background unavailable: {path}: {exc}")

    def new_page(image_path):
        page = tk.Frame(panel, width=w, height=h, bg="#101820")
        page.place(x=0, y=0, width=w, height=h)
        add_background(page, image_path)
        pages[id(page)] = page
        return page

    def label(page, text, x, y, size=17, color="white"):
        widget = tk.Label(page, text=text, font=("Arial", size, "bold"),
                          bg="#222222", fg=color, justify="center", padx=12, pady=7)
        widget.place(x=x, y=y, anchor="center")
        return widget

    selection = new_page(NSWIFT_MAIN_BACKGROUND)
    label(selection, "Nswift GPU Driver Installer", 400, 65, 26)
    label(selection, "Select GPU Series", 400, 185, 17)

    model_menu = ttk.Combobox(selection, values=NSWIFT_GPU_DATABASE["BlueForce"],
                              state="readonly", width=38)
    model_menu.place(x=250, y=315)
    def update_models(series):
        models = NSWIFT_GPU_DATABASE[series]
        model_menu.configure(values=models)
        model_menu.current(0)

    series_menu = ttk.Combobox(selection, values=list(NSWIFT_GPU_DATABASE),
                               state="readonly", width=38)
    series_menu.bind("<<ComboboxSelected>>", lambda _event: update_models(series_menu.get()))
    series_menu.place(x=250, y=215)
    label(selection, "Select GPU Model", 400, 285, 17)
    series_menu.current(0)
    model_menu.current(0)

    def cancel_job():
        if jobs["progress"] is not None:
            try:
                panel.after_cancel(jobs["progress"])
            except tk.TclError:
                pass
            jobs["progress"] = None

    def exit_installer():
        cancel_job()
        close_nswift_installer()
        if on_exit:
            on_exit()

    def open_installation():
        cancel_job()
        selected_series = series_menu.get()
        selected_model = model_menu.get()
        installation = new_page(NSWIFT_INSTALL_BACKGROUND)
        _nswift_state["installation"] = installation
        installation.lift()
        label(installation, "Nswift Driver Installation", 400, 75, 28)
        label(installation, f"GPU Series: {selected_series}\nInstalling driver for:\nNswift {selected_model}",
              400, 190, 20, "#00BFFF")
        status = label(installation, "Preparing installation...", 400, 310, 16)
        bar = ttk.Progressbar(installation, length=500, maximum=100, value=0)
        bar.place(x=150, y=360, height=20)
        pct = label(installation, "0%", 400, 420, 20)
        label(installation, "Simulation only: no real drivers are installed.", 400, 557, 11)
        progress = 0

        def finish_installation():
            cancel_job()
            _nswift_state["installation"] = None
            installation.destroy()
            selection.lift()

        def complete_installation():
            save_driver(selected_series, selected_model)
            cancel_job()
            close_nswift_installer()
            open_control_panel(root, on_close=on_exit)

        finish = ttk.Button(installation, text="Finish", command=complete_installation)
        back = ttk.Button(installation, text="Back", command=finish_installation)
        back.place(x=15, y=15)

        def update_progress():
            nonlocal progress
            jobs["progress"] = None
            if not installation.winfo_exists():
                return
            progress += 1
            bar.configure(value=progress)
            pct.configure(text=f"{progress}%")
            if progress < 20:
                message = "Preparing installation..."
            elif progress < 45:
                message = "Checking GPU compatibility (simulated)..."
            elif progress < 75:
                message = "Extracting driver files (simulated)..."
            elif progress < 100:
                message = "Configuring driver components (simulated)..."
            else:
                message = "Installation simulation completed!"
                finish.place(x=310, y=475)
            status.configure(text=message)
            if progress < 100:
                jobs["progress"] = panel.after(80, update_progress)

        jobs["progress"] = panel.after(500, update_progress)

    ttk.Button(selection, text="Install Driver", command=open_installation).place(
        x=290, y=410, width=220, height=45)
    ttk.Button(selection, text="Exit" if on_exit else "Back to desktop", command=exit_installer).place(
        x=310, y=505, width=180, height=35)
    selection.lift()

if __name__ == "__main__":
    window = tk.Tk()
    window.title("Nswift GPU Driver Installer")
    window.geometry("800x600")
    window.resizable(False, False)
    open_nswift_installer(window, on_exit=window.destroy)
    window.mainloop()
