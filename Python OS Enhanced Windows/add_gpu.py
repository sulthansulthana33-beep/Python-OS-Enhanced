"""Developer tool: add or edit Nswift GPUs. Run:  python add_gpu.py"""
import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
import Nswift_GPU_Driver_Installer as nswift

FIELDS = list(nswift.SPEC_FIELDS) + ["Cooling", "Best for"]

window = tk.Tk()
window.title("Add a GPU")
window.resizable(False, False)
form = ttk.Frame(window, padding=16)
form.pack()


def row(number, label, widget):
    ttk.Label(form, text=label).grid(row=number, column=0, sticky="w", padx=(0, 10), pady=2)
    widget.grid(row=number, column=1, sticky="ew", pady=2)
    return widget


def all_models():
    return [m for models in nswift.NSWIFT_GPU_DATABASE.values() for m in models]


picker = row(0, "Copy or edit a GPU", ttk.Combobox(form, values=all_models(), state="readonly", width=34))
series = row(1, "Series (pick or type new)", ttk.Combobox(form, values=list(nswift.NSWIFT_GPU_DATABASE)))
model = row(2, "GPU name", ttk.Entry(form))
fps = row(3, "Speed (FPS)", ttk.Entry(form))
entries = {name: row(4 + i, name, ttk.Entry(form)) for i, name in enumerate(FIELDS)}


def fill(widget, value):
    widget.delete(0, "end")
    widget.insert(0, value)


def pick(_event=None):
    name = picker.get()
    fill(series, next(k for k, v in nswift.NSWIFT_GPU_DATABASE.items() if name in v))
    fill(model, name)
    fill(fps, nswift.GPU_FPS.get(name, nswift.DEFAULT_FPS))
    for field, entry in entries.items():
        fill(entry, nswift.GPU_DETAILS.get(name, {}).get(field, ""))


def save():
    name, group = model.get().strip(), series.get().strip()
    specs = {f: e.get().strip() for f, e in entries.items() if e.get().strip()}
    try:
        speed = int(fps.get())
        if not name or not group or speed < 1:
            raise ValueError
        for field in ("Base clock (MHz)", "Boost clock (MHz)"):
            if field in specs:
                specs[field] = int(specs[field])
        if "Memory" in specs:
            size = int(specs["Memory"].upper().replace("GB", ""))
            specs["Memory"] = f"{size} GB"
    except ValueError:
        messagebox.showwarning("Check the form", "Enter a series, a name, and whole numbers "
                               "for Speed, Memory (GB) and the clocks.")
        return
    saved = {}
    try:
        if os.path.exists(nswift.CUSTOM_GPU_FILE):
            with open(nswift.CUSTOM_GPU_FILE, encoding="utf-8") as file:
                saved = json.load(file)
        saved[name] = {"series": group, "fps": speed, "specs": specs}
        with open(nswift.CUSTOM_GPU_FILE + ".tmp", "w", encoding="utf-8") as file:
            json.dump(saved, file, indent=2)
        os.replace(nswift.CUSTOM_GPU_FILE + ".tmp", nswift.CUSTOM_GPU_FILE)
    except (OSError, ValueError, TypeError) as error:
        messagebox.showerror("Could not save", str(error))
        return
    nswift.load_custom_gpus()
    picker.configure(values=all_models())
    series.configure(values=list(nswift.NSWIFT_GPU_DATABASE))
    messagebox.showinfo("Saved", f"{name} saved. Restart Tkinter OS to see it.")


picker.bind("<<ComboboxSelected>>", pick)
ttk.Button(form, text="Save GPU", command=save).grid(
    row=4 + len(FIELDS), column=1, sticky="e", pady=(10, 0))
window.mainloop()
