import json
import os
import random
import tkinter as tk

from PIL import Image, ImageTk

PROJECT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))

# ============================================================
# EDIT HERE: GPU DETAILS
# ============================================================
# 1. New GPU: add its name to NSWIFT_GPU_DATABASE (below).
# 2. Its details: add a block to GPU_DETAILS using this format.
#    Skip any line you don't need; it shows as "Not specified".
#
#    "Model name": {
#        "Architecture": "", "Cores": "", "Memory": "", "Memory type": "",
#        "Bus width": "", "Base clock (MHz)": 0, "Boost clock (MHz)": 0,
#        "Power (W)": "", "Outputs": "", "Release year": "",
#        "Any extra label": "any extra information",
#    },

SPEC_FIELDS = ("Architecture", "Cores", "Memory", "Memory type", "Bus width",
               "Base clock (MHz)", "Boost clock (MHz)", "Power (W)",
               "Outputs", "Release year")

GPU_DETAILS = {
    # Example values (made up). Change them to your own.
    "BlueForce AGX 190": {
        "Architecture": "Nswift Nova", "Cores": "12288", "Memory": "24 GB",
        "Memory type": "GDDR6X", "Bus width": "384-bit",
        "Base clock (MHz)": 2100, "Boost clock (MHz)": 2600,
        "Power (W)": "350", "Outputs": "3x DisplayPort, 1x HDMI",
        "Release year": "2026", "Cooling": "Triple fan",
    },
    "W3000": {
        "Architecture": "Nswift Nova W", "Memory": "48 GB",
        "Best for": "Workstation rendering",
    },
}


def gpu_details(model):
    """All standard fields for a model, followed by any extra ones."""
    details = dict.fromkeys(SPEC_FIELDS, "Not specified")
    details.update(GPU_DETAILS.get(model, {}))
    return details


# GPU list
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


# ============================================================
# THEME AND REUSABLE WIDGETS
# ============================================================
BG, SIDE, CARD, LINE = "#1a1a1a", "#111111", "#262626", "#3a3a3a"
GREEN, WHITE, GREY = "#76B900", "#f2f2f2", "#9a9a9a"

# Mode: (GPU load %, temperature C, clock factor, fan %)
MODES = {"Quiet": (25, 48, 0.7, 30), "Balanced": (45, 60, 0.85, 50),
         "Performance": (70, 72, 1.0, 75)}
SETTINGS = {"mode": "Balanced", "auto_fan": True, "fan": 50,
            "resolution": "1920 x 1080", "refresh": "144 Hz", "vsync": True}


def font(size=11, bold=False):
    return ("Segoe UI", size, "bold" if bold else "normal")


def text(parent, value="", size=11, color=WHITE, bold=False, **extra):
    extra.setdefault("bg", parent["bg"])
    return tk.Label(parent, text=value, fg=color, font=font(size, bold), **extra)


def button(parent, value, command, primary=True):
    colour, hover = (GREEN, "#8fd400") if primary else (LINE, "#4d4d4d")
    widget = tk.Button(parent, text=value, command=command, bg=colour,
                       fg="black" if primary else WHITE, activebackground=hover,
                       relief="flat", bd=0, font=font(11, True),
                       cursor="hand2", padx=18, pady=7)
    widget.bind("<Enter>", lambda _e: widget.configure(bg=hover))
    widget.bind("<Leave>", lambda _e: widget.configure(bg=colour))
    return widget


def dropdown(parent, values, current, command=None, width=24):
    variable = tk.StringVar(parent, current)
    widget = tk.OptionMenu(parent, variable, *values, command=command)
    widget.configure(bg=CARD, fg=WHITE, activebackground=LINE, width=width,
                     activeforeground=WHITE, highlightthickness=1,
                     highlightbackground=LINE, relief="flat", font=font())
    widget["menu"].configure(bg=CARD, fg=WHITE, activebackground=GREEN,
                             activeforeground="black", font=font())
    widget.variable = variable
    return widget


def toggle(parent, value, initial, command):
    state = {"on": initial}
    row = tk.Frame(parent, bg=parent["bg"])
    canvas = tk.Canvas(row, width=44, height=22, bg=parent["bg"],
                       highlightthickness=0, cursor="hand2")
    canvas.pack(side="left")
    text(row, value).pack(side="left", padx=10)

    def draw():
        canvas.delete("all")
        canvas.create_line(11, 11, 33, 11, width=20, capstyle="round",
                           fill=GREEN if state["on"] else LINE)
        x = 33 if state["on"] else 11
        canvas.create_oval(x - 8, 3, x + 8, 19, fill=WHITE, outline="")

    def click(_event):
        state["on"] = not state["on"]
        draw()
        command(state["on"])

    canvas.bind("<Button-1>", click)
    draw()
    return row


def meter(parent, width, height=8):
    canvas = tk.Canvas(parent, width=width, height=height, bg=LINE,
                       highlightthickness=0)
    fill = canvas.create_rectangle(0, 0, 0, height, fill=GREEN, outline="")
    canvas.set = lambda percent: canvas.coords(
        fill, 0, 0, width * max(0, min(percent, 100)) / 100, height)
    return canvas


# ============================================================
# CONTROL PANEL (readings are simulated)
# ============================================================
def build_control_panel(page, series, model, on_back):
    details = gpu_details(model)
    header = tk.Frame(page, bg=SIDE)
    header.place(x=0, y=0, relwidth=1, height=52)
    tk.Frame(header, bg=GREEN, width=6).pack(side="left", fill="y")
    text(header, "NSWIFT Control Panel", 15, bold=True).pack(side="left", padx=14)
    button(header, "✕", on_back, False).pack(side="right", padx=8)
    text(header, f"Nswift {model}", 10, GREY).pack(side="right", padx=8)

    sidebar = tk.Frame(page, bg=SIDE)
    sidebar.place(x=0, y=52, width=190, relheight=1, height=-52)
    body = tk.Frame(page, bg=BG)
    body.place(x=210, y=68, width=565, height=515)
    tabs, links = {}, {}

    def show(name):
        for key, tab in tabs.items():
            tab.pack_forget()
            links[key].configure(bg=SIDE, fg=GREY)
        tabs[name].pack(fill="both", expand=True)
        links[name].configure(bg=CARD, fg=GREEN)

    for group, names in (("MONITOR", ("Performance", "System info")),
                         ("SETTINGS", ("Power and cooling", "Display")),
                         ("SUPPORT", ("Drivers",))):
        text(sidebar, group, 9, GREY, True).pack(anchor="w", padx=16, pady=(16, 4))
        for name in names:
            tabs[name] = tk.Frame(body, bg=BG)
            text(tabs[name], name, 18, bold=True).pack(anchor="w", pady=(0, 12))
            links[name] = tk.Label(sidebar, text=name, anchor="w", bg=SIDE,
                                   fg=GREY, font=font(11, True), padx=22,
                                   pady=8, cursor="hand2")
            links[name].pack(fill="x")
            links[name].bind("<Button-1>", lambda _e, n=name: show(n))

    # Performance: live tiles and graph
    grid = tk.Frame(tabs["Performance"], bg=BG)
    grid.pack(fill="x")
    tiles = []
    for i, name in enumerate(("GPU load", "Temperature", "Core clock", "Fan speed")):
        tile = tk.Frame(grid, bg=CARD, padx=14, pady=10)
        tile.grid(row=i // 2, column=i % 2, padx=(0, 10), pady=(0, 10), sticky="w")
        text(tile, name, 10, GREY).pack(anchor="w")
        value = text(tile, "--", 19, bold=True)
        value.pack(anchor="w")
        bar = meter(tile, 235, 5)
        bar.pack(pady=(6, 0))
        tiles.append((value, bar))
    text(tabs["Performance"], "GPU load, last 60 seconds (simulated)",
         10, GREY).pack(anchor="w", pady=(6, 4))
    graph = tk.Canvas(tabs["Performance"], width=540, height=170, bg=CARD,
                      highlightthickness=0)
    graph.pack(anchor="w")
    history = []

    # System info: specification table that scrolls with the mouse wheel
    specs = tk.Text(tabs["System info"], bg=CARD, fg=WHITE, font=font(),
                    relief="flat", height=17, width=64, padx=14, pady=10,
                    tabs=(200,), wrap="word")
    specs.tag_configure("key", foreground=GREY)
    rows = [("GPU", f"Nswift {model}"), ("Series", series), *details.items()]
    for key, value in rows:
        specs.insert("end", f"{key}\t", "key")
        specs.insert("end", f"{value}\n")
    specs.configure(state="disabled", spacing1=3, spacing3=3)
    specs.pack(anchor="w")

    def copy_specs():
        page.clipboard_clear()
        page.clipboard_append("\n".join(f"{k}: {v}" for k, v in rows))

    button(tabs["System info"], "Copy details", copy_specs, False).pack(
        anchor="w", pady=10)

    # Power and cooling
    power = tabs["Power and cooling"]
    text(power, "Power mode", color=GREY).pack(anchor="w")
    dropdown(power, list(MODES), SETTINGS["mode"],
             lambda v: SETTINGS.update(mode=v)).pack(anchor="w", pady=(4, 20))
    toggle(power, "Automatic fan control", SETTINGS["auto_fan"],
           lambda v: SETTINGS.update(auto_fan=v)).pack(anchor="w")
    text(power, "Manual fan speed % (used when automatic is off)",
         color=GREY).pack(anchor="w", pady=(20, 0))
    slider = tk.Scale(power, from_=20, to=100, orient="horizontal", length=420,
                      bg=BG, fg=WHITE, troughcolor=LINE, activebackground=GREEN,
                      highlightthickness=0, bd=0,
                      command=lambda v: SETTINGS.update(fan=int(float(v))))
    slider.set(SETTINGS["fan"])
    slider.pack(anchor="w")

    # Display
    display = tabs["Display"]
    for title, key, values in (
            ("Resolution", "resolution",
             ["1280 x 720", "1920 x 1080", "2560 x 1440", "3840 x 2160"]),
            ("Refresh rate", "refresh", ["60 Hz", "120 Hz", "144 Hz", "240 Hz"])):
        text(display, title, color=GREY).pack(anchor="w")
        dropdown(display, values, SETTINGS[key],
                 lambda v, k=key: SETTINGS.update({k: v})).pack(
                     anchor="w", pady=(4, 18))
    toggle(display, "Vertical sync", SETTINGS["vsync"],
           lambda v: SETTINGS.update(vsync=v)).pack(anchor="w")

    # Drivers
    drivers = tabs["Drivers"]
    text(drivers, "Nswift Driver 1.0.0 (simulated)", 13, bold=True).pack(anchor="w")
    result = text(drivers, "Installation simulation completed", color=GREY)
    result.pack(anchor="w", pady=(4, 16))

    def check_updates():
        result.configure(text="Checking (simulated)...")
        page.after(1500, lambda: result.winfo_exists() and result.configure(
            text="You have the latest simulated driver."))

    button(drivers, "Check for updates", check_updates).pack(anchor="w")

    def update():
        if not page.winfo_exists():
            return
        load, temp, factor, fan = MODES[SETTINGS["mode"]]
        try:
            boost = int(details["Boost clock (MHz)"])
        except (TypeError, ValueError):
            boost = 2500
        load += random.randint(-6, 6)
        temp += random.randint(-2, 2)
        clock = int(boost * factor) + random.randint(-40, 40)
        if not SETTINGS["auto_fan"]:
            temp -= round((SETTINGS["fan"] - fan) * 0.2)
            fan = SETTINGS["fan"]
        readings = ((f"{load}%", load), (f"{temp} °C", temp),
                    (f"{clock} MHz", clock * 100 / boost), (f"{fan}%", fan))
        for (value, bar), (words, percent) in zip(tiles, readings):
            value.configure(text=words)
            bar.set(percent)
        history.append(load)
        del history[:-60]
        graph.delete("all")
        for y in (42, 85, 127):
            graph.create_line(0, y, 540, y, fill=LINE)
        if len(history) > 1:
            points = [c for i, v in enumerate(history)
                      for c in (i * 540 / 59, 170 - v * 1.7)]
            graph.create_line(*points, fill=GREEN, width=2)
        page.after(1000, update)

    show("Performance")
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

    summary = label(selection, "", 400, 370, 10, GREY)

    def show_summary(model):
        info = gpu_details(model)
        summary.configure(text=f"Memory: {info['Memory']}   |   "
                               f"Architecture: {info['Architecture']}")

    first = next(iter(NSWIFT_GPU_DATABASE))
    model_menu = dropdown(selection, NSWIFT_GPU_DATABASE[first],
                          NSWIFT_GPU_DATABASE[first][0], show_summary, 34)
    model_menu.place(x=400, y=318, anchor="center")

    def update_models(series):
        models = NSWIFT_GPU_DATABASE[series]
        menu = model_menu["menu"]
        menu.delete(0, "end")
        for name in models:
            menu.add_command(label=name, command=lambda n=name: (
                model_menu.variable.set(n), show_summary(n)))
        model_menu.variable.set(models[0])
        show_summary(models[0])

    series_menu = dropdown(selection, list(NSWIFT_GPU_DATABASE), first,
                           update_models, 34)
    series_menu.place(x=400, y=222, anchor="center")
    label(selection, "Select GPU Model", 400, 278, 14)
    show_summary(model_menu.variable.get())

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
        selected_series = series_menu.variable.get()
        selected_model = model_menu.variable.get()
        installation = new_page(NSWIFT_INSTALL_BACKGROUND)
        _nswift_state["installation"] = installation
        installation.lift()
        label(installation, "Nswift Driver Installation", 400, 75, 28)
        label(installation, f"GPU Series: {selected_series}\nInstalling driver for:\nNswift {selected_model}",
              400, 190, 20, "#00BFFF")
        status = label(installation, "Preparing installation...", 400, 310, 16)
        bar = meter(installation, 500, 12)
        bar.place(x=150, y=364)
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

        finish = button(installation, "Finish", complete_installation)
        back = button(installation, "Back", finish_installation, False)
        back.place(x=15, y=15)

        def update_progress():
            nonlocal progress
            jobs["progress"] = None
            if not installation.winfo_exists():
                return
            progress += 1
            bar.set(progress)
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

    button(selection, "INSTALL DRIVER", open_installation).place(
        x=290, y=410, width=220, height=45)
    button(selection, "Exit" if on_exit else "Back to desktop", exit_installer, False).place(
        x=310, y=505, width=180, height=35)
    selection.lift()

if __name__ == "__main__":
    window = tk.Tk()
    window.title("Nswift GPU Driver Installer")
    window.geometry("800x600")
    window.resizable(False, False)
    open_nswift_installer(window, on_exit=window.destroy)
    window.mainloop()
