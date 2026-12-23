import tkinter as tk
from tkinter import messagebox, ttk

import Nswift_GPU_Driver_Installer as nswift

COMPONENTS = {
    "Processors": ["Nswift Core X9 9900", "Nswift Core X7 9700"],
    "Memory": ["16 GB DDR5 RAM", "16 GB DDR5 RAM"],
    "Disk drives": ["Nswift 1 TB NVMe SSD", "Nswift 2 TB HDD"],
    "Network adapters": ["Nswift Wi-Fi 6E Adapter", "Nswift Ethernet Controller"],
    "Keyboards": ["Standard PS/2 Keyboard"],
    "Mice and pointing devices": ["HID-compliant Mouse"],
}

_window = {"frame": None}


def close_device_manager():
    frame, _window["frame"] = _window["frame"], None
    if frame is not None:
        try:
            frame.destroy()
        except tk.TclError:
            pass


def open_device_manager(root, on_close=None):
    close_device_manager()
    frame = tk.Frame(root, bg="#f0f0f0", highlightbackground="#59718d",
                     highlightthickness=2)
    frame.place(relx=0.5, rely=0.5, anchor="center", width=720, height=520)
    _window["frame"] = frame

    def close():
        close_device_manager()
        if on_close:
            on_close()

    header = tk.Frame(frame, bg="#1f4e79")
    header.pack(fill="x")
    tk.Label(header, text="Nswift Device Manager", bg="#1f4e79", fg="white",
             font=("Segoe UI", 12, "bold")).pack(side="left", padx=10, pady=6)
    tk.Button(header, text="✕", command=close, relief="flat",
              bg="#1f4e79", fg="white").pack(side="right", padx=6)

    tree = ttk.Treeview(frame, show="tree", height=9)
    tree.pack(fill="x", padx=10, pady=(10, 6))
    info = tk.Text(frame, height=10, font=("Segoe UI", 10), relief="flat",
                   padx=10, pady=8, tabs=(180,))
    buttons = tk.Frame(frame, bg="#f0f0f0")
    buttons.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
    info.pack(fill="both", expand=True, padx=10, pady=(0, 8))
    devices = {}
    simulated_components = {}
    state = {"drivers": None}

    def show_properties(_event=None):
        selected = tree.selection()
        driver = devices.get(selected[0]) if selected else None
        if driver:
            series, model = driver
            active = driver == nswift.installed_driver()
            rows = [("Device", f"Nswift {model}"), ("Series", series),
                    ("Status", "Active" if active else "Installed"),
                    ("Driver version", "1.0.0 (simulated)"),
                    *nswift.gpu_details(model).items()]
        elif selected and selected[0] in simulated_components:
            category, name = simulated_components[selected[0]]
            rows = [("Device", name), ("Category", category),
                    ("Status", "Working properly (simulated)"),
                    ("Driver", "Virtual device (simulated)")]
        else:
            rows = [("Status", "Select a simulated component to see its details.")]
        info.configure(state="normal")
        info.delete("1.0", "end")
        info.insert("end", "\n".join(f"{key}\t{value}" for key, value in rows))
        info.configure(state="disabled")
        uninstall_button.configure(state="normal" if driver else "disabled")

    def refresh():
        state["drivers"] = nswift.installed_drivers()
        tree.delete(*tree.get_children())
        devices.clear()
        simulated_components.clear()
        computer = tree.insert("", "end", text="Tkinter OS (simulated)",
                               open=True)
        adapters = tree.insert(computer, "end", text="Display adapters", open=True)
        for series, model in state["drivers"]:
            item = tree.insert(adapters, "end", text=f"Nswift {model}")
            devices[item] = (series, model)
        if not state["drivers"]:
            tree.insert(adapters, "end",
                        text="⚠ Basic Display Adapter (no Nswift driver)")
        for name in ("Keyboards", "Mice and pointing devices", "Processors"):
            tree.insert(computer, "end", text=name)
        for category, components in COMPONENTS.items():
            parent = tree.insert(computer, "end", text=category, open=True)
            for component in components:
                item = tree.insert(parent, "end", text=component)
                simulated_components[item] = (category, component)
        if devices:
            tree.selection_set(list(devices)[-1])
        show_properties()

    def uninstall():
        selected = tree.selection()
        driver = devices.get(selected[0]) if selected else None
        if driver and messagebox.askyesno(
                "Uninstall driver", f"Uninstall Nswift {driver[1]}?", parent=root):
            nswift.remove_driver(*driver)
            nswift.close_control_panel()
            refresh()

    uninstall_button = tk.Button(buttons, text="Uninstall driver", command=uninstall)
    uninstall_button.pack(side="left")
    tk.Button(buttons, text="Scan for changes", command=refresh).pack(
        side="left", padx=8)
    tree.bind("<<TreeviewSelect>>", show_properties)

    def watch():
        # Update by itself when a driver finishes installing
        if frame.winfo_exists():
            if nswift.installed_drivers() != state["drivers"]:
                refresh()
            frame.after(1500, watch)

    refresh()
    watch()
    frame.lift()


if __name__ == "__main__":
    window = tk.Tk()
    window.title("Nswift Device Manager")
    window.geometry("720x520")
    open_device_manager(window, on_close=window.destroy)
    window.mainloop()
