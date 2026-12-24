import tkinter as tk
import Nswift_GPU_Driver_Installer as nswift
import Device_Manager as simulated_device_manager
import App_Store
import Music_Player
import shutil
import urllib.request
import urllib.error
from urllib.parse import urlparse, unquote, quote, quote_plus
import webbrowser,math ,json,operator, ast,  threading, datetime, time, os, subprocess, platform, sys, random, hashlib, hmac, re, tempfile, sqlite3, uuid
from tkinter import filedialog, colorchooser, ttk, messagebox, simpledialog
from PIL import Image, ImageTk



BOOT_STARTUP_TARGETS={}


PROJECT_DIRECTORY = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIRECTORY = os.path.join(PROJECT_DIRECTORY, "assets")




def get_app_data_directory():
    """Use a writable per-user data folder on each Windows PC."""
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(base, "TkinterOS")


APP_DATA_DIRECTORY = os.path.realpath(get_app_data_directory())
os.makedirs(APP_DATA_DIRECTORY, exist_ok=True)
USERS_DB_FILE = os.path.join(APP_DATA_DIRECTORY, "users.sqlite3")
LOGIN_FAILURE_LIMIT = 5
LOGIN_LOCKOUT_SECONDS = 30
LOGIN_ATTEMPTS = {}
desktop_authenticated = False
desktop_user = None
desktop_login_gate = {"panel": None, "startup": False}
recovery_console_window = None

APPS_FOLDER = os.path.join(APP_DATA_DIRECTORY, "apps")
DOWNLOADS_FOLDER = os.path.join(APP_DATA_DIRECTORY, "downloads")
os.makedirs(APPS_FOLDER, exist_ok=True)
os.makedirs(DOWNLOADS_FOLDER, exist_ok=True)

def launch_installed_app(filepath):
    try:
        subprocess.Popen([sys.executable, os.path.abspath(filepath)],
                         cwd=os.path.dirname(os.path.abspath(filepath)))
    except OSError as e:
        messagebox.showerror(
            "Launch Error",
            str(e)
        )





def bundled_asset(filename):
    """Return a path to an optional image shipped in the assets folder."""
    return os.path.join(ASSETS_DIRECTORY, filename)


def managed_file_path(folder, filename):
    """Return a safe path inside one of this app's managed data folders."""
    if not isinstance(filename, str) or not filename or filename in (".", ".."):
        raise ValueError("Invalid file name.")
    if (os.path.basename(filename) != filename or "/" in filename or "\\" in filename
            or filename.endswith((" ", "."))
            or any(ord(char) < 32 or char in '<>:"|?*' for char in filename)):
        raise ValueError("That file name is not allowed.")
    reserved = {"CON", "PRN", "AUX", "NUL"}
    reserved.update(f"COM{number}" for number in range(1, 10))
    reserved.update(f"LPT{number}" for number in range(1, 10))
    if filename.split(".", 1)[0].upper() in reserved:
        raise ValueError("That file name is reserved by Windows.")

    safe_folder = os.path.realpath(folder)
    safe_path = os.path.realpath(os.path.join(safe_folder, filename))
    try:
        if os.path.normcase(os.path.commonpath((APP_DATA_DIRECTORY, safe_folder))) != os.path.normcase(APP_DATA_DIRECTORY):
            raise ValueError("The managed folder is outside this app's data folder.")
        if os.path.normcase(os.path.commonpath((safe_folder, safe_path))) != os.path.normcase(safe_folder):
            raise ValueError("The selected file is outside the app data folder.")
    except ValueError as exc:
        raise ValueError("The selected file is outside the app data folder.") from exc
    return safe_path

def require_https_response(response):
    """Reject redirects that downgrade a secure download to plain HTTP."""
    if urlparse(response.geturl()).scheme.casefold() != "https":
        raise ValueError("The download redirected away from HTTPS and was stopped.")
def atomic_write_json(path, data, indent=4):
    """Write JSON through a unique temporary file in the destination folder."""
    parent = os.path.dirname(os.path.abspath(path))
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                prefix=".tkos-", suffix=".tmp", dir=parent, delete=False) as output:
            temporary_path = output.name
            json.dump(data, output, indent=indent)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.remove(temporary_path)
            except OSError:
                pass

UI = {
    "background": "#f3f6fb",
    "surface": "#ffffff",
    "surface_alt": "#f7f9fc",
    "text": "#1b1b1b",
    "muted": "#626a73",
    "border": "#d6dbe1",
    "accent": "#0078d4",
    "accent_hover": "#106ebe",
    "navy": "#202020",
}


def setup_theme(window):
    """Set a consistent, modern light theme for Tk and ttk widgets."""
    style = ttk.Style(window)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TFrame", background=UI["background"])
    style.configure("Surface.TFrame", background=UI["surface"])
    style.configure("TLabel", background=UI["background"], foreground=UI["text"],
                    font=("Segoe UI", 10))
    style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"),
                    foreground=UI["text"])
    style.configure("Muted.TLabel", foreground=UI["muted"])
    style.configure("TButton", font=("Segoe UI", 10), padding=(12, 8),
                    background=UI["surface"], foreground=UI["text"], borderwidth=0)
    style.map("TButton", background=[("active", "#e7efff"), ("pressed", "#dbe7ff")],
              foreground=[("disabled", UI["muted"])])
    style.configure("Accent.TButton", background=UI["accent"], foreground="white")
    style.map("Accent.TButton", background=[("active", UI["accent_hover"])],
              foreground=[("active", "white")])
    style.configure("TEntry", padding=8, fieldbackground=UI["surface"],
                    foreground=UI["text"], bordercolor=UI["border"])
    style.configure("TNotebook", background=UI["background"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(14, 9), background="#e4eaf2",
                    foreground=UI["muted"])
    style.map("TNotebook.Tab", background=[("selected", UI["surface"])],
              foreground=[("selected", UI["accent"])])
    style.configure("Treeview", background=UI["surface"], foreground=UI["text"],
                    fieldbackground=UI["surface"], rowheight=30)
    style.configure("Treeview.Heading", background="#e9eef5", foreground=UI["text"],
                    font=("Segoe UI", 9, "bold"))

    window.option_add("*Font", ("Segoe UI", 10))
    window.option_add("*Toplevel.background", UI["background"])
    window.option_add("*Frame.background", UI["background"])
    window.option_add("*Label.background", UI["background"])
    window.option_add("*Label.foreground", UI["text"])
    window.option_add("*Button.background", UI["surface"])
    window.option_add("*Button.foreground", UI["text"])
    window.option_add("*Button.activeBackground", "#e7efff")
    window.option_add("*Button.activeForeground", UI["accent"])
    window.option_add("*Button.relief", "flat")
    window.option_add("*Button.borderWidth", 0)
    window.option_add("*Button.padX", 12)
    window.option_add("*Button.padY", 7)
    window.option_add("*Entry.background", UI["surface"])
    window.option_add("*Entry.foreground", UI["text"])
    window.option_add("*Entry.insertBackground", UI["text"])
    window.option_add("*Listbox.background", UI["surface"])
    window.option_add("*Listbox.foreground", UI["text"])
    window.option_add("*Listbox.selectBackground", "#dbe7ff")
    window.option_add("*Listbox.selectForeground", UI["text"])
    window.option_add("*Text.background", UI["surface"])
    window.option_add("*Text.foreground", UI["text"])
    window.option_add("*Text.insertBackground", UI["text"])

def load_image(path, size, fallback_color="#4a90e2"):
    """Load an image when available, otherwise provide a simple placeholder."""
    try:
        with Image.open(path) as source:
            rgba = source.convert("RGBA")
        background = Image.new("RGBA", rgba.size, fallback_color)
        background.alpha_composite(rgba)
        image = background.convert("RGB")
    except (OSError, TypeError):
        image = Image.new("RGB", size, fallback_color)
    return image.resize(size, Image.Resampling.LANCZOS)

def safe_calculate(expression):
    """Evaluate basic arithmetic without executing arbitrary Python code."""
    if len(expression) > 120:
        raise ValueError("Expression is too long")
    binary_ops = {ast.Add: operator.add, ast.Sub: operator.sub,
                  ast.Mult: operator.mul, ast.Div: operator.truediv,
                  ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
                  ast.Pow: operator.pow}
    unary_ops = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if isinstance(node.value, float) and not math.isfinite(node.value):
                raise ValueError("Number is outside the supported range")
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in binary_ops:
            left, right = evaluate(node.left), evaluate(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Exponent is too large")
            value = binary_ops[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in unary_ops:
            value = unary_ops[type(node.op)](evaluate(node.operand))
        else:
            raise ValueError("Only basic arithmetic is allowed")
        if isinstance(value, (int, float)) and abs(value) > 1e100:
            raise ValueError("Result is too large")
        return value

    return evaluate(ast.parse(expression, mode="eval"))

# --- Advanced Calculator App ---
def open_calculator():
    calc = tk.Toplevel(root)
    calc.configure(bg="#1e1e1e")  # dark background
    calc.title("Advanced Calculator")
    calc.geometry("420x520")
    calc.resizable(False, False)

    # Modern style
    style = ttk.Style()
    style.configure("TEntry", font=("Segoe UI", 24))
    style.configure("TButton", font=("Segoe UI", 14), padding=10)

    entry = ttk.Entry(calc, width=20, justify="right")
    entry.grid(row=0, column=0, columnspan=5, pady=15, padx=10, sticky="ew")

    history = tk.Listbox(calc, height=5, width=35, font=("Segoe UI", 12),
                         bg="#252526", fg="white", highlightthickness=0,
                         borderwidth=0)
    history.grid(row=1, column=0, columnspan=5, pady=10, padx=10, sticky="ew")

    def click_button(value): entry.insert(tk.END, value)
    def clear(): entry.delete(0, tk.END)

    def calculate():
        try:
            result = safe_calculate(entry.get())
            history.insert(tk.END, f"{entry.get()} = {result}")
            entry.delete(0, tk.END)
            entry.insert(tk.END, str(result))
        except Exception:
            entry.delete(0, tk.END); entry.insert(tk.END, "Error")

    def sqrt():
        try:
            value = float(entry.get()); result = math.sqrt(value)
            history.insert(tk.END, f"√{value} = {result}")
            entry.delete(0, tk.END); entry.insert(tk.END, str(result))
        except Exception:
            entry.delete(0, tk.END); entry.insert(tk.END, "Error")

    def power():
        try:
            value = float(entry.get()); result = value ** 2
            history.insert(tk.END, f"{value}² = {result}")
            entry.delete(0, tk.END); entry.insert(tk.END, str(result))
        except Exception:
            entry.delete(0, tk.END); entry.insert(tk.END, "Error")

    def percent():
        try:
            value = float(entry.get()); result = value / 100
            history.insert(tk.END, f"{value}% = {result}")
            entry.delete(0, tk.END); entry.insert(tk.END, str(result))
        except Exception:
            entry.delete(0, tk.END); entry.insert(tk.END, "Error")

    buttons = [
        ("7",2,0), ("8",2,1), ("9",2,2), ("/",2,3), ("√",2,4),
        ("4",3,0), ("5",3,1), ("6",3,2), ("*",3,3), ("x²",3,4),
        ("1",4,0), ("2",4,1), ("3",4,2), ("-",4,3), ("%",4,4),
        ("0",5,0), (".",5,1), ("+",5,2), ("=",5,3), ("C",5,4),
    ]

    for (text, row, col) in buttons:
        if text == "=": action = calculate
        elif text == "C": action = clear
        elif text == "√": action = sqrt
        elif text == "x²": action = power
        elif text == "%": action = percent
        else: action = lambda val=text: click_button(val)

        ttk.Button(calc, text=text, command=action).grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

    # Make grid responsive
    for i in range(6):
        calc.rowconfigure(i, weight=1)
    for j in range(5):
        calc.columnconfigure(j, weight=1)

#Notepad
def open_notepad():
    note = tk.Toplevel(root)
    note.title("Notepad")
    note.geometry("700x500")

    editor_frame = tk.Frame(note)
    editor_frame.pack(fill="both", expand=True)
    text_area = tk.Text(editor_frame, wrap="word", font=("Consolas", 12), undo=True)
    scrollbar = tk.Scrollbar(editor_frame, command=text_area.yview)
    text_area.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    text_area.pack(side="left", fill="both", expand=True)
    status = tk.Label(note, text="Ready", anchor="w")
    status.pack(side="bottom", fill="x")
    current_file = {"path": None}

    def save_file(event=None, save_as=False):
        path = current_file["path"]
        if save_as or not path:
            path = filedialog.asksaveasfilename(
                parent=note, title="Save text file", defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
            if not path:
                return "break" if event else None
            current_file["path"] = path
        try:
            with open(path, "w", encoding="utf-8", newline="") as output:
                output.write(text_area.get("1.0", "end-1c"))
            note.title(f"Notepad - {os.path.basename(path)}")
            status.config(text=f"Saved {path}")
        except OSError as exc:
            messagebox.showerror("Save failed", str(exc), parent=note)
        return "break" if event else None

    def open_file(event=None):
        path = filedialog.askopenfilename(
            parent=note, title="Open text file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not path:
            return "break" if event else None
        try:
            with open(path, "r", encoding="utf-8-sig") as source:
                content = source.read()
            text_area.delete("1.0", tk.END)
            text_area.insert("1.0", content)
            current_file["path"] = path
            note.title(f"Notepad - {os.path.basename(path)}")
            status.config(text=f"Opened {path}")
        except (OSError, UnicodeError) as exc:
            messagebox.showerror("Open failed", str(exc), parent=note)
        return "break" if event else None

    def new_file(event=None):
        text_area.delete("1.0", tk.END)
        current_file["path"] = None
        note.title("Notepad - Untitled")
        status.config(text="New file")
        return "break" if event else None

    menu_bar = tk.Menu(note)
    file_menu = tk.Menu(menu_bar, tearoff=0)
    file_menu.add_command(label="New (Ctrl+N)", command=new_file)
    file_menu.add_command(label="Open (Ctrl+O)", command=open_file)
    file_menu.add_command(label="Save (Ctrl+S)", command=save_file)
    file_menu.add_command(label="Save As", command=lambda: save_file(save_as=True))
    file_menu.add_separator()
    file_menu.add_command(label="Exit", command=note.destroy)
    menu_bar.add_cascade(label="File", menu=file_menu)

    edit_menu = tk.Menu(menu_bar, tearoff=0)
    edit_menu.add_command(label="Undo (Ctrl+Z)", command=lambda: text_area.event_generate("<<Undo>>"))
    edit_menu.add_command(label="Redo (Ctrl+Y)", command=lambda: text_area.event_generate("<<Redo>>"))
    edit_menu.add_separator()
    edit_menu.add_command(label="Cut (Ctrl+X)", command=lambda: text_area.event_generate("<<Cut>>"))
    edit_menu.add_command(label="Copy (Ctrl+C)", command=lambda: text_area.event_generate("<<Copy>>"))
    edit_menu.add_command(label="Paste (Ctrl+V)", command=lambda: text_area.event_generate("<<Paste>>"))
    menu_bar.add_cascade(label="Edit", menu=edit_menu)
    note.config(menu=menu_bar)

    note.bind("<Control-n>", new_file)
    note.bind("<Control-o>", open_file)
    note.bind("<Control-s>", save_file)
    note.bind("<Control-Shift-S>", lambda event: save_file(event, save_as=True))
    note.bind("<Control-x>", lambda event: text_area.event_generate("<<Cut>>"))
    note.bind("<Control-c>", lambda event: text_area.event_generate("<<Copy>>"))
    note.bind("<Control-v>", lambda event: text_area.event_generate("<<Paste>>"))

# --- Local AI Assistant (Ollama) ---
def open_local_ai():
    """Chat with models already installed in the local Ollama app."""
    window = tk.Toplevel(root)
    window.state('zoomed')
    window.title("Local AI Assistant")
    window.geometry("900x700")
    window.minsize(700, 520)
    window.configure(bg=UI["background"])

    tk.Label(window, text="Local AI Assistant", font=("Segoe UI", 20, "bold"),
             bg=UI["background"], fg=UI["text"]).pack(anchor="w", padx=22, pady=(18, 2))
    tk.Label(window, text="Choose a model downloaded on this PC and run it with local Ollama.",
             bg=UI["background"], fg=UI["muted"]).pack(anchor="w", padx=24, pady=(0, 14))

    connection = tk.Frame(window, bg=UI["surface"], padx=14, pady=12)
    connection.pack(fill="x", padx=18, pady=(0, 12))
    local_endpoint = "http://127.0.0.1:11434"
    model_var = tk.StringVar(value="")
    tk.Label(connection, text="Runtime", bg=UI["surface"], fg=UI["text"]).grid(
        row=0, column=0, sticky="w", padx=(0, 8), pady=3)
    tk.Label(connection, text="Ollama · this PC", bg=UI["surface"], fg=UI["text"],
             font=("Segoe UI", 9, "bold")).grid(
        row=0, column=1, sticky="w", padx=(0, 14), pady=3)
    tk.Label(connection, text="Installed model", bg=UI["surface"], fg=UI["text"]).grid(
        row=0, column=2, sticky="w", padx=(0, 8), pady=3)
    model_box = ttk.Combobox(connection, textvariable=model_var,
                             values=(), width=24, state="disabled")
    model_box.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=3)
    connection.columnconfigure(3, weight=1)

    status_var = tk.StringVar(value="Checking for Ollama…")
    status_label = tk.Label(connection, textvariable=status_var, bg=UI["surface"],
                            fg=UI["muted"], anchor="w", wraplength=590)
    status_label.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
    buttons_frame = tk.Frame(connection, bg=UI["surface"])
    buttons_frame.grid(row=1, column=2, columnspan=2, sticky="e", pady=(7, 0))

    chat_frame = tk.Frame(window, bg=UI["surface"])
    chat_frame.pack(fill="both", expand=True, padx=18, pady=(0, 12))
    chat_log = tk.Text(chat_frame, wrap="word", state="disabled", padx=16, pady=14,
                       font=("Segoe UI", 11), relief="flat", bg=UI["surface"],
                       fg=UI["text"], insertbackground=UI["text"])
    scrollbar = ttk.Scrollbar(chat_frame, command=chat_log.yview)
    chat_log.configure(yscrollcommand=scrollbar.set)
    chat_log.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    chat_log.tag_configure("speaker", font=("Segoe UI", 10, "bold"), foreground=UI["accent"])
    chat_log.tag_configure("error", foreground="#b91c1c")

    prompt_frame = tk.Frame(window, bg=UI["background"])
    prompt_frame.pack(fill="x", padx=18, pady=(0, 8))
    prompt_entry = ttk.Entry(prompt_frame)
    prompt_entry.pack(side="left", fill="x", expand=True, ipady=5)
    prompt_entry.insert(0, "Message your local AI…")
    prompt_entry.bind("<FocusIn>", lambda event: prompt_entry.delete(0, tk.END)
                      if prompt_entry.get() == "Message your local AI…" else None)

    messages = [{"role": "system", "content":
                 "You are a helpful assistant. Give clear, accurate, concise answers."}]
    busy = {"value": False}
    action_buttons = []

    def set_status(message):
        status_var.set(message)

    def on_ui(callback, *args):
        def apply_callback():
            try:
                if window.winfo_exists():
                    callback(*args)
            except tk.TclError:
                pass
        try:
            window.after(0, apply_callback)
        except tk.TclError:
            pass

    def add_message(speaker, content, tag="speaker"):
        chat_log.configure(state="normal")
        chat_log.insert(tk.END, speaker + "\n", tag)
        chat_log.insert(tk.END, content + "\n\n")
        chat_log.configure(state="disabled")
        chat_log.see(tk.END)

    def request_json(path, payload=None, timeout=30):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request = urllib.request.Request(
            local_endpoint + path,
            data=data,
            headers={"Content-Type": "application/json"} if data is not None else {},
            method="POST" if data is not None else "GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Ollama returned HTTP {exc.code}: {detail or exc.reason}") from exc

    def set_busy(value):
        busy["value"] = value
        state = "disabled" if value else "normal"
        send_button.configure(state=state)
        for button in action_buttons:
            button.configure(state=state)

    def start_job(status, worker):
        if busy["value"]:
            return False
        set_busy(True)
        set_status(status)
        threading.Thread(target=worker, daemon=True).start()
        return True

    def refresh_models():
        def worker():
            try:
                result = request_json("/api/tags", timeout=15)
                names = [item.get("name", "") for item in result.get("models", [])
                         if item.get("name")]
                def connected():
                    choices = list(dict.fromkeys(names))
                    model_box.configure(values=choices,
                                         state="readonly" if choices else "disabled")
                    if names:
                        if model_var.get() not in names:
                            model_var.set(names[0])
                        set_status(f"Connected to Ollama on this PC · {len(names)} installed model(s).")
                    else:
                        model_var.set("")
                        set_status("Ollama is running locally, but no models are installed. Install one in Ollama, then refresh.")
                on_ui(connected)
            except Exception as exc:
                on_ui(set_status, f"Can't reach local Ollama at 127.0.0.1:11434 ({exc}). Open Ollama, then refresh.")
            finally:
                on_ui(set_busy, False)

        start_job("Looking for models installed in local Ollama…", worker)

    def send_message(event=None):
        if busy["value"]:
            return "break" if event else None
        prompt = prompt_entry.get().strip()
        model = model_var.get().strip()
        if not prompt or prompt == "Message your local AI…":
            return "break" if event else None
        if not model:
            messagebox.showwarning("Local AI", "No installed model is selected. Refresh the model list and choose one.", parent=window)
            return "break" if event else None

        prompt_entry.delete(0, tk.END)
        add_message("You", prompt)
        messages.append({"role": "user", "content": prompt})
        history = [messages[0]] + messages[1:][-12:]

        def worker():
            try:
                result = request_json("/api/chat", {
                    "model": model,
                    "messages": history,
                    "stream": False,
                    "options": {"num_ctx": 4096, "num_predict": 1024},
                    "keep_alive": "10m",
                }, timeout=300)
                answer = result.get("message", {}).get("content", "").strip()
                if not answer:
                    answer = "(The model returned an empty response.)"
                def received():
                    messages.append({"role": "assistant", "content": answer})
                    add_message("Local AI", answer)
                    set_status(f"Ready · {model}")
                on_ui(received)
            except Exception as exc:
                def failed():
                    if messages and messages[-1].get("role") == "user":
                        messages.pop()
                    add_message("Couldn't get a response", str(exc), "error")
                    set_status("Check that Ollama is running and this model is installed.")
                on_ui(failed)
            finally:
                on_ui(set_busy, False)

        start_job(f"Generating with {model}…", worker)
        return "break" if event else None

    def new_chat():
        if busy["value"]:
            return
        messages[:] = [messages[0]]
        chat_log.configure(state="normal")
        chat_log.delete("1.0", tk.END)
        chat_log.configure(state="disabled")
        add_message("Local AI", "Ready. Chat runs with Ollama on this PC using its local API.")
        set_status("New conversation")

    refresh_button = ttk.Button(buttons_frame, text="Refresh models", command=refresh_models)
    refresh_button.pack(side="left", padx=(0, 6))
    action_buttons.append(refresh_button)

    send_button = ttk.Button(prompt_frame, text="Send", style="Accent.TButton", command=send_message)
    send_button.pack(side="left", padx=(10, 0))
    prompt_entry.bind("<Return>", send_message)
    ttk.Button(window, text="New chat", command=new_chat).pack(anchor="e", padx=22, pady=(0, 12))
    add_message("Local AI", "Ready. Chat runs with Ollama on this PC using its local API.")
    window.bind("<Control-Return>", send_message)
    window.after(250, refresh_models)

# File Explorer for files kept inside the app data folders.
def open_file_explorer():
    window = tk.Toplevel(root)
    window.title("File Explorer")
    window.geometry("850x570")
    window.minsize(650, 420)
    window.configure(bg=UI["background"])
    setup_theme(window)

    toolbar = tk.Frame(window, bg=UI["surface"])
    toolbar.pack(fill="x", padx=14, pady=(14, 8))
    location_label = tk.Label(toolbar, text="Home", font=("Segoe UI", 13, "bold"),
                              bg=UI["surface"], fg=UI["text"])
    location_label.pack(side="left", padx=(8, 0))
    ttk.Button(toolbar, text="Refresh", command=lambda: show_folder(current_folder["name"])
               if current_folder["name"] else show_home()).pack(side="right", padx=4)

    content = tk.Frame(window, bg=UI["background"])
    content.pack(fill="both", expand=True, padx=14, pady=(0, 8))
    sidebar = tk.Frame(content, bg=UI["surface"], width=170)
    sidebar.pack(side="left", fill="y", padx=(0, 10))
    sidebar.pack_propagate(False)
    main = tk.Frame(content, bg=UI["surface"])
    main.pack(side="left", fill="both", expand=True)
    ttk.Button(sidebar, text="Home", command=lambda: show_home()).pack(fill="x", padx=8, pady=(12, 4))
    ttk.Button(sidebar, text="Downloads", command=lambda: show_folder("Downloads")).pack(fill="x", padx=8, pady=4)
    ttk.Button(sidebar, text="Apps", command=lambda: show_folder("Apps")).pack(fill="x", padx=8, pady=4)
    ttk.Separator(sidebar).pack(fill="x", padx=10, pady=10)
    tk.Label(sidebar, text="Files stay in this Windows account's TkinterOS folder.", wraplength=140,
             justify="left", bg=UI["surface"], fg=UI["muted"],
             font=("Segoe UI", 8)).pack(anchor="w", padx=14, pady=4)

    columns = ("name", "type", "size", "modified")
    listing = ttk.Treeview(main, columns=columns, show="headings", selectmode="browse")
    for key, label, width in (("name", "Name", 260), ("type", "Type", 100),
                              ("size", "Size", 100), ("modified", "Date modified", 160)):
        listing.heading(key, text=label)
        listing.column(key, width=width, anchor="w")
    listing.pack(fill="both", expand=True, padx=10, pady=10)
    item_paths = {}
    current_folder = {"name": None}

    def show_home():
        current_folder["name"] = None
        location_label.config(text="Home")
        listing.delete(*listing.get_children())
        item_paths.clear()
        for name, folder in (("Downloads", DOWNLOADS_FOLDER), ("Apps", APPS_FOLDER)):
            try:
                count = sum(1 for entry in os.scandir(folder)
                            if entry.is_file(follow_symlinks=False))
            except OSError:
                count = 0
            item = listing.insert("", "end", values=(name, "Folder", f"{count} items", ""))
            item_paths[item] = name

    def show_folder(name):
        folder = {"Downloads": DOWNLOADS_FOLDER, "Apps": APPS_FOLDER}.get(name)
        if not folder:
            show_home()
            return
        current_folder["name"] = name
        location_label.config(text=f"Home  ›  {name}")
        listing.delete(*listing.get_children())
        item_paths.clear()
        try:
            entries = sorted(os.scandir(folder), key=lambda entry: entry.name.casefold())
        except OSError as exc:
            messagebox.showerror("File Explorer", f"Could not read this folder: {exc}", parent=window)
            return
        for entry in entries:
            try:
                path = managed_file_path(folder, entry.name)
                if not os.path.isfile(path):
                    continue
                stat = os.stat(path, follow_symlinks=False)
            except (OSError, ValueError):
                continue
            extension = os.path.splitext(entry.name)[1].lower()
            kind = "Python file" if extension == ".py" else (extension[1:].upper() + " file" if extension else "File")
            size = f"{stat.st_size:,} bytes"
            modified = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
            item = listing.insert("", "end", values=(entry.name, kind, size, modified))
            item_paths[item] = path

    def open_selected(_event=None):
        selection = listing.selection()
        if not selection:
            return
        path = item_paths.get(selection[0])
        if path in ("Apps", "Downloads"):
            show_folder(path)
            return
        if not path:
            return
        try:
            path = managed_file_path(os.path.dirname(path), os.path.basename(path))
            extension = os.path.splitext(path)[1].casefold()
            if extension in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}:
                with Image.open(path) as source:
                    preview_image = ImageTk.PhotoImage(source.convert("RGB").copy())
                preview = tk.Toplevel(window)
                preview.title(os.path.basename(path))
                preview.geometry("720x560")
                preview.configure(bg=UI["background"])
                image_label = tk.Label(preview, image=preview_image, bg=UI["background"])
                image_label.image = preview_image
                image_label.pack(fill="both", expand=True, padx=12, pady=12)
            elif extension in {".txt", ".md", ".json", ".csv", ".log", ".html", ".htm", ".xml", ".py"}:
                if os.path.getsize(path) > 3 * 1024 * 1024:
                    raise ValueError("Preview is limited to files under 3 MB.")
                with open(path, "r", encoding="utf-8", errors="replace") as source:
                    content_text = source.read()
                preview = tk.Toplevel(window)
                preview.title("Preview — " + os.path.basename(path))
                preview.geometry("850x620")
                preview.configure(bg=UI["background"])
                tk.Label(preview, text=os.path.basename(path), font=("Segoe UI", 12, "bold"),
                         bg=UI["background"], fg=UI["text"]).pack(anchor="w", padx=12, pady=(10, 4))
                if extension == ".py":
                    tk.Label(preview, text="Source preview only. Use App & File Store to run a trusted Tkinter app.",
                             bg=UI["background"], fg=UI["muted"]).pack(anchor="w", padx=12, pady=(0, 6))
                text_view = tk.Text(preview, wrap="none", font=("Consolas", 10),
                                    bg="#101827", fg="#e2e8f0", insertbackground="white")
                text_view.pack(fill="both", expand=True, padx=10, pady=(0, 10))
                text_view.insert("1.0", content_text)
                text_view.configure(state="disabled")
            else:
                messagebox.showinfo("File Explorer", "This file type has no built-in preview.", parent=window)
        except (OSError, ValueError) as exc:
            messagebox.showerror("File Explorer", f"Could not preview this file: {exc}", parent=window)

    listing.bind("<Double-1>", open_selected)
    listing.bind("<Return>", open_selected)
    bottom = tk.Frame(window, bg=UI["background"])
    bottom.pack(fill="x", padx=14, pady=(0, 12))
    tk.Label(bottom, text="Project files", bg=UI["background"], fg=UI["muted"]).pack(side="left")
    ttk.Button(bottom, text="Open", style="Accent.TButton", command=open_selected).pack(
        side="right", padx=8)
    show_home()


# Nswift GPU Driver Installer lives in Nswift_GPU_Driver_Installer.py.
def open_nswift_installer():
    if desktop_authenticated:
        nswift.open_nswift_installer(root)


def open_nswift_control_panel():
    if desktop_authenticated:
        nswift.open_control_panel(root)


def close_nswift_installer():
    nswift.close_nswift_installer()
    nswift.close_control_panel()


# Start menu and taskbar panels
def open_app_store():
    App_Store.open_app_store(root, APPS_FOLDER, launch_installed_app)


def open_music_player():
    Music_Player.open_music_player(root)


def open_start_menu(search_first=False):
    menu = tk.Toplevel(root)
    menu.overrideredirect(True)
    menu.configure(bg=UI["surface"])
    menu.update_idletasks()
    screen_width = max(root.winfo_width(), root.winfo_screenwidth())
    screen_height = max(root.winfo_height(), root.winfo_screenheight())
    menu_width = min(560, max(420, screen_width - 24))
    menu_height = min(630, max(480, screen_height - 86))
    menu_x = max(12, (screen_width - menu_width) // 2)
    menu_y = max(8, screen_height - menu_height - 66)
    menu.geometry(f"{menu_width}x{menu_height}+{menu_x}+{menu_y}")
    menu.transient(root)

    header = tk.Frame(menu, bg=UI["surface"])
    header.pack(fill="x", padx=24, pady=(20, 14))
    tk.Label(header, text="Start", font=("Segoe UI", 20, "bold"),
             bg=UI["surface"], fg=UI["text"]).pack(side="left")
    tk.Label(header, text=f"Signed in as {desktop_user or 'Guest'}",
             font=("Segoe UI", 9), bg=UI["surface"], fg=UI["muted"]).pack(
                 side="right", pady=(8, 0))

    search = ttk.Entry(menu)
    placeholder = "Search apps, settings, and tools"
    search.insert(0, placeholder)
    search.pack(fill="x", padx=22, pady=(0, 15), ipady=4)
    grid_heading = tk.Frame(menu, bg=UI["surface"])
    grid_heading.pack(fill="x", padx=25, pady=(0, 7))
    tk.Label(grid_heading, text="Pinned", font=("Segoe UI", 11, "bold"),
             bg=UI["surface"], fg=UI["text"]).pack(side="left")
    tk.Label(grid_heading, text="Search to find an app", font=("Segoe UI", 9),
             bg=UI["surface"], fg=UI["muted"]).pack(side="right")
    app_grid = tk.Frame(menu, bg=UI["surface"])
    app_grid.pack(fill="both", expand=True, padx=20, pady=(0, 8))

    apps = [
        ("App Store", open_app_store),
        ("Music Player", open_music_player),
        ("Local AI Assistant", open_local_ai),
        ("Nswift GPU Driver Installer", open_nswift_installer),
        ("Task Manager", open_task_manager),
        ("File Explorer", open_file_explorer),
        ("Browser", open_browser),
        ("Calculator", open_calculator),
        ("Notepad", open_notepad),
        ("Paint", open_paint),
        ("Snake Game", open_snake),
        ("Project Shell", open_cmd),
        ("System Info", open_pyinfo32),
        ("Settings", open_settings),
        ("Security Center", open_security_center),
        ("Amazon", login_screen),
        ("Power Options", shutdown_mgr),
        
    ]

    if nswift.installed_driver():
        apps.insert(2, ("Nswift Control Panel", open_nswift_control_panel))

    def launch(action):
        menu.destroy()
        if action in (open_nswift_installer, open_nswift_control_panel):
            root.after(120, action)
        else:
            action()

    def populate_apps(event=None):
        for child in app_grid.winfo_children():
            child.destroy()
        query = search.get().strip().casefold()
        if query in ("", placeholder.casefold()):
            query = ""
        matches = [item for item in apps if query in item[0].casefold()]
        for index, (name, action) in enumerate(matches):
            options = {
                "text": name,
                "command": lambda run=action: launch(run),
                "font": ("Segoe UI", 9), "bg": UI["surface_alt"], "fg": UI["text"],
                "activebackground": "#e8f3fc", "activeforeground": UI["accent"],
                "relief": "flat", "bd": 0, "width": 14, "height": 2,
                "cursor": "hand2", "wraplength": 130,
            }
            options.update(image=shell_icon(name, 28), compound="top",
                           width=110, height=58, wraplength=110)
            button = tk.Button(app_grid, **options)
            button.grid(row=index // 4, column=index % 4, sticky="nsew", padx=5, pady=5)
        for column in range(4):
            app_grid.columnconfigure(column, weight=1)
        for row in range(max(1, (len(matches) + 3) // 4)):
            app_grid.rowconfigure(row, weight=1)
        if not matches:
            tk.Label(app_grid, text="No matching apps", bg=UI["surface"],
                     fg=UI["muted"]).grid(row=0, column=0, columnspan=4, pady=24)

    def clear_placeholder(_event=None):
        if search.get() == placeholder:
            search.delete(0, tk.END)

    search.bind("<KeyRelease>", populate_apps)
    search.bind("<FocusIn>", clear_placeholder)
    def launch_search_result(_event=None):
        query = search.get().strip().casefold()
        if query == placeholder.casefold():
            return "break"
        match = next((action for name, action in apps if query in name.casefold()), None)
        if match:
            launch(match)
        elif "setting" in query:
            launch(open_settings)
        return "break"

    search.bind("<Return>", launch_search_result)
    search.bind("<Escape>", lambda _event: menu.destroy())
    populate_apps()

    footer = tk.Frame(menu, bg="#f1f4f8", height=62)
    footer.pack(fill="x", side="bottom")
    footer.pack_propagate(False)
    account_button = tk.Button(footer, text=f"●  {desktop_user or 'Guest'}",
                               command=lambda: launch(open_settings), font=("Segoe UI", 10),
                               bg="#f1f4f8", fg=UI["text"], activebackground="#e5ebf2",
                               relief="flat", cursor="hand2")
    account_button.pack(side="left", padx=24, pady=13)
    power_button = tk.Button(footer, text="⏻", command=lambda: launch(shutdown_mgr),
                             font=("Segoe UI Symbol", 16), bg="#f1f4f8", fg=UI["text"],
                             activebackground="#e5ebf2", relief="flat", cursor="hand2")
    power_button.pack(side="right", padx=24, pady=9)
    menu.bind("<Escape>", lambda _event: menu.destroy())
    def close_if_focus_left():
        try:
            focused = menu.focus_get()
            if focused is None or focused.winfo_toplevel() is not menu:
                menu.destroy()
        except tk.TclError:
            pass

    menu.bind("<FocusOut>", lambda _event: menu.after_idle(close_if_focus_left))
    menu.focus_force()
    if search_first:
        clear_placeholder()
        search.focus_set()
    return menu


quick_setting_states = {"Wi-Fi": True, "Bluetooth": False,
                        "Airplane mode": False, "Battery saver": False}
system_panel_state = {"window": None, "kind": None}


def close_system_panel():
    panel = system_panel_state.get("window")
    system_panel_state.update(window=None, kind=None)
    if panel is not None:
        try:
            panel.destroy()
        except tk.TclError:
            pass


def toggle_system_panel(kind):
    if system_panel_state.get("kind") == kind:
        close_system_panel()
        return
    close_system_panel()
    panel = tk.Toplevel(root)
    panel.overrideredirect(True)
    panel.configure(bg=UI["surface"])
    panel.transient(root)
    panel_width = 350
    panel_height = 390 if kind == "quick" else (300 if kind == "calendar" else 350)
    root.update_idletasks()
    x = max(8, root.winfo_rootx() + root.winfo_width() - panel_width - 12)
    y = max(8, root.winfo_rooty() + root.winfo_height() - panel_height - 62)
    panel.geometry(f"{panel_width}x{panel_height}+{x}+{y}")
    system_panel_state.update(window=panel, kind=kind)

    body = tk.Frame(panel, bg=UI["surface"], highlightbackground=UI["border"],
                    highlightthickness=1)
    body.pack(fill="both", expand=True)
    title = {"quick": "Quick settings", "calendar": "Date and time",
             "notifications": "Notifications"}.get(kind, "System")
    tk.Label(body, text=title, font=("Segoe UI", 16, "bold"),
             bg=UI["surface"], fg=UI["text"]).pack(anchor="w", padx=20, pady=(18, 12))

    if kind == "quick":
        tiles = tk.Frame(body, bg=UI["surface"])
        tiles.pack(fill="x", padx=16)

        def refresh_tiles():
            for child in tiles.winfo_children():
                child.destroy()
            for index, (name, enabled) in enumerate(quick_setting_states.items()):
                tile = tk.Button(
                    tiles, text=f"{'●' if enabled else '○'}  {name}", anchor="w",
                    command=lambda key=name: toggle_setting(key),
                    font=("Segoe UI", 9), relief="flat", bd=0, cursor="hand2",
                    bg="#dceeff" if enabled else UI["surface_alt"], fg=UI["text"],
                    activebackground="#c9e3fb", padx=12, pady=12)
                tile.grid(row=index // 2, column=index % 2, sticky="ew", padx=4, pady=4)
            tiles.columnconfigure(0, weight=1)
            tiles.columnconfigure(1, weight=1)

        def toggle_setting(name):
            quick_setting_states[name] = not quick_setting_states[name]
            refresh_tiles()

        refresh_tiles()
        tk.Label(body, text=f"Volume   72%", font=("Segoe UI", 9),
                 bg=UI["surface"], fg=UI["text"]).pack(anchor="w", padx=22, pady=(18, 4))
        tk.Label(body, text="Brightness   80%", font=("Segoe UI", 9),
                 bg=UI["surface"], fg=UI["text"]).pack(anchor="w", padx=22, pady=(4, 6))
        tk.Label(body, text="Demo controls only; Windows settings are unchanged.",
                 font=("Segoe UI", 8), bg=UI["surface"], fg=UI["muted"]).pack(
                     anchor="w", padx=20, pady=(4, 10))
        action_row = tk.Frame(body, bg=UI["surface"])
        action_row.pack(fill="x", padx=16, side="bottom", pady=14)
        ttk.Button(action_row, text="Settings", command=lambda: (close_system_panel(), open_settings())).pack(side="left")
        ttk.Button(action_row, text="Lock", command=lambda: (close_system_panel(), lock_desktop())).pack(side="right")
    elif kind == "calendar":
        now = datetime.datetime.now()
        tk.Label(body, text=now.strftime("%A, %B %d, %Y"), font=("Segoe UI", 12),
                 bg=UI["surface"], fg=UI["muted"]).pack(anchor="w", padx=22, pady=(5, 0))
        time_label = tk.Label(body, text=now.strftime("%I:%M %p"), font=("Segoe UI", 30),
                              bg=UI["surface"], fg=UI["text"])
        time_label.pack(anchor="w", padx=20, pady=(8, 16))
        tk.Label(body, text="Local desktop time", font=("Segoe UI", 9),
                 bg=UI["surface"], fg=UI["muted"]).pack(anchor="w", padx=22)
        ttk.Button(body, text="Open Settings",
                   command=lambda: (close_system_panel(), open_settings())).pack(
                       anchor="w", padx=20, pady=18)
    else:
        now = datetime.datetime.now()
        tk.Label(body, text=now.strftime("%A, %B %d"), font=("Segoe UI", 12),
                 bg=UI["surface"], fg=UI["muted"]).pack(anchor="w", padx=22, pady=(5, 0))
        tk.Label(body, text=now.strftime("%I:%M %p"), font=("Segoe UI", 30),
                 bg=UI["surface"], fg=UI["text"]).pack(anchor="w", padx=20, pady=(6, 14))
        separator = tk.Frame(body, bg=UI["border"], height=1)
        separator.pack(fill="x", padx=20, pady=8)
        tk.Label(body, text="\n\n".join(NOTIFICATIONS[:3]) or "You're all caught up", wraplength=300, font=("Segoe UI", 9),
                 bg=UI["surface"], fg=UI["text"]).pack(pady=(8, 5))
        tk.Label(body, text="New app alerts will appear here.", font=("Segoe UI", 9),
                 bg=UI["surface"], fg=UI["muted"]).pack()
        ttk.Button(body, text="Open Settings", command=lambda: (close_system_panel(), open_settings())).pack(pady=20)

#Command prompt
def open_cmd(event=None):
    cmd_win = tk.Toplevel(root)
    cmd_win.title("Tkinter Project Shell")
    cmd_win.geometry("700x400")
    cmd_win.configure(bg="black")

    output = tk.Text(cmd_win, bg="black", fg="lime", insertbackground="lime",
                     font=("Consolas", 12), wrap="word")
    output.pack(fill="both", expand=True)
    output.insert(tk.END, "Tkinter Project Shell — commands run inside this simulation only.\nType help for commands.\n> ")

    def run_command(event=None):
        line = output.get("insert linestart", "insert lineend")
        command = line.partition("> ")[2].strip()
        output.insert(tk.END, "\n")
        if command:
            name, _, argument = command.partition(" ")
            name, argument = name.casefold(), argument.strip()
            if name == "help":
                output.insert(tk.END, "Commands: help, ver, date, time, echo <text>, apps, start <app>, clear, exit\n")
                output.insert(tk.END, "This project shell does not run Windows commands or scripts.\n")
            elif name == "ver":
                output.insert(tk.END, "Tkinter OS Project Shell 1.0 (simulated)\n")
            elif name == "date":
                output.insert(tk.END, datetime.datetime.now().strftime("%A, %B %d, %Y\n"))
            elif name == "time":
                output.insert(tk.END, datetime.datetime.now().strftime("%I:%M:%S %p\n"))
            elif name == "echo":
                output.insert(tk.END, argument + "\n")
            elif name == "apps":
                output.insert(tk.END, "App Store, Music Player, Local AI Assistant, Task Manager, File Explorer, Browser, Calculator, Notepad, Paint, Snake Game, Settings, Device Manager, Security Center\n")
            elif name == "start":
                app_actions = {
                    "music": open_music_player, "music player": open_music_player,
                    "store": open_app_store, "app store": open_app_store,
                    "ai": open_local_ai, "local ai": open_local_ai,
                    "task manager": open_task_manager, "taskmgr": open_task_manager,
                    "file explorer": open_file_explorer, "explorer": open_file_explorer,
                    "files": open_file_explorer,
                    "browser": open_browser, "calculator": open_calculator, "calc": open_calculator,
                    "notepad": open_notepad, "paint": open_paint, "settings": open_settings,
                    "security": open_security_center, "security center": open_security_center,
                    "device manager": open_device_manager, "devmgmt": open_device_manager,
                    "dvmgr": open_device_manager,
                }
                action = app_actions.get(argument.casefold())
                if action:
                    action()
                else:
                    output.insert(tk.END, "Choose a built-in app. Type apps to see the list.\n")
            elif name == "clear":
                output.delete("1.0", tk.END)
            elif name == "exit":
                cmd_win.destroy()
                return "break"
            else:
                output.insert(tk.END, "Unknown project command. Type help. Windows commands are disabled here.\n")
        output.insert(tk.END, "> ")
        output.see(tk.END)
        return "break"

    output.bind("<Return>", run_command)


def open_security_center():
    """Show local account safeguards, diagnostics, and Microsoft Defender actions."""
    window = tk.Toplevel(root)
    window.title("Security Center")
    window.geometry("820x680")
    window.minsize(700, 560)
    window.configure(bg=UI["background"])

    tk.Label(window, text="Security Center", font=("Segoe UI", 21, "bold"),
             bg=UI["background"], fg=UI["text"]).pack(anchor="w", padx=24, pady=(22, 4))
    tk.Label(window, text="Local account protection, diagnostics, and Defender controls",
             bg=UI["background"], fg=UI["muted"]).pack(anchor="w", padx=26, pady=(0, 12))

    protections = [
        ("Desktop sign-in", "The desktop asks for an app-local account. New passwords are 12–128 characters and stored as salted PBKDF2 hashes. Five failed sign-ins trigger a 30-second lockout."),
        ("Multiple users", "Create the first app account at sign-in, then add accounts from Security Center after confirming your password. Store profiles are keyed by username; these are not Windows accounts."),
        ("Project shell", "The command window accepts built-in simulation commands only. It cannot run PowerShell, Command Prompt, or arbitrary scripts."),
        ("Downloads", "Direct downloads require HTTPS and are limited to 25 MB. Files are kept in this Windows account's downloads or apps folders."),
        ("Project app runtime", "Tkinter Python apps open in project-owned windows. Their code still has your Windows account's permissions; the project runtime is not a security sandbox."),
        ("Antivirus", "On-demand scans use Microsoft Defender when its Windows PowerShell cmdlets are available. This app is not an antivirus engine and does not provide real-time protection."),
        ("Local AI", "The assistant connects to Ollama at 127.0.0.1 on this PC. Choose a locally downloaded model to keep inference local."),
        ("Store payment demo", "The shop does not process payments. Its card form saves only the last four digits, expiry, and name. Do not enter real payment details."),
    ]
    card = tk.Frame(window, bg=UI["surface"], highlightthickness=1,
                    highlightbackground=UI["border"])
    card.pack(fill="x", padx=22, pady=(0, 10))
    for title, detail in protections:
        row = tk.Frame(card, bg=UI["surface"])
        row.pack(fill="x", padx=16, pady=(10, 0))
        tk.Label(row, text="✓", font=("Segoe UI", 15, "bold"),
                 bg=UI["surface"], fg="#15803d").pack(side="left", anchor="n", padx=(0, 10))
        copy = tk.Frame(row, bg=UI["surface"])
        copy.pack(side="left", fill="x", expand=True)
        tk.Label(copy, text=title, font=("Segoe UI", 10, "bold"),
                 bg=UI["surface"], fg=UI["text"]).pack(anchor="w")
        tk.Label(copy, text=detail, bg=UI["surface"], fg=UI["muted"],
                 justify="left", wraplength=720).pack(anchor="w", pady=(2, 0))

    diagnostic_frame = tk.Frame(window, bg=UI["surface"], highlightthickness=1,
                                highlightbackground=UI["border"])
    diagnostic_frame.pack(fill="both", expand=True, padx=22, pady=(0, 10))
    tk.Label(diagnostic_frame, text="Self-diagnostics and Microsoft Defender",
             font=("Segoe UI", 11, "bold"), bg=UI["surface"], fg=UI["text"]).pack(
                 anchor="w", padx=14, pady=(10, 4))
    report = tk.Text(diagnostic_frame, height=7, wrap="word", state="disabled",
                     font=("Consolas", 9), relief="flat", bg=UI["surface_alt"],
                     fg=UI["text"], padx=10, pady=8)
    report.pack(fill="both", expand=True, padx=12, pady=(0, 8))
    report.configure(state="normal")
    report.insert("1.0", "Run diagnostics to check local account data, app folders, and Defender availability.\n")
    report.configure(state="disabled")

    def show_report(text):
        if not window.winfo_exists():
            return
        report.configure(state="normal")
        report.delete("1.0", tk.END)
        report.insert("1.0", text)
        report.configure(state="disabled")

    def run_diagnostics_action():
        show_report("Checking project files and Microsoft Defender…")
        def worker():
            try:
                result = security_diagnostics()
            except Exception as exc:
                result = f"Diagnostics could not complete: {exc}"
            try:
                window.after(0, lambda text=result: show_report(text))
            except tk.TclError:
                pass
        threading.Thread(target=worker, daemon=True).start()

    def run_scan(scan_kind):
        if scan_kind == "quick":
            show_report("Microsoft Defender quick scan requested. Scanning can take a while; review detections in Windows Security.")
        else:
            show_report("Microsoft Defender custom scan of this app's apps and downloads folders requested.")
        def worker():
            try:
                result = request_defender_scan(scan_kind)
            except Exception as exc:
                result = f"Defender scan could not start: {exc}"
            try:
                window.after(0, lambda text=result: show_report(text))
            except tk.TclError:
                pass
        threading.Thread(target=worker, daemon=True).start()

    actions = tk.Frame(window, bg=UI["background"])
    actions.pack(fill="x", padx=22, pady=(0, 12))
    ttk.Button(actions, text="Run diagnostics", command=run_diagnostics_action).pack(side="left", padx=(0, 6))
    ttk.Button(actions, text="Defender quick scan", command=lambda: run_scan("quick")).pack(side="left", padx=6)
    ttk.Button(actions, text="Scan app folders", command=lambda: run_scan("project")).pack(side="left", padx=6)
    ttk.Button(actions, text="Change password", command=change_current_password).pack(side="left", padx=6)
    ttk.Button(actions, text="Add user", command=add_local_user).pack(side="left", padx=6)

    footer = tk.Frame(window, bg=UI["background"])
    footer.pack(fill="x", padx=22, pady=(0, 18))
    ttk.Button(footer, text="Close", command=window.destroy).pack(side="right")


def _powershell_executable():
    if os.name != "nt":
        raise RuntimeError("Microsoft Defender integration is available only on Windows.")
    executable = shutil.which("powershell.exe") or shutil.which("powershell")
    if not executable:
        candidate = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                 "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        if os.path.isfile(candidate):
            executable = candidate
    if not executable:
        raise RuntimeError("Windows PowerShell was not found.")
    return executable


def _run_defender_powershell(script, timeout=30):
    executable = _powershell_executable()
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    result = subprocess.run(
        [executable, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, timeout=timeout, creationflags=flags)
    if result.returncode:
        detail = (result.stderr or result.stdout or "PowerShell returned an error.").strip()
        raise RuntimeError(detail[:1200])
    return result.stdout.strip()


def _defender_status():
    script = (
        "$ErrorActionPreference = 'Stop'; "
        "if (-not (Get-Command Get-MpComputerStatus -ErrorAction SilentlyContinue)) "
        "{ throw 'Microsoft Defender cmdlets are unavailable.' }; "
        "Get-MpComputerStatus | Select-Object AMServiceEnabled,AntivirusEnabled,"
        "RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | ConvertTo-Json -Compress"
    )
    output = _run_defender_powershell(script)
    try:
        status = json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Defender returned an unreadable status response.") from exc
    if not isinstance(status, dict):
        raise RuntimeError("Defender returned an unexpected status response.")
    return status


def _powershell_quote(value):
    return "'" + os.path.abspath(value).replace("'", "''") + "'"


def request_defender_scan(scan_kind):
    if scan_kind == "quick":
        script = (
            "$ErrorActionPreference = 'Stop'; "
            "if (-not (Get-Command Start-MpScan -ErrorAction SilentlyContinue)) "
            "{ throw 'Microsoft Defender scan cmdlets are unavailable.' }; "
            "Start-MpScan -ScanType QuickScan; "
            "Write-Output 'Quick scan command completed. Check Windows Security for findings.'"
        )
    elif scan_kind == "project":
        paths = [folder for folder in (APPS_FOLDER, DOWNLOADS_FOLDER) if os.path.isdir(folder)]
        if not paths:
            raise RuntimeError("The project apps and downloads folders are not available.")
        commands = " ".join(
            f"Start-MpScan -ScanType CustomScan -ScanPath {_powershell_quote(path)};"
            for path in paths)
        script = (
            "$ErrorActionPreference = 'Stop'; "
            "if (-not (Get-Command Start-MpScan -ErrorAction SilentlyContinue)) "
            "{ throw 'Microsoft Defender scan cmdlets are unavailable.' }; "
            f"{commands} "
            "Write-Output 'Custom scan commands completed. Check Windows Security for findings.'"
        )
    else:
        raise ValueError("Unsupported Defender scan type.")
    timeout = 60 * 60 if scan_kind == "quick" else 30 * 60
    return _run_defender_powershell(script, timeout=timeout)


def security_diagnostics():
    lines = [f"Python: {sys.version.split()[0]} — {'OK' if sys.version_info >= (3, 9) else 'update recommended'}",
             f"Platform: {platform.platform()}"]
    try:
        account_data = load_users()
        account_rows = [row for row in account_data.values() if isinstance(row, dict)]
        hashed = sum(bool(row.get("password_hash") and row.get("password_salt")) for row in account_rows)
        lines.append(f"Account database: OK · {len(account_rows)} account(s), {hashed} salted password hash(es)")
    except (OSError, ValueError, TypeError) as exc:
        lines.append(f"Account database: ERROR · {exc}")
    for label, folder in (("App data folder", APP_DATA_DIRECTORY), ("Apps folder", APPS_FOLDER),
                          ("Downloads folder", DOWNLOADS_FOLDER)):
        try:
            real_folder = os.path.realpath(folder)
            if not os.path.isdir(real_folder):
                raise OSError("folder is missing")
            if os.path.commonpath((APP_DATA_DIRECTORY, real_folder)) != APP_DATA_DIRECTORY:
                raise OSError("folder resolves outside app data")
            with tempfile.NamedTemporaryFile(prefix=".tkos-check-", dir=real_folder, delete=True):
                pass
            lines.append(f"{label}: OK · exists and writable")
        except (OSError, ValueError) as exc:
            lines.append(f"{label}: ERROR · {exc}")
    try:
        status = _defender_status()
        lines.extend(("Microsoft Defender:",
                      f"  Antivirus enabled: {status.get('AntivirusEnabled', 'Unknown')}",
                      f"  Real-time protection: {status.get('RealTimeProtectionEnabled', 'Unknown')}",
                      f"  Security service: {status.get('AMServiceEnabled', 'Unknown')}",
                      f"  Signatures last updated: {status.get('AntivirusSignatureLastUpdated') or 'Unknown'}"))
    except (OSError, subprocess.SubprocessError, RuntimeError, json.JSONDecodeError) as exc:
        lines.append(f"Microsoft Defender: unavailable · {exc}")
    lines.append("\nDiagnostics are informational. They do not certify the computer as malware-free.")
    return "\n".join(lines)


def change_current_password():
    username = desktop_user
    if not username:
        messagebox.showinfo("Change password", "Sign in to an app account first.", parent=root)
        return
    old_password = simpledialog.askstring("Change password", "Current password:", show="*", parent=root)
    if old_password is None:
        return
    new_password = simpledialog.askstring("Change password", "New password (12–128 characters):",
                                          show="*", parent=root)
    if new_password is None:
        return
    confirm = simpledialog.askstring("Change password", "Confirm new password:", show="*", parent=root)
    if confirm is None:
        return
    if len(new_password) < 12 or len(new_password) > 128:
        messagebox.showwarning("Change password", "Use a password with 12–128 characters.", parent=root)
        return
    if not hmac.compare_digest(new_password.encode("utf-8"), confirm.encode("utf-8")):
        messagebox.showwarning("Change password", "The new passwords do not match.", parent=root)
        return
    users = load_users()
    user_key = next((name for name in users if isinstance(name, str)
                     and name.casefold() == username.casefold()), None)
    record = users.get(user_key) if user_key else None
    if not isinstance(record, dict):
        messagebox.showerror("Change password", "The signed-in account could not be found.", parent=root)
        return
    valid = False
    if record.get("password_hash") and record.get("password_salt"):
        try:
            _, digest = hash_password(old_password, record["password_salt"])
            valid = hmac.compare_digest(digest, str(record["password_hash"]))
        except (TypeError, ValueError):
            valid = False
    elif "password" in record:
        valid = hmac.compare_digest(str(record.get("password", "")).encode("utf-8"),
                                    old_password.encode("utf-8"))
    if not valid:
        messagebox.showerror("Change password", "Current password is incorrect.", parent=root)
        return
    salt, digest = hash_password(new_password)
    record["password_salt"], record["password_hash"] = salt, digest
    record.pop("password", None)
    try:
        save_users(users)
    except OSError as exc:
        messagebox.showerror("Change password", f"Could not save the new password: {exc}", parent=root)
        return
    messagebox.showinfo("Change password", "Password updated.", parent=root)


def add_local_user():
    """Add another app account only after re-checking the unlocked user's password."""
    username = desktop_user
    if not username:
        messagebox.showinfo("Add user", "Sign in to an app account first.", parent=root)
        return
    current_password = simpledialog.askstring(
        "Add user", f"Confirm the password for {username}:", show="*", parent=root)
    if current_password is None:
        return
    new_username = simpledialog.askstring("Add user", "New username:", parent=root)
    if new_username is None:
        return
    new_username = new_username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", new_username):
        messagebox.showwarning("Add user", "Use a 3–32 character username with letters, numbers, dots, dashes, or underscores.", parent=root)
        return
    new_password = simpledialog.askstring("Add user", "New password (12–128 characters):",
                                          show="*", parent=root)
    if new_password is None:
        return
    if len(new_password) < 12 or len(new_password) > 128:
        messagebox.showwarning("Add user", "Use a password with 12–128 characters.", parent=root)
        return
    confirmation = simpledialog.askstring("Add user", "Confirm the new password:", show="*", parent=root)
    if confirmation is None:
        return
    if not hmac.compare_digest(new_password.encode("utf-8"), confirmation.encode("utf-8")):
        messagebox.showwarning("Add user", "The new passwords do not match.", parent=root)
        return
    try:
        users = load_users()
        account_key = next((name for name in users if isinstance(name, str)
                            and name.casefold() == username.casefold()), None)
        account = users.get(account_key) if account_key else None
        valid = False
        if isinstance(account, dict) and account.get("password_hash") and account.get("password_salt"):
            try:
                _, digest = hash_password(current_password, account["password_salt"])
                valid = hmac.compare_digest(digest, str(account["password_hash"]))
            except (TypeError, ValueError):
                valid = False
        elif isinstance(account, dict) and "password" in account:
            valid = hmac.compare_digest(str(account.get("password", "")).encode("utf-8"),
                                        current_password.encode("utf-8"))
        if not valid:
            messagebox.showerror("Add user", "Current account password is incorrect.", parent=root)
            return
        if any(isinstance(name, str) and name.casefold() == new_username.casefold()
               for name in users):
            messagebox.showwarning("Add user", "That username already exists.", parent=root)
            return
        salt, digest = hash_password(new_password)
        users[new_username] = {"password_salt": salt, "password_hash": digest,
                               "balance": 1000, "cards": [], "orders": [], "wishlist": []}
        save_users(users)
    except (OSError, ValueError, TypeError) as exc:
        messagebox.showerror("Add user", f"Could not create the account: {exc}", parent=root)
        return
    messagebox.showinfo("Add user", f"Account {new_username} was created. Lock the desktop to sign in as that user.", parent=root)

def open_task_manager():
    """Show a Windows-style task manager using synthetic project-only activity."""
    manager = tk.Toplevel(root)
    manager.title("Task Manager — Project Simulation")
    manager.geometry("1120x740")
    manager.minsize(930, 620)
    manager.configure(bg="#f5f7fb")

    accent = "#0078d4"
    ink = "#1b1b1b"
    muted = "#606a75"
    line = "#e3e8ef"
    surface = "#ffffff"
    style = ttk.Style(manager)
    style.configure("Sim.Treeview", background=surface, foreground=ink,
                    fieldbackground=surface, rowheight=31, font=("Segoe UI", 9))
    style.configure("Sim.Treeview.Heading", background="#f3f6fa", foreground=ink,
                    font=("Segoe UI", 9, "bold"), padding=(8, 8))
    style.map("Sim.Treeview", background=[("selected", "#dceeff")],
              foreground=[("selected", ink)])

    tasks = [
        {"id": "APP-001", "name": "TkinterOS Desktop", "status": "Running",
         "base_cpu": 4.2, "base_memory": 620, "base_disk": 0.20, "base_network": 1.0,
         "base_gpu": 0.0, "base_vram": 0},
        {"id": "APP-002", "name": "Local AI Assistant", "status": "Running",
         "base_cpu": 8.0, "base_memory": 980, "base_disk": 1.10, "base_network": 5.0,
         "base_gpu": 26.0, "base_vram": 2600},
        {"id": "APP-003", "name": "Project AI Connector", "status": "Running",
         "base_cpu": 3.4, "base_memory": 470, "base_disk": 0.50, "base_network": 2.0,
         "base_gpu": 17.0, "base_vram": 1700},
        {"id": "APP-004", "name": "Browser App", "status": "Suspended",
         "base_cpu": 1.7, "base_memory": 560, "base_disk": 0.25, "base_network": 18.0,
         "base_gpu": 4.0, "base_vram": 240},
        {"id": "APP-005", "name": "Notepad", "status": "Suspended",
         "base_cpu": 0.3, "base_memory": 130, "base_disk": 0.05, "base_network": 0.0,
         "base_gpu": 0.0, "base_vram": 0},
        {"id": "APP-006", "name": "Paint Canvas", "status": "Suspended",
         "base_cpu": 0.8, "base_memory": 280, "base_disk": 0.08, "base_network": 0.0,
         "base_gpu": 0.0, "base_vram": 0},
        {"id": "APP-007", "name": "Calculator", "status": "Running",
         "base_cpu": 0.2, "base_memory": 85, "base_disk": 0.01, "base_network": 0.0,
         "base_gpu": 0.0, "base_vram": 0},
    ]
    simulated_capacity = {"cpu_cores": 8, "memory_mb": 16384, "gpu_vram_mb": 8192}
    resource_specs = {
        "CPU": {"color": "#0078d4", "caption": "Virtual CPU · 8 simulated cores"},
        "Memory": {"color": "#107c10", "caption": "Virtual memory · 16 GB simulated"},
        "Disk": {"color": "#8764b8", "caption": "Project disk activity · simulated"},
        "Network": {"color": "#ca5010", "caption": "Project network activity · simulated"},
        "GPU": {"color": "#d83b01", "caption": "GPU activity · synthetic sample data"},
    }
    resource_values = {name: 0.0 for name in resource_specs}
    history = {name: [] for name in resource_specs}
    extra_details = {name: "" for name in resource_specs}
    selected_resource = {"name": "CPU"}
    selected_task = {"id": None}
    sort_state = {"column": "name", "reverse": False}
    timer = {"id": None}
    query_var = tk.StringVar()

    header = tk.Frame(manager, bg=surface, highlightbackground=line, highlightthickness=1)
    header.pack(fill="x", padx=12, pady=(12, 0))
    title_block = tk.Frame(header, bg=surface)
    title_block.pack(side="left", padx=18, pady=12)
    tk.Label(title_block, text="Task Manager", font=("Segoe UI", 19, "bold"),
             bg=surface, fg=ink).pack(anchor="w")
    tk.Label(title_block, text="Project simulation", font=("Segoe UI", 9),
             bg=surface, fg=muted).pack(anchor="w", pady=(2, 0))
    simulation_badge = tk.Label(header, text="SIMULATION · NO WINDOWS PROCESS DATA",
                                font=("Segoe UI", 8, "bold"), bg="#e7f3ff",
                                fg=accent, padx=10, pady=7)
    simulation_badge.pack(side="right", padx=18)

    body = tk.Frame(manager, bg="#f5f7fb")
    body.pack(fill="both", expand=True, padx=12, pady=(0, 12))
    rail = tk.Frame(body, bg="#f5f7fb", width=184)
    rail.pack(side="left", fill="y", padx=(0, 10), pady=10)
    rail.pack_propagate(False)
    tk.Label(rail, text="PROJECT", font=("Segoe UI", 8, "bold"),
             bg="#f5f7fb", fg=muted).pack(anchor="w", padx=12, pady=(12, 8))
    content = tk.Frame(body, bg=surface, highlightbackground=line, highlightthickness=1)
    content.pack(side="left", fill="both", expand=True, pady=10)
    processes_page = tk.Frame(content, bg=surface)
    performance_page = tk.Frame(content, bg=surface)
    processes_page.place(relwidth=1, relheight=1)
    performance_page.place(relwidth=1, relheight=1)
    page_buttons = {}

    def show_page(name):
        if name == "Processes":
            processes_page.tkraise()
        else:
            performance_page.tkraise()
        for page_name, button in page_buttons.items():
            active = page_name == name
            button.configure(bg="#e5f2fc" if active else "#f5f7fb",
                             fg=accent if active else ink,
                             font=("Segoe UI", 10, "bold" if active else "normal"))

    for page_name in ("Processes", "Performance"):
        button = tk.Button(
            rail, text=page_name, anchor="w", padx=12, pady=10,
            font=("Segoe UI", 10), bg="#f5f7fb", fg=ink,
            activebackground="#e5f2fc", activeforeground=accent,
            relief="flat", bd=0, cursor="hand2",
            command=lambda page=page_name: show_page(page))
        button.pack(fill="x", padx=4, pady=2)
        page_buttons[page_name] = button
    tk.Label(rail, text="All values are generated for this project.\n"
                       "No Windows processes, disk, network, or GPU are queried.",
             justify="left", wraplength=150, font=("Segoe UI", 8),
             bg="#f5f7fb", fg=muted).pack(side="bottom", anchor="w", padx=10, pady=12)

    process_header = tk.Frame(processes_page, bg=surface)
    process_header.pack(fill="x", padx=20, pady=(18, 12))
    tk.Label(process_header, text="Processes", font=("Segoe UI", 17, "bold"),
             bg=surface, fg=ink).pack(anchor="w")
    tk.Label(process_header, text="Simulated tasks belonging to this Tkinter project",
             bg=surface, fg=muted).pack(anchor="w", pady=(3, 0))

    process_toolbar = tk.Frame(processes_page, bg=surface)
    process_toolbar.pack(fill="x", padx=20, pady=(0, 10))
    search_entry = ttk.Entry(process_toolbar, textvariable=query_var, width=34)
    search_entry.pack(side="left", fill="x", expand=True, ipady=4)
    task_count_var = tk.StringVar(value="")
    tk.Label(process_toolbar, textvariable=task_count_var, bg=surface,
             fg=muted).pack(side="right", padx=(12, 0))

    table_frame = tk.Frame(processes_page, bg=surface)
    table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 18))
    columns = ("name", "status", "cpu", "memory", "disk", "network", "task_id")
    process_table = ttk.Treeview(table_frame, columns=columns, show="headings",
                                 style="Sim.Treeview", selectmode="browse")
    headings = {"name": "Name", "status": "Status", "cpu": "CPU",
                "memory": "Memory", "disk": "Disk", "network": "Network",
                "task_id": "Project task ID"}
    widths = {"name": 250, "status": 100, "cpu": 80, "memory": 100,
              "disk": 95, "network": 105, "task_id": 125}

    def sort_processes(column):
        if sort_state["column"] == column:
            sort_state["reverse"] = not sort_state["reverse"]
        else:
            sort_state["column"], sort_state["reverse"] = column, False
        render_processes()

    for column in columns:
        process_table.heading(column, text=headings[column],
                              command=lambda key=column: sort_processes(key))
        process_table.column(column, width=widths[column], stretch=column == "name",
                             anchor="w" if column in ("name", "status") else "e")
    process_table.tag_configure("running", foreground=ink)
    process_table.tag_configure("suspended", foreground="#66717d")
    process_table.tag_configure("ended", foreground="#9aa3ad")
    process_table.tag_configure("high", background="#fff1ed")
    process_table.tag_configure("selected", background="#e5f2fc")
    table_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=process_table.yview)
    process_table.configure(yscrollcommand=table_scroll.set)
    process_table.pack(side="left", fill="both", expand=True)
    table_scroll.pack(side="right", fill="y")

    performance_header = tk.Frame(performance_page, bg=surface)
    performance_header.pack(fill="x", padx=20, pady=(18, 12))
    tk.Label(performance_header, text="Performance", font=("Segoe UI", 17, "bold"),
             bg=surface, fg=ink).pack(anchor="w")
    tk.Label(performance_header, text="Live 2D charts from simulated project activity",
             bg=surface, fg=muted).pack(anchor="w", pady=(3, 0))
    performance_body = tk.Frame(performance_page, bg=surface)
    performance_body.pack(fill="both", expand=True, padx=20, pady=(0, 16))
    resource_rail = tk.Frame(performance_body, bg="#f6f8fb", width=175,
                             highlightbackground=line, highlightthickness=1)
    resource_rail.pack(side="left", fill="y", padx=(0, 16))
    resource_rail.pack_propagate(False)
    tk.Label(resource_rail, text="RESOURCES", font=("Segoe UI", 8, "bold"),
             bg="#f6f8fb", fg=muted).pack(anchor="w", padx=12, pady=(12, 6))
    resource_buttons = {}

    chart_area = tk.Frame(performance_body, bg=surface)
    chart_area.pack(side="left", fill="both", expand=True)
    chart_heading = tk.Frame(chart_area, bg=surface)
    chart_heading.pack(fill="x", pady=(0, 8))
    resource_title_var = tk.StringVar(value="CPU")
    resource_caption_var = tk.StringVar(value="Virtual CPU · 8 simulated cores")
    resource_value_var = tk.StringVar(value="0%")
    tk.Label(chart_heading, textvariable=resource_title_var,
             font=("Segoe UI", 15, "bold"), bg=surface, fg=ink).pack(anchor="w")
    tk.Label(chart_heading, textvariable=resource_caption_var,
             font=("Segoe UI", 9), bg=surface, fg=muted).pack(anchor="w", pady=(2, 0))
    tk.Label(chart_heading, textvariable=resource_value_var,
             font=("Segoe UI", 28, "bold"), bg=surface, fg=accent).pack(anchor="w", pady=(8, 2))
    graph = tk.Canvas(chart_area, bg="#fbfdff", highlightthickness=1,
                      highlightbackground=line, height=350)
    graph.pack(fill="both", expand=True)
    graph_info_var = tk.StringVar(value="Generated sample values · updates every second")
    tk.Label(chart_area, textvariable=graph_info_var, bg=surface,
             fg=muted, anchor="w").pack(fill="x", pady=(8, 0))

    def all_tasks():
        return {task["id"]: task for task in tasks}

    def simulate_tick():
        for task in tasks:
            status = task["status"]
            if status == "Running":
                cpu_base = task["base_cpu"]
                task["cpu"] = max(0.0, cpu_base + random.uniform(-cpu_base * 0.55 - 0.25,
                                                                  cpu_base * 0.65 + 0.5))
                task["memory"] = max(0.0, task["base_memory"] * random.uniform(0.96, 1.045))
                task["disk"] = max(0.0, task["base_disk"] * random.uniform(0.15, 1.8))
                task["network"] = max(0.0, task["base_network"] * random.uniform(0.2, 1.6))
                task["gpu"] = max(0.0, task["base_gpu"] + random.uniform(-4.0, 5.0)) if task["base_gpu"] else 0.0
                task["vram"] = task["base_vram"]
            elif status == "Suspended":
                task["cpu"] = task["disk"] = task["network"] = task["gpu"] = task["vram"] = 0.0
                task["memory"] = task["base_memory"] * 0.34
            else:
                task["cpu"] = task["memory"] = task["disk"] = task["network"] = task["gpu"] = task["vram"] = 0.0

        running = [task for task in tasks if task["status"] == "Running"]
        cpu_cap = boot_settings.get("cpu_limit_percent", 80)
        gpu_cap = boot_settings.get("gpu_limit_percent", 80)
        cpu_value = min(float(cpu_cap),
                        sum(task["cpu"] for task in running) + random.uniform(0.5, 3.2))
        memory_used = min(simulated_capacity["memory_mb"],
                          1250 + sum(task["memory"] for task in tasks))
        memory_value = memory_used / simulated_capacity["memory_mb"] * 100
        disk_rate = sum(task["disk"] for task in running) + random.uniform(0.05, 0.7)
        disk_value = min(100.0, 5.0 + disk_rate * 12.0)
        down_rate = sum(task["network"] for task in running) * random.uniform(0.62, 1.18)
        up_rate = sum(task["network"] for task in running) * random.uniform(0.12, 0.38)
        hardware = simulated_device_manager.load_components()
        cpus = hardware["Processors"]
        gpus = simulated_device_manager.graphics_names()
        adapters = hardware["Network adapters"]
        if not adapters:
            down_rate = up_rate = 0.0
        network_value = min(100.0, (down_rate + up_rate) / 2.2)
        for key, names, missing in (("CPU", cpus, "No processor installed"),
                                    ("GPU", gpus, "No GPU installed"),
                                    ("Network", adapters, "No network adapter installed")):
            resource_specs[key]["caption"] = "\n".join(names) or missing
        gpu_value = min(float(gpu_cap),
                        sum(task["gpu"] for task in running) + random.uniform(0.0, 4.0))
        gpu_memory = min(simulated_capacity["gpu_vram_mb"],
                         sum(task["vram"] for task in running))
        if not gpus:
            gpu_value = gpu_memory = 0
        resource_values.update({"CPU": cpu_value, "Memory": memory_value,
                                "Disk": disk_value, "Network": network_value, "GPU": gpu_value})
        cpu_mode = boot_settings.get("cpu_mode", "Balanced")
        cpu_limit = cpu_cap
        cpu_boost = "on" if boot_settings.get("cpu_boost_enabled", True) else "off"
        gpu_mode = boot_settings.get("gpu_mode", "Balanced")
        gpu_limit = gpu_cap
        gpu_boost = "on" if boot_settings.get("gpu_boost_enabled", True) else "off"
        extra_details.update({
            "CPU": f"{cpu_value:.1f}% · {simulated_capacity['cpu_cores']} simulated cores · "
                   f"{cpu_mode} profile ({cpu_limit}% cap, boost {cpu_boost})",
            "Memory": f"{memory_used / 1024:.1f} GB used of 16.0 GB simulated",
            "Disk": f"{disk_rate:.2f} MB/s project disk activity",
            "Network": f"↓ {down_rate:.0f} KB/s · ↑ {up_rate:.0f} KB/s simulated",
            "GPU": f"{gpu_memory / 1024:.1f} / 8.0 GB simulated VRAM · "
                  f"{gpu_mode} profile ({gpu_limit}% cap, boost {gpu_boost}) · synthetic data",
        })
        for name in resource_specs:
            history[name].append(resource_values[name])
            del history[name][:-60]

    def render_processes():
        query = query_var.get().strip().casefold()
        rows = []
        for task in tasks:
            if query and query not in task["name"].casefold() and query not in task["id"].casefold():
                continue
            rows.append(task)
        key_name = sort_state["column"]
        if key_name in ("cpu", "memory", "disk", "network"):
            rows.sort(key=lambda task: task.get(key_name, 0.0), reverse=sort_state["reverse"])
        elif key_name == "task_id":
            rows.sort(key=lambda task: task["id"], reverse=sort_state["reverse"])
        else:
            rows.sort(key=lambda task: task["name"].casefold(), reverse=sort_state["reverse"])
        process_table.delete(*process_table.get_children())
        for task in rows:
            tags = [task["status"].casefold()]
            if task["status"] == "Running" and task.get("cpu", 0.0) >= 25:
                tags.append("high")
            process_table.insert("", tk.END, iid=task["id"], values=(
                task["name"], task["status"], f"{task.get('cpu', 0.0):.1f}%",
                f"{task.get('memory', 0.0):.0f} MB",
                f"{task.get('disk', 0.0):.2f} MB/s",
                f"{task.get('network', 0.0):.0f} KB/s", task["id"]), tags=tuple(tags))
        task_count_var.set(f"{len(rows)} project tasks · simulation only")
        if selected_task["id"] in all_tasks() and process_table.exists(selected_task["id"]):
            process_table.selection_set(selected_task["id"])

    def selected_task_changed(event=None):
        selection = process_table.selection()
        selected_task["id"] = selection[0] if selection else None
        task = all_tasks().get(selected_task["id"])
        if task:
            end_button.configure(state="normal" if task["status"] != "Ended" else "disabled")
            start_button.configure(state="normal" if task["status"] != "Running" else "disabled")
        else:
            end_button.configure(state="disabled")
            start_button.configure(state="disabled")

    def end_simulated_task():
        task = all_tasks().get(selected_task["id"])
        if not task or task["status"] == "Ended":
            return
        if not messagebox.askyesno(
                "End simulated task",
                f"End {task['name']} in this project simulation?\n\n"
                "This changes the simulated list only. It will not close a Windows app.",
                parent=manager):
            return
        task["status"] = "Ended"
        render_processes()
        selected_task_changed()

    def start_simulated_task():
        task = all_tasks().get(selected_task["id"])
        if not task or task["status"] == "Running":
            return
        task["status"] = "Running"
        render_processes()
        selected_task_changed()

    def add_simulated_task():
        name = simpledialog.askstring("Add simulated task", "Project task name:", parent=manager)
        if not name or not name.strip():
            return
        number = max([int(task["id"].split("-")[-1]) for task in tasks] + [0]) + 1
        tasks.append({"id": f"APP-{number:03d}", "name": name.strip(), "status": "Running",
                      "base_cpu": random.uniform(0.5, 5.0), "base_memory": random.randint(90, 500),
                      "base_disk": random.uniform(0.02, 0.25), "base_network": random.uniform(0, 2),
                      "base_gpu": 0.0, "base_vram": 0,
                      "cpu": 0.0, "memory": 0.0, "disk": 0.0, "network": 0.0,
                      "gpu": 0.0, "vram": 0})
        render_processes()
        selected_task["id"] = f"APP-{number:03d}"
        process_table.selection_set(selected_task["id"])
        selected_task_changed()

    def update_resource_display():
        name = selected_resource["name"]
        spec = resource_specs[name]
        resource_title_var.set(name)
        resource_caption_var.set(spec["caption"])
        resource_value_var.set(f"{resource_values[name]:.0f}%")
        graph_info_var.set(extra_details[name] + " · synthetic samples only")
        for resource_name, button in resource_buttons.items():
            active = resource_name == name
            button.configure(bg="#e5f2fc" if active else "#f6f8fb",
                             fg=accent if active else ink,
                             font=("Segoe UI", 9, "bold" if active else "normal"))

    def select_resource(name):
        selected_resource["name"] = name
        update_resource_display()
        draw_graph()

    def draw_graph(event=None):
        graph.delete("all")
        width = max(graph.winfo_width(), 300)
        height = max(graph.winfo_height(), 180)
        left, top, right, bottom = 54, 22, width - 18, height - 36
        plot_width, plot_height = right - left, bottom - top
        if plot_width <= 0 or plot_height <= 0:
            return
        for percent in (0, 25, 50, 75, 100):
            y = bottom - percent / 100 * plot_height
            graph.create_line(left, y, right, y, fill="#e5eaf0", width=1)
            graph.create_text(left - 9, y, text=f"{percent}%", anchor="e",
                              fill="#687381", font=("Segoe UI", 8))
        for fraction, label in zip((0, .25, .5, .75, 1),
                                   ("60s ago", "45s", "30s", "15s", "Now")):
            x = left + fraction * plot_width
            graph.create_line(x, top, x, bottom, fill="#f0f3f7", width=1)
            graph.create_text(x, bottom + 17, text=label, anchor="center",
                              fill="#687381", font=("Segoe UI", 8))
        name = selected_resource["name"]
        samples = history[name]
        color = resource_specs[name]["color"]
        if not samples:
            return
        step = plot_width / 59
        points = []
        for index, value in enumerate(samples):
            x = right - (len(samples) - 1 - index) * step
            y = bottom - max(0.0, min(float(value), 100.0)) / 100 * plot_height
            points.extend((x, y))
        if len(samples) > 1:
            area = [points[0], bottom] + points + [points[-2], bottom]
            graph.create_polygon(*area, fill="#e7f3ff", outline="")
            graph.create_line(*points, fill=color, width=2.5, smooth=True)
        else:
            graph.create_oval(points[0] - 3, points[1] - 3,
                              points[0] + 3, points[1] + 3, fill=color, outline=color)

    for name, spec in resource_specs.items():
        button = tk.Button(
            resource_rail, text=f"{name}    0%", anchor="w", padx=11, pady=10,
            font=("Segoe UI", 9), bg="#f6f8fb", fg=ink,
            activebackground="#e5f2fc", activeforeground=accent,
            relief="flat", bd=0, cursor="hand2",
            command=lambda resource=name: select_resource(resource))
        button.pack(fill="x", padx=5, pady=2)
        resource_buttons[name] = button

    action_bar = tk.Frame(header, bg=surface)
    action_bar.pack(side="right", padx=(0, 12))
    new_button = ttk.Button(action_bar, text="Add simulated task", command=add_simulated_task)
    new_button.pack(side="left", padx=(0, 6))
    start_button = ttk.Button(action_bar, text="Start task", command=start_simulated_task,
                              state="disabled")
    start_button.pack(side="left", padx=(0, 6))
    end_button = ttk.Button(action_bar, text="End task", command=end_simulated_task,
                            style="Accent.TButton", state="disabled")
    end_button.pack(side="left")

    process_table.bind("<<TreeviewSelect>>", selected_task_changed)
    query_var.trace_add("write", lambda *_: render_processes())
    graph.bind("<Configure>", draw_graph)

    def update_simulation():
        if not manager.winfo_exists():
            return
        simulate_tick()
        render_processes()
        for name, button in resource_buttons.items():
            button.configure(text=f"{name}    {resource_values[name]:.0f}%")
        update_resource_display()
        draw_graph()
        status_text.set(f"Simulation running · updated {datetime.datetime.now().strftime('%I:%M:%S %p')}")
        timer["id"] = manager.after(1000, update_simulation)

    def refresh_simulation(event=None):
        if timer["id"] is not None:
            try:
                manager.after_cancel(timer["id"])
            except tk.TclError:
                pass
            timer["id"] = None
        update_simulation()
        return "break" if event else None

    status_text = tk.StringVar(value="Simulation ready")
    tk.Label(manager, textvariable=status_text, bg="#f5f7fb", fg=muted,
             anchor="w", font=("Segoe UI", 8)).pack(fill="x", padx=20, pady=(0, 9))

    def close_manager():
        if timer["id"] is not None:
            try:
                manager.after_cancel(timer["id"])
            except tk.TclError:
                pass
        manager.destroy()

    manager.protocol("WM_DELETE_WINDOW", close_manager)
    manager.bind("<F5>", refresh_simulation)
    manager.bind("<Control-Delete>", lambda event: end_simulated_task())
    show_page("Processes")
    simulate_tick()
    render_processes()
    update_resource_display()
    manager.after(150, draw_graph)
    timer["id"] = manager.after(1000, update_simulation)
def shutdown(event=None):
    # Create a fullscreen black window
    shut_win = tk.Toplevel(root)
    shut_win.attributes("-fullscreen", True)   # full screen
    shut_win.configure(bg="black")

    tk.Label(shut_win, text="Shutting down...", fg="white", bg="black",
             font=("Consolas", 40)).pack(expand=True)

    shut_win.after(2000, root.quit)
#Paint App
def open_paint():
    """Windows Paint-inspired raster editor, integrated with Tkinter OS."""
    from PIL import ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance
    import colorsys, math, random

    win = tk.Toplevel(root)
    win.title("Untitled - Paint")
    win.geometry("1150x760")
    win.minsize(780, 530)
    win.configure(bg="#f1f4f9")
    bg, white, blue = "#f1f4f9", "#ffffff", "#0078d4"
    state = {"tool": "Pencil", "color": "#111827", "secondary": "#ffffff",
             "size": 4, "fill": False, "zoom": 1.0, "path": None,
             "dirty": False, "start": None, "last": None, "before": None,
             "image": Image.new("RGB", (1100, 680), "white"),
             "undo": [], "redo": [], "preview": None}
    tools = ["Pencil", "Brush", "Eraser", "Fill", "Picker", "Text", "Line",
             "Rectangle", "Ellipse", "Rounded rectangle", "Triangle", "Select", "Diamond", "Pentagon", "Hexagon", "Star", "Arrow", "Heart", "Spray", "Marker", "Calligraphy", "Airbrush"]
    palette = ["#000000", "#7f7f7f", "#880015", "#ed1c24", "#ff7f27",
               "#fff200", "#22b14c", "#00a2e8", "#3f48cc", "#a349a4",
               "#ffffff", "#c3c3c3", "#b97a57", "#ffaec9", "#ffc90e",
               "#efe4b0", "#b5e61d", "#99d9ea", "#7092be", "#c8bfe7"]

    menu = tk.Menu(win)
    file_menu = tk.Menu(menu, tearoff=0)
    edit_menu = tk.Menu(menu, tearoff=0)
    menu.add_cascade(label="File", menu=file_menu)
    menu.add_cascade(label="Edit", menu=edit_menu)
    image_menu = tk.Menu(menu, tearoff=0)
    menu.add_cascade(label="Image", menu=image_menu)
    win.config(menu=menu)

    ribbon = tk.Frame(win, bg=white, padx=12, pady=10)
    ribbon.pack(fill="x")
    tk.Label(ribbon, text="Paint", bg=white, fg="#1b2a41",
             font=("Segoe UI", 19, "bold")).pack(side="left", padx=(2, 18))
    tool_frame = tk.LabelFrame(ribbon, text="Tools and shapes", bg=white,
                               fg="#526173", font=("Segoe UI", 9))
    tool_frame.pack(side="left", fill="y", padx=5)
    tool_buttons = {}
    def choose_tool(name):
        state["tool"] = name
        for key, button in tool_buttons.items():
            button.config(bg="#dbeafe" if key == name else white,
                          fg="#0758a5" if key == name else "#202b3a")
        status_var.set(f"{name} selected")
    for index, name in enumerate(tools):
        button = tk.Button(tool_frame, text=name, width=13, relief="flat",
                           bg=white, cursor="hand2", font=("Segoe UI", 9),
                           command=lambda n=name: choose_tool(n))
        button.grid(row=index // 4, column=index % 4, padx=2, pady=2, sticky="ew")
        tool_buttons[name] = button

    options = tk.LabelFrame(ribbon, text="Options", bg=white, fg="#526173")
    options.pack(side="left", padx=8, fill="y")
    tk.Label(options, text="Size", bg=white).pack(anchor="w", padx=8)
    size_var = tk.IntVar(value=4)
    tk.Scale(options, from_=1, to=40, variable=size_var, orient="horizontal",
             showvalue=True, bg=white, highlightthickness=0, length=120,
             command=lambda value: state.update(size=int(float(value)))).pack(padx=6)
    fill_var = tk.BooleanVar(value=False)
    tk.Checkbutton(options, text="Filled shapes", variable=fill_var, bg=white,
                   command=lambda: state.update(fill=fill_var.get())).pack(anchor="w", padx=8)

    colors = tk.LabelFrame(ribbon, text="Colors", bg=white, fg="#526173")
    colors.pack(side="left", padx=6, fill="y")
    current_color = tk.Label(colors, text="Color 1", bg=state["color"], fg="white",
                             width=9, height=2, relief="solid", bd=1)
    current_color.grid(row=0, column=0, rowspan=2, padx=7)
    def set_color(value):
        state["color"] = value
        current_color.configure(bg=value, fg="black" if value.lower() in ("#ffffff", "#fff200") else "white")
    for index, color in enumerate(palette):
        tk.Button(colors, bg=color, width=2, height=1, bd=1, relief="solid",
                  command=lambda c=color: set_color(c)).grid(
                      row=index // 10, column=1 + index % 10, padx=1, pady=1)
    def color_wheel():
        dialog = tk.Toplevel(win)
        dialog.title("Color wheel")
        dialog.geometry("330x390")
        dialog.resizable(False, False)
        dialog.transient(win)
        wheel = Image.new("RGB", (260, 260), "#eeeeee")
        pixels = wheel.load()
        for yy in range(260):
            for xx in range(260):
                dx, dy = xx - 130, yy - 130
                radius = math.hypot(dx, dy) / 126
                if radius <= 1:
                    hue = (math.atan2(dy, dx) / (2 * math.pi)) % 1
                    rgb = colorsys.hsv_to_rgb(hue, radius, 1)
                    pixels[xx, yy] = tuple(round(v * 255) for v in rgb)
        photo = ImageTk.PhotoImage(wheel)
        canvas = tk.Canvas(dialog, width=260, height=260, highlightthickness=0)
        canvas.pack(pady=8)
        canvas.create_image(0, 0, image=photo, anchor="nw")
        canvas.photo = photo
        brightness = tk.DoubleVar(value=100)
        preview = tk.Label(dialog, text="Selected color", bg=state["color"], width=22, height=2)
        preview.pack()
        def pick(event=None):
            xx, yy = event.x - 130, event.y - 130
            radius = math.hypot(xx, yy) / 126
            if radius > 1:
                return
            hue = (math.atan2(yy, xx) / (2 * math.pi)) % 1
            rgb = colorsys.hsv_to_rgb(hue, min(1, radius), brightness.get() / 100)
            color = "#%02x%02x%02x" % tuple(round(v * 255) for v in rgb)
            set_color(color)
            preview.config(bg=color)
        canvas.bind("<Button-1>", pick)
        canvas.bind("<B1-Motion>", pick)
        tk.Scale(dialog, label="Brightness", from_=0, to=100, orient="horizontal",
                 variable=brightness, length=250).pack()
        tk.Button(dialog, text="Done", command=dialog.destroy).pack(pady=3)

    def custom_color():
        selected = colorchooser.askcolor(color=state["color"], parent=win)[1]
        if selected:
            set_color(selected)
    tk.Button(colors, text="Edit colors", command=custom_color,
              bg=white, relief="groove").grid(row=2, column=1, columnspan=5, pady=3)

    tk.Button(colors, text="Color wheel", command=color_wheel,
              bg="#dbeafe", relief="flat").grid(row=2, column=6, columnspan=5, pady=3)

    actions = tk.Frame(win, bg="#e6ebf2", padx=12, pady=6)
    actions.pack(fill="x")
    workspace = tk.Frame(win, bg="#cbd3df")
    workspace.pack(fill="both", expand=True)
    board = tk.Canvas(workspace, bg="#dce2eb", highlightthickness=0)
    hbar = ttk.Scrollbar(workspace, orient="horizontal", command=board.xview)
    vbar = ttk.Scrollbar(workspace, orient="vertical", command=board.yview)
    board.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
    hbar.pack(side="bottom", fill="x")
    vbar.pack(side="right", fill="y")
    board.pack(side="left", fill="both", expand=True)
    image_id = board.create_image(12, 12, anchor="nw")
    footer = tk.Frame(win, bg=white, padx=12, pady=5)
    footer.pack(side="bottom", fill="x")
    status_var = tk.StringVar(value="Ready")
    tk.Label(footer, textvariable=status_var, bg=white, fg="#44556a").pack(side="left")
    size_label = tk.Label(footer, bg=white, fg="#44556a")
    size_label.pack(side="right", padx=12)

    def update_title():
        name = os.path.basename(state["path"]) if state["path"] else "Untitled"
        win.title(f"{'*' if state['dirty'] else ''}{name} - Paint")
        size_label.config(text=f"{state['image'].width} x {state['image'].height} px  |  {int(state['zoom'] * 100)}%")

    def render():
        image = state["preview"] if state["preview"] is not None else state["image"]
        zoom = state["zoom"]
        target = (max(1, round(image.width * zoom)), max(1, round(image.height * zoom)))
        display = image.resize(target, Image.Resampling.NEAREST if zoom > 1 else Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(display)
        board.itemconfigure(image_id, image=photo)
        board.photo = photo
        board.configure(scrollregion=(0, 0, target[0] + 24, target[1] + 24))
        update_title()

    def remember():
        state["undo"].append(state["image"].copy())
        if len(state["undo"]) > 20:
            state["undo"].pop(0)
        state["redo"].clear()
    def changed():
        state["dirty"] = True
        state["preview"] = None
        render()
    def undo(event=None):
        if state["undo"]:
            state["redo"].append(state["image"].copy())
            state["image"] = state["undo"].pop()
            changed()
        return "break"
    def redo(event=None):
        if state["redo"]:
            state["undo"].append(state["image"].copy())
            state["image"] = state["redo"].pop()
            changed()
        return "break"
    def confirm_discard():
        return not state["dirty"] or messagebox.askyesno(
            "Unsaved changes", "Discard the unsaved changes?", parent=win)
    def new_file(event=None):
        if not confirm_discard():
            return "break"
        state["image"] = Image.new("RGB", (1100, 680), "white")
        state.update(path=None, dirty=False, preview=None, undo=[], redo=[])
        render()
        return "break"
    def open_file(event=None):
        if not confirm_discard():
            return "break"
        path = filedialog.askopenfilename(parent=win, title="Open picture",
                   filetypes=[("Pictures", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"), ("All files", "*.*")])
        if path:
            try:
                with Image.open(path) as source:
                    if source.width * source.height > 30_000_000:
                        raise ValueError("Image exceeds 30 megapixels")
                    state["image"] = source.convert("RGB")
                state.update(path=path, dirty=False, preview=None, undo=[], redo=[])
                render()
            except (OSError, ValueError) as exc:
                messagebox.showerror("Open picture", str(exc), parent=win)
        return "break"
    def save_file(event=None, save_as=False):
        path = state["path"]
        if save_as or not path:
            path = filedialog.asksaveasfilename(parent=win, title="Save picture",
                defaultextension=".png", filetypes=[("PNG", "*.png"),
                ("JPEG", "*.jpg"), ("Bitmap", "*.bmp")])
        if path:
            try:
                state["image"].save(path)
                state.update(path=path, dirty=False)
                update_title()
                status_var.set("Saved " + path)
            except (OSError, ValueError) as exc:
                messagebox.showerror("Save picture", str(exc), parent=win)
        return "break"
    def clear_canvas():
        remember()
        state["image"] = Image.new("RGB", state["image"].size, "white")
        changed()
    def resize_picture():
        width = simpledialog.askinteger("Resize", "New width in pixels:", parent=win,
                                        initialvalue=state["image"].width, minvalue=1, maxvalue=5000)
        if width is None:
            return
        height = simpledialog.askinteger("Resize", "New height in pixels:", parent=win,
                                         initialvalue=state["image"].height, minvalue=1, maxvalue=5000)
        if height is None:
            return
        remember()
        state["image"] = state["image"].resize((width, height), Image.Resampling.LANCZOS)
        changed()
    def zoom_by(factor):
        state["zoom"] = max(.25, min(4.0, state["zoom"] * factor))
        render()

    for title, command in (("New", new_file), ("Open", open_file),
                           ("Save", save_file), ("Save as", lambda: save_file(save_as=True)),
                           ("Undo", undo), ("Redo", redo), ("Resize", resize_picture),
                           ("Clear", clear_canvas), ("Zoom +", lambda: zoom_by(1.25)),
                           ("Zoom -", lambda: zoom_by(.8))):
        tk.Button(actions, text=title, bg=white, fg="#23344a", relief="flat",
                  padx=12, pady=6, command=command).pack(side="left", padx=3)
    for label, command in (("New", new_file), ("Open...", open_file),
                           ("Save", save_file), ("Save As...", lambda: save_file(save_as=True))):
        file_menu.add_command(label=label, command=command)
    for label, command in (("Undo", undo), ("Redo", redo),
                           ("Clear", clear_canvas), ("Resize...", resize_picture)):
        edit_menu.add_command(label=label, command=command)

    def apply_image(name, operation):
        remember()
        try:
            state["image"] = operation(state["image"].copy()).convert("RGB")
        except Exception as exc:
            state["undo"].pop()
            messagebox.showerror("Paint", str(exc), parent=win)
            return
        changed()
        status_var.set(name + " applied")

    image_ops = [
        ("Rotate right 90", lambda im: im.transpose(Image.Transpose.ROTATE_270)),
        ("Rotate left 90", lambda im: im.transpose(Image.Transpose.ROTATE_90)),
        ("Rotate 180", lambda im: im.transpose(Image.Transpose.ROTATE_180)),
        ("Flip horizontal", ImageOps.mirror),
        ("Flip vertical", ImageOps.flip),
        ("Grayscale", ImageOps.grayscale),
        ("Invert colors", ImageOps.invert),
        ("Blur", lambda im: im.filter(ImageFilter.GaussianBlur(2))),
        ("Sharpen", lambda im: im.filter(ImageFilter.UnsharpMask(radius=2, percent=180))),
        ("Increase contrast", lambda im: ImageEnhance.Contrast(im).enhance(1.3)),
        ("Increase brightness", lambda im: ImageEnhance.Brightness(im).enhance(1.2)),
    ]
    for name, operation in image_ops:
        image_menu.add_command(label=name, command=lambda n=name, op=operation: apply_image(n, op))
    image_menu.add_separator()
    image_menu.add_command(label="Resize...", command=resize_picture)
    image_menu.add_command(label="Select area, then Crop", command=lambda: choose_tool("Select"))

    def crop_selection():
        box = state.get("selection")
        if not box:
            messagebox.showinfo("Crop", "Choose Select, then drag a rectangle on the image.", parent=win)
            return
        x1, y1, x2, y2 = box
        if x2 <= x1 or y2 <= y1:
            return
        remember()
        state["image"] = state["image"].crop((x1, y1, x2, y2))
        state["selection"] = None
        changed()
        choose_tool("Pencil")
    image_menu.add_command(label="Crop selection    Ctrl+Shift+X", command=crop_selection)
    tk.Button(actions, text="Crop", bg=white, relief="flat", padx=10, pady=6,
              command=crop_selection).pack(side="left", padx=3)

    def coords(event):
        x = round((board.canvasx(event.x) - 12) / state["zoom"])
        y = round((board.canvasy(event.y) - 12) / state["zoom"])
        return max(0, min(state["image"].width - 1, x)), max(0, min(state["image"].height - 1, y))
    def draw_action(image, start, end, tool):
        draw = ImageDraw.Draw(image)
        color = "white" if tool == "Eraser" else state["color"]
        width = state["size"] * (2 if tool in ("Brush", "Marker") else 1)
        x1, y1 = start
        x2, y2 = end
        if tool in ("Spray", "Airbrush"):
            radius = max(3, width * 3)
            distance = max(1, int(math.hypot(x2-x1, y2-y1)))
            for step in range(distance + 1):
                cx = x1 + (x2-x1)*step/distance
                cy = y1 + (y2-y1)*step/distance
                for _ in range(max(5, width * (3 if tool == "Spray" else 7))):
                    dx, dy = random.uniform(-radius, radius), random.uniform(-radius, radius)
                    if dx*dx + dy*dy <= radius*radius:
                        px, py = int(cx+dx), int(cy+dy)
                        if 0 <= px < image.width and 0 <= py < image.height:
                            draw.point((px, py), fill=color)
        elif tool == "Calligraphy":
            draw.line((x1, y1, x2, y2), fill=color, width=max(1, width//2))
            for xx, yy in ((x1,y1), (x2,y2)):
                draw.line((xx-width//2, yy+width//2, xx+width//2, yy-width//2), fill=color, width=2)
        elif tool in ("Pencil", "Brush", "Eraser", "Marker"):
            draw.line((x1, y1, x2, y2), fill=color, width=width, joint="curve")
            r = max(1, width // 2)
            draw.ellipse((x2-r, y2-r, x2+r, y2+r), fill=color)
        elif tool == "Line":
            draw.line((x1, y1, x2, y2), fill=color, width=width)
        elif tool in ("Rectangle", "Ellipse", "Rounded rectangle"):
            box = (min(x1,x2), min(y1,y2), max(x1,x2), max(y1,y2))
            fill = color if state["fill"] else None
            if tool == "Rectangle":
                draw.rectangle(box, outline=color, fill=fill, width=width)
            elif tool == "Ellipse":
                draw.ellipse(box, outline=color, fill=fill, width=width)
            else:
                draw.rounded_rectangle(box, radius=min(25, (box[2]-box[0])//4,
                                    (box[3]-box[1])//4), outline=color, fill=fill, width=width)
        elif tool in ("Diamond", "Pentagon", "Hexagon", "Star", "Arrow", "Heart"):
            left, right = sorted((x1, x2))
            top, bottom = sorted((y1, y2))
            cx, cy = (left+right)/2, (top+bottom)/2
            rx, ry = max(1,(right-left)/2), max(1,(bottom-top)/2)
            if tool == "Diamond":
                vertices = [(cx,top),(right,cy),(cx,bottom),(left,cy)]
            elif tool == "Arrow":
                vertices = [(left,top+ry*.45),(cx,top+ry*.45),(cx,top),
                            (right,cy),(cx,bottom),(cx,bottom-ry*.45),(left,bottom-ry*.45)]
            elif tool == "Heart":
                vertices = [(cx,bottom)]
                for i in range(101):
                    t = math.pi*2*i/100
                    vertices.append((cx+rx*(16*math.sin(t)**3)/18,
                                     cy-ry*(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/18))
            else:
                sides = {"Pentagon":5,"Hexagon":6,"Star":10}[tool]
                vertices = []
                for i in range(sides):
                    theta = -math.pi/2 + 2*math.pi*i/sides
                    factor = .45 if tool == "Star" and i%2 else 1
                    vertices.append((cx+rx*factor*math.cos(theta),cy+ry*factor*math.sin(theta)))
            draw.polygon(vertices, fill=color if state["fill"] else None)
            draw.line(vertices+[vertices[0]], fill=color, width=width, joint="curve")
        elif tool == "Triangle":
            vertices = [(x1+x2)//2, min(y1,y2)], [min(x1,x2), max(y1,y2)], [max(x1,x2), max(y1,y2)]
            draw.polygon(vertices, fill=color if state["fill"] else None)
            draw.line(vertices + [vertices[0]], fill=color, width=width, joint="curve")

    def press(event):
        point = coords(event)
        state["start"] = point
        state["last"] = point
        tool = state["tool"]
        if tool == "Picker":
            set_color("#%02x%02x%02x" % state["image"].getpixel(point))
            choose_tool("Pencil")
            state["start"] = None
            return
        if tool == "Text":
            text = simpledialog.askstring("Text", "Enter text to place on the picture:", parent=win)
            if text:
                remember()
                try:
                    font = ImageFont.truetype("arial.ttf", max(12, state["size"] * 4))
                except OSError:
                    font = ImageFont.load_default()
                ImageDraw.Draw(state["image"]).text(point, text, fill=state["color"], font=font)
                changed()
            state["start"] = None
            return
        remember()
        state["before"] = state["image"].copy()
        if tool == "Fill":
            ImageDraw.floodfill(state["image"], point, state["color"], thresh=0)
            changed()
        elif tool in ("Pencil", "Brush", "Eraser", "Spray", "Marker", "Calligraphy", "Airbrush"):
            draw_action(state["image"], point, point, tool)
            changed()

    def motion(event):
        if state["start"] is None or state["tool"] in ("Fill", "Picker", "Text"):
            return
        point = coords(event)
        tool = state["tool"]
        if tool in ("Pencil", "Brush", "Eraser", "Spray", "Marker", "Calligraphy", "Airbrush"):
            draw_action(state["image"], state["last"], point, tool)
            state["last"] = point
            changed()
        else:
            preview = state["before"].copy()
            if tool == "Select":
                from PIL import ImageDraw as _ImageDraw
                x1, x2 = sorted((state["start"][0], point[0]))
                y1, y2 = sorted((state["start"][1], point[1]))
                _ImageDraw.Draw(preview).rectangle((x1, y1, x2, y2), outline="#0078d4", width=2)
            else:
                draw_action(preview, state["start"], point, tool)
            state["preview"] = preview
            render()

    def release(event):
        if state["start"] is None:
            return
        tool = state["tool"]
        if tool == "Select":
            p1, p2 = state["start"], coords(event)
            x1, x2 = sorted((p1[0], p2[0]))
            y1, y2 = sorted((p1[1], p2[1]))
            state["selection"] = (x1, y1, min(x2 + 1, state["image"].width),
                                  min(y2 + 1, state["image"].height))
            status_var.set("Area selected. Click Crop to keep it.")
            state["preview"] = None
            render()
        elif tool in ("Line", "Rectangle", "Ellipse", "Rounded rectangle", "Triangle", "Diamond", "Pentagon", "Hexagon", "Star", "Arrow", "Heart"):
            state["image"] = state["before"].copy()
            draw_action(state["image"], state["start"], coords(event), tool)
            changed()
        state.update(start=None, last=None, before=None, preview=None)

    board.bind("<ButtonPress-1>", press)
    board.bind("<B1-Motion>", motion)
    board.bind("<ButtonRelease-1>", release)
    win.bind("<Control-n>", new_file)
    win.bind("<Control-o>", open_file)
    win.bind("<Control-s>", save_file)
    win.bind("<Control-Shift-S>", lambda event: save_file(event, save_as=True))
    win.bind("<Control-z>", undo)
    win.bind("<Control-y>", redo)
    win.bind("<Control-Shift-X>", lambda event: crop_selection())
    def close():
        if confirm_discard():
            win.destroy()
    win.protocol("WM_DELETE_WINDOW", close)
    choose_tool("Pencil")
    render()


def open_device_manager():
    """Open the simulated Nswift Device Manager inside Tkinter OS."""
    if not desktop_authenticated:
        return
    simulated_device_manager.open_device_manager(root)

# --- Amazon App ---
PRODUCTS_FILE = os.path.join(APP_DATA_DIRECTORY, "products.json")
PRODUCT_IMAGES_FOLDER = os.path.join(APP_DATA_DIRECTORY, "product_images")
current_user =  None
COUPONS = {"SAVE10": 0.10, "HALF": 0.50, "WELCOME5": 0.05}
DEFAULT_DEMO_PRODUCTS = [
    {"name": "Sample wireless headphones", "price": 49.99,
     "desc": "Demo item for trying the local store. No real product is sold.",
     "category": "Electronics", "rating": 4.5, "reviews": [], "image": ""},
    {"name": "Sample USB-C hub", "price": 29.99,
     "desc": "Demo item for trying search, cart, and checkout.",
     "category": "Electronics", "rating": 4.0, "reviews": [], "image": ""},
    {"name": "Sample mechanical keyboard", "price": 79.99,
     "desc": "Demo item for trying the local marketplace.",
     "category": "Accessories", "rating": 4.5, "reviews": [], "image": ""},
    {"name": "Sample notebook set", "price": 8.99,
     "desc": "Demo item with virtual pricing; no real product is sold.",
     "category": "Stationery", "rating": 4.0, "reviews": [], "image": ""},
]

def open_amazon(username=None):
    """
    Enhanced Amazon app window.
    Features:
      - Search, sort, filter
      - Wishlist (per-user)
      - Cart with quantity and remove
      - Checkout that saves orders in the local account database
      - Add credit card to user profile
      - Order history and delivery tracking simulation
      - Ratings & reviews per product
      - Coupons
      - Logout
      - Dark mode toggle
      - Image zoom preview
    """
    global current_user

    # Ensure username is set
    if username:
        current_user = username

    # Load and normalize product records. Ignore malformed entries instead of
    # letting one bad row break the whole marketplace window.
    try:
        with open(PRODUCTS_FILE, "r", encoding="utf-8") as source:
            raw_products = json.load(source)
    except (OSError, json.JSONDecodeError):
        raw_products = []
    products = []
    if isinstance(raw_products, list):
        for product in raw_products:
            if not isinstance(product, dict) or not str(product.get("name", "")).strip():
                continue
            try:
                price = float(product.get("price", 0))
                rating = float(product.get("rating", 0))
            except (TypeError, ValueError):
                continue
            if not math.isfinite(price) or price < 0 or not math.isfinite(rating):
                continue
            product["name"] = str(product["name"]).strip()
            product["price"] = price
            product["rating"] = min(5.0, max(0.0, rating))
            product["desc"] = str(product.get("desc", ""))
            product["category"] = str(product.get("category", "General"))
            raw_reviews = product.get("reviews", [])
            valid_reviews = []
            if isinstance(raw_reviews, list):
                for review in raw_reviews:
                    if not isinstance(review, dict):
                        continue
                    try:
                        review_rating = int(review.get("rating", 0))
                    except (TypeError, ValueError):
                        continue
                    if 1 <= review_rating <= 5:
                        valid_reviews.append({"user": str(review.get("user", "")),
                                              "rating": review_rating,
                                              "text": str(review.get("text", ""))})
            product["reviews"] = valid_reviews
            products.append(product)

    # A fresh install gets virtual sample items so the buyer flow can be tried
    # before another local account creates a listing.
    if not products:
        products = [dict(product) for product in DEFAULT_DEMO_PRODUCTS]

    # Seller listings live in the SQLite account database, separate from the
    # sample catalog file, and are merged into the storefront for browsing.
    catalog_products = products[:]
    try:
        products.extend(load_marketplace_listings())
    except OSError as exc:
        messagebox.showerror("Marketplace", str(exc), parent=root)
        return

    # Load users
    users = load_users()
    if not current_user or current_user not in users:
        messagebox.showerror("Account unavailable",
                             "The signed-in app account could not be found. Sign in again before opening the store.",
                             parent=root)
        return

    # Local state
    cart = []  # list of dicts: {"product":p, "qty":n}
    applied_coupon = {"code": None, "discount": 0.0}
    dark_mode = False
    npc_timer = {"after_id": None, "closed": False}

    # Main window
    store = tk.Toplevel(root)
    store.title(f"Amazon App - Logged in as {current_user}")
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    store_width = min(1240, max(980, screen_width - 48))
    store_height = min(760, max(600, screen_height - 96))
    store.geometry(f"{store_width}x{store_height}+{max(0, (screen_width-store_width)//2)}+{max(0, (screen_height-store_height)//2)}")
    store.configure(bg="white")
    store.minsize(980, 600)

    # Top toolbar: Search, Sort, Filter, Theme, Logout
    toolbar = tk.Frame(store, bg="white")
    toolbar.pack(fill="x", padx=8, pady=6)

    search_var = tk.StringVar()
    search_entry = tk.Entry(toolbar, textvariable=search_var, width=30)
    search_entry.pack(side="left", padx=(0,6))
    tk.Button(toolbar, text="Search", command=lambda: refresh_products(search_var.get())).pack(side="left", padx=4)

    tk.Label(toolbar, text="Sort:", bg="white").pack(side="left", padx=(12,4))
    sort_var = tk.StringVar(value="none")
    tk.OptionMenu(toolbar, sort_var, "none", "price_low", "price_high", "rating",
                  command=lambda _value: refresh_products(search_var.get())).pack(side="left")

    tk.Label(toolbar, text="Category:", bg="white").pack(side="left", padx=(12,4))
    category_var = tk.StringVar(value="All")
    categories = ["All"] + sorted(list({p.get("category","General") for p in products}))
    category_menu = tk.OptionMenu(toolbar, category_var, *categories,
                                  command=lambda _value: refresh_products(search_var.get()))
    category_menu.pack(side="left")

    coupon_var = tk.StringVar()
    tk.Entry(toolbar, textvariable=coupon_var, width=12).pack(side="right", padx=6)
    tk.Button(toolbar, text="Apply Coupon", command=lambda: apply_coupon(coupon_var.get().strip().upper())).pack(side="right", padx=4)
    tk.Button(toolbar, text="Toggle Theme", command=lambda: toggle_theme()).pack(side="right", padx=8)
    tk.Button(toolbar, text="Logout", bg="red", fg="white", command=lambda: logout()).pack(side="right", padx=8)

    market_actions = tk.Frame(store, bg="#f3f6fb")
    market_actions.pack(fill="x", padx=10, pady=(0, 4))
    tk.Label(market_actions, text="Marketplace", font=("Segoe UI", 10, "bold"),
             bg="#f3f6fb", fg=UI["text"]).pack(side="left", padx=(8, 10), pady=6)
    ttk.Button(market_actions, text="Sell a product",
               command=lambda: open_listing_editor()).pack(side="left", padx=4)
    ttk.Button(market_actions, text="My products",
               command=lambda: open_my_listings()).pack(side="left", padx=4)
    ttk.Button(market_actions, text="Banking",
               command=lambda: open_wallet()).pack(side="left", padx=4)
    market_status_label = tk.Label(market_actions,
                                   text="Demo catalog · virtual wallet only · no real payments",
                                   bg="#f3f6fb", fg=UI["muted"], font=("Segoe UI", 8))
    market_status_label.pack(side="right", padx=8)

    # Left: product list + search/sort controls
    product_frame = tk.Frame(store, bg="white")
    product_frame.pack(side="left", fill="y", padx=10, pady=10)

    tk.Label(product_frame, text="Products", font=("Segoe UI", 16, "bold"), bg="white").pack(pady=5)
    product_list = tk.Listbox(product_frame, font=("Segoe UI", 12), height=24, width=36)
    product_list.pack(pady=5)

    # Middle: product details
    detail_frame = tk.Frame(store, bg="white")
    detail_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

    detail_label = tk.Label(detail_frame, text="Select a product to view details", font=("Segoe UI", 14), bg="white", justify="left")
    detail_label.pack(pady=6)

    image_label = tk.Label(detail_frame, bg="white")
    image_label.pack(pady=6)

    # Rating and review area
    review_frame = tk.Frame(detail_frame, bg="white")
    review_frame.pack(fill="x", pady=6)
    tk.Label(review_frame, text="Your Rating (1-5):", bg="white").pack(side="left")
    rating_var = tk.IntVar(value=5)
    tk.Spinbox(review_frame, from_=1, to=5, textvariable=rating_var, width=3).pack(side="left", padx=6)
    review_text = tk.Entry(review_frame, width=50)
    review_text.pack(side="left", padx=6)
    tk.Button(review_frame, text="Submit Review", command=lambda: submit_review()).pack(side="left", padx=6)

    # Right: cart, wishlist, profile
    right_frame = tk.Frame(store, bg="white")
    right_frame.pack(side="right", fill="y", padx=10, pady=10)

    # Cart
    tk.Label(right_frame, text="Cart", font=("Segoe UI", 16, "bold"), bg="white").pack(pady=5)
    cart_list = tk.Listbox(right_frame, font=("Segoe UI", 12), height=10, width=36)
    cart_list.pack(pady=5)

    qty_var = tk.StringVar(value="1")
    tk.Label(right_frame, text="Qty:", bg="white").pack()
    tk.Spinbox(right_frame, from_=1, to=99, textvariable=qty_var, width=5).pack()

    tk.Button(right_frame, text="Add to Cart", bg="orange", command=lambda: add_to_cart(qty_var.get())).pack(pady=6)
    tk.Button(right_frame, text="Remove Selected", command=lambda: remove_from_cart()).pack(pady=4)
    tk.Button(right_frame, text="View Cart", bg="lightblue", command=lambda: view_cart()).pack(pady=4)
    tk.Button(right_frame, text="Checkout", bg="green", fg="white", command=lambda: checkout()).pack(pady=6)

    # Wishlist
    tk.Label(right_frame, text="Wishlist", font=("Segoe UI", 14, "bold"), bg="white").pack(pady=(12,4))
    wishlist_list = tk.Listbox(right_frame, font=("Segoe UI", 12), height=6, width=36)
    wishlist_list.pack(pady=4)
    tk.Button(right_frame, text="Add to Wishlist", command=lambda: add_to_wishlist()).pack(pady=4)
    tk.Button(right_frame, text="Remove Wishlist Item", command=lambda: remove_wishlist_item()).pack(pady=4)

    # Profile / Orders
    tk.Label(right_frame, text="Profile", font=("Segoe UI", 14, "bold"), bg="white").pack(pady=(12,4))
    profile_frame = tk.Frame(right_frame, bg="white")
    profile_frame.pack(fill="x")
    balance_label = tk.Label(profile_frame,
                             text=f"Balance: ${float(users.get(current_user,{}).get('balance',0)):,.2f}",
                             bg="white")
    balance_label.pack(anchor="w")
    tk.Button(profile_frame, text="Add Card", command=lambda: add_card()).pack(anchor="w", pady=4)
    tk.Button(profile_frame, text="View Orders", command=lambda: show_orders()).pack(anchor="w", pady=4)

    displayed_products = []

    def reload_seller_products():
        products[:] = catalog_products
        products.extend(load_marketplace_listings())

    def refresh_category_menu():
        menu = category_menu["menu"]
        menu.delete(0, "end")
        available_categories = ["All"] + sorted({
            str(product.get("category", "General")) for product in products
            if product.get("_active", True)})
        if category_var.get() not in available_categories:
            category_var.set("All")
        for category in available_categories:
            menu.add_radiobutton(
                label=category, variable=category_var, value=category,
                command=lambda: refresh_products(search_var.get()))

    # Helper: refresh product list with search/sort/filter
    def refresh_products(query=""):
        nonlocal displayed_products
        product_list.delete(0, tk.END)

        filtered = [p for p in products if p.get("_active", True)
                    and (not p.get("_listing_id") or int(p.get("_stock", 0)) > 0)]
        q = query.strip().lower()
        if q:
          filtered = [p for p in filtered if q in p.get("name","").lower() or q in p.get("desc","").lower()]

        cat = category_var.get()
        if cat and cat != "All":
            filtered = [p for p in filtered if p.get("category","General") == cat]

        s = sort_var.get()
        if s == "price_low":
           filtered = sorted(filtered, key=lambda x: float(x.get("price", 0)))
        elif s == "price_high":
            filtered = sorted(filtered, key=lambda x: float(x.get("price", 0)), reverse=True)
        elif s == "rating":
            filtered = sorted(filtered, key=lambda x: float(x.get("rating", 0)), reverse=True)

        displayed_products = filtered[:]   # keep mapping
        for p in displayed_products:
            seller = p.get("_seller_username")
            suffix = f"  ·  {seller}" if seller else ""
            product_list.insert(tk.END, f"{p['name']} - ${p['price']:.2f}{suffix}")
    # Show details for selected product
    def show_details(event=None):
        sel = product_list.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx >= len(displayed_products):
            return
        p = displayed_products[idx]
        seller = p.get("_seller_username")
        stock_text = f"\nAvailable: {p.get('_stock', 0)}" if seller else ""
        seller_text = f"\nSeller: {seller}" if seller else "\nSeller: Tkinter OS Store"
        detail_label.config(text=f"{p['name']}\n\nPrice: ${p['price']:.2f}{stock_text}{seller_text}\n\n{p.get('desc','')}\n\nRating: {p.get('rating',0):.1f} ({len(p.get('reviews',[]))} reviews)")
        # load image if exists
        if p.get("image") and os.path.exists(p["image"]):
            try:
                img = Image.open(p["image"]).resize((220,220), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                image_label.config(image=photo)
                image_label.image = photo
                image_label.bind("<Button-1>", lambda e, path=p["image"]: zoom_image(path))
            except Exception:
                image_label.config(image="", text="Image error")
        else:
            image_label.config(image="", text="No image")

    product_list.bind("<<ListboxSelect>>", show_details)

    # Add to cart
    def add_to_cart(qty=1):
        sel = product_list.curselection()
        if not sel:
            messagebox.showwarning("Add to Cart", "Select a product first.")
            return
        idx = sel[0]
        if idx >= len(displayed_products):
            return
        try:
            qty = int(qty)
        except (TypeError, ValueError):
            messagebox.showwarning("Quantity", "Enter a whole number quantity.", parent=store)
            return
        if qty < 1 or qty > 99:
            messagebox.showwarning("Quantity", "Quantity must be between 1 and 99.", parent=store)
            return
        p = displayed_products[idx]
        if p.get("_listing_id") and str(p.get("_seller_username", "")).casefold() == current_user.casefold():
            messagebox.showinfo("Your listing", "You cannot buy your own listing from this account.", parent=store)
            return
        if p.get("_listing_id") and qty > int(p.get("_stock", 0)):
            messagebox.showwarning("Stock", f"Only {p.get('_stock', 0)} are currently listed.", parent=store)
            return
        # check if already in cart
        for item in cart:
            old_key = item["product"].get("_listing_id") or item["product"]["name"].casefold()
            new_key = p.get("_listing_id") or p["name"].casefold()
            if old_key == new_key:
                if p.get("_listing_id") and item["qty"] + qty > int(p.get("_stock", 0)):
                    messagebox.showwarning("Stock", "That quantity exceeds the available stock.", parent=store)
                    return
                item["qty"] += qty
                view_cart()
                messagebox.showinfo("Cart", f"Updated quantity for {p['name']}.", parent=store)
                return
        cart.append({"product": p, "qty": qty})
        view_cart()
        messagebox.showinfo("Cart", f"{p['name']} added to cart.", parent=store)

    def remove_from_cart():
        sel = cart_list.curselection()
        if not sel:
            messagebox.showwarning("Remove", "Select an item in cart to remove.")
            return
        idx = sel[0]
        if idx >= len(cart):
            messagebox.showwarning("Remove", "Select a cart item, not the total row.", parent=store)
            return
        cart.pop(idx)
        view_cart()

    def view_cart():
        cart_list.delete(0, tk.END)
        total = 0.0
        for item in cart:
            name = item["product"]["name"]
            price = float(item["product"]["price"])
            qty = item["qty"]
            cart_list.insert(tk.END, f"{name} x{qty} - ${price*qty:.2f}")
            total += price * qty
        # apply coupon
        discount = applied_coupon["discount"]
        if discount and total > 0:
            discounted = total * (1 - discount)
            cart_list.insert(tk.END, f"---\nSubtotal: ${total:.2f}  Coupon: {applied_coupon['code']} (-{discount*100:.0f}%)\nTotal: ${discounted:.2f}")
        else:
            cart_list.insert(tk.END, f"---\nTotal: ${total:.2f}")

    # Wishlist functions
    def add_to_wishlist():
        sel = product_list.curselection()
        if not sel:
            messagebox.showwarning("Wishlist", "Select a product first.")
            return
        if sel[0] >= len(displayed_products):
            return
        p = displayed_products[sel[0]]
        u = users.setdefault(current_user, {"wishlist": [], "cards": [], "orders": [], "balance": 1000})
        wishlist = u.setdefault("wishlist", [])
        if p["name"] in wishlist:
            messagebox.showinfo("Wishlist", "Already in wishlist.")
            return
        wishlist.append(p["name"])
        save_users(users)
        refresh_wishlist()
        messagebox.showinfo("Wishlist", f"{p['name']} added to wishlist.")

    def remove_wishlist_item():
        sel = wishlist_list.curselection()
        if not sel:
            messagebox.showwarning("Wishlist", "Select an item to remove.")
            return
        name = wishlist_list.get(sel[0])
        u = users.get(current_user, {})
        wishlist = u.get("wishlist", [])
        if name in wishlist:
            wishlist.remove(name)
            save_users(users)
            refresh_wishlist()

    def refresh_wishlist():
        wishlist_list.delete(0, tk.END)
        u = users.get(current_user, {})
        for name in u.get("wishlist", []):
            wishlist_list.insert(tk.END, name)

    # Ratings & reviews
    def submit_review():
        sel = product_list.curselection()
        if not sel:
            messagebox.showwarning("Review", "Select a product first.")
            return
        if sel[0] >= len(displayed_products):
            return
        p = displayed_products[sel[0]]
        try:
            r = int(rating_var.get())
        except (TypeError, ValueError):
            messagebox.showwarning("Review", "Choose a rating from 1 to 5.", parent=store)
            return
        if r < 1 or r > 5:
            messagebox.showwarning("Review", "Choose a rating from 1 to 5.", parent=store)
            return
        text = review_text.get().strip()
        if p.get("_listing_id"):
            try:
                save_marketplace_review(p["_listing_id"], current_user, r, text)
                reload_seller_products()
                refresh_category_menu()
                refresh_products(search_var.get())
                messagebox.showinfo("Review", "Thanks for reviewing this seller listing!", parent=store)
            except (OSError, ValueError, sqlite3.Error) as exc:
                messagebox.showwarning("Review", str(exc), parent=store)
            return
        p.setdefault("reviews", []).append({"user": current_user, "rating": r, "text": text})
        # update average rating
        ratings = [rev["rating"] for rev in p["reviews"]]
        p["rating"] = sum(ratings) / len(ratings)
        # save products
        catalog_only = [product for product in products if not product.get("_listing_id")]
        atomic_write_json(PRODUCTS_FILE, catalog_only, indent=4)
        messagebox.showinfo("Review", "Thanks for your review!")
        refresh_products(search_var.get())

    # Coupons
    def apply_coupon(code):
        code = code.strip().upper()
        if not code:
            messagebox.showwarning("Coupon", "Enter a coupon code.")
            return
        if code in COUPONS:
            applied_coupon["code"] = code
            applied_coupon["discount"] = COUPONS[code]
            messagebox.showinfo("Coupon", f"Coupon {code} applied ({COUPONS[code]*100:.0f}% off).")
            view_cart()
        else:
            messagebox.showwarning("Coupon", "Invalid coupon code.")

    # Add card
    def add_card():
        add_win = tk.Toplevel(store)
        add_win.title("Add Card")
        add_win.geometry("350x220")
        tk.Label(add_win, text="Card Number").pack(pady=6)
        tk.Label(add_win, text="Demo only — do not enter real payment details. Only the last four digits are saved.",
                 wraplength=330, fg=UI["muted"]).pack(padx=8)
        card_entry = tk.Entry(add_win)
        card_entry.pack(pady=4)
        tk.Label(add_win, text="Expiry (MM/YY)").pack(pady=6)
        exp_entry = tk.Entry(add_win)
        exp_entry.pack(pady=4)
        tk.Label(add_win, text="Name on Card").pack(pady=6)
        name_entry = tk.Entry(add_win)
        name_entry.pack(pady=4)

        def save_card():
            num = card_entry.get().strip()
            exp = exp_entry.get().strip()
            nm = name_entry.get().strip()
            if not (num and exp and nm):
                messagebox.showwarning("Card", "Fill all fields.")
                return
            if not num.isdigit() or len(num) < 12:
                messagebox.showwarning("Card", "Enter a valid card number.", parent=add_win)
                return
            users.setdefault(current_user, {}).setdefault("cards", []).append({"number": num[-4:], "exp": exp, "name": nm})
            save_users(users)
            messagebox.showinfo("Card", "Card added.")
            add_win.destroy()

        tk.Button(add_win, text="Save Card", command=save_card).pack(pady=10)

    # Seller tools
    def open_listing_editor(listing_id=None, on_saved=None):
        existing = None
        if listing_id:
            existing = next((item for item in load_marketplace_listings()
                             if item["_listing_id"] == listing_id
                             and item["_seller_username"].casefold() == current_user.casefold()), None)
            if existing is None:
                messagebox.showerror("My products", "That listing could not be found for this account.", parent=store)
                return

        editor = tk.Toplevel(store)
        editor.title("Edit product" if existing else "List a product")
        editor.geometry("540x610")
        editor.minsize(500, 560)
        editor.configure(bg=UI["background"])
        tk.Label(editor, text="Edit product" if existing else "List a product",
                 font=("Segoe UI", 18, "bold"), bg=UI["background"],
                 fg=UI["text"]).pack(anchor="w", padx=20, pady=(16, 2))
        tk.Label(editor, text="Your listing and photo are saved for this Windows account.",
                 bg=UI["background"], fg=UI["muted"]).pack(anchor="w", padx=20, pady=(0, 12))

        form = tk.Frame(editor, bg=UI["surface"], padx=16, pady=12)
        form.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        name_var = tk.StringVar(value=existing.get("name", "") if existing else "")
        category_value = existing.get("category", "General") if existing else "General"
        category_var_form = tk.StringVar(value=category_value)
        price_var = tk.StringVar(value=f"{existing['price']:.2f}" if existing else "")
        stock_var = tk.StringVar(value=str(existing.get("_stock", 1)) if existing else "1")
        image_state = {"source": None,
                       "filename": os.path.basename(existing.get("image", "")) if existing else ""}

        def add_field(label, widget, row):
            tk.Label(form, text=label, bg=UI["surface"], fg=UI["text"],
                     font=("Segoe UI", 9, "bold")).grid(row=row, column=0, sticky="w", pady=5)
            widget.grid(row=row, column=1, sticky="ew", pady=5)

        name_entry = ttk.Entry(form, textvariable=name_var)
        add_field("Product name", name_entry, 0)
        category_entry = ttk.Entry(form, textvariable=category_var_form)
        add_field("Category", category_entry, 1)
        price_entry = ttk.Entry(form, textvariable=price_var)
        add_field("Price ($)", price_entry, 2)
        stock_entry = ttk.Entry(form, textvariable=stock_var)
        add_field("Quantity", stock_entry, 3)

        tk.Label(form, text="Description", bg=UI["surface"], fg=UI["text"],
                 font=("Segoe UI", 9, "bold")).grid(row=4, column=0, sticky="nw", pady=5)
        description = tk.Text(form, height=6, wrap="word", font=("Segoe UI", 10))
        description.grid(row=4, column=1, sticky="ew", pady=5)
        if existing:
            description.insert("1.0", existing.get("desc", ""))

        image_label_text = tk.StringVar(value=(image_state["filename"] or "No image selected"))
        tk.Label(form, text="Product photo", bg=UI["surface"], fg=UI["text"],
                 font=("Segoe UI", 9, "bold")).grid(row=5, column=0, sticky="nw", pady=5)
        image_row = tk.Frame(form, bg=UI["surface"])
        image_row.grid(row=5, column=1, sticky="ew", pady=5)
        tk.Label(image_row, textvariable=image_label_text, bg=UI["surface"],
                 fg=UI["muted"], wraplength=230, justify="left").pack(side="left", fill="x", expand=True)

        def choose_image():
            path = filedialog.askopenfilename(
                parent=editor, title="Choose a product photo",
                filetypes=[("Image files", "*.png *.jpg *.jpeg *.webp *.gif *.bmp")])
            if not path:
                return
            extension = os.path.splitext(path)[1].casefold()
            if extension not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}:
                messagebox.showwarning("Product photo", "Choose a PNG, JPEG, WebP, GIF, or BMP image.", parent=editor)
                return
            try:
                if os.path.getsize(path) > 8 * 1024 * 1024:
                    raise ValueError("Product photos must be 8 MB or smaller.")
                with Image.open(path) as image_file:
                    if (image_file.width > 12000 or image_file.height > 12000
                            or image_file.width * image_file.height > 40_000_000):
                        raise ValueError("The image dimensions are too large.")
                    image_file.verify()
            except (OSError, ValueError) as exc:
                messagebox.showerror("Product photo", f"This image could not be used: {exc}", parent=editor)
                return
            image_state["source"] = path
            image_label_text.set(os.path.basename(path))

        ttk.Button(image_row, text="Browse…", command=choose_image).pack(side="right", padx=(6, 0))
        form.columnconfigure(1, weight=1)

        def save_listing():
            name = name_var.get().strip()
            category = category_var_form.get().strip() or "General"
            description_text = description.get("1.0", "end-1c").strip()
            try:
                price = round(float(price_var.get().strip()), 2)
                stock = int(stock_var.get().strip())
            except (TypeError, ValueError, OverflowError):
                messagebox.showwarning("Product details", "Enter a valid price and whole-number quantity.", parent=editor)
                return
            if not name or len(name) > 80:
                messagebox.showwarning("Product details", "Product names must contain 1–80 characters.", parent=editor)
                return
            if not math.isfinite(price) or price <= 0 or price > 1_000_000:
                messagebox.showwarning("Product details", "Price must be greater than $0 and no more than $1,000,000.", parent=editor)
                return
            if stock < 1 or stock > 9999:
                messagebox.showwarning("Product details", "Quantity must be from 1 to 9,999.", parent=editor)
                return
            if len(category) > 40 or len(description_text) > 1500:
                messagebox.showwarning("Product details", "Category is limited to 40 characters and description to 1,500.", parent=editor)
                return

            image_filename = image_state["filename"]
            copied_image = None
            if image_state["source"]:
                try:
                    os.makedirs(PRODUCT_IMAGES_FOLDER, exist_ok=True)
                    image_filename = uuid.uuid4().hex + os.path.splitext(image_state["source"])[1].casefold()
                    copied_image = managed_file_path(PRODUCT_IMAGES_FOLDER, image_filename)
                    shutil.copyfile(image_state["source"], copied_image)
                except (OSError, ValueError) as exc:
                    messagebox.showerror("Product photo", f"Could not save the image in the project: {exc}", parent=editor)
                    return

            listing = {
                "listing_id": existing["_listing_id"] if existing else uuid.uuid4().hex,
                "seller_username": current_user,
                "name": name,
                "description": description_text,
                "category": category,
                "price": price,
                "stock": stock,
                "image_filename": image_filename,
                "active": existing.get("_active", True) if existing else True,
                "created_at": existing.get("_created_at") if existing else datetime.datetime.now().isoformat(timespec="seconds"),
                "is_new": existing is None,
            }
            try:
                save_marketplace_listing(listing)
            except (OSError, ValueError) as exc:
                if copied_image and os.path.exists(copied_image):
                    try:
                        os.remove(copied_image)
                    except OSError:
                        pass
                messagebox.showerror("Listing", str(exc), parent=editor)
                return
            try:
                reload_seller_products()
                refresh_category_menu()
                refresh_products(search_var.get())
            except OSError as exc:
                market_status_label.config(text=f"Listing saved; refresh failed: {exc}")
                editor.destroy()
                if on_saved:
                    on_saved()
                return
            market_status_label.config(text=f"Listing saved: {name}")
            editor.destroy()
            if on_saved:
                on_saved()

        button_row = tk.Frame(editor, bg=UI["background"])
        button_row.pack(fill="x", padx=16, pady=(0, 14))
        ttk.Button(button_row, text="Save listing", style="Accent.TButton",
                   command=save_listing).pack(side="right")
        ttk.Button(button_row, text="Cancel", command=editor.destroy).pack(side="right", padx=8)
        name_entry.focus_set()

    def open_my_listings():
        manager = tk.Toplevel(store)
        manager.title("My products")
        manager.geometry("760x460")
        manager.minsize(620, 360)
        manager.configure(bg=UI["background"])
        tk.Label(manager, text="My products", font=("Segoe UI", 18, "bold"),
                 bg=UI["background"], fg=UI["text"]).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(manager, text="Manage inventory, listing status, and NPC sales.",
                 bg=UI["background"], fg=UI["muted"]).pack(anchor="w", padx=16, pady=(0, 10))
        listing_box = tk.Listbox(manager, font=("Segoe UI", 10), height=14)
        listing_box.pack(fill="both", expand=True, padx=16, pady=4)
        listing_ids = []

        def refresh_my_listings():
            listing_box.delete(0, tk.END)
            listing_ids.clear()
            try:
                own = [item for item in load_marketplace_listings()
                       if item["_seller_username"].casefold() == current_user.casefold()]
            except OSError as exc:
                messagebox.showerror("My products", str(exc), parent=manager)
                return
            for item in own:
                state = "Active" if item["_active"] else "Paused"
                if item["_stock"] == 0:
                    state = "Sold out"
                listing_ids.append(item["_listing_id"])
                listing_box.insert(tk.END,
                    f"{item['name']}  ·  ${item['price']:.2f}  ·  stock {item['_stock']}  ·  "
                    f"{item['_sales_count']} sold  ·  {state}")
            if not own:
                listing_box.insert(tk.END, "No listings yet — choose ‘New listing’ to add a product.")

        def selected_listing():
            selection = listing_box.curselection()
            if not selection or selection[0] >= len(listing_ids):
                messagebox.showinfo("My products", "Select one of your listings first.", parent=manager)
                return None
            return listing_ids[selection[0]]

        def edit_selected():
            selected_id = selected_listing()
            if selected_id:
                open_listing_editor(selected_id, on_saved=refresh_my_listings)

        def toggle_selected():
            selected_id = selected_listing()
            if not selected_id:
                return
            try:
                set_marketplace_listing_active(selected_id, current_user)
                reload_seller_products()
                refresh_category_menu()
                refresh_products(search_var.get())
                refresh_my_listings()
            except (OSError, ValueError) as exc:
                messagebox.showerror("My products", str(exc), parent=manager)

        actions = tk.Frame(manager, bg=UI["background"])
        actions.pack(fill="x", padx=16, pady=12)
        ttk.Button(actions, text="New listing", style="Accent.TButton",
                   command=lambda: open_listing_editor(on_saved=refresh_my_listings)).pack(side="left")
        ttk.Button(actions, text="Edit selected", command=edit_selected).pack(side="left", padx=6)
        ttk.Button(actions, text="Pause / resume", command=toggle_selected).pack(side="left", padx=6)
        ttk.Button(actions, text="Refresh", command=refresh_my_listings).pack(side="right")
        refresh_my_listings()

    def open_wallet():
        wallet = tk.Toplevel(store)
        wallet.title("Demo banking")
        wallet.geometry("760x500")
        wallet.minsize(620, 400)
        wallet.configure(bg=UI["background"])
        tk.Label(wallet, text="Demo wallet", font=("Segoe UI", 18, "bold"),
                 bg=UI["background"], fg=UI["text"]).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(wallet, text="Purchases use this balance; your sales and NPC orders add revenue here. No real payments are processed.",
                 wraplength=700, justify="left", bg=UI["background"], fg=UI["muted"]).pack(
                     anchor="w", padx=16, pady=(0, 8))
        wallet_balance = tk.Label(wallet, text="", font=("Segoe UI", 14, "bold"),
                                  bg=UI["surface"], fg=UI["text"], anchor="w", padx=12, pady=10)
        wallet_balance.pack(fill="x", padx=16, pady=6)
        transaction_row = tk.Frame(wallet, bg=UI["background"])
        transaction_row.pack(fill="x", padx=16, pady=6)
        amount_var = tk.StringVar()
        ttk.Label(transaction_row, text="Amount ($)").pack(side="left", padx=(0, 6))
        amount_entry = ttk.Entry(transaction_row, textvariable=amount_var, width=14)
        amount_entry.pack(side="left", padx=(0, 8))
        history = ttk.Treeview(wallet, columns=("date", "type", "amount", "details"),
                               show="headings", height=12)
        for column, title, width in (("date", "Date", 145), ("type", "Type", 110),
                                     ("amount", "Amount", 95), ("details", "Details", 330)):
            history.heading(column, text=title)
            history.column(column, width=width, anchor="w")
        history.pack(fill="both", expand=True, padx=16, pady=8)

        def refresh_wallet():
            try:
                fresh_users = load_users()
                users.clear()
                users.update(fresh_users)
                balance = float(users.get(current_user, {}).get("balance", 0))
                wallet_balance.config(text=f"Available demo balance: ${balance:,.2f}")
                balance_label.config(text=f"Balance: ${balance:,.2f}")
                connection = _open_users_database()
                try:
                    rows = connection.execute(
                        """SELECT created_at, kind, amount, description, counterparty
                           FROM marketplace_transactions WHERE username=?
                           ORDER BY transaction_id DESC LIMIT 100""", (current_user,)).fetchall()
                finally:
                    connection.close()
            except (OSError, sqlite3.Error, ValueError) as exc:
                messagebox.showerror("Demo wallet", str(exc), parent=wallet)
                return
            history.delete(*history.get_children())
            for created_at, kind, amount, description, counterparty in rows:
                date_text = str(created_at).replace("T", " ")[:16]
                detail = description + (f" · {counterparty}" if counterparty else "")
                history.insert("", "end", values=(date_text, kind, f"${amount:+,.2f}", detail))

        def wallet_action(direction):
            try:
                amount = round(float(amount_var.get().strip()), 2)
                if not math.isfinite(amount) or amount <= 0 or amount > 100000:
                    raise ValueError("Enter an amount greater than $0 and no more than $100,000.")
                if direction == "deposit":
                    apply_wallet_change(current_user, amount, "Demo deposit", "Added demo funds", "Demo payment")
                else:
                    apply_wallet_change(current_user, -amount, "Demo withdrawal", "Moved funds out of demo wallet", "Demo bank")
                amount_var.set("")
                refresh_wallet()
            except (OSError, ValueError, TypeError) as exc:
                messagebox.showwarning("Demo wallet", str(exc), parent=wallet)

        ttk.Button(transaction_row, text="Add demo funds", style="Accent.TButton",
                   command=lambda: wallet_action("deposit")).pack(side="left", padx=4)
        ttk.Button(transaction_row, text="Withdraw demo funds",
                   command=lambda: wallet_action("withdraw")).pack(side="left", padx=4)
        refresh_wallet()

    # Checkout: deduct balance, save order, start delivery simulation
    def checkout():
        if not cart:
            messagebox.showwarning("Checkout", "Cart is empty.", parent=store)
            return
        try:
            order, balance = process_marketplace_checkout(
                current_user, cart, applied_coupon["discount"])
        except (OSError, ValueError, TypeError) as exc:
            messagebox.showwarning("Checkout", str(exc), parent=store)
            return
        users.setdefault(current_user, {})["balance"] = balance
        users[current_user].setdefault("orders", []).append(order)
        cart.clear()
        applied_coupon.update(code=None, discount=0.0)
        coupon_var.set("")
        view_cart()
        balance_label.config(text=f"Balance: ${balance:,.2f}")
        reload_seller_products()
        refresh_category_menu()
        refresh_products(search_var.get())
        market_status_label.config(text=f"Order placed · ${order['total']:,.2f} charged to demo wallet")
        messagebox.showinfo("Checkout", f"Order placed. Order ID: {order['id']}\n\nPaid from your demo wallet: ${order['total']:,.2f}", parent=store)
        # start delivery simulation for this order
        threading.Thread(target=simulate_delivery, args=(current_user, order["id"]), daemon=True).start()

    # Show orders
    def show_orders():
        try:
            fresh_users = load_users()
            users.clear()
            users.update(fresh_users)
        except OSError as exc:
            messagebox.showerror("Your Orders", str(exc), parent=store)
            return
        u = users.get(current_user, {})
        orders = u.get("orders", [])
        ord_win = tk.Toplevel(store)
        ord_win.title("Your Orders")
        ord_win.geometry("500x400")
        lb = tk.Listbox(ord_win, width=80, height=20)
        lb.pack(fill="both", expand=True)
        for o in orders[::-1]:
            lb.insert(tk.END, f"{o['id']} - {o['status']} - ${o['total']:.2f} - {o['time']}")

    # Delivery simulation (updates order status over time)
    def simulate_delivery(user, order_id):
        # Update only the matching order row data, avoiding a stale full-account rewrite.
        steps = ["Processing", "Shipped", "Out for Delivery", "Delivered"]
        for s in steps:
            connection = None
            try:
                connection = _open_users_database()
                with connection:
                    row = connection.execute(
                        "SELECT orders_json FROM accounts WHERE username=?", (user,)).fetchone()
                    if row:
                        saved_orders = _deserialize_account_data(row[0], "orders")
                        if isinstance(saved_orders, list):
                            changed = False
                            for saved_order in saved_orders:
                                if isinstance(saved_order, dict) and saved_order.get("id") == order_id:
                                    saved_order["status"] = s
                                    changed = True
                            if changed:
                                connection.execute(
                                    "UPDATE accounts SET orders_json=? WHERE username=?",
                                    (_serialize_account_data(saved_orders, "orders"), user))
            except (OSError, sqlite3.Error, ValueError):
                pass
            finally:
                if connection is not None:
                    connection.close()
            time.sleep(6)

    def schedule_npc_purchase(delay_seconds=None):
        if npc_timer["closed"]:
            return
        if delay_seconds is None:
            delay_seconds = max(15, min(300, int(random.expovariate(1 / 75))))
        try:
            npc_timer["after_id"] = store.after(delay_seconds * 1000, npc_purchase_cycle)
        except tk.TclError:
            npc_timer["closed"] = True

    def npc_purchase_cycle():
        if npc_timer["closed"]:
            return
        try:
            sale = process_npc_marketplace_purchase()
            if sale and sale["seller"].casefold() == current_user.casefold():
                users.setdefault(current_user, {})["balance"] = sale["balance"]
                balance_label.config(text=f"Balance: ${sale['balance']:,.2f}")
                market_status_label.config(
                    text=f"NPC {sale['buyer']} bought {sale['quantity']} × {sale['name']} · +${sale['amount']:,.2f}")
                reload_seller_products()
                refresh_category_menu()
                refresh_products(search_var.get())
            elif sale:
                market_status_label.config(text=f"NPC purchase recorded for seller {sale['seller']}.")
        except (OSError, ValueError, tk.TclError) as exc:
            try:
                market_status_label.config(text=f"NPC market paused: {exc}")
            except tk.TclError:
                npc_timer["closed"] = True
        schedule_npc_purchase()

    def close_marketplace():
        npc_timer["closed"] = True
        if npc_timer["after_id"] is not None:
            try:
                store.after_cancel(npc_timer["after_id"])
            except tk.TclError:
                pass
        store.destroy()

    def marketplace_destroyed(event):
        if event.widget is store:
            npc_timer["closed"] = True
            if npc_timer["after_id"] is not None:
                try:
                    store.after_cancel(npc_timer["after_id"])
                except tk.TclError:
                    pass

    store.bind("<Destroy>", marketplace_destroyed, add="+")

    # Image zoom
    def zoom_image(path):
        if not os.path.exists(path):
            return
        z = tk.Toplevel(store)
        z.title("Image Preview")
        img = Image.open(path)
        w, h = img.size
        # limit preview size
        max_w, max_h = 800, 600
        scale = min(max_w / w, max_h / h, 1.0)
        img = img.resize((int(w*scale), int(h*scale)), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        lbl = tk.Label(z, image=photo)
        lbl.image = photo
        lbl.pack()

    # Toggle theme
    def toggle_theme():
        nonlocal dark_mode
        dark_mode = not dark_mode
        bg = "#222" if dark_mode else "white"
        fg = "white" if dark_mode else "black"
        store.configure(bg=bg)
        for widget in store.winfo_children():
            try:
                widget.configure(bg=bg)
            except Exception:
                pass
        # update labels explicitly
        detail_label.configure(bg=bg, fg=fg)
        image_label.configure(bg=bg)
        product_frame.configure(bg=bg)
        right_frame.configure(bg=bg)
        toolbar.configure(bg=bg)

    # Logout
    def logout():
        global current_user
        if messagebox.askyesno("Logout", "Do you want to log out?"):
            current_user = None
            close_marketplace()

    # Initialize UI state
    store.protocol("WM_DELETE_WINDOW", close_marketplace)
    refresh_products()
    refresh_wishlist()
    view_cart()
    schedule_npc_purchase(random.randint(18, 42))
#--- User Management ---
def hash_password(password, salt=None):
    salt_bytes = bytes.fromhex(salt) if salt else os.urandom(16)
    if len(salt_bytes) != 16:
        raise ValueError("Invalid password salt.")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, 200_000)
    return salt_bytes.hex(), digest.hex()


def _open_users_database():
    connection = None
    try:
        connection = sqlite3.connect(USERS_DB_FILE, timeout=10)
        connection.execute(
            """CREATE TABLE IF NOT EXISTS accounts (
                   username TEXT PRIMARY KEY COLLATE NOCASE,
                   password_salt TEXT NOT NULL DEFAULT '',
                   password_hash TEXT NOT NULL DEFAULT '',
                   balance REAL NOT NULL DEFAULT 1000,
                   cards_json TEXT NOT NULL DEFAULT '[]',
                   orders_json TEXT NOT NULL DEFAULT '[]',
                   wishlist_json TEXT NOT NULL DEFAULT '[]',
                   extra_json TEXT NOT NULL DEFAULT '{}'
               )""")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS marketplace_listings (
                   listing_id TEXT PRIMARY KEY,
                   seller_username TEXT NOT NULL COLLATE NOCASE,
                   name TEXT NOT NULL,
                   description TEXT NOT NULL DEFAULT '',
                   category TEXT NOT NULL DEFAULT 'General',
                   price REAL NOT NULL CHECK(price > 0),
                   stock INTEGER NOT NULL DEFAULT 1 CHECK(stock >= 0),
                   image_filename TEXT NOT NULL DEFAULT '',
                   active INTEGER NOT NULL DEFAULT 1,
                   sales_count INTEGER NOT NULL DEFAULT 0,
                   rating REAL NOT NULL DEFAULT 0,
                   reviews_json TEXT NOT NULL DEFAULT '[]',
                   created_at TEXT NOT NULL
               )""")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS marketplace_transactions (
                   transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                   username TEXT NOT NULL COLLATE NOCASE,
                   kind TEXT NOT NULL,
                   amount REAL NOT NULL,
                   description TEXT NOT NULL,
                   counterparty TEXT NOT NULL DEFAULT '',
                   created_at TEXT NOT NULL
               )""")
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_market_transactions_user "
            "ON marketplace_transactions(username, transaction_id DESC)")
        connection.commit()
        return connection
    except sqlite3.Error as exc:
        if connection is not None:
            connection.close()
        raise OSError(f"Could not open the local account database: {exc}") from exc


def _serialize_account_data(value, label):
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Could not store account {label}.") from exc


def _user_record_to_database_row(username, record):
    if not isinstance(username, str) or not username.strip():
        raise ValueError("Account usernames must be non-empty text.")
    if not isinstance(record, dict):
        raise ValueError(f"Account data for {username!r} is invalid.")

    profile = dict(record)
    salt = profile.pop("password_salt", "")
    digest = profile.pop("password_hash", "")
    if "password" in profile:
        raise ValueError("Plain-text passwords are not supported; change the password in Settings.")
    if bool(salt) != bool(digest):
        raise ValueError(f"Password data for {username!r} is incomplete.")

    balance = profile.pop("balance", 1000)
    try:
        balance = float(balance)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Balance data for {username!r} is invalid.") from exc
    cards = profile.pop("cards", [])
    orders = profile.pop("orders", [])
    wishlist = profile.pop("wishlist", [])
    return (
        username.strip(), str(salt), str(digest), balance,
        _serialize_account_data(cards, "cards"),
        _serialize_account_data(orders, "orders"),
        _serialize_account_data(wishlist, "wishlist"),
        _serialize_account_data(profile, "profile"),
    )


def _deserialize_account_data(value, label):
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"The saved account {label} data is damaged.") from exc


def load_users():
    connection = _open_users_database()
    try:
        users = {}
        rows = connection.execute(
            """SELECT username, password_salt, password_hash, balance,
                      cards_json, orders_json, wishlist_json, extra_json
               FROM accounts ORDER BY rowid""").fetchall()
        for username, salt, digest, balance, cards, orders, wishlist, extra in rows:
            profile = _deserialize_account_data(extra, "profile")
            if not isinstance(profile, dict):
                raise ValueError(f"Saved account data for {username!r} is invalid.")
            profile.update({
                "balance": balance,
                "cards": _deserialize_account_data(cards, "cards"),
                "orders": _deserialize_account_data(orders, "orders"),
                "wishlist": _deserialize_account_data(wishlist, "wishlist"),
            })
            if salt and digest:
                profile["password_salt"] = salt
                profile["password_hash"] = digest
            users[username] = profile
    except sqlite3.Error as exc:
        raise OSError(f"Could not read the local account database: {exc}") from exc
    finally:
        connection.close()
    return users

def save_users(users):
    """Save profile fields without clobbering live wallet or order updates."""
    if not isinstance(users, dict):
        raise ValueError("Local account data must be a username-to-account mapping.")
    connection = _open_users_database()
    try:
        with connection:
            for username, record in users.items():
                row = _user_record_to_database_row(username, record)
                connection.execute(
                    """INSERT INTO accounts
                       (username, password_salt, password_hash, balance,
                        cards_json, orders_json, wishlist_json, extra_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(username) DO UPDATE SET
                           password_salt=excluded.password_salt,
                           password_hash=excluded.password_hash,
                           cards_json=excluded.cards_json,
                           wishlist_json=excluded.wishlist_json,
                           extra_json=excluded.extra_json""", row)
    except sqlite3.Error as exc:
        raise OSError(f"Could not save the local account database: {exc}") from exc
    finally:
        connection.close()


def load_marketplace_listings():
    connection = _open_users_database()
    try:
        rows = connection.execute(
            """SELECT listing_id, seller_username, name, description, category,
                      price, stock, image_filename, active, sales_count, rating,
                      reviews_json, created_at
               FROM marketplace_listings ORDER BY created_at DESC""").fetchall()
        listings = []
        for row in rows:
            (listing_id, seller, name, description, category, price, stock,
             image_filename, active, sales_count, rating, reviews_json, created_at) = row
            image_path = ""
            if image_filename:
                try:
                    image_path = managed_file_path(PRODUCT_IMAGES_FOLDER, image_filename)
                except ValueError:
                    image_path = ""
            try:
                reviews = json.loads(reviews_json)
                if not isinstance(reviews, list):
                    reviews = []
            except (TypeError, json.JSONDecodeError):
                reviews = []
            listings.append({
                "_listing_id": listing_id,
                "_seller_username": seller,
                "_stock": stock,
                "_active": bool(active),
                "_sales_count": sales_count,
                "_created_at": created_at,
                "name": name,
                "desc": description,
                "category": category,
                "price": price,
                "rating": float(rating or 0),
                "reviews": reviews,
                "image": image_path,
            })
        return listings
    except sqlite3.Error as exc:
        raise OSError(f"Could not read marketplace listings: {exc}") from exc
    finally:
        connection.close()


def save_marketplace_listing(listing):
    required = ("listing_id", "seller_username", "name", "description", "category",
                "price", "stock", "image_filename", "active", "created_at")
    if not isinstance(listing, dict) or any(key not in listing for key in required):
        raise ValueError("The product listing is incomplete.")
    connection = _open_users_database()
    try:
        with connection:
            if listing.get("is_new"):
                connection.execute(
                    """INSERT INTO marketplace_listings
                       (listing_id, seller_username, name, description, category,
                        price, stock, image_filename, active, sales_count, rating,
                        reviews_json, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, '[]', ?)""",
                    (listing["listing_id"], listing["seller_username"], listing["name"],
                     listing["description"], listing["category"], listing["price"],
                     listing["stock"], listing["image_filename"], int(listing["active"]),
                     listing["created_at"]))
            else:
                cursor = connection.execute(
                    """UPDATE marketplace_listings
                       SET name=?, description=?, category=?, price=?, stock=?,
                           image_filename=?, active=?
                       WHERE listing_id=? AND seller_username=?""",
                    (listing["name"], listing["description"], listing["category"],
                     listing["price"], listing["stock"], listing["image_filename"],
                     int(listing["active"]), listing["listing_id"], listing["seller_username"]))
                if cursor.rowcount != 1:
                    raise ValueError("This listing no longer belongs to the signed-in account.")
    except sqlite3.Error as exc:
        raise OSError(f"Could not save the product listing: {exc}") from exc
    finally:
        connection.close()


def save_marketplace_review(listing_id, reviewer, rating, text):
    connection = _open_users_database()
    try:
        with connection:
            row = connection.execute(
                "SELECT seller_username, reviews_json FROM marketplace_listings WHERE listing_id=?",
                (listing_id,)).fetchone()
            if row is None:
                raise ValueError("That listing is no longer available.")
            seller, saved_reviews = row
            if seller.casefold() == reviewer.casefold():
                raise ValueError("You cannot review your own listing.")
            reviews = json.loads(saved_reviews)
            if not isinstance(reviews, list):
                reviews = []
            cleaned_reviews = []
            for review in reviews:
                if not isinstance(review, dict):
                    continue
                try:
                    saved_rating = int(review.get("rating", 0))
                except (TypeError, ValueError):
                    continue
                if 1 <= saved_rating <= 5:
                    cleaned_reviews.append({"user": str(review.get("user", "")),
                                            "rating": saved_rating,
                                            "text": str(review.get("text", ""))})
            reviews = cleaned_reviews
            reviews.append({"user": reviewer, "rating": int(rating), "text": str(text)})
            average = sum(review["rating"] for review in reviews) / len(reviews)
            connection.execute(
                "UPDATE marketplace_listings SET reviews_json=?, rating=? WHERE listing_id=?",
                (_serialize_account_data(reviews, "listing reviews"), average, listing_id))
    except sqlite3.Error as exc:
        raise OSError(f"Could not save the product review: {exc}") from exc
    finally:
        connection.close()


def apply_wallet_change(username, amount, kind, description, counterparty=""):
    """Atomically adjust the demo wallet and append a bank ledger entry."""
    connection = _open_users_database()
    try:
        with connection:
            row = connection.execute(
                "SELECT balance FROM accounts WHERE username=?", (username,)).fetchone()
            if row is None:
                raise ValueError("The signed-in account could not be found.")
            balance = float(row[0])
            amount = round(float(amount), 2)
            if not math.isfinite(amount) or amount == 0:
                raise ValueError("Enter a valid amount greater than zero.")
            if balance + amount < -0.0001:
                raise ValueError("There are not enough funds in the demo wallet.")
            new_balance = round(balance + amount, 2)
            connection.execute("UPDATE accounts SET balance=? WHERE username=?",
                               (new_balance, username))
            connection.execute(
                """INSERT INTO marketplace_transactions
                   (username, kind, amount, description, counterparty, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, kind, amount, description, counterparty,
                 datetime.datetime.now().isoformat(timespec="seconds")))
        return new_balance
    except sqlite3.Error as exc:
        raise OSError(f"Could not update the demo wallet: {exc}") from exc
    finally:
        connection.close()


def process_npc_marketplace_purchase():
    """Simulate one NPC purchase, updating listing stock and seller wallet together."""
    connection = _open_users_database()
    try:
        with connection:
            listings = connection.execute(
                """SELECT listing_id, seller_username, name, price, stock
                   FROM marketplace_listings WHERE active=1 AND stock>0""").fetchall()
            if not listings:
                return None
            listing_id, seller, name, price, stock = random.choice(listings)
            quantity = random.randint(1, min(int(stock), 3))
            amount = round(float(price) * quantity, 2)
            updated = connection.execute(
                """UPDATE marketplace_listings
                   SET stock=stock-?, sales_count=sales_count+?
                   WHERE listing_id=? AND active=1 AND stock>=?""",
                (quantity, quantity, listing_id, quantity))
            if updated.rowcount != 1:
                return None
            seller_row = connection.execute(
                "SELECT balance FROM accounts WHERE username=?", (seller,)).fetchone()
            if seller_row is None:
                raise ValueError("The seller account for this listing no longer exists.")
            new_balance = round(float(seller_row[0]) + amount, 2)
            connection.execute("UPDATE accounts SET balance=? WHERE username=?",
                               (new_balance, seller))
            buyer_name = random.choice(("Avery", "Jordan", "Riley", "Casey", "Morgan", "Taylor"))
            buyer = f"{buyer_name}-{random.randint(100, 999)}"
            connection.execute(
                """INSERT INTO marketplace_transactions
                   (username, kind, amount, description, counterparty, created_at)
                   VALUES (?, 'NPC sale', ?, ?, ?, ?)""",
                (seller, amount, f"Sold {quantity} × {name}", buyer,
                 datetime.datetime.now().isoformat(timespec="seconds")))
        return {"listing_id": listing_id, "seller": seller, "name": name,
                "quantity": quantity, "amount": amount, "buyer": buyer,
                "balance": new_balance}
    except sqlite3.Error as exc:
        raise OSError(f"Could not complete the simulated NPC sale: {exc}") from exc
    finally:
        connection.close()


def set_marketplace_listing_active(listing_id, seller_username):
    connection = _open_users_database()
    try:
        with connection:
            row = connection.execute(
                "SELECT active FROM marketplace_listings WHERE listing_id=? AND seller_username=?",
                (listing_id, seller_username)).fetchone()
            if row is None:
                raise ValueError("That listing could not be found for this account.")
            next_state = 0 if row[0] else 1
            cursor = connection.execute(
                "UPDATE marketplace_listings SET active=? WHERE listing_id=? AND seller_username=?",
                (next_state, listing_id, seller_username))
            if cursor.rowcount != 1:
                raise ValueError("The listing status could not be changed.")
        return bool(next_state)
    except sqlite3.Error as exc:
        raise OSError(f"Could not update listing status: {exc}") from exc
    finally:
        connection.close()


def process_marketplace_checkout(username, cart, discount):
    """Charge the buyer and credit seller wallets in one SQLite transaction."""
    connection = _open_users_database()
    order_id = "ORD-" + uuid.uuid4().hex[:10].upper()
    try:
        with connection:
            buyer_row = connection.execute(
                "SELECT balance, orders_json FROM accounts WHERE username=?", (username,)).fetchone()
            if buyer_row is None:
                raise ValueError("The buyer account could not be found.")
            balance, orders_json = float(buyer_row[0]), buyer_row[1]
            order_items = []
            listing_updates = []
            subtotal = 0.0
            for item in cart:
                product = item["product"]
                quantity = int(item["qty"])
                if quantity < 1:
                    raise ValueError("Cart quantity is invalid.")
                listing_id = product.get("_listing_id")
                seller = None
                if listing_id:
                    listing_row = connection.execute(
                        """SELECT seller_username, name, price, stock, active
                           FROM marketplace_listings WHERE listing_id=?""", (listing_id,)).fetchone()
                    if listing_row is None:
                        raise ValueError(f"{product.get('name', 'A listing')} is no longer available.")
                    seller, name, price, stock, active = listing_row
                    if not active or int(stock) < quantity:
                        raise ValueError(f"Not enough stock remains for {name}.")
                    if str(seller).casefold() == username.casefold():
                        raise ValueError("You cannot purchase your own listing.")
                    listing_updates.append((listing_id, seller, name, float(price), quantity))
                else:
                    name, price = str(product["name"]), float(product["price"])
                line_subtotal = round(price * quantity, 2)
                subtotal += line_subtotal
                order_items.append({"name": name, "qty": quantity, "price": price,
                                    "seller": seller or "Tkinter OS Store"})

            discount = min(1.0, max(0.0, float(discount)))
            total = round(subtotal * (1.0 - discount), 2)
            if balance + 0.0001 < total:
                raise ValueError(f"Insufficient wallet balance. Need ${total:,.2f}; available ${balance:,.2f}.")
            orders = _deserialize_account_data(orders_json, "orders")
            if not isinstance(orders, list):
                raise ValueError("The saved order history is invalid.")

            for listing_id, seller, name, price, quantity in listing_updates:
                updated = connection.execute(
                    """UPDATE marketplace_listings
                       SET stock=stock-?, sales_count=sales_count+?
                       WHERE listing_id=? AND active=1 AND stock>=?""",
                    (quantity, quantity, listing_id, quantity))
                if updated.rowcount != 1:
                    raise ValueError(f"Stock changed while checking out {name}. Please review your cart.")
                seller_amount = round(price * quantity * (1.0 - discount), 2)
                seller_balance = connection.execute(
                    "SELECT balance FROM accounts WHERE username=?", (seller,)).fetchone()
                if seller_balance is None:
                    raise ValueError(f"The seller account for {name} could not be found.")
                connection.execute("UPDATE accounts SET balance=? WHERE username=?",
                                   (round(float(seller_balance[0]) + seller_amount, 2), seller))
                connection.execute(
                    """INSERT INTO marketplace_transactions
                       (username, kind, amount, description, counterparty, created_at)
                       VALUES (?, 'Product sale', ?, ?, ?, ?)""",
                    (seller, seller_amount, f"Sold {quantity} × {name}", username,
                     datetime.datetime.now().isoformat(timespec="seconds")))

            order = {"id": order_id, "items": order_items, "total": total,
                     "status": "Processing", "time": datetime.datetime.now().isoformat()}
            orders.append(order)
            connection.execute("UPDATE accounts SET balance=?, orders_json=? WHERE username=?",
                               (round(balance - total, 2), _serialize_account_data(orders, "orders"), username))
            connection.execute(
                """INSERT INTO marketplace_transactions
                   (username, kind, amount, description, counterparty, created_at)
                   VALUES (?, 'Purchase', ?, ?, 'Tkinter OS Store', ?)""",
                (username, -total, f"Order {order_id}",
                 datetime.datetime.now().isoformat(timespec="seconds")))
        return order, round(balance - total, 2)
    except sqlite3.Error as exc:
        raise OSError(f"Could not complete checkout: {exc}") from exc
    finally:
        connection.close()

def login_screen():
    global current_user
    if current_user:   # Existing session is already active.
        open_amazon(current_user)
        return

    login_win = tk.Toplevel(root)
    login_win.title("Amazon Login")
    login_win.geometry("400x300")
    login_win.configure(bg=UI["background"])

    tk.Label(login_win, text="Username").pack(pady=5)
    user_entry = tk.Entry(login_win)
    user_entry.pack(pady=5)

    tk.Label(login_win, text="Password").pack(pady=5)
    pass_entry = tk.Entry(login_win, show="*")
    pass_entry.pack(pady=5)

    def login():
        global current_user
        users = load_users()
        u, password = user_entry.get().strip(), pass_entry.get()
        if not u:
            messagebox.showwarning("Login", "Enter your username.", parent=login_win)
            return
        if len(password) > 128:
            messagebox.showwarning("Login", "Password is too long.", parent=login_win)
            return
        lock_key = u.casefold()[:64]
        if boot_settings.get("account_lockout_enabled", True):
            attempt = LOGIN_ATTEMPTS.get(lock_key, {})
            remaining = attempt.get("locked_until", 0) - time.monotonic()
            if remaining > 0:
                messagebox.showwarning("Sign-in temporarily locked",
                                       f"Try again in {int(remaining + 0.99)} seconds.",
                                       parent=login_win)
                return
        user_key = next((saved for saved in users
                         if isinstance(saved, str) and saved.casefold() == u.casefold()), None)
        record = users.get(user_key, {}) if user_key is not None else {}
        if not isinstance(record, dict):
            record = {}
        valid = False
        if record.get("password_hash") and record.get("password_salt"):
            try:
                salt, digest = hash_password(password, record["password_salt"])
                valid = hmac.compare_digest(digest, str(record["password_hash"]))
            except (TypeError, ValueError):
                valid = False
        elif "password" in record:
            stored_password = str(record.get("password", ""))
            valid = hmac.compare_digest(stored_password.encode("utf-8"), password.encode("utf-8"))
            if valid:
                salt, digest = hash_password(password)
                record["password_salt"] = salt
                record["password_hash"] = digest
                record.pop("password", None)
                save_users(users)
        if valid:
            LOGIN_ATTEMPTS.pop(lock_key, None)
            current_user = user_key
            login_win.destroy()
            open_amazon(user_key)
        else:
            if boot_settings.get("account_lockout_enabled", True):
                failed = LOGIN_ATTEMPTS.get(lock_key, {}).get("failures", 0) + 1
                if failed >= LOGIN_FAILURE_LIMIT:
                    LOGIN_ATTEMPTS[lock_key] = {
                        "failures": 0,
                        "locked_until": time.monotonic() + LOGIN_LOCKOUT_SECONDS,
                    }
                    messagebox.showwarning(
                        "Sign-in temporarily locked",
                        f"Too many failed attempts. Try again in {LOGIN_LOCKOUT_SECONDS} seconds.",
                        parent=login_win)
                else:
                    LOGIN_ATTEMPTS[lock_key] = {"failures": failed, "locked_until": 0}
                    messagebox.showwarning("Login Failed", "Invalid credentials", parent=login_win)
            else:
                LOGIN_ATTEMPTS.pop(lock_key, None)
                messagebox.showwarning("Login Failed", "Invalid credentials", parent=login_win)

    def register():
        users = load_users()
        u, password = user_entry.get().strip(), pass_entry.get()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", u):
            messagebox.showwarning("Registration",
                "Use a 3–32 character username with letters, numbers, dots, dashes, or underscores.",
                parent=login_win)
            return
        if len(password) < 12:
            messagebox.showwarning("Registration", "Use a password with at least 12 characters.", parent=login_win)
            return
        if len(password) > 128:
            messagebox.showwarning("Registration", "Passwords can be at most 128 characters.", parent=login_win)
            return
        confirmation = simpledialog.askstring(
            "Registration", "Confirm the new password:", show="*", parent=login_win)
        if confirmation is None:
            return
        if not hmac.compare_digest(password.encode("utf-8"), confirmation.encode("utf-8")):
            messagebox.showwarning("Registration", "The passwords do not match.", parent=login_win)
            return
        if any(isinstance(existing, str) and existing.casefold() == u.casefold()
               for existing in users):
            messagebox.showwarning("Error", "User already exists", parent=login_win)
            return
        salt, digest = hash_password(password)
        users[u] = {"password_salt": salt, "password_hash": digest,
                    "balance": 1000, "cards": [], "orders": [], "wishlist": []}
        try:
            save_users(users)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Registration", f"Could not save the account: {exc}", parent=login_win)
            return
        messagebox.showinfo("Registered", "Account created successfully!", parent=login_win)

    tk.Button(login_win, text="Login", command=login).pack(pady=10)
    tk.Button(login_win, text="Register", command=register).pack(pady=5)


def unlock_desktop_for_recovery():
    """Unlock only the simulated desktop as Guest, without signing in an account."""
    global current_user, desktop_authenticated, desktop_user
    if desktop_authenticated:
        return False
    panel = desktop_login_gate.get("panel")
    if panel is None or not panel.winfo_exists():
        return False
    startup = desktop_login_gate.get("startup", False)
    current_user = None
    desktop_user = None
    desktop_authenticated = True
    panel.destroy()
    desktop_login_gate.update(panel=None, startup=False)
    if startup and boot_state.get("booting") and not boot_state.get("setup_open"):
        boot_state["advance_id"] = root.after(BOOT_TICK_MS, advance_boot)
    return True


# These are virtual volumes for the recovery-console demo. Formatting them never
# accesses or changes Windows drives or the user's files.
SIMULATED_RECOVERY_VOLUMES = {
    "System volume (C:) - 64 GB": {"filesystem": "NTFS", "label": "TkOS",
                                    "allocation": "Default", "quick": True,
                                    "verify": False, "compression": False},
    "Data volume (D:) - 128 GB": {"filesystem": "exFAT", "label": "Data",
                                  "allocation": "Default", "quick": True,
                                  "verify": False, "compression": False},
}

def open_project_recovery_console(event=None):
    """Show a small allowlisted command prompt while the app desktop is locked."""
    global recovery_console_window
    if desktop_authenticated:
        return None
    if not boot_settings.get("recovery_console_enabled", True):
        return "break" if event else None
    if recovery_console_window is not None:
        try:
            if recovery_console_window.winfo_exists():
                recovery_console_window.lift()
                recovery_console_window.focus_force()
                return "break"
        except tk.TclError:
            pass
        recovery_console_window = None

    console = tk.Toplevel(root)
    recovery_console_window = console
    console.title("Tkinter OS Recovery Console")
    console.geometry("650x360")
    console.minsize(500, 280)
    console.configure(bg="#101827")
    console.transient(root)

    output = tk.Text(console, bg="#080d14", fg="#c7f9cc", insertbackground="white",
                     font=("Consolas", 10), wrap="word", height=14, state="disabled")
    output.pack(fill="both", expand=True, padx=12, pady=(12, 6))
    command_entry = ttk.Entry(console)
    command_entry.pack(fill="x", padx=12, pady=(0, 12))

    def write_line(text):
        output.configure(state="normal")
        output.insert("end", text + "\n")
        output.see("end")
        output.configure(state="disabled")

    def open_format_options():
        """Open options for formatting a virtual volume in this demo only."""
        dialog = tk.Toplevel(console)
        dialog.title("Simulated Disk Format Options")
        dialog.geometry("490x560")
        dialog.minsize(450, 520)
        dialog.configure(bg=UI["background"])
        dialog.transient(console)

        tk.Label(dialog, text="Format a simulated volume",
                 font=("Segoe UI", 17, "bold"), bg=UI["background"],
                 fg=UI["text"]).pack(anchor="w", padx=20, pady=(18, 4))
        tk.Label(dialog,
                 text="These are virtual drives for Tkinter OS. This will not format a Windows drive or change your files.",
                 wraplength=440, justify="left", bg=UI["background"],
                 fg=UI["muted"]).pack(anchor="w", padx=20, pady=(0, 14))

        form = ttk.Frame(dialog, padding=(20, 0, 20, 8))
        form.pack(fill="both", expand=True)
        disk_var = tk.StringVar(value=next(iter(SIMULATED_RECOVERY_VOLUMES)))
        filesystem_var = tk.StringVar(value="NTFS")
        allocation_var = tk.StringVar(value="Default")
        label_var = tk.StringVar()
        quick_var = tk.BooleanVar(value=True)
        verify_var = tk.BooleanVar(value=False)
        compression_var = tk.BooleanVar(value=False)

        ttk.Label(form, text="Virtual volume").grid(row=0, column=0, sticky="w", pady=(0, 4))
        disk_box = ttk.Combobox(form, textvariable=disk_var,
                                values=tuple(SIMULATED_RECOVERY_VOLUMES),
                                state="readonly", width=34)
        disk_box.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        ttk.Label(form, text="File system").grid(row=2, column=0, sticky="w", pady=(0, 4))
        filesystem_box = ttk.Combobox(form, textvariable=filesystem_var,
                                      values=("NTFS", "FAT32", "exFAT"),
                                      state="readonly", width=20)
        filesystem_box.grid(row=3, column=0, sticky="w", pady=(0, 12))

        ttk.Label(form, text="Allocation unit size").grid(row=4, column=0, sticky="w", pady=(0, 4))
        allocation_box = ttk.Combobox(
            form, textvariable=allocation_var,
            values=("Default", "4 KB", "8 KB", "16 KB", "32 KB", "64 KB"),
            state="readonly", width=20)
        allocation_box.grid(row=5, column=0, sticky="w", pady=(0, 12))

        ttk.Label(form, text="Volume label (up to 32 characters)").grid(
            row=6, column=0, sticky="w", pady=(0, 4))
        label_entry = ttk.Entry(form, textvariable=label_var, width=38)
        label_entry.grid(row=7, column=0, sticky="ew", pady=(0, 12))

        options = ttk.LabelFrame(form, text="Format options", padding=10)
        options.grid(row=8, column=0, sticky="ew", pady=(0, 10))
        ttk.Checkbutton(options, text="Quick format (clear the virtual volume metadata only)",
                        variable=quick_var).pack(anchor="w", pady=3)
        ttk.Checkbutton(options, text="Verify the volume after formatting",
                        variable=verify_var).pack(anchor="w", pady=3)
        compression_box = ttk.Checkbutton(
            options, text="Enable file compression (NTFS only)",
            variable=compression_var)
        compression_box.pack(anchor="w", pady=3)

        def sync_volume_options(*_args):
            saved = SIMULATED_RECOVERY_VOLUMES.get(disk_var.get(), {})
            filesystem_var.set(saved.get("filesystem", "NTFS"))
            allocation_var.set(saved.get("allocation", "Default"))
            label_var.set(saved.get("label", ""))
            quick_var.set(saved.get("quick", True))
            verify_var.set(saved.get("verify", False))
            compression_var.set(saved.get("compression", False))

        def sync_compression_option(*_args):
            if filesystem_var.get() == "NTFS":
                compression_box.state(("!disabled",))
            else:
                compression_var.set(False)
                compression_box.state(("disabled",))

        disk_var.trace_add("write", sync_volume_options)
        filesystem_var.trace_add("write", sync_compression_option)
        sync_volume_options()
        sync_compression_option()
        form.columnconfigure(0, weight=1)

        def cancel_format():
            if dialog.winfo_exists():
                dialog.destroy()
            write_line("Simulated disk format cancelled.")
            command_entry.focus_set()

        def apply_format():
            volume = disk_var.get()
            filesystem = filesystem_var.get()
            allocation = allocation_var.get()
            label = label_var.get().strip()
            if volume not in SIMULATED_RECOVERY_VOLUMES:
                messagebox.showwarning("Format options", "Choose a virtual volume.", parent=dialog)
                return
            if filesystem not in ("NTFS", "FAT32", "exFAT"):
                messagebox.showwarning("Format options", "Choose a supported file system.", parent=dialog)
                return
            if allocation not in ("Default", "4 KB", "8 KB", "16 KB", "32 KB", "64 KB"):
                messagebox.showwarning("Format options", "Choose a valid allocation unit size.", parent=dialog)
                return
            if len(label) > 32 or any(char in label for char in '\\/:*?"<>|'):
                messagebox.showwarning(
                    "Format options",
                    "The volume label must be 32 characters or fewer and cannot contain \\/:*?\"<>|.",
                    parent=dialog)
                return

            quick = quick_var.get()
            verify = verify_var.get()
            compression = compression_var.get() if filesystem == "NTFS" else False
            method = "Quick format" if quick else "Full format"
            answer = messagebox.askyesno(
                "Confirm simulated format",
                f"Apply these settings to {volume}?\n\n"
                f"File system: {filesystem}\n"
                f"Method: {method}\n"
                f"Allocation unit: {allocation}\n"
                f"Volume label: {label or '(none)'}\n\n"
                "This is a simulation. No Windows drive or real files will be changed.",
                parent=dialog)
            if not answer:
                return

            SIMULATED_RECOVERY_VOLUMES[volume].update({
                "filesystem": filesystem,
                "allocation": allocation,
                "label": label,
                "quick": quick,
                "verify": verify,
                "compression": compression,
            })
            details = [filesystem, method, f"allocation {allocation}",
                       f"label {label or '(none)'}",
                       "verification on" if verify else "verification off"]
            if compression:
                details.append("compression on")
            write_line(f"Simulated format complete for {volume}: " + ", ".join(details) + ".")
            dialog.destroy()
            command_entry.focus_set()

        buttons = ttk.Frame(dialog, padding=(20, 0, 20, 16))
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Cancel", command=cancel_format).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Format", style="Accent.TButton",
                   command=apply_format).pack(side="right")
        dialog.protocol("WM_DELETE_WINDOW", cancel_format)
        dialog.grab_set()
        dialog.lift()
        label_entry.focus_set()

    def close_console():
        global recovery_console_window
        if recovery_console_window is console:
            recovery_console_window = None
        console.destroy()

    def run_project_command(event=None):
        command = command_entry.get().strip().casefold()
        command_entry.delete(0, "end")
        write_line(f"> {command}")
        if command in ("help", "?"):
            write_line("Available commands:")
            write_line("  help          Show this list")
            write_line("  format-disk   Open simulated disk formatting options")
            write_line("  tkos-unlock   Open the simulated desktop in Guest/Recovery mode")
            write_line("  exit          Close this console")
        elif command == "exit":
            close_console()
        elif command == "format-disk":
            write_line("Opening virtual disk format options. No real drives will be changed.")
            open_format_options()
        elif command == "tkos-unlock":
            approved = messagebox.askyesno(
                "Guest / Recovery mode",
                "Unlock this app's simulated desktop as Guest? This does not sign in to or reveal any named account.\n\n"
                "Use the normal username and password to access account-specific data.",
                parent=console)
            if approved and unlock_desktop_for_recovery():
                write_line("Desktop unlocked in Guest/Recovery mode. Named accounts remain signed out.")
                console.after(700, close_console)
            elif approved:
                write_line("The sign-in screen is no longer available. Close and reopen the console.")
            else:
                write_line("Unlock cancelled.")
        elif command:
            write_line("Command not recognized. Enter 'help' for available project commands.")
        return "break" if event else None

    console.protocol("WM_DELETE_WINDOW", close_console)
    write_line("Tkinter OS project recovery console")
    write_line("This accepts only the listed project commands; it does not run Windows commands or Python code.")
    write_line("Enter 'help' to see commands.")
    command_entry.bind("<Return>", run_project_command)
    command_entry.focus_set()
    return "break"


# Wallpapers are separate files in the project folder, not in app data.
SCREEN_WALLPAPER_DIR = os.path.join(PROJECT_DIRECTORY, "wallpapers")
os.makedirs(SCREEN_WALLPAPER_DIR, exist_ok=True)

def screen_wallpaper_path(kind):
    if kind not in ("boot", "login"):
        raise ValueError("Unknown screen")
    for extension in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        candidate = os.path.join(SCREEN_WALLPAPER_DIR, kind + extension)
        if os.path.isfile(candidate):
            return candidate
    return os.path.join(SCREEN_WALLPAPER_DIR, kind + ".png")

def set_screen_wallpaper(kind, source_path):
    """Copy an image into the project's separate wallpapers folder."""
    if kind not in ("boot", "login"):
        raise ValueError("Unknown screen")
    with Image.open(source_path) as image:
        if image.width * image.height > 50_000_000:
            raise ValueError("Choose an image smaller than 50 megapixels.")
        converted = image.convert("RGB")
        destination = os.path.join(SCREEN_WALLPAPER_DIR, kind + ".png")
        temporary = destination + ".tmp.png"
        try:
            converted.save(temporary, format="PNG")
            os.replace(temporary, destination)
            for extension in (".jpg", ".jpeg", ".webp", ".bmp"):
                other = os.path.join(SCREEN_WALLPAPER_DIR, kind + extension)
                if os.path.isfile(other):
                    os.remove(other)
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)

def clear_screen_wallpaper(kind):
    if kind not in ("boot", "login"):
        raise ValueError("Unknown screen")
    for extension in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        path = os.path.join(SCREEN_WALLPAPER_DIR, kind + extension)
        if os.path.isfile(path):
            os.remove(path)

def attach_screen_wallpaper(parent, kind):
    """Place a cover-cropped background behind other widgets; update on resize."""
    path = screen_wallpaper_path(kind)
    if not os.path.isfile(path):
        return None
    try:
        with Image.open(path) as image:
            source = image.convert("RGB")
    except (OSError, ValueError):
        return None
    background = tk.Label(parent, borderwidth=0, highlightthickness=0)
    background.place(x=0, y=0, relwidth=1, relheight=1)
    background.lower()
    pending = {"job": None, "size": None}
    def render():
        pending["job"] = None
        if not background.winfo_exists():
            return
        width, height = max(1, parent.winfo_width()), max(1, parent.winfo_height())
        if pending["size"] == (width, height):
            return
        from PIL import ImageOps
        picture = ImageTk.PhotoImage(ImageOps.fit(source, (width, height),
                                                  method=Image.Resampling.LANCZOS))
        background.configure(image=picture)
        background.image = picture
        pending["size"] = (width, height)
    def schedule(event=None):
        if pending["job"] is not None:
            parent.after_cancel(pending["job"])
        pending["job"] = parent.after(100, render)
    parent.bind("<Configure>", schedule, add="+")
    schedule()
    return background

def desktop_login_screen(startup=False):
    """Cover the simulated desktop until an app-local account signs in."""
    panel = tk.Frame(root, bg="#101827")
    desktop_login_gate.update(panel=panel, startup=startup)
    panel.place(relwidth=1, relheight=1)
    panel.lift()
    attach_screen_wallpaper(panel, "login")
    card = tk.Frame(panel, bg=UI["surface"], padx=34, pady=28,
                    highlightthickness=1, highlightbackground=UI["border"])
    card.place(relx=0.5, rely=0.48, anchor="center")
    add_logo(card, UI["surface"])
    tk.Label(card, text="Tkinter OS", font=("Segoe UI", 24, "bold"),
             bg=UI["surface"], fg=UI["text"]).pack(pady=(0, 3))
    tk.Label(card, text="Sign in to unlock this app's desktop",
             bg=UI["surface"], fg=UI["muted"]).pack(pady=(0, 16))
    username_entry = ttk.Entry(card, width=34)
    username_entry.pack(fill="x", pady=5, ipady=3)
    username_entry.insert(0, "Username")
    password_entry = ttk.Entry(card, width=34, show="*")
    password_entry.pack(fill="x", pady=5, ipady=3)

    try:
        users_present = bool(load_users())
    except Exception:
        users_present = True
    hint = "Use your existing app account." if users_present else "First use? Create a local app account below."
    tk.Label(card, text=hint, bg=UI["surface"], fg=UI["muted"]).pack(pady=(6, 10))
    recovery_hint = ("Press F5 for project recovery commands (Guest mode only)."
                     if boot_settings.get("recovery_console_enabled", True)
                     else "F5 recovery tools are disabled by the current security profile.")
    tk.Label(card, text=recovery_hint, bg=UI["surface"], fg=UI["muted"]).pack(pady=(0, 6))

    def finish_sign_in(user_key):
        global current_user, desktop_authenticated, desktop_user, recovery_console_window
        current_user = user_key
        desktop_user = user_key
        desktop_authenticated = True
        panel.destroy()
        desktop_login_gate.update(panel=None, startup=False)
        if recovery_console_window is not None:
            try:
                recovery_console_window.destroy()
            except tk.TclError:
                pass
            recovery_console_window = None
        if startup and boot_state.get("booting") and not boot_state.get("setup_open"):
            boot_state["advance_id"] = root.after(BOOT_TICK_MS, advance_boot)

    def authenticate(event=None):
        username, password = username_entry.get().strip(), password_entry.get()
        if username == "Username":
            username = ""
        if not username or len(password) > 128:
            messagebox.showwarning("Sign in", "Enter a username and a password of at most 128 characters.", parent=panel)
            return "break" if event else None
        lock_key = username.casefold()[:64]
        if boot_settings.get("account_lockout_enabled", True):
            attempt = LOGIN_ATTEMPTS.get(lock_key, {})
            remaining = attempt.get("locked_until", 0) - time.monotonic()
            if remaining > 0:
                messagebox.showwarning("Sign-in temporarily locked",
                                       f"Try again in {int(remaining + 0.99)} seconds.", parent=panel)
                return "break" if event else None
        try:
            users = load_users()
        except Exception as exc:
            messagebox.showerror("Sign in", f"Could not read local accounts: {exc}", parent=panel)
            return "break" if event else None
        user_key = next((saved for saved in users if isinstance(saved, str)
                         and saved.casefold() == username.casefold()), None)
        record = users.get(user_key, {}) if user_key else {}
        valid = False
        if isinstance(record, dict):
            if record.get("password_hash") and record.get("password_salt"):
                try:
                    _, digest = hash_password(password, record["password_salt"])
                    valid = hmac.compare_digest(digest, str(record["password_hash"]))
                except (TypeError, ValueError):
                    valid = False
            elif "password" in record:
                valid = hmac.compare_digest(str(record.get("password", "")).encode("utf-8"),
                                            password.encode("utf-8"))
                if valid:
                    salt, digest = hash_password(password)
                    record["password_salt"], record["password_hash"] = salt, digest
                    record.pop("password", None)
                    try:
                        save_users(users)
                    except OSError as exc:
                        messagebox.showwarning("Account migration", f"Signed in, but could not update the saved password hash: {exc}", parent=panel)
        if valid and user_key:
            LOGIN_ATTEMPTS.pop(lock_key, None)
            finish_sign_in(user_key)
        else:
            if boot_settings.get("account_lockout_enabled", True):
                failed = LOGIN_ATTEMPTS.get(lock_key, {}).get("failures", 0) + 1
                if failed >= LOGIN_FAILURE_LIMIT:
                    LOGIN_ATTEMPTS[lock_key] = {"failures": 0,
                                                "locked_until": time.monotonic() + LOGIN_LOCKOUT_SECONDS}
                    message = f"Too many failed attempts. Try again in {LOGIN_LOCKOUT_SECONDS} seconds."
                else:
                    LOGIN_ATTEMPTS[lock_key] = {"failures": failed, "locked_until": 0}
                    message = "Invalid username or password."
            else:
                LOGIN_ATTEMPTS.pop(lock_key, None)
                message = "Invalid username or password."
            messagebox.showwarning("Sign-in failed", message, parent=panel)
        return "break" if event else None

    def register(event=None):
        """Offer first-user creation at startup without allowing anonymous extra accounts."""
        try:
            existing_users = load_users()
        except (OSError, ValueError, TypeError) as exc:
            messagebox.showerror("Create account", f"Could not read accounts: {exc}", parent=panel)
            return "break" if event else None
        if existing_users:
            messagebox.showinfo("Create account",
                "An account already exists. Sign in and use Security Center > Add user.", parent=panel)
            return "break" if event else None
        username, password = username_entry.get().strip(), password_entry.get()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{3,32}", username):
            messagebox.showwarning("Create account",
                "Use 3-32 letters, numbers, dots, dashes or underscores for the username.", parent=panel)
            return "break" if event else None
        if not 12 <= len(password) <= 128:
            messagebox.showwarning("Create account", "Use a password of 12-128 characters.", parent=panel)
            return "break" if event else None
        confirmation = simpledialog.askstring("Create account", "Confirm password:",
                                              show="*", parent=panel)
        if confirmation is None:
            return "break" if event else None
        if not hmac.compare_digest(password.encode("utf-8"), confirmation.encode("utf-8")):
            messagebox.showwarning("Create account", "Passwords do not match.", parent=panel)
            return "break" if event else None
        try:
            salt, digest = hash_password(password)
            # An atomic first-account insert avoids overwriting existing profiles.
            connection = _open_users_database()
            try:
                with connection:
                    if connection.execute("SELECT 1 FROM accounts LIMIT 1").fetchone():
                        raise ValueError("An account already exists. Sign in to add more users.")
                    connection.execute(
                        "INSERT INTO accounts (username, password_salt, password_hash) VALUES (?, ?, ?)",
                        (username, salt, digest))
            finally:
                connection.close()
        except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
            messagebox.showerror("Create account", f"Could not create account: {exc}", parent=panel)
            return "break" if event else None
        messagebox.showinfo("Account created", "Your account is ready.", parent=panel)
        finish_sign_in(username)
        return "break" if event else None

    button_row = tk.Frame(card, bg=UI["surface"])
    button_row.pack(fill="x", pady=(8, 0))
    ttk.Button(button_row, text="Sign in", style="Accent.TButton",
               command=authenticate).pack(side="left", expand=True, fill="x", padx=(0, 5))
    ttk.Button(button_row, text="Create new user", command=register).pack(
        side="left", expand=True, fill="x", padx=(5, 0))
    if users_present:
        tk.Label(card, text="Additional users require sign-in: Security Center > Add user.",
                 bg=UI["surface"], fg=UI["muted"]).pack(pady=(10, 0))
    username_entry.bind("<FocusIn>", lambda _event: username_entry.delete(0, tk.END)
                        if username_entry.get() == "Username" else None)
    password_entry.bind("<Return>", authenticate)
    username_entry.focus_set()


def lock_desktop():
    """Close open app windows and return to the app-local sign-in screen."""
    global current_user, desktop_authenticated, desktop_user
    if not desktop_authenticated:
        return
    if not messagebox.askyesno("Lock desktop", "Close open app windows and lock this desktop?", parent=root):
        return
    close_nswift_installer()
    for child in root.winfo_children():
        if isinstance(child, tk.Toplevel):
            try:
                child.destroy()
            except tk.TclError:
                pass
    current_user = None
    desktop_user = None
    desktop_authenticated = False
    desktop_login_screen(startup=False)

# --- Context Menu (Right Click) ---
def show_context_menu(event=None):
    if event is None:
        return
    menu = tk.Menu(root, tearoff=0)
    menu.configure(bg=UI["surface"], fg=UI["text"], activebackground="#e7efff",
                   activeforeground=UI["accent"], borderwidth=0, relief="flat")
    menu.add_command(label="Refresh", command=lambda: (root.update_idletasks(), queue_wallpaper_resize()))
    menu.add_separator()
    menu.add_command(label="Arrange icons", command=arrange_icons)
    menu.add_command(label="Large / small icons", command=toggle_icon_size)
    menu.add_separator()
    menu.add_command(label="Display settings", command=open_settings)
    menu.add_command(label="File Explorer", command=open_file_explorer)
    menu.add_separator()
    menu.add_command(label="Run app…", command=open_run)
    menu.add_command(label="Project Shell", command=open_cmd)
    menu.add_command(label="Security Center", command=open_security_center)
    menu.add_command(label="App Store", command=login_screen)
    menu.post(event.x_root, event.y_root)

def open_settings():
    settings_win = tk.Toplevel(root)
    settings_win.title("Settings")
    settings_win.geometry("860x560")
    settings_win.minsize(720, 480)
    settings_win.configure(bg=UI["background"])
    setup_theme(settings_win)

    heading = tk.Frame(settings_win, bg=UI["background"])
    heading.pack(fill="x", padx=22, pady=(18, 8))
    tk.Label(heading, text="Settings", font=("Segoe UI", 22, "bold"),
             bg=UI["background"], fg=UI["text"]).pack(anchor="w")
    tk.Label(heading, text="Personalize this desktop and manage your local account.",
             font=("Segoe UI", 9), bg=UI["background"], fg=UI["muted"]).pack(
                 anchor="w", pady=(2, 0))

    notebook = ttk.Notebook(settings_win)
    notebook.pack(fill="both", expand=True, padx=18, pady=(8, 18))

    # --- Personalization Tab ---
    personalize_tab = tk.Frame(notebook, bg="white")
    notebook.add(personalize_tab, text="Personalization")

    def change_wallpaper():
        global wallpaper_source
        file_path = filedialog.askopenfilename(
            title="Choose Wallpaper",
            filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")]
        )
        if file_path:
            try:
                wallpaper_source = Image.open(file_path).convert("RGB")
                atomic_write_json(os.path.join(APP_DATA_DIRECTORY, "wallpaper_config.json"),
                                  {"wallpaper": file_path}, indent=2)
                queue_wallpaper_resize()
            except (OSError, ValueError) as exc:
                messagebox.showerror("Wallpaper", f"Could not load this image: {exc}", parent=settings_win)

    tk.Label(personalize_tab, text="Choose a picture for the desktop background.",
             bg="white", fg=UI["muted"]).pack(anchor="w", padx=24, pady=(24, 8))
    ttk.Button(personalize_tab, text="Change wallpaper", command=change_wallpaper).pack(
        anchor="w", padx=24, pady=8)

    tk.Label(personalize_tab, text="Boot and sign-in wallpapers (separate images)",
             bg="white", fg=UI["text"], font=("Segoe UI", 11, "bold")).pack(
                 anchor="w", padx=24, pady=(18, 6))
    tk.Label(personalize_tab,
             text="Images are stored in the wallpapers folder beside this Python file. Changes appear next boot/sign-in.",
             bg="white", fg=UI["muted"]).pack(anchor="w", padx=24, pady=(0, 8))
    for kind, title in (("boot", "Boot screen"), ("login", "Username/password screen")):
        row = tk.Frame(personalize_tab, bg="white")
        row.pack(fill="x", padx=24, pady=5)
        tk.Label(row, text=title, bg="white", fg=UI["text"], width=27,
                 anchor="w").pack(side="left")
        def choose_screen_image(target=kind):
            selected = filedialog.askopenfilename(
                parent=settings_win, title=f"Choose {target} wallpaper",
                filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")])
            if selected:
                try:
                    set_screen_wallpaper(target, selected)
                    messagebox.showinfo("Wallpaper saved",
                        f"{target.capitalize()} wallpaper will appear next time that screen opens.",
                        parent=settings_win)
                except (OSError, ValueError) as exc:
                    messagebox.showerror("Wallpaper", str(exc), parent=settings_win)
        def clear_screen_image(target=kind):
            try:
                clear_screen_wallpaper(target)
            except FileNotFoundError:
                pass
            except OSError as exc:
                messagebox.showerror("Wallpaper", str(exc), parent=settings_win)
                return
            messagebox.showinfo("Wallpaper removed",
                f"Default {target} background will be used next time.", parent=settings_win)
        ttk.Button(row, text="Choose image", command=choose_screen_image).pack(side="left", padx=5)
        ttk.Button(row, text="Use default", command=clear_screen_image).pack(side="left", padx=5)

    # --- Theme Tab ---
    theme_tab = tk.Frame(notebook, bg="white")
    notebook.add(theme_tab, text="Theme")

    def change_theme_color():
        color = colorchooser.askcolor()[1]
        if color:
            UI["navy"] = color
            taskbar_button_style.update(bg=color, activebackground=color)
            taskbar.configure(bg=color)
            pending = list(taskbar.winfo_children())
            while pending:
                widget = pending.pop()
                pending.extend(widget.winfo_children())
                try:
                    widget.configure(bg=color, activebackground=color)
                except tk.TclError:
                    try:
                        widget.configure(bg=color)
                    except tk.TclError:
                        pass

    tk.Label(theme_tab, text="Choose the color used by the taskbar.",
             bg="white", fg=UI["muted"]).pack(anchor="w", padx=24, pady=(24, 8))
    ttk.Button(theme_tab, text="Change taskbar color", command=change_theme_color).pack(
        anchor="w", padx=24, pady=8)

    # --- System Tab ---
    system_tab = tk.Frame(notebook, bg="white")
    notebook.add(system_tab, text="System")

    tk.Label(system_tab, text="About this desktop", font=("Segoe UI", 15, "bold"),
             bg="white", fg=UI["text"]).pack(anchor="w", padx=24, pady=(24, 12))
    tk.Label(system_tab, text="Tkinter OS v2.0 · Windows-style desktop simulation",
             bg="white", fg=UI["text"]).pack(anchor="w", padx=24, pady=5)
    tk.Label(system_tab, text=f"Python version: {os.sys.version.split()[0]}",
             bg="white", fg=UI["muted"]).pack(anchor="w", padx=24, pady=5)
    tk.Label(system_tab, text="Power actions in this app only affect the simulated desktop.",
             bg="white", fg=UI["muted"]).pack(anchor="w", padx=24, pady=5)
    ttk.Button(system_tab, text="Device Manager", command=open_device_manager).pack(
        anchor="w", padx=24, pady=(12, 4))
    ttk.Button(system_tab, text="Power options", command=shutdown_mgr).pack(
        anchor="w", padx=24, pady=14)

    # --- Account Tab ---
    account_tab = tk.Frame(notebook, bg="white")
    notebook.add(account_tab, text="Account")
    signed_in_name = desktop_user or "Guest / Recovery session"
    tk.Label(account_tab, text=f"Current session: {signed_in_name}",
             font=("Segoe UI", 12, "bold"), bg="white", fg=UI["text"]).pack(
                 anchor="w", padx=24, pady=(24, 8))
    tk.Label(account_tab,
             text="Account passwords are stored as salted hashes in the local SQLite account database.",
             wraplength=580, justify="left", bg="white", fg=UI["muted"]).pack(
                 anchor="w", padx=24, pady=6)
    password_button = ttk.Button(account_tab, text="Change password",
                                 command=change_current_password)
    password_button.pack(anchor="w", padx=24, pady=14)
    if not desktop_user:
        password_button.state(["disabled"])


#Pyinfo32 function
def open_pyinfo32():
    info_win = tk.Toplevel(root)
    info_win.title("Python System Information (pyinfo32)")
    info_win.geometry("800x600")
    info_win.configure(bg="black")

    text = tk.Text(info_win, bg="black", fg="lime", font=("Consolas", 12))
    text.pack(fill="both", expand=True)

    system_info = f"""
------------------- SYSTEM SPECS -----------------------
Operating System : {platform.platform()}
Processor        : {platform.processor() or 'Unknown'}
Architecture     : {platform.machine()}
CPU threads      : {os.cpu_count() or 'Unknown'}
Python           : {sys.version.split()[0]}
--------------------------------------------------------
"""

    # Display info
    text.insert(tk.END, system_info)
    text.insert(tk.END, "\n--- End of pyinfo32 report ---")

# Snake game. The Tk after-loop keeps the rest of the desktop responsive.
def open_snake():
    cell = 20
    columns = rows = 25
    width, height = columns * cell, rows * cell
    window = tk.Toplevel(root)
    window.title("Snake Game")
    window.resizable(False, False)
    window.configure(bg="#101827")

    header = tk.Frame(window, bg="#101827")
    header.pack(fill="x", padx=12, pady=(10, 6))
    score_var = tk.StringVar(value="Score: 0")
    tk.Label(header, textvariable=score_var, font=("Segoe UI", 12, "bold"),
             bg="#101827", fg="white").pack(side="left")
    hint = tk.Label(header, text="Arrow keys or WASD · Esc to close",
                    font=("Segoe UI", 9), bg="#101827", fg="#b9c7df")
    hint.pack(side="right")

    canvas = tk.Canvas(window, width=width, height=height, bg="#0b1220",
                       highlightthickness=1, highlightbackground="#31415f")
    canvas.pack(padx=12, pady=(0, 12))
    game = {"snake": [], "direction": (1, 0), "next_direction": (1, 0),
            "food": None, "score": 0, "running": False, "after_id": None}

    def draw():
        canvas.delete("all")
        if game["food"] is not None:
            food_x, food_y = game["food"]
            canvas.create_oval(food_x * cell + 3, food_y * cell + 3,
                               (food_x + 1) * cell - 3, (food_y + 1) * cell - 3,
                               fill="#ef4444", outline="")
        for index, (x, y) in enumerate(game["snake"]):
            color = "#86efac" if index == 0 else "#22c55e"
            canvas.create_rectangle(x * cell + 1, y * cell + 1,
                                    (x + 1) * cell - 1, (y + 1) * cell - 1,
                                    fill=color, outline="#0b1220")

    def finish_game(message):
        game["running"] = False
        game["after_id"] = None
        canvas.create_rectangle(42, height // 2 - 42, width - 42, height // 2 + 42,
                                fill="#101827", outline="#31415f")
        canvas.create_text(width // 2, height // 2 - 12, text=message,
                           fill="white", font=("Segoe UI", 17, "bold"))
        canvas.create_text(width // 2, height // 2 + 18,
                           text=f"Final score: {game['score']} · Choose Restart to play again",
                           fill="#b9c7df", font=("Segoe UI", 10))

    def place_food():
        free_cells = [(x, y) for x in range(columns) for y in range(rows)
                      if (x, y) not in game["snake"]]
        return random.choice(free_cells) if free_cells else None

    def tick():
        game["after_id"] = None
        if not game["running"] or not window.winfo_exists():
            return
        game["direction"] = game["next_direction"]
        dx, dy = game["direction"]
        head_x, head_y = game["snake"][0]
        new_head = (head_x + dx, head_y + dy)
        eating = new_head == game["food"]
        collision_body = game["snake"] if eating else game["snake"][:-1]
        if (new_head[0] < 0 or new_head[0] >= columns or
                new_head[1] < 0 or new_head[1] >= rows or new_head in collision_body):
            finish_game("Game over")
            return
        game["snake"].insert(0, new_head)
        if eating:
            game["score"] += 1
            game["food"] = place_food()
            score_var.set(f"Score: {game['score']}")
            if game["food"] is None:
                draw()
                finish_game("You win!")
                return
        else:
            game["snake"].pop()
        draw()
        game["after_id"] = window.after(110, tick)

    def change_direction(dx, dy):
        current_dx, current_dy = game["direction"]
        if (dx, dy) != (-current_dx, -current_dy):
            game["next_direction"] = (dx, dy)
        return "break"

    def on_key(event):
        directions = {
            "Up": (0, -1), "w": (0, -1), "Down": (0, 1), "s": (0, 1),
            "Left": (-1, 0), "a": (-1, 0), "Right": (1, 0), "d": (1, 0),
        }
        if event.keysym == "Escape":
            window.destroy()
            return "break"
        direction = directions.get(event.keysym) or directions.get(event.char.lower())
        if direction:
            return change_direction(*direction)

    def restart():
        if game["after_id"] is not None:
            try:
                window.after_cancel(game["after_id"])
            except tk.TclError:
                pass
        game.update({"snake": [(6, 12), (5, 12), (4, 12)],
                     "direction": (1, 0), "next_direction": (1, 0),
                     "score": 0, "running": True, "after_id": None})
        game["food"] = place_food()
        score_var.set("Score: 0")
        draw()
        game["after_id"] = window.after(110, tick)

    def close_game():
        if game["after_id"] is not None:
            try:
                window.after_cancel(game["after_id"])
            except tk.TclError:
                pass
        window.destroy()

    controls = tk.Frame(window, bg="#101827")
    controls.pack(fill="x", padx=12, pady=(0, 12))
    ttk.Button(controls, text="Restart", command=restart).pack(side="left")
    ttk.Button(controls, text="Close", command=close_game).pack(side="right")
    window.bind("<KeyPress>", on_key)
    window.protocol("WM_DELETE_WINDOW", close_game)
    restart()
#Browser
def open_browser():
    browser_win = tk.Toplevel(root)
    browser_win.title("Web Browser")
    browser_win.geometry("800x600")
    browser_win.configure(bg=UI["background"])

    tk.Label(browser_win, text="Web Browser", font=("Segoe UI", 18, "bold"),
             bg=UI["background"], fg=UI["text"]).pack(pady=(18, 4))
    tk.Label(browser_win, text="Web pages open in your default Windows browser.",
             bg=UI["background"], fg=UI["muted"]).pack(pady=(0, 10))
    tk.Label(browser_win, text="Enter a web address:",
             bg=UI["background"], fg=UI["text"]).pack(pady=5)

    url_entry = tk.Entry(browser_win, width=60)
    url_entry.pack(pady=5)

    def go():
        url = url_entry.get().strip()

        if not url:
            return
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        parsed = urlparse(url)
        if parsed.scheme in ("http", "https") and parsed.netloc:
            webbrowser.open(url)
        else:
            messagebox.showerror("Invalid address", "Enter a valid web address.", parent=browser_win)

    tk.Button(browser_win, text="Go", command=go).pack(pady=10)

    # Quick links
    frame = tk.Frame(browser_win)
    frame.pack(pady=20)
    google_icon = ImageTk.PhotoImage(load_image(
        bundled_asset("google_logo.png"), (42, 42), "#ffffff"))
    Youtube_icon = ImageTk.PhotoImage(load_image(bundled_asset("Youtube_logo.png"),(42,42),"#ffffff"))
    tk.Button(
        frame,
        text="Google", image=google_icon, compound="top",
        command=lambda: webbrowser.open("https://google.com")
    ).pack(side="left", padx=5)
    frame.google_icon = google_icon

    tk.Button(
        frame,
        text="YouTube",image=Youtube_icon,compound="top",
        command=lambda: webbrowser.open("https://youtube.com")
    ).pack(side="left", padx=5)

    tk.Button(
        frame,
        text="Wikipedia",
        command=lambda: webbrowser.open("https://wikipedia.org")
    ).pack(side="left", padx=5)

def close_app_windows():
    """Close open Tkinter app windows without affecting Windows itself."""
    close_nswift_installer()
    for child in root.winfo_children():
        if isinstance(child, tk.Toplevel):
            try:
                child.destroy()
            except tk.TclError:
                pass


def end_desktop_session():
    """Sign out of the app-local desktop and return to its account gate."""
    global current_user, desktop_authenticated, desktop_user
    if not desktop_authenticated:
        return
    close_app_windows()
    current_user = None
    desktop_user = None
    desktop_authenticated = False
    desktop_login_screen(startup=False)


def restart_desktop_simulation():
    """Simulate restarting this desktop, then require a fresh app sign-in."""
    if not desktop_authenticated:
        return
    close_app_windows()
    restart_screen = tk.Frame(root, bg="#101827")
    restart_screen.place(relwidth=1, relheight=1)
    restart_screen.lift()
    tk.Label(restart_screen, text="Restarting Tkinter OS…",
             font=("Segoe UI", 22, "bold"), bg="#101827", fg="white").place(
                 relx=0.5, rely=0.48, anchor="center")

    def finish_restart():
        try:
            restart_screen.destroy()
        except tk.TclError:
            pass
        end_desktop_session()

    root.after(1400, finish_restart)


def sht_exe(combo, power_window):
    """Apply the selected simulated power action."""
    selected_option = combo.get().strip()
    if selected_option not in {"Shutdown", "Restart", "Log Out", "Switch User"}:
        messagebox.showwarning("Power Options", "Choose an action first.", parent=power_window)
        return
    power_window.destroy()
    if selected_option == "Shutdown":
        shutdown()
    elif selected_option == "Restart":
        restart_desktop_simulation()
    else:
        # Both actions return to sign-in, where a different local app user can sign in.
        end_desktop_session()


def shutdown_mgr(event=None):
    """Open safe power controls for this Tkinter simulation only."""
    if not desktop_authenticated:
        return "break" if event else None
    power_window = tk.Toplevel(root)
    power_window.title("Power Options")
    power_window.geometry("400x220")
    power_window.resizable(False, False)
    power_window.transient(root)
    power_window.configure(bg=UI["background"])
    tk.Label(power_window, text="Power Options", font=("Segoe UI", 16, "bold"),
             bg=UI["background"], fg=UI["text"]).pack(pady=(18, 4))
    tk.Label(power_window, text="These actions affect this app only; Windows will not shut down or restart.",
             wraplength=350, justify="center", bg=UI["background"],
             fg=UI["muted"]).pack(padx=16, pady=(0, 10))
    options = ("Shutdown", "Restart", "Log Out", "Switch User")
    choice = ttk.Combobox(power_window, values=options, state="readonly", width=26)
    choice.pack(pady=6)
    choice.current(0)
    buttons = tk.Frame(power_window, bg=UI["background"])
    buttons.pack(pady=12)
    ttk.Button(buttons, text="OK", style="Accent.TButton",
               command=lambda: sht_exe(choice, power_window)).pack(side="left", padx=5)
    ttk.Button(buttons, text="Cancel", command=power_window.destroy).pack(side="left", padx=5)
    choice.bind("<Return>", lambda _event: (sht_exe(choice, power_window), "break")[1])
    power_window.protocol("WM_DELETE_WINDOW", power_window.destroy)
    choice.focus_set()
    return "break" if event else None



#Main Window
root = tk.Tk()
root.state('zoomed')
root.overrideredirect(True)
setup_theme(root)

# Load wallpaper from config if available
default_path = bundled_asset("wallpaper.png")
try:
    with open(os.path.join(APP_DATA_DIRECTORY, "wallpaper_config.json"), "r", encoding="utf-8") as f:
        data = json.load(f)
        path = data.get("wallpaper", default_path) if isinstance(data, dict) else default_path
except (OSError, json.JSONDecodeError, UnicodeDecodeError):
    path = default_path

wallpaper_source = load_image(path, (1900, 1000), "#202b3a")
photo = ImageTk.PhotoImage(wallpaper_source)

canvas = tk.Canvas(root, width=1900, height=1000, bg="#202b3a", highlightthickness=0)
canvas.pack(fill="both", expand=True)
wallpaper_item = canvas.create_image(0, 0, image=photo, anchor="nw", tags="wallpaper")
canvas.tag_lower("wallpaper")
canvas.image = photo

wallpaper_resize_job = {"id": None}
def resize_wallpaper(event=None):
    width, height = max(canvas.winfo_width(), 1), max(canvas.winfo_height(), 1)
    scale = max(width / wallpaper_source.width, height / wallpaper_source.height)
    size = (int(wallpaper_source.width * scale), int(wallpaper_source.height * scale))
    resized = wallpaper_source.resize(size, Image.Resampling.LANCZOS)
    left, top = (size[0] - width) // 2, (size[1] - height) // 2
    image = ImageTk.PhotoImage(resized.crop((left, top, left + width, top + height)))
    canvas.itemconfigure(wallpaper_item, image=image)
    canvas.image = image

def queue_wallpaper_resize(event=None):
    if wallpaper_resize_job["id"]:
        root.after_cancel(wallpaper_resize_job["id"])
    wallpaper_resize_job["id"] = root.after(100, resize_wallpaper)

canvas.bind("<Configure>", queue_wallpaper_resize)
canvas.create_text(34, 30, anchor="nw", text="YOUR DESKTOP", fill="#ffffff",
                   font=("Segoe UI", 9, "bold"), tags="desktop-label")

# Windows-style taskbar
taskbar = tk.Frame(root, bg=UI["navy"], height=56)
taskbar.pack(side="bottom", fill="x")
taskbar.pack_propagate(False)

# --- User-provided Desktop PNGs ---
calculator_image = ImageTk.PhotoImage(load_image(
    bundled_asset("calculator_icon.png"), (60, 60), "#3b82f6"))
paint_image = ImageTk.PhotoImage(load_image(
    bundled_asset("color_palette.png"), (60, 60), "#e879f9"))
calculator_menu_image = ImageTk.PhotoImage(load_image(
    bundled_asset("calculator_icon.png"), (36, 36), "#3b82f6"))
paint_menu_image = ImageTk.PhotoImage(load_image(
    bundled_asset("color_palette.png"), (36, 36), "#e879f9"))
icon_window = canvas.create_image(100, 90, image=calculator_image,
                                  tags=("desktop-icon", "calculator-icon"))
calc_label = canvas.create_text(100, 132, text="Calculator", anchor="n",
                                fill="white", font=("Segoe UI", 9),
                                tags=("desktop-icon", "calculator-icon"))
paint_icon_window = canvas.create_image(200, 90, image=paint_image,
                                        tags=("desktop-icon", "paint-icon"))
paint_label = canvas.create_text(200, 132, text="Paint", anchor="n",
                                 fill="white", font=("Segoe UI", 9),
                                 tags=("desktop-icon", "paint-icon"))
explorer_icon = canvas.create_text(300, 90, text="📁", font=("Segoe UI Emoji", 42),
                                   tags=("desktop-icon", "explorer-icon"))
explorer_label = canvas.create_text(300, 132, text="File Explorer", anchor="n",
                                    fill="white", font=("Segoe UI", 9),
                                    tags=("desktop-icon", "explorer-icon"))
settings_icon = ImageTk.PhotoImage(load_image(
    bundled_asset("gear.png"), (60, 60), "#facc15"))



# --- Smooth Dragging Logic ---
drag_data = {"item": None, "offset_x": 0, "offset_y": 0,
             "last_x": 0, "last_y": 0, "label": None}

def start_drag(event, item, label_item=None):
    drag_data["item"] = item
    coords = canvas.coords(item)
    pointer_x = canvas.canvasx(event.x_root - canvas.winfo_rootx())
    pointer_y = canvas.canvasy(event.y_root - canvas.winfo_rooty())
    drag_data["offset_x"] = coords[0] - pointer_x
    drag_data["offset_y"] = coords[1] - pointer_y
    drag_data["last_x"], drag_data["last_y"] = pointer_x, pointer_y
    drag_data["label"] = label_item

def do_drag(event):
    if drag_data["item"]:
        pointer_x = canvas.canvasx(event.x_root - canvas.winfo_rootx())
        pointer_y = canvas.canvasy(event.y_root - canvas.winfo_rooty())
        delta_x = pointer_x - drag_data["last_x"]
        delta_y = pointer_y - drag_data["last_y"]
        canvas.move(drag_data["item"], delta_x, delta_y)
        if drag_data["label"] is not None:
            canvas.move(drag_data["label"], delta_x, delta_y)
        drag_data["last_x"], drag_data["last_y"] = pointer_x, pointer_y

def stop_drag(event):
    drag_data["item"] = None

# Centered Start, Search, and pinned apps.
taskbar_center = tk.Frame(taskbar, bg=UI["navy"])
taskbar_center.place(relx=0.5, rely=0.5, anchor="center")
taskbar_button_style = {
    "borderwidth": 0, "highlightthickness": 0, "bg": UI["navy"],
    "activebackground": "#343434", "fg": "#f3f4f6", "activeforeground": "white",
    "cursor": "hand2", "relief": "flat",
}
start_btn = tk.Button(taskbar_center, text="⊞", font=("Segoe UI Symbol", 25),
                      command=open_start_menu, **taskbar_button_style)
start_btn.pack(side="left", padx=(8, 4), pady=4)
search_btn = tk.Button(taskbar_center, text="⌕  Search", font=("Segoe UI", 10),
                       command=lambda: open_start_menu(search_first=True),
                       padx=12, pady=8, **taskbar_button_style)
search_btn.pack(side="left", padx=(2, 8), pady=5)

for icon_image, action in ((calculator_menu_image, open_calculator),
                           (paint_menu_image, open_paint)):
    tk.Button(taskbar_center, image=icon_image, width=36, height=36,
              command=action, **taskbar_button_style).pack(side="left", padx=4, pady=7)

# System tray panels are local to this simulation and never change Windows settings.
system_tray = tk.Frame(taskbar, bg=UI["navy"])
system_tray.pack(side="right", padx=(4, 10), fill="y")
for label, panel_kind in (("ENG", "quick"), ("◖", "quick"), ("▰", "quick"), ("◉", "notifications")):
    tk.Button(system_tray, text=label, font=("Segoe UI", 9),
              command=lambda kind=panel_kind: toggle_system_panel(kind),
              padx=5, **taskbar_button_style).pack(side="left", fill="y")

clock_label = tk.Button(system_tray, text="", font=("Segoe UI", 9),
                        command=lambda: toggle_system_panel("calendar"),
                        justify="right", padx=8, **taskbar_button_style)
clock_label.pack(side="left", padx=(2, 3), fill="y")

def update_clock():
    clock_label.config(text=datetime.datetime.now().strftime("%I:%M %p\n%a, %b %d"))
    root.after(30_000, update_clock)

update_clock()

# --- Run Dialog ---
def open_run(event=None):   # works with both button and shortcut
    run_win = tk.Toplevel(root)
    run_win.title("Run")
    run_win.geometry("400x120")
    run_win.configure(bg=UI["background"])

    tk.Label(run_win, text="Enter an app name (for example: notepad, calculator, browser, ai, or security):",
             bg=UI["background"]).pack(pady=5)

    entry = tk.Entry(run_win, width=40)
    entry.pack(pady=5)

    def run_command(event=None):
      cmd = entry.get().strip().lower()
      if cmd == "notepad":
          open_notepad()
      elif cmd in ("calculator", "calc"):
          open_calculator()
      elif cmd in ("taskmgr", "task manager"):
           open_task_manager()
      elif cmd == "cmd":
          open_cmd()
      elif cmd in ("explorer", "files", "file explorer"):
          open_file_explorer()
      elif cmd == "paint":
          open_paint()
      elif cmd == "pyinfo32":
          open_pyinfo32()
      elif cmd =="snake":
          open_snake()
      elif cmd =="dvmgr":
          open_device_manager()
      elif cmd in ("browser", "bwr"):
          open_browser()
      elif cmd in ("ai", "local ai", "assistant"):
          open_local_ai()
      elif cmd in ("nswift", "nswift installer", "gpu driver"):
          open_nswift_installer()
      elif cmd in ("security", "security center"):
          open_security_center()
      elif cmd in ("power", "shutdown manager", "power options"):
          shutdown_mgr()
      else:
          tk.Label(run_win, text=f"'{cmd}' not recognized", fg="#dc2626", bg=UI["background"]).pack()
      return "break" if event else None

    # Bind Enter key to the entry widget
    entry.bind("<Return>", run_command)

    button_frame = tk.Frame(run_win, bg=UI["background"])
    button_frame.pack(pady=5)

    tk.Button(button_frame, text="OK", command=run_command).pack(side="left", padx=5)
    tk.Button(button_frame, text="Cancel", command=run_win.destroy).pack(side="left", padx=5)
    return "break" if event else None

# Bind global shortcuts, but do not allow them to open app windows at the lock screen.
def desktop_shortcut(action):
    def invoke(_event=None):
        if desktop_authenticated:
            action()
        return "break"
    return invoke

root.bind("<Control-r>", desktop_shortcut(open_run))
root.bind("<Control-e>", desktop_shortcut(open_file_explorer))
root.bind("<Control-Shift-Z>", desktop_shortcut(open_cmd))
root.bind("<Control-Shift-Escape>", desktop_shortcut(open_task_manager))
root.bind("<Control-Escape>", desktop_shortcut(open_start_menu))
root.bind("<Control-Alt-a>", desktop_shortcut(open_local_ai))
root.bind("<Control-Shift-m>", desktop_shortcut(open_task_manager))
root.bind("<Control-q>", desktop_shortcut(shutdown_mgr))


# Bind Alt+Q globally
root.bind("<Alt-q>", shutdown)
# Right-click desktop context menu.
canvas.bind("<Button-3>", show_context_menu)

for tag, item, label_item, action in (
        ("calculator-icon", icon_window, calc_label, open_calculator),
        ("paint-icon", paint_icon_window, paint_label, open_paint),
        ("explorer-icon", explorer_icon, explorer_label, open_file_explorer)):
    canvas.tag_bind(tag, "<ButtonPress-1>",
                    lambda event, icon=item, label=label_item: start_drag(event, icon, label))
    canvas.tag_bind(tag, "<B1-Motion>", do_drag)
    canvas.tag_bind(tag, "<ButtonRelease-1>", stop_drag)
    canvas.tag_bind(tag, "<Double-Button-1>",
                    lambda _event, launch=action: launch())

# --- Icons, logos and desktop shell ---
# Built-in icons ship in the "icons" folder. A file that was changed or swapped
# no longer matches its fingerprint and is ignored. Developers: after editing an
# icon, run lock_icons.py to update the fingerprints.
ICON_DIRECTORY = os.path.join(PROJECT_DIRECTORY, "icons")
ICON_HASHES = {
    "amazon": "7c4713e44582f25929c51abd4ae2ec4e1812300b390d180a4680868ca1894c2d",
    "app_store": "58e1a7b98c83c900b619fcaa5c5b5aa3f38b104bbf553621b7a99514e7bb3f10",
    "browser": "0adda952753c4d2581a70bd4e697e4c254106ff29985f86affe5435aa01e877b",
    "calculator": "c7001b3ce602e328d158913b2a0290748774dcd9962bcd529cae00833af4a193",
    "file_explorer": "10763c04018f30608439d3fa35f14a450a6e748692ad4eea0939236f1df9ef57",
    "local_ai_assistant": "68bf6207378c5b5352f2ddaee41466f5e240be3e993ada4397c54c2aadd697ba",
    "logo": "803dddb7e1484e73f42d1581df08700654eb034724bc2c3616101712b041ddfa",
    "music_player": "cc421520e9d860d38d3172dcdbd2e3bab159d98d69fd4f33138de2eb5b8554c2",
    "notepad": "ce8ba1bb60afe9e0693801d62cdff8ff09498b64490b69129291d370530a39ce",
    "nswift_control_panel": "48d42c2adedd9b838389cce7b655482e622ac99005c1f878c03e8621d1a21c33",
    "nswift_gpu_driver_installer": "2c8671ffd9b02a64f4c9952cb029ec466e20f16002953b74153778d370a75d8a",
    "paint": "e5a22105c2c02c2eae4359b3902cc38aea1be475acc56ed0e0ca289177934304",
    "power_options": "f6a47b009c7849b2bb32e0ee005ca6e43b20591781b8a453dbad05b6f870fcee",
    "project_shell": "16f519f08f380f2db468f13e7f5ed4b84918364134154ec1b82e25af0a3aa8e9",
    "security_center": "0f2ceb1ecacbf2a3e8ab2ab3697f264d8ca4ad7a724dd0de59d6eb308744eb2d",
    "settings": "9f028aea53af7182adc231d952adaa24dafccd34c6b80a915afc3223f69a5210",
    "snake_game": "f916f52429714a0fd00770ce1fe69b5f2e5f6c7d48245c6773757a40d0e7bda7",
    "start": "67ffa7db2bf6cef7ab7930387bdc49781abec7f2eb947fa7bfa0ae199923c206",
    "system_info": "17de141cb269913d5a29eafecf48e21bcaae32dfb7567775ca174fd212b6d469",
    "task_manager": "67c958f36a25fd4827333b3649fae3f01e9e15a15fe9257a412dbfd5e3e7678b",
}
LAYOUT_PATH = os.path.join(APP_DATA_DIRECTORY, "desktop_layout.json")
ICON_CACHE = {}
NOTIFICATIONS = []

DESKTOP_APPS = [
    ("File Explorer", open_file_explorer), ("Browser", open_browser),
    ("App Store", open_app_store), ("Music Player", open_music_player),
    ("Local AI Assistant", open_local_ai), ("Calculator", open_calculator),
    ("Notepad", open_notepad), ("Paint", open_paint), ("Snake Game", open_snake),
    ("Task Manager", open_task_manager), ("Project Shell", open_cmd),
    ("System Info", open_pyinfo32), ("Settings", open_settings),
    ("Security Center", open_security_center), ("Amazon", login_screen),
    ("Power Options", shutdown_mgr),
]

def icon_key(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")

def find_icon(key):
    path = os.path.join(ICON_DIRECTORY, key + ".png")
    try:
        with open(path, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() == ICON_HASHES.get(key):
                return path
    except OSError:
        pass
    return None

def shell_icon(name, size):
    """The built-in icon, or a letter tile if it is missing or altered."""
    if (name, size) in ICON_CACHE:
        return ICON_CACHE[name, size]
    picture = Image.new("RGBA", (size, size))
    path = find_icon(icon_key(name))
    try:
        if not path:
            raise OSError("no built-in icon")
        with Image.open(path) as source:
            art = source.convert("RGBA")
        art.thumbnail((size, size), Image.Resampling.LANCZOS)
        picture.paste(art, ((size - art.width) // 2, (size - art.height) // 2))
    except (OSError, ValueError):
        from PIL import ImageDraw, ImageFont
        colors = ("#0078d4", "#107c10", "#8764b8", "#ca5010", "#038387", "#c239b3")
        draw = ImageDraw.Draw(picture)
        draw.rounded_rectangle((0, 0, size - 1, size - 1), size // 5,
                               fill=colors[sum(map(ord, name)) % len(colors)])
        try:
            font = ImageFont.truetype("segoeuib.ttf", size // 2)
        except OSError:
            font = ImageFont.load_default()
        draw.text((size / 2, size / 2), name[:1], fill="white", font=font, anchor="mm")
    ICON_CACHE[name, size] = ImageTk.PhotoImage(picture)
    return ICON_CACHE[name, size]

def add_logo(parent, background, before=None):
    if find_icon("logo"):
        label = tk.Label(parent, image=shell_icon("logo", 96), bg=background)
        label.pack(pady=(0, 8), **({"before": before} if before else {}))

def load_layout():
    try:
        with open(LAYOUT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}

desktop_layout = load_layout()

def save_layout():
    try:
        atomic_write_json(LAYOUT_PATH, desktop_layout, indent=2)
    except OSError:
        pass

def draw_desktop_icons():
    canvas.delete("desktop-icon", "desktop-label")
    size = 64 if desktop_layout.get("large") else 48
    step = size + 52
    rows = max(1, (root.winfo_screenheight() - 90) // step)
    positions = desktop_layout.get("positions", {})
    for index, (name, action) in enumerate(DESKTOP_APPS):
        tag = "app_" + icon_key(name)
        x, y = 60 + (index // rows) * 110, 45 + (index % rows) * step
        saved = positions.get(tag)
        if isinstance(saved, list) and len(saved) == 2:
            x, y = saved
        tags = ("desktop-icon", tag)
        canvas.create_image(x, y, image=shell_icon(name, size), tags=tags)
        canvas.create_text(x, y + size // 2 + 4, text=name, anchor="n", width=100,
                           justify="center", fill="white", font=("Segoe UI", 9), tags=tags)
        last = {}
        def press(event, last=last):
            last.update(x=event.x, y=event.y, moved=False)
        def drag(event, tag=tag, last=last):
            canvas.move(tag, event.x - last["x"], event.y - last["y"])
            last.update(x=event.x, y=event.y, moved=True)
        def release(_event, tag=tag, last=last):
            if last.get("moved"):
                image_item = canvas.find_withtag(tag)[0]
                desktop_layout.setdefault("positions", {})[tag] = canvas.coords(image_item)
                save_layout()
        canvas.tag_bind(tag, "<ButtonPress-1>", press)
        canvas.tag_bind(tag, "<B1-Motion>", drag)
        canvas.tag_bind(tag, "<ButtonRelease-1>", release)
        canvas.tag_bind(tag, "<Double-Button-1>", lambda _e, run=action: run())

def arrange_icons():
    desktop_layout.pop("positions", None)
    save_layout()
    draw_desktop_icons()

def toggle_icon_size():
    desktop_layout["large"] = not desktop_layout.get("large")
    arrange_icons()

def open_windows():
    return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel)
            and not w.overrideredirect() and w.state() != "withdrawn"]

def toggle_window(window):
    try:
        if window.state() == "iconic":
            window.deiconify()
            window.lift()
            window.focus_force()
        else:
            window.iconify()
    except tk.TclError:
        window.lift()

def show_desktop():
    for window in open_windows():
        try:
            window.iconify()
        except tk.TclError:
            pass

running_state = {"seen": None}

def refresh_taskbar():
    """Show one taskbar button for each open window."""
    windows = open_windows()
    seen = [(str(w), w.title()) for w in windows]
    if seen != running_state["seen"]:
        running_state["seen"] = seen
        for child in running_bar.winfo_children():
            child.destroy()
        for window in windows[:10]:
            title = window.title() or "Window"
            name = next((n for n, _ in DESKTOP_APPS if n.lower() in title.lower()), title)
            tk.Button(running_bar, image=shell_icon(name, 28), text="▬", compound="top",
                      font=("Segoe UI", 5), command=lambda w=window: toggle_window(w),
                      **{**taskbar_button_style, "fg": "#60cdff"}).pack(side="left", padx=2)

def watch_windows():
    refresh_taskbar()
    root.after(700, watch_windows)

def build_taskbar():
    for child in taskbar_center.winfo_children():
        if child not in (start_btn, search_btn, running_bar):
            child.destroy()
    if find_icon("start"):
        start_btn.configure(image=shell_icon("start", 32))
    else:
        start_btn.configure(image="")
    for name, action in (("File Explorer", open_file_explorer), ("Browser", open_browser),
                         ("Notepad", open_notepad), ("Settings", open_settings)):
        tk.Button(taskbar_center, image=shell_icon(name, 32), command=action,
                  **taskbar_button_style).pack(side="left", padx=4, before=running_bar)

def refresh_shell():
    ICON_CACHE.clear()
    running_state["seen"] = None
    draw_desktop_icons()
    build_taskbar()
    refresh_taskbar()

def notify(title, message):
    """Windows-style pop-up, also kept in the notification panel."""
    NOTIFICATIONS.insert(0, f"{title}: {message}")
    del NOTIFICATIONS[5:]
    toast = tk.Frame(root, bg=UI["surface"], padx=16, pady=12,
                     highlightthickness=1, highlightbackground=UI["accent"])
    tk.Label(toast, text=title, bg=UI["surface"], font=("Segoe UI", 10, "bold")).pack(anchor="w")
    tk.Label(toast, text=message, bg=UI["surface"], wraplength=280,
             justify="left").pack(anchor="w")
    toast.place(relx=1, rely=1, x=-14, y=-70, anchor="se")
    root.after(5000, toast.destroy)

def welcome_when_signed_in():
    if desktop_authenticated and not boot_state["booting"]:
        notify(f"Welcome, {desktop_user or 'Guest'}",
               "Double-click an icon to open it. Right-click the desktop to personalize.")
    else:
        root.after(500, welcome_when_signed_in)

running_bar = tk.Frame(taskbar_center, bg=UI["navy"])
running_bar.pack(side="left", padx=(8, 0))
tk.Button(system_tray, text="▕", command=show_desktop,
          **taskbar_button_style).pack(side="left", fill="y")
refresh_shell()
watch_windows()
root.after(1000, welcome_when_signed_in)

# Project boot setup. This is a simulated firmware-style screen for this app;
# it does not change Windows or the computer's real BIOS/UEFI settings.
BOOT_SETTINGS_SCHEMA = 3
BOOT_SETTINGS_PATH = os.path.join(
    APP_DATA_DIRECTORY, "tkinter_os_boot.json")

# These controls model a firmware profile inside Tkinter OS. They do not tune
# physical CPU/GPU hardware or change Windows security settings.
BOOT_PERFORMANCE_PROFILES = ("Balanced", "Performance", "Power Saver", "Custom")
BOOT_SECURITY_PROFILES = ("Standard", "Strict", "Recovery-friendly", "Custom")
BOOT_PERFORMANCE_PRESETS = {
    "Balanced": {"cpu_mode": "Balanced", "cpu_limit_percent": 80,
                 "cpu_boost_enabled": True, "gpu_mode": "Balanced",
                 "gpu_limit_percent": 80, "gpu_boost_enabled": True},
    "Performance": {"cpu_mode": "Performance", "cpu_limit_percent": 100,
                    "cpu_boost_enabled": True, "gpu_mode": "High Performance",
                    "gpu_limit_percent": 100, "gpu_boost_enabled": True},
    "Power Saver": {"cpu_mode": "Efficiency", "cpu_limit_percent": 60,
                    "cpu_boost_enabled": False, "gpu_mode": "Low Power",
                    "gpu_limit_percent": 60, "gpu_boost_enabled": False},
}
BOOT_SECURITY_PRESETS = {
    "Standard": {"secure_boot_enabled": True, "startup_integrity_check": True,
                 "account_lockout_enabled": True, "recovery_console_enabled": True},
    "Strict": {"secure_boot_enabled": True, "startup_integrity_check": True,
               "account_lockout_enabled": True, "recovery_console_enabled": False},
    "Recovery-friendly": {"secure_boot_enabled": True, "startup_integrity_check": False,
                          "account_lockout_enabled": True, "recovery_console_enabled": True},
}
BOOT_THEMES = {
    "Midnight Blue": {"background": "#0b1020", "card": "#111a2e",
                      "track": "#26334d", "accent": "#60a5fa",
                      "text": "#e7efff", "muted": "#aab7cf"},
    "Violet": {"background": "#160f24", "card": "#241936",
               "track": "#3b2b53", "accent": "#b48cff",
               "text": "#f3eaff", "muted": "#c8b5dd"},
    "Forest": {"background": "#091c18", "card": "#122b25",
               "track": "#29483d", "accent": "#67d6a0",
               "text": "#e5fff4", "muted": "#afd1c0"},
}
# Extension point: add new persisted settings here and normalize them below.
BOOT_DEFAULTS = {
    "schema_version": BOOT_SETTINGS_SCHEMA,
    "startup_app": "Desktop",
    "boot_duration": 3,
    "show_animation": True,
    "theme": "Midnight Blue",
    "performance_profile": "Balanced",
    "cpu_mode": "Balanced",
    "cpu_limit_percent": 80,
    "cpu_boost_enabled": True,
    "gpu_mode": "Balanced",
    "gpu_limit_percent": 80,
    "gpu_boost_enabled": True,
    "security_profile": "Standard",
    "secure_boot_enabled": True,
    "startup_integrity_check": True,
    "account_lockout_enabled": True,
    "recovery_console_enabled": True,
}

def normalize_boot_settings(raw_settings):
    """Validate current settings and migrate older boot settings files."""
    settings = dict(BOOT_DEFAULTS)
    if not isinstance(raw_settings, dict):
        raise ValueError("Boot settings must be a JSON object.")
    version = raw_settings.get("schema_version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version > BOOT_SETTINGS_SCHEMA:
        raise ValueError("This boot settings file was made by a newer project version.")
    target = raw_settings.get("startup_app", settings["startup_app"])
    if target in BOOT_STARTUP_TARGETS:
        settings["startup_app"] = target
    duration = raw_settings.get("boot_duration", settings["boot_duration"])
    try:
        if isinstance(duration, bool):
            raise ValueError
        settings["boot_duration"] = max(2, min(10, int(duration)))
    except (TypeError, ValueError, OverflowError):
        pass
    animation = raw_settings.get("show_animation", settings["show_animation"])
    if isinstance(animation, bool):
        settings["show_animation"] = animation
    theme = raw_settings.get("theme", settings["theme"])
    if theme in BOOT_THEMES:
        settings["theme"] = theme

    choice_fields = {
        "performance_profile": BOOT_PERFORMANCE_PROFILES,
        "cpu_mode": ("Balanced", "Performance", "Efficiency"),
        "gpu_mode": ("Balanced", "High Performance", "Low Power"),
        "security_profile": BOOT_SECURITY_PROFILES,
    }
    for field, choices in choice_fields.items():
        value = raw_settings.get(field, settings[field])
        if value in choices:
            settings[field] = value

    for field in ("cpu_limit_percent", "gpu_limit_percent"):
        value = raw_settings.get(field, settings[field])
        try:
            if isinstance(value, bool):
                raise ValueError
            settings[field] = max(25, min(100, int(value)))
        except (TypeError, ValueError, OverflowError):
            pass

    for field in ("cpu_boost_enabled", "gpu_boost_enabled", "secure_boot_enabled",
                  "startup_integrity_check", "account_lockout_enabled",
                  "recovery_console_enabled"):
        value = raw_settings.get(field, settings[field])
        if isinstance(value, bool):
            settings[field] = value
    return settings

def load_boot_settings():
    try:
        with open(BOOT_SETTINGS_PATH, "r", encoding="utf-8") as settings_file:
            settings = normalize_boot_settings(json.load(settings_file))
            # Apply the Standard profile even when an older saved profile was Strict.
            settings.update(BOOT_SECURITY_PRESETS["Standard"])
            settings["security_profile"] = "Standard"
            return settings
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError):
        return dict(BOOT_DEFAULTS)

def save_boot_settings(settings):
    """Save atomically so an interrupted write does not corrupt the config."""
    normalized = normalize_boot_settings(settings)
    atomic_write_json(BOOT_SETTINGS_PATH, normalized, indent=2)
    return normalized

boot_settings = load_boot_settings()
BOOT_TICK_MS = 50
boot_state = {
    "progress": 0,
    "steps": max(1, round(boot_settings["boot_duration"] * 1000 / BOOT_TICK_MS)),
    "booting": True,
    "setup_open": False,
    "advance_id": None,
    "finish_id": None,
}
boot_theme = BOOT_THEMES[boot_settings["theme"]]

boot_screen = tk.Frame(root, bg=boot_theme["background"])
boot_screen.place(relwidth=1, relheight=1)
boot_screen.lift()
attach_screen_wallpaper(boot_screen, "boot")
boot_card = tk.Frame(boot_screen, bg=boot_theme["card"], padx=48, pady=38)
boot_card.place(relx=0.5, rely=0.5, anchor="center")
boot_title = tk.Label(boot_card, text="Tkinter OS", font=("Segoe UI", 25, "bold"),
                      fg=boot_theme["text"], bg=boot_theme["card"])
boot_title.pack(pady=(8, 4))
add_logo(boot_card, boot_theme["card"], boot_title)
boot_status_text = f"Starting · {boot_settings['performance_profile']} profile"
if boot_settings["secure_boot_enabled"]:
    boot_status_text += " · Secure Boot simulated"
if boot_settings["startup_integrity_check"]:
    boot_status_text += " · Integrity step simulated"
boot_status = tk.Label(boot_card, text=boot_status_text, wraplength=430,
                       justify="center", font=("Segoe UI", 10),
                       fg=boot_theme["muted"], bg=boot_theme["card"])
boot_status.pack(pady=(0, 18))
boot_progress = tk.Canvas(boot_card, width=320, height=5,
                          bg=boot_theme["track"], highlightthickness=0)
boot_bar = boot_progress.create_rectangle(0, 0, 0, 5,
                                           fill=boot_theme["accent"], width=0)
if boot_settings["show_animation"]:
    boot_progress.pack()
boot_setup_prompt = tk.Label(
    boot_card, text="Press F2 to open Boot Setup",
    font=("Segoe UI", 9, "bold"), fg=boot_theme["text"], bg=boot_theme["card"])
boot_setup_prompt.pack(pady=(16, 0))

def apply_boot_theme(theme_name):
    colors = BOOT_THEMES.get(theme_name, BOOT_THEMES["Midnight Blue"])
    boot_screen.configure(bg=colors["background"])
    boot_card.configure(bg=colors["card"])
    boot_title.configure(bg=colors["card"], fg=colors["text"])
    boot_status.configure(bg=colors["card"], fg=colors["muted"])
    boot_setup_prompt.configure(bg=colors["card"], fg=colors["text"])
    boot_progress.configure(bg=colors["track"])
    boot_progress.itemconfigure(boot_bar, fill=colors["accent"])

def finish_boot():
    boot_state["finish_id"] = None
    if not boot_state["booting"] or boot_state["setup_open"]:
        return
    boot_state["booting"] = False
    if boot_screen.winfo_exists():
        boot_screen.destroy()
    startup_action = BOOT_STARTUP_TARGETS.get(boot_settings["startup_app"])
    if startup_action is not None:
        startup_action()

def advance_boot():
    boot_state["advance_id"] = None
    if not boot_state["booting"] or boot_state["setup_open"]:
        return
    boot_state["progress"] = min(boot_state["progress"] + 320 / boot_state["steps"], 320)
    if boot_settings["show_animation"]:
        boot_progress.coords(boot_bar, 0, 0, boot_state["progress"], 5)
    if boot_state["progress"] < 320:
        boot_state["advance_id"] = root.after(BOOT_TICK_MS, advance_boot)
    else:
        boot_status.config(text=f"Ready · {boot_settings['performance_profile']} profile")
        boot_state["finish_id"] = root.after(250, finish_boot)

def enter_boot_setup(event=None):
    if not desktop_authenticated or not boot_state["booting"] or boot_state["setup_open"]:
        return "break"
    for key in ("advance_id", "finish_id"):
        callback_id = boot_state[key]
        if callback_id is not None:
            try:
                root.after_cancel(callback_id)
            except tk.TclError:
                pass
            boot_state[key] = None
    boot_state["setup_open"] = True
    boot_status.config(text="Startup paused · Boot Setup is open")

    setup = tk.Toplevel(root)
    setup.state('zoomed')
    setup.title("Tkinter OS Boot Setup")
    setup.geometry("820x590")
    setup.minsize(740, 540)
    setup.configure(bg="#0b1020")
    setup.transient(root)
    setup.grab_set()
    setup_colors = BOOT_THEMES[boot_settings["theme"]]

    shell = tk.Frame(setup, bg=setup_colors["card"],
                     highlightbackground="#31415f", highlightthickness=1)
    shell.pack(fill="both", expand=True, padx=14, pady=14)
    tk.Label(shell, text="BOOT SETUP UTILITY", font=("Segoe UI", 19, "bold"),
             bg=setup_colors["card"], fg=setup_colors["text"]).pack(
                 anchor="w", padx=24, pady=(18, 2))
    tk.Label(shell, text="TKINTER OS · PROJECT SETTINGS ONLY",
             font=("Consolas", 9, "bold"), bg=setup_colors["card"],
             fg=setup_colors["accent"]).pack(anchor="w", padx=25, pady=(0, 12))

    tabs = ttk.Notebook(shell)
    tabs.pack(fill="both", expand=True, padx=20, pady=(0, 10))
    # Extension point: register future setup pages here, then build their controls.
    page_specs = ("Overview", "Startup", "Performance", "Security",
                  "Boot & Display", "Devices", "About")
    setup_pages = {}
    for page_name in page_specs:
        page = tk.Frame(tabs, bg="#17233a")
        tabs.add(page, text=page_name)
        setup_pages[page_name] = page
    system_tab = setup_pages["Overview"]
    startup_tab = setup_pages["Startup"]
    performance_tab = setup_pages["Performance"]
    security_tab = setup_pages["Security"]
    display_tab = setup_pages["Boot & Display"]
    about_tab = setup_pages["About"]

    tk.Label(system_tab, text="System Overview", font=("Segoe UI", 15, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=24, pady=(20, 12))
    summary_profile_var = tk.StringVar(value=boot_settings["performance_profile"])
    summary_compute_var = tk.StringVar(
        value=f"CPU {boot_settings['cpu_mode']} · {boot_settings['cpu_limit_percent']}% | "
              f"GPU {boot_settings['gpu_mode']} · {boot_settings['gpu_limit_percent']}%")
    summary_security_var = tk.StringVar(
        value=f"{boot_settings['security_profile']} · "
              f"Secure Boot {'On' if boot_settings['secure_boot_enabled'] else 'Off'} · "
              f"Sign-in lockout {'On' if boot_settings['account_lockout_enabled'] else 'Off'}")
    summary_rows = (
        ("Product", tk.StringVar(value="Tkinter OS")),
        ("Setup utility", tk.StringVar(value="Project-simulated firmware settings")),
        ("Settings format", tk.StringVar(value=f"Version {BOOT_SETTINGS_SCHEMA}")),
        ("Current boot", tk.StringVar(value="Paused while setup is open")),
        ("Performance profile", summary_profile_var),
        ("CPU / GPU tuning", summary_compute_var),
        ("Security profile", summary_security_var),
    )
    for label, value in summary_rows:
        row = tk.Frame(system_tab, bg="#17233a")
        row.pack(fill="x", padx=26, pady=6)
        tk.Label(row, text=label, width=22, anchor="w", font=("Segoe UI", 10),
                 bg="#17233a", fg="#9fb1cf").pack(side="left")
        tk.Label(row, textvariable=value, anchor="w", font=("Segoe UI", 10, "bold"),
                 bg="#17233a", fg="#e7efff").pack(side="left")

    tk.Label(startup_tab, text="Startup options", font=("Segoe UI", 15, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=24, pady=(20, 6))
    tk.Label(startup_tab,
             text="Choose which project window opens after the desktop finishes booting.",
             wraplength=650, justify="left", font=("Segoe UI", 10),
             bg="#17233a", fg="#b9c7df").pack(anchor="w", padx=26, pady=(0, 12))
    startup_app_var = tk.StringVar(value=boot_settings["startup_app"])
    tk.Label(startup_tab, text="Open after boot:", font=("Segoe UI", 10, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=26, pady=(4, 5))
    startup_box = ttk.Combobox(
        startup_tab, textvariable=startup_app_var,
        values=tuple(BOOT_STARTUP_TARGETS), state="readonly", width=34)
    startup_box.pack(anchor="w", padx=26, ipady=4)
    startup_help = tk.StringVar()
    help_text = {
        "Desktop": "Start the normal Tkinter OS desktop.",
        "Local AI Assistant": "Start the desktop, then open the local Ollama assistant.",
        "Task Manager": "Start the desktop, then open its simulated Task Manager.",
    }
    tk.Label(startup_tab, textvariable=startup_help, wraplength=650,
             justify="left", font=("Segoe UI", 9), bg="#17233a",
             fg="#9fb1cf").pack(anchor="w", padx=26, pady=(10, 0))
    startup_app_var.trace_add("write", lambda *_: startup_help.set(
        help_text.get(startup_app_var.get(), help_text["Desktop"])))
    startup_help.set(help_text["Desktop"])

    tk.Label(performance_tab, text="Performance & Hardware Profile",
             font=("Segoe UI", 15, "bold"), bg="#17233a", fg="#e7efff").pack(
                 anchor="w", padx=24, pady=(18, 4))
    tk.Label(performance_tab,
             text="Tune the CPU and GPU profile used by Tkinter OS's simulation. These controls do not overclock or change real hardware.",
             wraplength=700, justify="left", font=("Segoe UI", 9),
             bg="#17233a", fg="#9fb1cf").pack(anchor="w", padx=26, pady=(0, 12))

    performance_profile_var = tk.StringVar(value=boot_settings["performance_profile"])
    cpu_mode_var = tk.StringVar(value=boot_settings["cpu_mode"])
    cpu_limit_var = tk.IntVar(value=boot_settings["cpu_limit_percent"])
    cpu_boost_var = tk.BooleanVar(value=boot_settings["cpu_boost_enabled"])
    gpu_mode_var = tk.StringVar(value=boot_settings["gpu_mode"])
    gpu_limit_var = tk.IntVar(value=boot_settings["gpu_limit_percent"])
    gpu_boost_var = tk.BooleanVar(value=boot_settings["gpu_boost_enabled"])
    performance_syncing = {"active": False}

    profile_row = tk.Frame(performance_tab, bg="#17233a")
    profile_row.pack(fill="x", padx=26, pady=(0, 10))
    tk.Label(profile_row, text="Performance preset", font=("Segoe UI", 10, "bold"),
             bg="#17233a", fg="#e7efff").pack(side="left", padx=(0, 12))
    profile_box = ttk.Combobox(profile_row, textvariable=performance_profile_var,
                               values=BOOT_PERFORMANCE_PROFILES,
                               state="readonly", width=22)
    profile_box.pack(side="left", ipady=3)

    tuning_cards = tk.Frame(performance_tab, bg="#17233a")
    tuning_cards.pack(fill="both", expand=True, padx=22, pady=(0, 12))
    cpu_card = tk.Frame(tuning_cards, bg="#1d2c45", padx=14, pady=12)
    cpu_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
    gpu_card = tk.Frame(tuning_cards, bg="#1d2c45", padx=14, pady=12)
    gpu_card.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
    tuning_cards.columnconfigure(0, weight=1)
    tuning_cards.columnconfigure(1, weight=1)
    tuning_cards.rowconfigure(0, weight=1)

    tk.Label(cpu_card, text="CPU", font=("Segoe UI", 13, "bold"),
             bg="#1d2c45", fg="#e7efff").pack(anchor="w", pady=(0, 8))
    tk.Label(cpu_card, text="Operating mode", bg="#1d2c45", fg="#b9c7df").pack(anchor="w")
    ttk.Combobox(cpu_card, textvariable=cpu_mode_var,
                 values=("Balanced", "Performance", "Efficiency"),
                 state="readonly", width=20).pack(anchor="w", pady=(3, 8))
    tk.Scale(cpu_card, label="CPU power limit (%)", from_=25, to=100,
             resolution=5, orient="horizontal", variable=cpu_limit_var,
             bg="#1d2c45", fg="#e7efff", troughcolor="#31415f",
             activebackground="#60a5fa", highlightthickness=0,
             font=("Segoe UI", 9)).pack(fill="x", pady=(0, 5))
    tk.Checkbutton(cpu_card, text="Enable simulated CPU boost", variable=cpu_boost_var,
                   bg="#1d2c45", fg="#e7efff", activebackground="#1d2c45",
                   activeforeground="#e7efff", selectcolor="#31415f",
                   highlightthickness=0).pack(anchor="w", pady=(2, 0))

    tk.Label(gpu_card, text="GPU", font=("Segoe UI", 13, "bold"),
             bg="#1d2c45", fg="#e7efff").pack(anchor="w", pady=(0, 8))
    tk.Label(gpu_card, text="Graphics mode", bg="#1d2c45", fg="#b9c7df").pack(anchor="w")
    ttk.Combobox(gpu_card, textvariable=gpu_mode_var,
                 values=("Balanced", "High Performance", "Low Power"),
                 state="readonly", width=20).pack(anchor="w", pady=(3, 8))
    tk.Scale(gpu_card, label="GPU power limit (%)", from_=25, to=100,
             resolution=5, orient="horizontal", variable=gpu_limit_var,
             bg="#1d2c45", fg="#e7efff", troughcolor="#31415f",
             activebackground="#60a5fa", highlightthickness=0,
             font=("Segoe UI", 9)).pack(fill="x", pady=(0, 5))
    tk.Checkbutton(gpu_card, text="Enable simulated GPU boost", variable=gpu_boost_var,
                   bg="#1d2c45", fg="#e7efff", activebackground="#1d2c45",
                   activeforeground="#e7efff", selectcolor="#31415f",
                   highlightthickness=0).pack(anchor="w", pady=(2, 0))

    def mark_performance_custom(*_args):
        if not performance_syncing["active"]:
            performance_profile_var.set("Custom")

    for variable in (cpu_mode_var, cpu_limit_var, cpu_boost_var,
                     gpu_mode_var, gpu_limit_var, gpu_boost_var):
        variable.trace_add("write", mark_performance_custom)

    def apply_performance_preset(_event=None):
        preset = BOOT_PERFORMANCE_PRESETS.get(performance_profile_var.get())
        if preset is None:
            return
        performance_syncing["active"] = True
        try:
            cpu_mode_var.set(preset["cpu_mode"])
            cpu_limit_var.set(preset["cpu_limit_percent"])
            cpu_boost_var.set(preset["cpu_boost_enabled"])
            gpu_mode_var.set(preset["gpu_mode"])
            gpu_limit_var.set(preset["gpu_limit_percent"])
            gpu_boost_var.set(preset["gpu_boost_enabled"])
        finally:
            performance_syncing["active"] = False
        update_boot_summary()

    profile_box.bind("<<ComboboxSelected>>", apply_performance_preset)

    tk.Label(security_tab, text="Security & Recovery",
             font=("Segoe UI", 15, "bold"), bg="#17233a", fg="#e7efff").pack(
                 anchor="w", padx=24, pady=(18, 4))
    tk.Label(security_tab,
             text="Choose the security profile for this app. Secure Boot and integrity indicators are simulated; account lockout and F5 recovery access apply only inside Tkinter OS.",
             wraplength=700, justify="left", font=("Segoe UI", 9),
             bg="#17233a", fg="#9fb1cf").pack(anchor="w", padx=26, pady=(0, 14))

    security_profile_var = tk.StringVar(value=boot_settings["security_profile"])
    secure_boot_var = tk.BooleanVar(value=boot_settings["secure_boot_enabled"])
    integrity_check_var = tk.BooleanVar(value=boot_settings["startup_integrity_check"])
    lockout_var = tk.BooleanVar(value=boot_settings["account_lockout_enabled"])
    recovery_console_var = tk.BooleanVar(value=boot_settings["recovery_console_enabled"])
    security_syncing = {"active": False}

    security_profile_row = tk.Frame(security_tab, bg="#17233a")
    security_profile_row.pack(fill="x", padx=26, pady=(0, 12))
    tk.Label(security_profile_row, text="Security preset", font=("Segoe UI", 10, "bold"),
             bg="#17233a", fg="#e7efff").pack(side="left", padx=(0, 12))
    security_box = ttk.Combobox(security_profile_row, textvariable=security_profile_var,
                                values=BOOT_SECURITY_PROFILES,
                                state="readonly", width=22)
    security_box.pack(side="left", ipady=3)

    security_card = tk.Frame(security_tab, bg="#1d2c45", padx=18, pady=14)
    security_card.pack(fill="x", padx=24, pady=4)
    for text, variable in (
            ("Simulate Secure Boot status", secure_boot_var),
            ("Show a simulated startup integrity step", integrity_check_var),
            ("Protect sign-in with temporary lockout after repeated failures", lockout_var),
            ("Allow F5 recovery tools while the desktop is locked", recovery_console_var)):
        tk.Checkbutton(security_card, text=text, variable=variable,
                       bg="#1d2c45", fg="#e7efff", activebackground="#1d2c45",
                       activeforeground="#e7efff", selectcolor="#31415f",
                       highlightthickness=0, anchor="w", justify="left").pack(
                           fill="x", anchor="w", pady=6)

    def mark_security_custom(*_args):
        if not security_syncing["active"]:
            security_profile_var.set("Custom")

    for variable in (secure_boot_var, integrity_check_var, lockout_var,
                     recovery_console_var):
        variable.trace_add("write", mark_security_custom)

    def apply_security_preset(_event=None):
        preset = BOOT_SECURITY_PRESETS.get(security_profile_var.get())
        if preset is None:
            return
        security_syncing["active"] = True
        try:
            secure_boot_var.set(preset["secure_boot_enabled"])
            integrity_check_var.set(preset["startup_integrity_check"])
            lockout_var.set(preset["account_lockout_enabled"])
            recovery_console_var.set(preset["recovery_console_enabled"])
        finally:
            security_syncing["active"] = False
        update_boot_summary()

    security_box.bind("<<ComboboxSelected>>", apply_security_preset)

    def update_boot_summary(*_args):
        summary_profile_var.set(performance_profile_var.get())
        summary_compute_var.set(
            f"CPU {cpu_mode_var.get()} · {cpu_limit_var.get()}% | "
            f"GPU {gpu_mode_var.get()} · {gpu_limit_var.get()}%")
        security_states = [
            "Secure Boot on" if secure_boot_var.get() else "Secure Boot off",
            "Integrity step on" if integrity_check_var.get() else "Integrity step off",
            "Lockout on" if lockout_var.get() else "Lockout off",
            "F5 recovery on" if recovery_console_var.get() else "F5 recovery off",
        ]
        summary_security_var.set(f"{security_profile_var.get()} · " + " · ".join(security_states))

    for variable in (performance_profile_var, cpu_mode_var, cpu_limit_var,
                     gpu_mode_var, gpu_limit_var, security_profile_var,
                     secure_boot_var, integrity_check_var, lockout_var,
                     recovery_console_var):
        variable.trace_add("write", update_boot_summary)
    update_boot_summary()

    tk.Label(display_tab, text="Boot and display", font=("Segoe UI", 15, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=24, pady=(20, 10))
    boot_duration_var = tk.StringVar(value=str(boot_settings["boot_duration"]))
    tk.Label(display_tab, text="Boot screen duration (2–10 seconds)",
             font=("Segoe UI", 10, "bold"), bg="#17233a", fg="#e7efff").pack(
                 anchor="w", padx=26, pady=(4, 5))
    tk.Spinbox(display_tab, from_=2, to=10, increment=1, wrap=True,
               textvariable=boot_duration_var, width=7, font=("Segoe UI", 10)).pack(
                   anchor="w", padx=26, ipady=3)
    show_animation_var = tk.BooleanVar(value=boot_settings["show_animation"])
    tk.Checkbutton(display_tab, text="Show animated boot progress bar",
                   variable=show_animation_var, bg="#17233a", fg="#e7efff",
                   activebackground="#17233a", activeforeground="#e7efff",
                   selectcolor="#26334d", font=("Segoe UI", 10)).pack(
                       anchor="w", padx=22, pady=(14, 8))
    tk.Label(display_tab, text="Boot screen theme", font=("Segoe UI", 10, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=26, pady=(7, 5))
    theme_var = tk.StringVar(value=boot_settings["theme"])
    ttk.Combobox(display_tab, textvariable=theme_var, values=tuple(BOOT_THEMES),
                 state="readonly", width=24).pack(anchor="w", padx=26, ipady=3)
    tk.Label(display_tab,
             text="Theme changes apply to the remaining boot screen. Animation and duration choices apply next launch; the startup app choice applies when this boot continues.",
             wraplength=650, justify="left", font=("Segoe UI", 9),
             bg="#17233a", fg="#9fb1cf").pack(anchor="w", padx=26, pady=(12, 0))

    tk.Label(about_tab, text="Personalize and extend", font=("Segoe UI", 15, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=24, pady=(20, 10))
    about_text = (
        "Settings are stored for this Windows account in its local TkinterOS app-data folder. "
        "The file uses a versioned format and is saved safely. Import and export are available "
        "from the Startup tab.\n\n"
        "Performance presets, CPU/GPU limits, boost controls, Secure Boot, and the startup "
        "integrity indicator are simulated inside this project. Sign-in lockout and F5 "
        "recovery access apply only to Tkinter OS.\n\n"
        "This utility does not tune physical hardware, change Windows security, or modify "
        "the computer's real BIOS/UEFI settings."
    )
    tk.Label(about_tab, text=about_text, wraplength=650, justify="left",
             font=("Segoe UI", 10), bg="#17233a", fg="#b9c7df").pack(
                 anchor="w", padx=26, pady=6)

    devices_tab = setup_pages["Devices"]
    tk.Label(devices_tab, text="Devices & Components", font=("Segoe UI", 15, "bold"),
             bg="#17233a", fg="#e7efff").pack(anchor="w", padx=24, pady=(18, 4))
    tk.Label(devices_tab, text="Simulated hardware. Add and Remove are saved immediately.",
             bg="#17233a", fg="#9fb1cf").pack(anchor="w", padx=26)
    category_var = tk.StringVar(value="Processors")
    category_box = ttk.Combobox(devices_tab, textvariable=category_var, state="readonly",
                                values=tuple(simulated_device_manager.COMPONENTS), width=34)
    category_box.pack(anchor="w", padx=26, pady=8)
    add_row = tk.Frame(devices_tab, bg="#17233a")
    add_row.pack(side="bottom", fill="x", padx=26, pady=10)
    device_list = tk.Listbox(devices_tab, height=8)
    device_list.pack(fill="both", expand=True, padx=26)
    device_name = ttk.Entry(add_row, width=36)
    device_name.pack(side="left")

    def show_devices(_event=None):
        device_list.delete(0, tk.END)
        for item in simulated_device_manager.load_components()[category_var.get()]:
            device_list.insert(tk.END, item)

    def change_devices(add):
        components = simulated_device_manager.load_components()
        items = components[category_var.get()]
        if add:
            name = device_name.get().strip()
            if not name:
                return
            items.append(name)
        else:
            selected = device_list.curselection()
            if not selected:
                return
            if category_var.get() == "Processors" and len(items) == 1:
                messagebox.showinfo("Devices", "At least one processor is required.",
                                    parent=setup)
                return
            del items[selected[0]]
        try:
            simulated_device_manager.save_components(components)
        except OSError as exc:
            messagebox.showerror("Devices", str(exc), parent=setup)
            return
        device_name.delete(0, tk.END)
        show_devices()

    ttk.Button(add_row, text="Add", command=lambda: change_devices(True)).pack(
        side="left", padx=6)
    ttk.Button(add_row, text="Remove selected",
               command=lambda: change_devices(False)).pack(side="left")
    category_box.bind("<<ComboboxSelected>>", show_devices)
    show_devices()

    def collect_setup_settings():
        return normalize_boot_settings({
            "schema_version": BOOT_SETTINGS_SCHEMA,
            "startup_app": startup_app_var.get(),
            "boot_duration": boot_duration_var.get(),
            "show_animation": show_animation_var.get(),
            "theme": theme_var.get(),
            "performance_profile": performance_profile_var.get(),
            "cpu_mode": cpu_mode_var.get(),
            "cpu_limit_percent": cpu_limit_var.get(),
            "cpu_boost_enabled": cpu_boost_var.get(),
            "gpu_mode": gpu_mode_var.get(),
            "gpu_limit_percent": gpu_limit_var.get(),
            "gpu_boost_enabled": gpu_boost_var.get(),
            "security_profile": security_profile_var.get(),
            "secure_boot_enabled": secure_boot_var.get(),
            "startup_integrity_check": integrity_check_var.get(),
            "account_lockout_enabled": lockout_var.get(),
            "recovery_console_enabled": recovery_console_var.get(),
        })

    def apply_setup_settings(settings):
        startup_app_var.set(settings["startup_app"])
        boot_duration_var.set(str(settings["boot_duration"]))
        show_animation_var.set(settings["show_animation"])
        theme_var.set(settings["theme"])
        performance_syncing["active"] = True
        try:
            performance_profile_var.set(settings["performance_profile"])
            cpu_mode_var.set(settings["cpu_mode"])
            cpu_limit_var.set(settings["cpu_limit_percent"])
            cpu_boost_var.set(settings["cpu_boost_enabled"])
            gpu_mode_var.set(settings["gpu_mode"])
            gpu_limit_var.set(settings["gpu_limit_percent"])
            gpu_boost_var.set(settings["gpu_boost_enabled"])
        finally:
            performance_syncing["active"] = False
        security_syncing["active"] = True
        try:
            security_profile_var.set(settings["security_profile"])
            secure_boot_var.set(settings["secure_boot_enabled"])
            integrity_check_var.set(settings["startup_integrity_check"])
            lockout_var.set(settings["account_lockout_enabled"])
            recovery_console_var.set(settings["recovery_console_enabled"])
        finally:
            security_syncing["active"] = False
        update_boot_summary()

    def reset_setup_settings():
        apply_setup_settings(BOOT_DEFAULTS)

    def import_setup_settings():
        path = filedialog.askopenfilename(
            parent=setup, title="Import Boot Setup settings",
            filetypes=(("Tkinter OS settings", "*.json"), ("All files", "*.*")))
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as settings_file:
                imported = normalize_boot_settings(json.load(settings_file))
            apply_setup_settings(imported)
        except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as exc:
            messagebox.showerror("Import settings", str(exc), parent=setup)

    def export_setup_settings():
        path = filedialog.asksaveasfilename(
            parent=setup, title="Export Boot Setup settings",
            defaultextension=".json", initialfile="tkinter_os_boot_settings.json",
            filetypes=(("Tkinter OS settings", "*.json"), ("All files", "*.*")))
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as settings_file:
                json.dump(collect_setup_settings(), settings_file, indent=2)
        except OSError as exc:
            messagebox.showerror("Export settings", str(exc), parent=setup)

    settings_actions = tk.Frame(startup_tab, bg="#17233a")
    settings_actions.pack(anchor="w", padx=22, pady=(20, 0))
    ttk.Button(settings_actions, text="Reset defaults",
               command=reset_setup_settings).pack(side="left", padx=4)
    ttk.Button(settings_actions, text="Import…",
               command=import_setup_settings).pack(side="left", padx=4)
    ttk.Button(settings_actions, text="Export…",
               command=export_setup_settings).pack(side="left", padx=4)

    footer = tk.Frame(shell, bg=setup_colors["card"])
    footer.pack(fill="x", padx=20, pady=(0, 14))
    tk.Label(footer, text="F10  Save & Continue     ESC  Discard & Continue",
             font=("Consolas", 9), bg=setup_colors["card"],
             fg=setup_colors["muted"]).pack(side="left", padx=5)
    closing = {"value": False}

    def leave_setup():
        if closing["value"]:
            return
        closing["value"] = True
        try:
            setup.grab_release()
        except tk.TclError:
            pass
        setup.destroy()
        boot_state["setup_open"] = False
        boot_status.config(text="Resuming startup...")
        boot_state["advance_id"] = root.after(80, advance_boot)

    def continue_boot(save_changes=False):
        if save_changes:
            updated = collect_setup_settings()
            boot_settings.update(updated)
            try:
                save_boot_settings(boot_settings)
            except OSError as exc:
                messagebox.showwarning(
                    "Boot Setup",
                    f"Could not save settings in this Windows account's app-data folder. The choices will apply for this boot only.\n\n{exc}",
                    parent=setup)
            apply_boot_theme(boot_settings["theme"])
        leave_setup()

    ttk.Button(footer, text="Continue without saving",
               command=lambda: continue_boot(False)).pack(side="right", padx=(8, 0))
    ttk.Button(footer, text="Save & Continue", style="Accent.TButton",
               command=lambda: continue_boot(True)).pack(side="right")
    setup.protocol("WM_DELETE_WINDOW", lambda: continue_boot(False))
    setup.bind("<Escape>", lambda _event: (continue_boot(False), "break")[1])
    setup.bind("<F10>", lambda _event: (continue_boot(True), "break")[1])
    setup.lift()
    setup.focus_force()
    return "break"

root.bind_all("<F2>", enter_boot_setup, add="+")
root.bind_all("<F5>", open_project_recovery_console, add="+")
root.after_idle(root.focus_force)
desktop_login_screen(startup=True)

root.mainloop()        