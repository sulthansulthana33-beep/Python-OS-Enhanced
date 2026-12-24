"""App Store: download, install, run and remove single-file Python apps."""
import hashlib, os, queue, re, tempfile, threading
import tkinter as tk
import urllib.request
from tkinter import ttk, messagebox, simpledialog
from urllib.parse import urlparse, unquote

BASE = "https://raw.githubusercontent.com/python/cpython/v3.12.0/Lib/turtledemo/"
MAX_BYTES = 2 * 1024 * 1024
# (name, file, description, sha256). Add your own apps here.
CATALOG = [
    ("Clock", "clock.py", "Analog clock", 
     "8728b6e1f7e81e8c9fbc5797588d1766e6be15d353e0f29c38f3e75d28084fcd"),
    ("Turtle Paint", "paint.py", "Click-to-draw painting", 
     "81aa22d0da1d934cb47edfef1883f9fe8ef864c56d484f79f9ec4b46457d047e"),
    ("Tower of Hanoi", "minimal_hanoi.py", "Puzzle animation, press Space", 
     "0e458a6257fb5a4ecd2785962850fa87924b23d4ead8aebb70aab38904ff8ef5"),
    ("Sorting Visualizer", "sorting_animate.py", "Watch sorting algorithms", 
     "a82a7608d3620cd8a956d3335bddbc2e30320486645de5d2ec26f481b0a74254"),
    ("Yin Yang", "yinyang.py", "Simple turtle art", 
     "0737a80b939aafcf3d8a1bf60b63e781979c749337d02b6c216680893f9fffc5"),
    ("Forest", "forest.py", "Animated fractal trees", 
     "68cd81b7da35ca49d9066cc2cba24768cddbf90797dbd619a559cf899cde926b"),
    ("Byte Design", "bytedesign.py", "Geometric pattern", 
     "6deeee99e0ddb4ed29a648f95d4d33e9f3292c21dbecec301337c22a605a280f"),
]
_window = None


def download(url, sha256=None):
    """Return the bytes of a valid Python file fetched over HTTPS."""
    if urlparse(url).scheme != "https":
        raise ValueError("Only https:// links are allowed.")
    request = urllib.request.Request(url, headers={"User-Agent": "TkinterOS-Store"})
    with urllib.request.urlopen(request, timeout=20) as response:
        if urlparse(response.geturl()).scheme != "https":
            raise ValueError("The download redirected away from HTTPS.")
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("The file is larger than 2 MB.")
    if sha256 and hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("The file does not match the store's checksum.")
    compile(data, "downloaded app", "exec")  # syntax check only, nothing runs
    return data


def save_app(folder, filename, data):
    handle, temporary = tempfile.mkstemp(dir=folder, suffix=".tmp")
    with os.fdopen(handle, "wb") as output:
        output.write(data)
    os.replace(temporary, os.path.join(folder, filename))


def open_app_store(root, folder, launch):
    global _window
    if _window is not None and _window.winfo_exists():
        _window.lift()
        return
    window = _window = tk.Toplevel(root)
    window.title("App Store")
    window.geometry("720x430")
    results = queue.Queue()

    table = ttk.Treeview(window, columns=("about", "status"), selectmode="browse")
    for column, title, width in (("#0", "App", 180), ("about", "Description", 380),
                                 ("status", "Status", 100)):
        table.heading(column, text=title)
        table.column(column, width=width)
    table.pack(fill="both", expand=True, padx=10, pady=10)
    status = tk.Label(window, text="Select an app.", anchor="w")

    def refresh():
        selected = table.selection()
        table.delete(*table.get_children())
        known = {item[1] for item in CATALOG}
        rows = [(item[1], item[0], item[2]) for item in CATALOG]
        rows += [(f, f[:-3], "Added from a link") for f in sorted(os.listdir(folder))
                 if f.endswith(".py") and f not in known]
        for filename, name, about in rows:
            installed = os.path.isfile(os.path.join(folder, filename))
            table.insert("", "end", iid=filename, text=name,
                         values=(about, "Installed" if installed else "Available"))
        if selected and table.exists(selected[0]):
            table.selection_set(selected[0])

    def fetch(url, filename, sha256=None):
        install_button.state(["disabled"])
        link_button.state(["disabled"])
        status.config(text=f"Downloading {filename}...")

        def worker():
            try:
                save_app(folder, filename, download(url, sha256))
                results.put(f"Installed {filename}.")
            except Exception as error:
                results.put(f"Install failed: {error}")

        threading.Thread(target=worker, daemon=True).start()

    def poll():
        if not results.empty():
            status.config(text=results.get())
            install_button.state(["!disabled"])
            link_button.state(["!disabled"])
            refresh()
        window.after(200, poll)

    def selected_file():
        selection = table.selection()
        if not selection:
            status.config(text="Select an app first.")
            return None
        return selection[0]

    def install():
        filename = selected_file()
        item = next((i for i in CATALOG if i[1] == filename), None)
        if item:
            fetch(BASE + filename, filename, item[3])
        elif filename:
            status.config(text="To update a linked app, use Install from link.")

    def install_link():
        url = simpledialog.askstring("Install from link", "HTTPS link to a .py file "
                                     "(on GitHub, use the Raw link):", parent=window)
        if not url:
            return
        url = url.strip()
        filename = unquote(urlparse(url).path.rsplit("/", 1)[-1])
        if (not re.fullmatch(r"[A-Za-z0-9_-]{1,60}\.py", filename)
                or any(filename == i[1] for i in CATALOG)):
            status.config(text="Use a simple .py file name that is not a store app.")
        elif messagebox.askyesno("Unverified app", "This app is not checked. It can read, "
                                 "change or delete your files.\n\nInstall only if you trust "
                                 "the author. Continue?", parent=window, icon="warning"):
            fetch(url, filename)

    def run():
        filename = selected_file()
        if not filename:
            return
        path = os.path.join(folder, filename)
        if os.path.isfile(path):
            launch(path)
        else:
            status.config(text="Install the app first.")

    def remove():
        filename = selected_file()
        if not filename or not os.path.isfile(os.path.join(folder, filename)):
            return
        if messagebox.askyesno("Uninstall", f"Remove {filename}?", parent=window):
            os.remove(os.path.join(folder, filename))
            status.config(text=f"Removed {filename}.")
            refresh()

    bar = ttk.Frame(window)
    bar.pack(fill="x", padx=10)
    install_button = ttk.Button(bar, text="Install", command=install)
    link_button = ttk.Button(bar, text="Install from link", command=install_link)
    for button in (install_button, ttk.Button(bar, text="Run", command=run),
                   ttk.Button(bar, text="Uninstall", command=remove), link_button):
        button.pack(side="left", padx=(0, 6))
    status.pack(fill="x", padx=10, pady=8)
    table.bind("<Double-1>", lambda _event: run())
    refresh()
    poll()
