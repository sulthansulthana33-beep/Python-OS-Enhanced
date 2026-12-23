import json
import math
import os
import random
import time
import tkinter as tk
from array import array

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


# ============================================================
# EDIT HERE: SIMULATED FPS (higher number = faster GPU)
# ============================================================
# FPS of each GPU on the "Balanced" preference.
GPU_FPS = {
    "BlueForce AGX 190": 390, "BlueForce AGX 180": 330,
    "BlueForce AGX 170": 270, "BlueForce AGX 160": 200,
    "BlueForce AGX 150": 150,
    "Quadro Q9000": 180, "Quadro Q8000": 150,
    "Quadro Q7000": 120, "Quadro Q6000": 95,
    "AGX Pro 9900": 210, "AGX Pro 9800": 175,
    "AGX Pro 9700": 140, "AGX Pro 9600": 110,
    "Titan X90": 280, "Titan X80": 230, "Titan X70": 185,
    "W1000": 90, "W2000": 125, "W3000": 170,
}
DEFAULT_FPS = 60  # used for a GPU that is not listed above

# How each image preference changes the FPS (1.0 = no change)
QUALITY_FPS = {"Performance": 1.7, "Balanced": 1.0, "Quality": 0.7}


def simulated_fps(model, quality):
    return GPU_FPS.get(model, DEFAULT_FPS) * QUALITY_FPS[quality]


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
            "quality": "Balanced", "render": "Shaded", "speed": "Normal",
            "animate": True, "resolution": "1920 x 1080", "refresh": "144 Hz", "vsync": True}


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
# 3D PREVIEW (real 3D maths drawn on a Tkinter canvas)
# ============================================================
# Preference: (segments around the ring, segments around the tube)
QUALITY = {"Performance": (14, 7), "Balanced": (24, 12), "Quality": (36, 18)}
SPEEDS = {"Slow": 0.5, "Normal": 1.2, "Fast": 2.5}


def torus(rings, sides):
    """Return the four corner points and surface normal of every face."""
    def point(i, j):
        u, v = 2 * math.pi * i / rings, 2 * math.pi * j / sides
        r = 1.5 + 0.6 * math.cos(v)
        return r * math.cos(u), r * math.sin(u), 0.6 * math.sin(v)

    faces = []
    for i in range(rings):
        u = 2 * math.pi * (i + 0.5) / rings
        for j in range(sides):
            v = 2 * math.pi * (j + 0.5) / sides
            normal = (math.cos(v) * math.cos(u), math.cos(v) * math.sin(u),
                      math.sin(v))
            corners = [point(i, j), point(i + 1, j),
                       point(i + 1, j + 1), point(i, j + 1)]
            faces.append((corners, normal))
    return faces


# GPU rendering through OpenGL. Needs: pip install moderngl
VERTEX_SHADER = """
#version 330
uniform mat3 rotation;
in vec3 position;
in vec3 normal;
out vec3 n;
void main() {
    vec3 p = rotation * position;
    n = rotation * normal;
    float w = 5.5 - p.z;
    gl_Position = vec4(p.x * 330.0 / 270.0, p.y * 330.0 / 135.0,
                       -p.z / 4.0 * w, w);
}
"""
FRAGMENT_SHADER = """
#version 330
uniform bool flat_colour;
uniform vec3 colour;
in vec3 n;
out vec4 result;
void main() {
    float light = max(0.0, dot(normalize(n), vec3(-0.4, -0.5, 0.77)));
    vec3 lit = colour * (0.18 + 0.82 * light) + vec3(0.55 * pow(light, 24.0));
    result = vec4(flat_colour ? colour : lit, 1.0);
}
"""


class GpuRenderer:
    def __init__(self):
        import moderngl
        self.gl = moderngl
        self.ctx = moderngl.create_standalone_context(require=330)
        self.name = self.ctx.info["GL_RENDERER"]
        software = ("llvmpipe", "softpipe", "swiftshader", "gdi generic",
                    "microsoft basic render")
        if any(word in self.name.lower() for word in software):
            raise RuntimeError("no graphics card available to OpenGL")
        self.program = self.ctx.program(vertex_shader=VERTEX_SHADER,
                                        fragment_shader=FRAGMENT_SHADER)
        size = (540, 270)
        samples = min(4, self.ctx.max_samples)  # real anti-aliasing
        self.target = self.ctx.framebuffer(
            self.ctx.renderbuffer(size, samples=samples),
            self.ctx.depth_renderbuffer(size, samples=samples))
        self.output = self.ctx.simple_framebuffer(size)
        self.meshes = {}

    def mesh(self, quality):
        if quality not in self.meshes:
            values = array("f")
            for corners, _ in torus(*QUALITY[quality]):
                for index in (0, 1, 2, 0, 2, 3):
                    x, y, z = corners[index]
                    ring = 1.5 / math.hypot(x, y)  # centre of the tube
                    values.extend((x, y, z, (x - x * ring) / 0.6,
                                   (y - y * ring) / 0.6, z / 0.6))
            buffer = self.ctx.buffer(values.tobytes())
            self.meshes[quality] = self.ctx.vertex_array(
                self.program, [(buffer, "3f 3f", "position", "normal")])
        return self.meshes[quality]

    def render(self, ax, ay, quality, style):
        ca, sa, cb, sb = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
        # Column by column: turn around X, then around Y
        self.program["rotation"].value = (
            cb, 0.0, -sb, sb * sa, ca, cb * sa, sb * ca, -sa, cb * ca)
        mesh = self.mesh(quality)
        self.target.use()
        self.ctx.clear(0.043, 0.043, 0.043, depth=1.0)
        self.ctx.enable(self.gl.DEPTH_TEST)
        self.ctx.depth_func = "<="
        green = (0.463, 0.725, 0.0)
        self.ctx.wireframe = style == "Wireframe"
        self.program["flat_colour"].value = style == "Wireframe"
        self.program["colour"].value = green
        mesh.render()
        if style == "Shaded + edges":
            self.ctx.wireframe = True
            self.program["flat_colour"].value = True
            self.program["colour"].value = (0.1, 0.1, 0.1)
            mesh.render()
        self.ctx.wireframe = False
        self.ctx.copy_framebuffer(self.output, self.target)
        return Image.frombytes("RGB", (540, 270), self.output.read())


_gpu = {"tried": False, "renderer": None}


def get_gpu_renderer():
    """Create the GPU renderer once; None means draw with the CPU."""
    if not _gpu["tried"]:
        _gpu["tried"] = True
        try:
            _gpu["renderer"] = GpuRenderer()
        except Exception as error:  # missing module, driver or OpenGL 3.3
            print(f"Nswift preview uses CPU drawing: {error}")
    return _gpu["renderer"]


def build_3d_page(tab, model):
    canvas = tk.Canvas(tab, width=540, height=270, bg="#0b0b0b",
                       highlightthickness=1, highlightbackground=LINE,
                       cursor="fleur")
    canvas.pack(anchor="w")
    view = {"ax": 0.9, "ay": 0.0, "mouse": None, "time": time.perf_counter(),
            "fps": 0.0, "fps_time": 0.0, "shown": None, "quality": None, "faces": []}

    def press(event):
        view["mouse"] = (event.x, event.y)

    def drag(event):
        x, y = view["mouse"]
        view["ay"] += (event.x - x) * 0.01
        view["ax"] += (event.y - y) * 0.01
        press(event)

    canvas.bind("<ButtonPress-1>", press)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", lambda _e: view.update(mouse=None))

    controls = tk.Frame(tab, bg=BG)
    controls.pack(anchor="w", fill="x", pady=(10, 0))
    for column, (title, key, values) in enumerate((
            ("Image preference", "quality", list(QUALITY)),
            ("Rendering", "render", ["Shaded", "Shaded + edges", "Wireframe"]),
            ("Rotation speed", "speed", list(SPEEDS)))):
        text(controls, title, color=GREY).grid(row=0, column=column, sticky="w")
        dropdown(controls, values, SETTINGS[key],
                 lambda v, k=key: SETTINGS.update({k: v}), 13).grid(
                     row=1, column=column, padx=(0, 10), sticky="w")
    toggle(tab, "Animate preview", SETTINGS["animate"],
           lambda v: SETTINGS.update(animate=v)).pack(anchor="w", pady=12)
    text(tab, "Drag the model to turn it. These settings change this "
         "preview only.", 10, GREY).pack(anchor="w")

    def rotate(point):
        x, y, z = point
        ca, sa = math.cos(view["ax"]), math.sin(view["ax"])
        cb, sb = math.cos(view["ay"]), math.sin(view["ay"])
        y, z = y * ca - z * sa, y * sa + z * ca
        return x * cb + z * sb, y, z * cb - x * sb

    renderer = {"gpu": get_gpu_renderer()}
    text(tab, f"GPU: Nswift {model} (simulated)", 11, GREEN, True).pack(anchor="w")

    def overlay():
        now = time.perf_counter()
        # Refresh twice a second, or at once when the preference changes
        if now - view["fps_time"] > 0.5 or view["shown"] != SETTINGS["quality"]:
            view["fps_time"], view["shown"] = now, SETTINGS["quality"]
            view["fps"] = (simulated_fps(model, SETTINGS["quality"])
                           * random.uniform(0.97, 1.03))
        canvas.create_text(10, 10, anchor="nw", fill=WHITE, font=font(10, True),
                           text=f"{view['fps']:.0f} FPS (simulated)  |  "
                                f"{len(view['faces'])} polygons")

    def draw():
        if view["quality"] != SETTINGS["quality"]:
            view["quality"] = SETTINGS["quality"]
            view["faces"] = torus(*QUALITY[view["quality"]])
        if renderer["gpu"]:
            try:
                image = renderer["gpu"].render(
                    view["ax"], view["ay"], SETTINGS["quality"], SETTINGS["render"])
                view["photo"] = ImageTk.PhotoImage(image, master=canvas)
                canvas.delete("all")
                canvas.create_image(1, 1, anchor="nw", image=view["photo"])
                overlay()
                return
            except Exception as error:
                renderer["gpu"] = None
                print(f"Nswift preview switched to CPU drawing: {error}")
        wire = SETTINGS["render"] == "Wireframe"
        visible = []
        for corners, normal in view["faces"]:
            points = [rotate(c) for c in corners]
            nx, ny, nz = rotate(normal)
            light = max(0.0, -0.4 * nx - 0.5 * ny + 0.77 * nz)
            visible.append((sum(q[2] for q in points), points, light, nz))
        visible.sort(key=lambda face: face[0])  # far faces are drawn first

        canvas.delete("all")
        for _, points, light, nz in visible:
            screen = []
            for x, y, z in points:
                scale = 330 / (5.5 - z)  # perspective: near looks bigger
                screen += (270 + x * scale, 135 + y * scale)
            if wire:
                canvas.create_polygon(screen, fill="", outline=GREEN)
                continue
            shade = 0.18 + 0.82 * light
            shine = int(140 * light ** 12)
            colour = "#%02x%02x%02x" % tuple(
                min(255, int(c * shade) + shine) for c in (118, 185, 0))
            edge = "#1a1a1a" if SETTINGS["render"] == "Shaded + edges" else colour
            canvas.create_polygon(screen, fill=colour, outline=edge)
        overlay()

    def animate():
        if not canvas.winfo_exists():
            return
        now = time.perf_counter()
        step, view["time"] = now - view["time"], now
        if canvas.winfo_ismapped():  # no work while another page is open
            if SETTINGS["animate"] and view["mouse"] is None:
                amount = SPEEDS[SETTINGS["speed"]] * min(step, 0.1)
                view["ay"] += amount
                view["ax"] += amount * 0.4
            draw()
        canvas.after(16, animate)

    animate()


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
                         ("SETTINGS", ("3D settings", "Power and cooling", "Display")),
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

    build_3d_page(tabs["3D settings"], model)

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


def installed_drivers():
    """List installed simulated GPUs (currently one saved GPU)."""
    driver = installed_driver()
    return [driver] if driver is not None else []


def remove_driver(series, model):
    """Remove only the matching simulated GPU state; never touch real drivers."""
    if installed_driver() != (series, model):
        return False
    try:
        os.remove(STATE_FILE)
    except FileNotFoundError:
        return False
    except OSError as error:
        print(f"Nswift could not remove the simulated driver: {error}")
        return False
    return True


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
