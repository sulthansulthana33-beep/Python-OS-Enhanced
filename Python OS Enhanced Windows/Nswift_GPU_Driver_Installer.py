import datetime
import colorsys
import csv
import json
import math
import os
import random
import time
import tkinter as tk
from tkinter import messagebox
from tkinter import filedialog
from array import array

from PIL import Image, ImageDraw, ImageTk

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

SPEC_FIELDS = ("Architecture", "Cores","AI Cores", "Memory", "Memory type", "Bus width",
               "Base clock (MHz)", "Boost clock (MHz)", "Power (W)",
               "Outputs", "Release year")

GPU_DETAILS = {
    # Example values (made up). Change them to your own.
    "BlueForce AGX 190": {
        "Architecture": "Nswift Nova", "Cores": "22288", "Memory": "32GB","AI Cores": "512 AI Cores",
        "Memory type": "GDDR7", "Bus width": "512-bit",
        "Base clock (MHz)": 2100, "Boost clock (MHz)": 2600,
        "Power (W)": "600", "Outputs": "3x DisplayPort, 1x HDMI",
        "Release year": "2026", "Cooling": "Triple fan",
    },
    "W3000": {
        "Architecture": "Nswift Nova W", "Memory": "48 GB",
        "Best for": "Workstation rendering",
    },
    "BlueForce AGX 180": {
                "Architecture": "Nswift Nova", "Cores": "18288", "Memory": "24 GB","AI Cores": "480 AI Cores",
                "Memory type": "GDDR7", "Bus width": "256-bit",
                "Base clock (MHz)": 2100, "Boost clock (MHz)": 2700,
                "Power (W)": "600", "Outputs": "3x DisplayPort, 1x HDMI",
                "Release year": "2026", "Cooling": "Triple fan",
    },
    "BlueForce AGX 170":{
                "Architecture": "Nswift Nova", "Cores": "12800", "Memory": "24 GB","AI Cores": "420 AI Cores",
                "Memory type": "GDDR7", "Bus width": "256-bit",
                "Base clock (MHz)": 2100, "Boost clock (MHz)": 2690,
                "Power (W)": "545", "Outputs": "3x DisplayPort, 1x HDMI",
                "Release year": "2026", "Cooling": "Triple fan",

    }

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
# GPUs added or edited with add_gpu.py are kept in gpus.json beside this file.
CUSTOM_GPU_FILE = os.path.join(PROJECT_DIRECTORY, "gpus.json")


def load_custom_gpus():
    try:
        with open(CUSTOM_GPU_FILE, encoding="utf-8") as file:
            saved = json.load(file)
        for model, info in saved.items():
            series, fps, specs = str(info["series"]), int(info["fps"]), dict(info["specs"])
            for models in NSWIFT_GPU_DATABASE.values():
                if model in models:
                    models.remove(model)
            NSWIFT_GPU_DATABASE.setdefault(series, []).append(model)
            GPU_FPS[model] = fps
            GPU_DETAILS[model] = {**GPU_DETAILS.get(model, {}), **specs}
        for series in [k for k, v in NSWIFT_GPU_DATABASE.items() if not v]:
            del NSWIFT_GPU_DATABASE[series]
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Nswift could not read gpus.json: {error}")


load_custom_gpus()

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
            "animate": True, "shape": "Torus", "material": "Nswift green",
            "light": -30, "shine": 24, "zoom": 1.0, "resolution": "1920 x 1080", "refresh": "144 Hz", "vsync": True}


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


SHAPES = ("Torus", "Sphere", "Torus knot", "Cube")
RENDERS = ("Shaded", "Shaded + edges", "Wireframe", "Points")
MATERIALS = {"Nswift green": (118, 185, 0), "Gold": (212, 160, 40),
             "Chrome": (170, 180, 195), "Ruby": (200, 30, 70),
             "Ocean": (30, 130, 210)}


def light_vector(degrees):
    """Direction of the lamp as it moves around the model."""
    a = math.radians(degrees)
    return 0.64 * math.sin(a), -0.5, 0.64 * math.cos(a)


def unit(x, y, z):
    length = math.sqrt(x * x + y * y + z * z) or 1.0
    return x / length, y / length, z / length


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def surface(shape, u, v):
    """A point and its outward direction; u and v run from 0 to 1."""
    a, b = 2 * math.pi * u, 2 * math.pi * v
    if shape == "Sphere":
        n = (math.sin(b / 2) * math.cos(a), math.sin(b / 2) * math.sin(a),
             -math.cos(b / 2))
        return tuple(1.8 * c for c in n), n
    if shape == "Torus":
        n = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
        return (1.5 * math.cos(a) + 0.6 * n[0], 1.5 * math.sin(a) + 0.6 * n[1],
                0.6 * n[2]), n

    def knot(t):  # centre line of a 2,3 torus knot
        r = 1.3 + 0.5 * math.cos(3 * t)
        return (r * math.cos(2 * t), r * math.sin(2 * t),
                0.5 * math.sin(3 * t))

    centre = knot(a)
    along = unit(*(p - q for p, q in zip(knot(a + 0.001), centre)))
    side = unit(*cross(along, (0, 0, 1)))
    up = cross(side, along)
    n = tuple(math.cos(b) * s + math.sin(b) * t for s, t in zip(side, up))
    return tuple(c + 0.28 * d for c, d in zip(centre, n)), n


def build_mesh(shape, quality):
    """Faces as (four corners, four corner normals, middle normal)."""
    faces = []
    rings, sides = QUALITY[quality]
    if shape == "Cube":
        cells = max(1, sides // 3)
        for axis in range(3):
            for sign in (-1, 1):
                def put(x, y):
                    point = [1.2 * x, 1.2 * y]
                    point.insert(axis, 1.2 * sign)
                    return tuple(point)
                normal = tuple(sign if k == axis else 0 for k in range(3))
                for i in range(cells):
                    for j in range(cells):
                        x0, y0 = 2 * i / cells - 1, 2 * j / cells - 1
                        x1, y1 = x0 + 2 / cells, y0 + 2 / cells
                        faces.append(([put(x0, y0), put(x1, y0), put(x1, y1),
                                       put(x0, y1)], [normal] * 4, normal))
        return faces
    if shape == "Torus knot":
        rings, sides = rings * 3, max(6, sides * 2 // 3)
    for i in range(rings):
        for j in range(sides):
            four = [surface(shape, (i + di) / rings, (j + dj) / sides)
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1))]
            middle = surface(shape, (i + 0.5) / rings, (j + 0.5) / sides)[1]
            faces.append(([p for p, _ in four], [n for _, n in four], middle))
    return faces


# GPU rendering through OpenGL. Needs: pip install moderngl
VERTEX_SHADER = """
#version 330
uniform mat3 rotation;
uniform float zoom;
in vec3 position;
in vec3 normal;
out vec3 n;
void main() {
    vec3 p = rotation * position * zoom;
    n = rotation * normal;
    float w = 5.5 - p.z;
    gl_Position = vec4(p.x * 300.0 / 270.0, p.y * 300.0 / 120.0,
                       -p.z / 4.0 * w, w);
}
"""
FRAGMENT_SHADER = """
#version 330
uniform bool flat_colour;
uniform vec3 colour;
uniform vec3 lamp;
uniform float shine;
in vec3 n;
out vec4 result;
void main() {
    float light = max(0.0, dot(normalize(n), normalize(lamp)));
    vec3 lit = colour * (0.18 + 0.82 * light) + vec3(0.55 * pow(light, shine));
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
        size = (540, 240)
        samples = min(4, self.ctx.max_samples)  # real anti-aliasing
        self.target = self.ctx.framebuffer(
            self.ctx.renderbuffer(size, samples=samples),
            self.ctx.depth_renderbuffer(size, samples=samples))
        self.output = self.ctx.simple_framebuffer(size)
        self.meshes = {}

    def mesh(self, shape, quality):
        if (shape, quality) not in self.meshes:
            values = array("f")
            for corners, normals, _ in build_mesh(shape, quality):
                for index in (0, 1, 2, 0, 2, 3):
                    values.extend((*corners[index], *normals[index]))
            buffer = self.ctx.buffer(values.tobytes())
            self.meshes[shape, quality] = self.ctx.vertex_array(
                self.program, [(buffer, "3f 3f", "position", "normal")])
        return self.meshes[shape, quality]

    def render(self, ax, ay):
        ca, sa, cb, sb = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay)
        # Column by column: turn around X, then around Y
        self.program["rotation"].value = (
            cb, 0.0, -sb, sb * sa, ca, cb * sa, sb * ca, -sa, cb * ca)
        mesh = self.mesh(SETTINGS["shape"], SETTINGS["quality"])
        style = SETTINGS["render"]
        colour = tuple(c / 255 for c in MATERIALS[SETTINGS["material"]])
        self.program["zoom"].value = SETTINGS["zoom"]
        self.program["lamp"].value = light_vector(SETTINGS["light"])
        self.program["shine"].value = float(SETTINGS["shine"])
        self.target.use()
        self.ctx.clear(0.043, 0.043, 0.043, depth=1.0)
        self.ctx.enable(self.gl.DEPTH_TEST)
        self.ctx.depth_func = "<="
        flat = style in ("Wireframe", "Points")
        self.ctx.wireframe = style == "Wireframe"
        self.program["flat_colour"].value = flat
        self.program["colour"].value = colour
        mesh.render(self.gl.POINTS if style == "Points" else self.gl.TRIANGLES)
        if style == "Shaded + edges":
            self.ctx.wireframe = True
            self.program["flat_colour"].value = True
            self.program["colour"].value = (0.1, 0.1, 0.1)
            mesh.render()
        self.ctx.wireframe = False
        self.ctx.copy_framebuffer(self.output, self.target)
        return Image.frombytes("RGB", (540, 240), self.output.read())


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
    canvas = tk.Canvas(tab, width=540, height=240, bg="#0b0b0b",
                       highlightthickness=1, highlightbackground=LINE,
                       cursor="fleur")
    canvas.pack(anchor="w")
    view = {"ax": 0.9, "ay": 0.0, "mouse": None, "time": time.perf_counter(),
            "fps": 0.0, "fps_time": 0.0, "shown": None, "key": None,
            "faces": [], "shapes": [], "image": None}

    def press(event):
        view["mouse"] = (event.x, event.y)

    def drag(event):
        x, y = view["mouse"]
        view["ay"] += (event.x - x) * 0.01
        view["ax"] += (event.y - y) * 0.01
        press(event)

    def zoom(step):
        SETTINGS["zoom"] = round(max(0.5, min(1.6, SETTINGS["zoom"] + step)), 2)

    canvas.bind("<ButtonPress-1>", press)
    canvas.bind("<B1-Motion>", drag)
    canvas.bind("<ButtonRelease-1>", lambda _e: view.update(mouse=None))
    canvas.bind("<MouseWheel>", lambda e: zoom(0.1 if e.delta > 0 else -0.1))
    canvas.bind("<Button-4>", lambda _e: zoom(0.1))  # Linux wheel
    canvas.bind("<Button-5>", lambda _e: zoom(-0.1))

    controls = tk.Frame(tab, bg=BG)
    controls.pack(anchor="w", pady=(8, 0))
    for i, (title, key, values) in enumerate((
            ("Model", "shape", SHAPES), ("Material", "material", list(MATERIALS)),
            ("Rendering", "render", RENDERS),
            ("Image preference", "quality", list(QUALITY)),
            ("Rotation speed", "speed", list(SPEEDS)))):
        cell = tk.Frame(controls, bg=BG)
        cell.grid(row=i // 3, column=i % 3, padx=(0, 10), sticky="w")
        text(cell, title, 10, GREY).pack(anchor="w")
        dropdown(cell, values, SETTINGS[key],
                 lambda v, k=key: SETTINGS.update({k: v}), 13).pack(anchor="w")
    toggle(controls, "Animate", SETTINGS["animate"],
           lambda v: SETTINGS.update(animate=v)).grid(row=1, column=2, sticky="sw")

    lamps = tk.Frame(tab, bg=BG)
    lamps.pack(anchor="w", pady=4)
    for column, (title, key, low, high) in enumerate((
            ("Light angle", "light", -180, 180), ("Highlight focus", "shine", 4, 80))):
        cell = tk.Frame(lamps, bg=BG)
        cell.grid(row=0, column=column, padx=(0, 20))
        text(cell, title, 10, GREY).pack(anchor="w")
        scale = tk.Scale(cell, from_=low, to=high, orient="horizontal",
                         length=250, bg=BG, fg=WHITE, troughcolor=LINE,
                         highlightthickness=0, bd=0,
                         command=lambda v, k=key: SETTINGS.update({k: int(float(v))}))
        scale.set(SETTINGS[key])
        scale.pack()

    def rotate(point):
        x, y, z = point
        ca, sa = math.cos(view["ax"]), math.sin(view["ax"])
        cb, sb = math.cos(view["ay"]), math.sin(view["ay"])
        y, z = y * ca - z * sa, y * sa + z * ca
        return x * cb + z * sb, y, z * cb - x * sb

    renderer = {"gpu": get_gpu_renderer()}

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
        canvas.create_text(10, 232, anchor="sw", fill=GREY, font=font(9),
                           text="Drag to turn, scroll to zoom")

    def draw():
        key = (SETTINGS["shape"], SETTINGS["quality"])
        if view["key"] != key:
            view["key"], view["faces"] = key, build_mesh(*key)
        if renderer["gpu"]:
            try:
                view["image"] = renderer["gpu"].render(view["ax"], view["ay"])
                view["photo"] = ImageTk.PhotoImage(view["image"], master=canvas)
                canvas.delete("all")
                canvas.create_image(1, 1, anchor="nw", image=view["photo"])
                overlay()
                return
            except Exception as error:
                renderer["gpu"], view["image"] = None, None
                print(f"Nswift preview switched to CPU drawing: {error}")
        style, size = SETTINGS["render"], SETTINGS["zoom"]
        base = MATERIALS[SETTINGS["material"]]
        lamp = unit(*light_vector(SETTINGS["light"]))
        visible = []
        for corners, _, normal in view["faces"]:
            points = [rotate(c) for c in corners]
            light = max(0.0, sum(a * b for a, b in zip(rotate(normal), lamp)))
            visible.append((sum(q[2] for q in points), points, light))
        visible.sort(key=lambda face: face[0])  # far faces are drawn first

        canvas.delete("all")
        view["shapes"] = []
        for _, points, light in visible:
            screen = []
            for x, y, z in points:
                scale = 300 * size / (5.5 - z * size)  # near looks bigger
                screen += (270 + x * scale, 120 + y * scale)
            shade = 0.18 + 0.82 * light
            shine = int(140 * light ** (SETTINGS["shine"] / 2))
            colour = "#%02x%02x%02x" % tuple(
                min(255, int(c * shade) + shine) for c in base)
            fill, edge = colour, colour
            if style == "Shaded + edges":
                edge = "#1a1a1a"
            elif style == "Wireframe":
                fill, edge = "", "#%02x%02x%02x" % base
            if style == "Points":
                x, y = screen[0], screen[1]
                canvas.create_rectangle(x, y, x + 2, y + 2, fill=colour, outline="")
                view["shapes"].append(([x, y, x + 2, y, x + 2, y + 2], colour, colour))
            else:
                canvas.create_polygon(screen, fill=fill, outline=edge)
                view["shapes"].append((screen, fill, edge))
        overlay()

    def reset_view():
        view.update(ax=0.9, ay=0.0)
        SETTINGS["zoom"] = 1.0

    def screenshot():
        image = view["image"]
        if image is None:  # CPU mode: redraw the same shapes into a picture
            image = Image.new("RGB", (540, 240), "#0b0b0b")
            pen = ImageDraw.Draw(image)
            for screen, fill, edge in view["shapes"]:
                pen.polygon(screen, fill=fill or None, outline=edge)
        image = image.copy()  # keep the frame that was on screen
        path = filedialog.asksaveasfilename(
            parent=tab, defaultextension=".png", filetypes=[("PNG", "*.png")])
        if path:
            try:
                image.save(path, "PNG")
                note.configure(text="Screenshot saved.")
            except OSError as error:
                note.configure(text=f"Could not save: {error}")

    actions = tk.Frame(tab, bg=BG)
    actions.pack(anchor="w")
    button(actions, "Reset view", reset_view, False).pack(side="left")
    button(actions, "Save screenshot", screenshot, False).pack(side="left", padx=8)
    note = text(actions, "", 10, GREY)
    note.pack(side="left")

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
DEFAULTS = {**SETTINGS, "core": 0, "memory": 0, "power": 100,
            "curve": [30, 35, 55, 80, 100]}  # fan % at CURVE_TEMPS
CURVE_TEMPS = (30, 45, 60, 75, 90)
_saved = {"profiles": {}, "scores": [], "apps": {}, "driver": "1.0.0"}


def settings_file():
    return os.path.join(os.path.dirname(STATE_FILE), "nswift_settings.json")


def clean_settings(data):
    """Keep only saved values that are safe to use."""
    result = json.loads(json.dumps(DEFAULTS))
    limits = {"fan": (20, 100), "core": (-200, 300), "memory": (-500, 1500),
              "power": (50, 120), "light": (-180, 180), "shine": (4, 80),
              "zoom": (0.5, 1.6)}
    choices = {"mode": MODES, "quality": QUALITY, "speed": SPEEDS,
               "shape": SHAPES, "material": MATERIALS,
               "render": RENDERS}
    for key, value in (data.items() if isinstance(data, dict) else ()):
        if key not in result or type(value) is not type(result[key]):
            continue
        if key in limits:
            value = max(limits[key][0], min(value, limits[key][1]))
        if key in choices and value not in choices[key]:
            continue
        if key == "curve" and not (len(value) == 5 and all(
                type(v) is int and 20 <= v <= 100 for v in value)):
            continue
        result[key] = value
    return result


def load_settings():
    try:
        with open(settings_file(), encoding="utf-8") as file:
            data = json.load(file)
        SETTINGS.update(clean_settings(data["current"]))
        _saved["profiles"] = dict(data["profiles"])
        _saved["scores"] = [s for s in data["scores"] if isinstance(s, dict)
                            and {"gpu", "score", "when"} <= s.keys()][-20:]
        _saved["apps"] = dict(data.get("apps", {}))
        _saved["driver"] = str(data.get("driver", "1.0.0"))
    except (OSError, ValueError, KeyError, TypeError):
        SETTINGS.update(clean_settings(SETTINGS))


def save_settings():
    try:
        os.makedirs(os.path.dirname(settings_file()), exist_ok=True)
        with open(settings_file(), "w", encoding="utf-8") as file:
            json.dump({"current": SETTINGS, **_saved}, file)
    except OSError as error:
        print(f"Nswift could not save settings: {error}")


def curve_fan(temp):
    points = list(zip(CURVE_TEMPS, SETTINGS["curve"]))
    for (t1, f1), (t2, f2) in zip(points, points[1:]):
        if temp <= t2:
            return round(f1 + (f2 - f1) * max(0, temp - t1) / (t2 - t1))
    return points[-1][1]


def slider(parent, title, key, low, high):
    text(parent, title, color=GREY).pack(anchor="w", pady=(8, 0))
    scale = tk.Scale(parent, from_=low, to=high, orient="horizontal", length=420,
                     bg=BG, fg=WHITE, troughcolor=LINE, activebackground=GREEN,
                     highlightthickness=0, bd=0,
                     command=lambda v: SETTINGS.update({key: int(float(v))}))
    scale.set(SETTINGS[key])
    scale.pack(anchor="w")


# Option lists for "Manage 3D"; the first choice is the default
OPTIONS_3D = {
    "Anti-aliasing": ("Application", "Off", "2x", "4x", "8x"),
    "Anisotropic filtering": ("Application", "Off", "4x", "8x", "16x"),
    "Texture quality": ("Quality", "High quality", "Performance"),
    "Upscaling": ("Off", "Quality", "Balanced", "Performance"),
    "Low latency": ("Off", "On", "Ultra"),
    "Max frame rate": ("Unlimited", "60 FPS", "120 FPS", "144 FPS"),
}
PROGRAMS = ("All programs", "Snake Game", "Paint", "Music Player", "Browser")
# Version: release notes (all simulated)
DRIVERS = {"1.2.0": "Adds upscaling profiles and lower latency.",
           "1.1.0": "Better fan control and benchmark fixes.",
           "1.0.0": "First release."}


def reference_score(model):
    # estimate for stock clocks on the Balanced power mode
    return int(GPU_FPS.get(model, DEFAULT_FPS) * 50 * MODES["Balanced"][2])


def build_manage_3d(tab):
    top = tk.Frame(tab, bg=BG)
    top.pack(anchor="w")
    text(top, "Settings for", color=GREY).pack(side="left", padx=(0, 10))
    rows = tk.Frame(tab, bg=BG)

    def show_program(program):
        for child in rows.winfo_children():
            child.destroy()
        stored = _saved["apps"].setdefault(program, {})
        for i, (name, values) in enumerate(OPTIONS_3D.items()):
            text(rows, name).grid(row=i, column=0, sticky="w", padx=(0, 20))

            def change(value, key=name):
                stored[key] = value
                save_settings()

            current = stored.get(name, values[0])
            dropdown(rows, values, current, change, 16).grid(row=i, column=1, pady=3)

    def restore():
        _saved["apps"].pop(chosen.variable.get(), None)
        show_program(chosen.variable.get())
        save_settings()

    chosen = dropdown(top, PROGRAMS, PROGRAMS[0], show_program, 18)
    chosen.pack(side="left")
    rows.pack(anchor="w", pady=14)
    button(tab, "Restore defaults", restore, False).pack(anchor="w")
    text(tab, "Saved per program. Simulated: programs are not changed.",
         10, GREY).pack(anchor="w", pady=10)
    show_program(PROGRAMS[0])


def build_color(tab):
    preview = tk.Canvas(tab, width=480, height=90, bg=BG, highlightthickness=0)
    preview.pack(anchor="w")
    values = {"Brightness": 50, "Contrast": 50, "Gamma": 100, "Vibrance": 50}
    scales = []

    def draw(_value=None):
        if len(scales) < 4:
            return
        bright, contrast, gamma, vivid = (s.get() for s in scales)
        preview.delete("all")
        for i in range(12):
            hue, light, sat = colorsys.rgb_to_hls(
                *colorsys.hsv_to_rgb(i / 12, 0.7, 0.8))
            rgb = colorsys.hls_to_rgb(hue, light, min(1, sat * vivid / 50))
            out = []
            for c in rgb:
                c = (c - 0.5) * (contrast / 50) + 0.5 + (bright - 50) / 100
                out.append(int(255 * max(0, min(1, c)) ** (100 / gamma)))
            preview.create_rectangle(i * 40, 0, i * 40 + 40, 90, outline="",
                                     fill="#%02x%02x%02x" % tuple(out))

    for name, start in values.items():
        text(tab, name, 10, GREY).pack(anchor="w", pady=(4, 0))
        scale = tk.Scale(tab, from_=30 if name == "Gamma" else 0,
                         to=280 if name == "Gamma" else 100, orient="horizontal",
                         length=470, bg=BG, fg=WHITE, troughcolor=LINE,
                         highlightthickness=0, bd=0, command=draw)
        scale.set(start)
        scale.pack(anchor="w")
        scales.append(scale)

    def reset():
        for scale, start in zip(scales, values.values()):
            scale.set(start)
        draw()

    button(tab, "Reset colour", reset, False).pack(anchor="w", pady=8)
    text(tab, "Changes this preview only, not your screen.", 10, GREY).pack(anchor="w")
    draw()


def build_games(tab, model):
    fps = GPU_FPS.get(model, DEFAULT_FPS)
    preset = "Ultra" if fps >= 250 else "High" if fps >= 150 else "Medium"
    text(tab, f"Recommended for {model}: {preset}", color=GREY).pack(anchor="w")
    for name in PROGRAMS[1:]:
        row = tk.Frame(tab, bg=CARD, padx=12, pady=8)
        row.pack(fill="x", pady=4)
        done = "Optimised" in _saved["apps"].get(name, {}).values()
        state = text(row, f"{name}: {'optimised' if done else 'not optimised'}")
        state.pack(side="left")

        def optimise(program=name, label=state):
            _saved["apps"].setdefault(program, {}).update({
                "Preset": "Optimised", "Anti-aliasing":
                "8x" if preset == "Ultra" else "4x" if preset == "High" else "2x"})
            label.configure(text=f"{program}: optimised")
            save_settings()

        button(row, "Optimise", optimise, False).pack(side="right")


def build_drivers(tab, page):
    current = text(tab, "", 13, bold=True)
    current.pack(anchor="w")
    note = text(tab, "", color=GREY)
    note.pack(anchor="w", pady=6)
    progress = meter(tab, 420, 10)
    progress.pack(anchor="w", pady=6)
    clean = {"on": False}
    toggle(tab, "Clean install (resets 3D program settings)", False,
           lambda v: clean.update(on=v)).pack(anchor="w", pady=6)
    busy = {"on": False}

    def refresh():
        current.configure(text=f"Nswift Driver {_saved['driver']} (simulated)")

    def install(version, step=0):
        if not progress.winfo_exists() or (step == 0 and busy["on"]):
            return
        busy["on"] = True
        progress.set(step)
        note.configure(text=f"Installing {version}... {step}%")
        if step < 100:
            page.after(100, lambda: install(version, step + 5))
            return
        busy["on"] = False
        _saved["driver"] = version
        if clean["on"]:
            _saved["apps"].clear()
        save_settings()
        refresh()
        note.configure(text=f"Version {version} installed.")

    for version, notes in DRIVERS.items():
        row = tk.Frame(tab, bg=CARD, padx=12, pady=8)
        row.pack(fill="x", pady=4)
        text(row, f"{version}   {notes}", 10).pack(side="left")
        button(row, "Install", lambda v=version: install(v), False).pack(side="right")
    refresh()


def build_control_panel(page, series, model, on_back, start="Performance"):
    load_settings()
    details = gpu_details(model)
    try:
        boost = int(details["Boost clock (MHz)"])
    except (TypeError, ValueError):
        boost = 2500
    try:
        vram = int(details["Memory"].upper().split("GB")[0])
    except (ValueError, IndexError):
        vram = 12

    header = tk.Frame(page, bg=SIDE)
    header.place(x=0, y=0, relwidth=1, height=52)
    tk.Frame(header, bg=GREEN, width=6).pack(side="left", fill="y")
    text(header, "NSWIFT Control Panel", 15, bold=True).pack(side="left", padx=14)

    def close():
        save_settings()
        on_back()

    button(header, "✕", close, False).pack(side="right", padx=8)
    text(header, f"Nswift {model}", 10, GREY).pack(side="right", padx=8)
    sidebar = tk.Frame(page, bg=SIDE)
    sidebar.place(x=0, y=52, width=190, relheight=1, height=-52)
    body = tk.Frame(page, bg=BG)
    body.place(x=210, y=64, width=570, height=525)
    tabs, links = {}, {}

    def show(name):
        for key, tab in tabs.items():
            tab.pack_forget()
            links[key].configure(bg=SIDE, fg=GREY)
        tabs[name].pack(fill="both", expand=True)
        links[name].configure(bg=CARD, fg=GREEN)

    for group, names in (
            ("Monitor", ("Performance", "Benchmark", "System info", "Games")),
            ("Tune", ("Overclocking", "Fan curve", "Power and cooling",
                      "Manage 3D", "3D settings", "Display", "Colour")),
            ("Manage", ("Profiles", "Drivers"))):
        text(sidebar, group, 9, GREY, True).pack(anchor="w", padx=16, pady=(8, 2))
        for name in names:
            tabs[name] = tk.Frame(body, bg=BG)
            text(tabs[name], name, 18, bold=True).pack(anchor="w", pady=(0, 10))
            links[name] = tk.Label(sidebar, text=name, anchor="w", bg=SIDE,
                                   fg=GREY, font=font(10, True), padx=22,
                                   pady=2, cursor="hand2")
            links[name].pack(fill="x")
            links[name].bind("<Button-1>", lambda _e, n=name: show(n))

    # Performance: six live tiles, selectable graph, pause and export
    perf = tabs["Performance"]
    grid = tk.Frame(perf, bg=BG)
    grid.pack(anchor="w")
    names = ("GPU load", "Temperature", "Core clock", "Fan speed",
             "Power draw", "Video memory")
    tiles, log = [], []
    for i, name in enumerate(names):
        tile = tk.Frame(grid, bg=CARD, padx=12, pady=8)
        tile.grid(row=i // 3, column=i % 3, padx=(0, 8), pady=(0, 8))
        text(tile, name, 10, GREY).pack(anchor="w")
        value = text(tile, "--", 16, bold=True, width=11, anchor="w")
        value.pack(anchor="w")
        bar = meter(tile, 150, 5)
        bar.pack(pady=(4, 0))
        tiles.append((value, bar))
    tools = tk.Frame(perf, bg=BG)
    tools.pack(anchor="w", pady=6)
    metric = dropdown(tools, names, "GPU load", width=13)
    metric.pack(side="left")
    paused = {"on": False}
    toggle(tools, "Pause", False, lambda v: paused.update(on=v)).pack(
        side="left", padx=14)
    status = text(perf, "", 10, GREY)

    def export():
        path = filedialog.asksaveasfilename(
            parent=page, defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows([names, *log])
            status.configure(text="Log saved.")
        except OSError as error:
            status.configure(text=f"Could not save the log: {error}")

    button(tools, "Export log", export, False).pack(side="left")
    graph = tk.Canvas(perf, width=540, height=150, bg=CARD, highlightthickness=0)
    graph.pack(anchor="w")
    status.pack(anchor="w", pady=6)

    # Benchmark: 10 second simulated stress test
    bench = tabs["Benchmark"]
    stress = {"left": 0}
    outcome = text(bench, "Runs a 10 second simulated stress test.", color=GREY)
    outcome.pack(anchor="w")
    progress = meter(bench, 420, 10)
    progress.pack(anchor="w", pady=10)
    button(bench, "Start benchmark",
           lambda: stress["left"] or stress.update(left=10)).pack(anchor="w")
    scores = tk.Text(bench, bg=CARD, fg=WHITE, font=font(10), relief="flat",
                     width=68, height=15, padx=12, pady=8, tabs=(40, 260))
    scores.tag_configure("mine", foreground=GREEN)
    scores.pack(anchor="w", pady=12)

    def list_scores():
        best = {}
        for run in _saved["scores"]:
            best[run["gpu"]] = max(run["score"], best.get(run["gpu"], 0))
        every = [m for group in NSWIFT_GPU_DATABASE.values() for m in group]
        table = sorted(((best.get(m, reference_score(m)), m) for m in every),
                       reverse=True)
        rank = [m for _, m in table].index(model) + 1 if model in every else "-"
        scores.configure(state="normal")
        scores.delete("1.0", "end")
        scores.insert("end", f"Your {model} ranks {rank} of {len(table)}\n", "mine")
        for run in reversed(_saved["scores"][-3:]):
            scores.insert("end", f"{run['when']}: {run['gpu']} scored "
                                 f"{run['score']:,}\n")
        scores.insert("end", "\nRanking (* = measured here, others estimated)\n")
        for place, (score, name) in enumerate(table, 1):
            scores.insert("end", f"{place}\t{name}{' *' if name in best else ''}"
                                 f"\t{score:,}\n", "mine" if name == model else "")
        scores.configure(state="disabled")

    list_scores()

    # System info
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

    def rebuild(tab):
        save_settings()
        for child in page.winfo_children():
            child.destroy()
        build_control_panel(page, series, model, on_back, tab)

    # Overclocking
    tune = tabs["Overclocking"]
    slider(tune, "Core clock offset (MHz)", "core", -200, 300)
    slider(tune, "Memory clock offset (MHz)", "memory", -500, 1500)
    slider(tune, "Power limit (%)", "power", 50, 120)
    text(tune, "Higher values raise speed, heat and power (simulated).",
         10, GREY).pack(anchor="w", pady=10)

    def reset():
        SETTINGS.update(core=0, memory=0, power=100)
        rebuild("Overclocking")

    button(tune, "Reset to default", reset, False).pack(anchor="w")

    # Fan curve: drag the points up or down
    fans = tabs["Fan curve"]
    text(fans, "Drag a point. Used when automatic fan control is on.",
         color=GREY).pack(anchor="w", pady=(0, 8))
    plot = tk.Canvas(fans, width=520, height=300, bg=CARD,
                     highlightthickness=0, cursor="hand2")
    plot.pack(anchor="w")

    def draw_curve():
        plot.delete("all")
        points = [(50 + i * 105, 270 - f * 2.4)
                  for i, f in enumerate(SETTINGS["curve"])]
        plot.create_line(*points, fill=GREEN, width=2)
        for (x, y), temp, fan in zip(points, CURVE_TEMPS, SETTINGS["curve"]):
            plot.create_oval(x - 7, y - 7, x + 7, y + 7, fill=WHITE, outline="")
            plot.create_text(x, y - 18, text=f"{fan}%", fill=WHITE)
            plot.create_text(x, 286, text=f"{temp} °C", fill=GREY)

    def drag(event):
        i = max(0, min(4, round((event.x - 50) / 105)))
        curve = list(SETTINGS["curve"])
        curve[i] = max(20, min(100, round((270 - event.y) / 2.4)))
        # keep the curve rising from left to right
        curve[:i] = [min(v, curve[i]) for v in curve[:i]]
        curve[i:] = [max(v, curve[i]) for v in curve[i:]]
        SETTINGS["curve"] = curve
        draw_curve()

    plot.bind("<Button-1>", drag)
    plot.bind("<B1-Motion>", drag)
    draw_curve()

    build_3d_page(tabs["3D settings"], model)

    power = tabs["Power and cooling"]
    text(power, "Power mode", color=GREY).pack(anchor="w")
    dropdown(power, list(MODES), SETTINGS["mode"],
             lambda v: SETTINGS.update(mode=v)).pack(anchor="w", pady=(4, 20))
    toggle(power, "Automatic fan control (uses fan curve)", SETTINGS["auto_fan"],
           lambda v: SETTINGS.update(auto_fan=v)).pack(anchor="w")
    slider(power, "Manual fan speed (%)", "fan", 20, 100)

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

    # Profiles
    profiles = tabs["Profiles"]
    text(profiles, "Profile name", color=GREY).pack(anchor="w")
    entry = tk.Entry(profiles, bg=CARD, fg=WHITE, insertbackground=WHITE,
                     relief="flat", font=font(12), width=30)
    entry.pack(anchor="w", pady=6, ipady=4)
    listing = tk.Listbox(profiles, bg=CARD, fg=WHITE, selectbackground=GREEN,
                         relief="flat", font=font(), width=40, height=9)
    for name in sorted(_saved["profiles"]):
        listing.insert("end", name)

    def chosen():
        picked = listing.curselection()
        return listing.get(picked[0]) if picked else None

    def save_profile():
        name = entry.get().strip()[:30]
        if name:
            _saved["profiles"][name] = dict(SETTINGS)
            rebuild("Profiles")

    def apply_profile():
        if chosen():
            SETTINGS.update(clean_settings(_saved["profiles"][chosen()]))
            rebuild("Profiles")

    def delete_profile():
        if chosen():
            del _saved["profiles"][chosen()]
            rebuild("Profiles")

    button(profiles, "Save profile", save_profile).pack(anchor="w")
    listing.pack(anchor="w", pady=12)
    row = tk.Frame(profiles, bg=BG)
    row.pack(anchor="w")
    button(row, "Apply profile", apply_profile).pack(side="left")
    button(row, "Delete profile", delete_profile, False).pack(side="left", padx=8)

    build_drivers(tabs["Drivers"], page)
    build_manage_3d(tabs["Manage 3D"])
    build_color(tabs["Colour"])
    build_games(tabs["Games"], model)

    heat = {"temp": float(MODES[SETTINGS["mode"]][1])}

    def update():
        if not graph.winfo_exists():  # panel closed or rebuilt
            return
        load, base_temp, factor, base_fan = MODES[SETTINGS["mode"]]
        load = 99 if stress["left"] else load + random.randint(-6, 6)
        limit = SETTINGS["power"] / 100
        clock = int(boost * factor * min(1, 0.4 + 0.6 * limit)
                    + SETTINGS["core"]) + random.randint(-30, 30)
        fan = (curve_fan(heat["temp"]) if SETTINGS["auto_fan"]
               else SETTINGS["fan"])
        target = (base_temp + (15 if stress["left"] else 0)
                  + SETTINGS["core"] / 30 + SETTINGS["memory"] / 300
                  + (limit - 1) * 30 - (fan - base_fan) * 0.2)
        heat["temp"] += (target - heat["temp"]) * 0.25
        temp = round(heat["temp"])
        try:
            rated = int(details["Power (W)"])
        except (TypeError, ValueError):
            rated = 250
        watts = round(rated * limit * (0.2 + 0.8 * load / 100))
        used = round(vram * (0.15 + 0.6 * load / 100), 1)
        readings = ((f"{load}%", load), (f"{temp} °C", temp),
                    (f"{clock} MHz", clock * 100 / boost), (f"{fan}%", fan),
                    (f"{watts} W", watts * 100 / (rated * 1.2)),
                    (f"{used}/{vram} GB", used * 100 / vram))
        for (value, bar), (words, percent) in zip(tiles, readings):
            value.configure(text=words)
            bar.set(percent)
        if stress["left"]:
            stress["left"] -= 1
            progress.set((10 - stress["left"]) * 10)
            outcome.configure(text=f"Testing... {stress['left']} s left")
            if not stress["left"]:
                score = int(GPU_FPS.get(model, DEFAULT_FPS) * 50 * clock / boost
                            * (1 + SETTINGS["memory"] / 20000))
                _saved["scores"] = (_saved["scores"] + [{
                    "gpu": model, "score": score,
                    "when": time.strftime("%d %b %H:%M")}])[-20:]
                outcome.configure(text=f"{model} scored {score:,}")
                list_scores()
                save_settings()
        if not paused["on"]:
            log.append([words for words, _ in readings])
            del log[:-600]
            index = names.index(metric.variable.get())
            history = [float(r[index].split()[0].split("/")[0].rstrip("%"))
                       for r in log[-60:]]
            top = max(100, max(history) * 1.15)
            graph.delete("all")
            for y in (37, 75, 112):
                graph.create_line(0, y, 540, y, fill=LINE)
            if len(history) > 1:
                graph.create_line(*[c for i, v in enumerate(history) for c in
                                    (i * 540 / 59, 150 - v * 150 / top)],
                                  fill=GREEN, width=2)
            status.configure(
                fg="#ff5c5c" if temp >= 85 else GREY,
                text=(f"Too hot: {temp} °C. Raise the fan speed." if temp >= 85
                      else f"Last 60 s: lowest {min(history):g}, average "
                           f"{sum(history) / len(history):.0f}, "
                           f"highest {max(history):g}"))
        page.after(1000, update)

    show(start)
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


def history_file():
    return os.path.join(os.path.dirname(STATE_FILE), "nswift_history.json")


def load_history():
    try:
        with open(history_file(), encoding="utf-8") as file:
            data = json.load(file)
        return [str(line) for line in data][-12:]
    except (OSError, ValueError, TypeError):
        return []


def add_history(line):
    lines = load_history() + [f"{datetime.datetime.now():%d %b %Y %H:%M}  {line}"]
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(history_file(), "w", encoding="utf-8") as file:
            json.dump(lines[-12:], file)
    except OSError as error:
        print(f"Nswift could not save the history: {error}")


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

    def open_installation(components=None):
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
            kind = "Custom: " + (", ".join(components) or "driver only") if components is not None else "Express"
            add_history(f"Installed {selected_model} ({kind})")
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

    installed_label = label(selection, "", 400, 125, 11, "#00BFFF")

    def refresh_status():
        driver = installed_driver()
        installed_label.configure(
            text=f"Installed: Nswift {driver[1]}" if driver else "No driver installed")
        for widget in (panel_button, remove_button):
            widget.configure(state="normal" if driver else "disabled")

    def overlay(title):
        card = tk.Frame(selection, bg="#101820", highlightbackground="#59718d",
                        highlightthickness=2)
        card.place(x=400, y=300, anchor="center", width=640, height=500)
        tk.Label(card, text=title, font=("Arial", 18, "bold"), bg="#101820",
                 fg="white").pack(pady=14)
        button(card, "Close", card.destroy, False).pack(side="bottom", pady=12)
        return card

    def table(card, headings, rows):
        grid = tk.Frame(card, bg="#101820")
        grid.pack()
        for r, row in enumerate([headings, *rows]):
            for c, value in enumerate(row):
                tk.Label(grid, text=value, bg="#101820", anchor="w", wraplength=210,
                         fg="#00BFFF" if r == 0 else "white",
                         font=("Arial", 10, "bold" if r == 0 or c == 0 else "normal")
                         ).grid(row=r, column=c, sticky="w", padx=10, pady=1)

    def spec_rows(*models):
        infos = [gpu_details(m) for m in models]
        keys = dict.fromkeys(k for info in infos for k in info)
        rows = [[k, *(info.get(k, "Not specified") for info in infos)] for k in keys]
        return rows + [["Speed (FPS)", *(GPU_FPS.get(m, DEFAULT_FPS) for m in models)]]

    def show_specs():
        model = model_menu.variable.get()
        table(overlay("Full specifications"), ["Spec", model], spec_rows(model))

    def show_compare():
        card = overlay("Compare GPUs")
        every = [m for group in NSWIFT_GPU_DATABASE.values() for m in group]
        result = tk.Frame(card, bg="#101820")

        def compare(other):
            for child in result.winfo_children():
                child.destroy()
            model = model_menu.variable.get()
            table(result, ["Spec", model, other], spec_rows(model, other))

        dropdown(card, every, every[0], compare, 30).pack(pady=(0, 8))
        result.pack()
        compare(every[0])

    def show_history():
        card = overlay("Install history")
        tk.Label(card, text="\n".join(reversed(load_history())) or "Nothing yet.",
                 bg="#101820", fg="white", justify="left").pack()

    def show_panel():
        close_nswift_installer()
        open_control_panel(root, on_close=on_exit)

    def uninstall():
        driver = installed_driver()
        if driver and messagebox.askyesno(
                "Uninstall", f"Remove the simulated driver for Nswift {driver[1]}?", parent=root):
            if remove_driver(*driver):
                close_control_panel()
                add_history(f"Removed {driver[1]}")
            refresh_status()

    install_type = dropdown(selection, ["Express", "Custom"], "Express", width=9)
    install_type.place(x=595, y=432, anchor="center")

    def start_install():
        if install_type.variable.get() == "Express":
            open_installation()
            return
        card = overlay("Choose components")
        tk.Label(card, text="Graphics driver (required)", bg="#101820",
                 fg="white").pack(pady=4)
        choices = {name: tk.BooleanVar(value=True) for name in
                   ("Control Panel extras", "HD audio", "Physics engine", "Game optimiser")}
        for name, value in choices.items():
            tk.Checkbutton(card, text=name, variable=value, bg="#101820", fg="white",
                           selectcolor="#222222", activebackground="#101820",
                           activeforeground="white").pack(anchor="w", padx=220)

        def go():
            picked = [name for name, value in choices.items() if value.get()]
            card.destroy()
            open_installation(picked)

        button(card, "Install selected", go).pack(pady=14)

    button(selection, "INSTALL DRIVER", start_install).place(
        x=290, y=410, width=220, height=45)
    extras = [("Full specs", show_specs), ("Compare", show_compare),
              ("History", show_history), ("Control Panel", show_panel),
              ("Uninstall", uninstall)]
    made = []
    for index, (name, command) in enumerate(extras):
        widget = button(selection, name, command, False)
        widget.place(x=25 + index * 153, y=464, width=138, height=32)
        made.append(widget)
    panel_button, remove_button = made[3], made[4]
    refresh_status()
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
