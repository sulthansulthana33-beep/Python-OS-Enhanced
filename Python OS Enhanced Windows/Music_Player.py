"""Music player using Windows' built-in MCI audio (no pip packages)."""
import ctypes, os
import tkinter as tk
from tkinter import ttk, filedialog

ALIAS = "tkos_music"
_window = None


def mci(command):
    buffer = ctypes.create_unicode_buffer(260)
    error = ctypes.windll.winmm.mciSendStringW(command, buffer, 260, 0)
    if error:
        ctypes.windll.winmm.mciGetErrorStringW(error, buffer, 260)
        raise OSError(buffer.value)
    return buffer.value


def clock(ms):
    return f"{ms // 60000}:{ms // 1000 % 60:02d}"


def open_music_player(root):
    global _window
    if _window is not None and _window.winfo_exists():
        _window.lift()
        return
    window = _window = tk.Toplevel(root)
    window.title("Music Player")
    window.geometry("520x420")
    songs = []
    state = {"index": None, "playing": False, "length": 0}

    title = tk.Label(window, text="Add some music to begin", font=("Segoe UI", 12, "bold"))
    title.pack(fill="x", padx=10, pady=8)
    playlist = tk.Listbox(window)
    playlist.pack(fill="both", expand=True, padx=10)
    progress = ttk.Scale(window, from_=0, to=100)
    progress.pack(fill="x", padx=10, pady=(8, 0))
    time_label = tk.Label(window, text="0:00 / 0:00")
    time_label.pack()

    def close_song():
        try:
            mci(f"close {ALIAS}")
        except OSError:
            pass  # nothing was open
        state.update(playing=False, length=0)

    def set_volume(value):
        if state["length"]:
            try:
                mci(f"setaudio {ALIAS} volume to {int(float(value)) * 10}")
            except OSError:
                pass  # some formats have no volume control

    def play(index):
        if not songs:
            return
        close_song()
        index %= len(songs)
        state["index"] = index
        playlist.selection_clear(0, "end")
        playlist.selection_set(index)
        playlist.see(index)
        name = os.path.basename(songs[index])
        try:
            mci(f'open "{songs[index]}" type mpegvideo alias {ALIAS}')
            mci(f"set {ALIAS} time format milliseconds")
            state["length"] = int(mci(f"status {ALIAS} length"))
            set_volume(volume.get())
            mci(f"play {ALIAS}")
        except (OSError, ValueError) as error:
            close_song()
            title.config(text=f"Cannot play {name}: {error}")
            return
        state["playing"] = True
        progress.config(to=state["length"])
        title.config(text=name)

    def toggle():
        if not state["length"]:
            selected = playlist.curselection()
            play(selected[0] if selected else 0)
            return
        mci(f"{'pause' if state['playing'] else 'resume'} {ALIAS}")
        state["playing"] = not state["playing"]

    def stop():
        close_song()
        progress.set(0)
        time_label.config(text="0:00 / 0:00")

    def step(amount):
        play((state["index"] or 0) + amount)

    def seek(_event):
        if state["length"]:
            mci(f"play {ALIAS} from {int(progress.get())}")
            if not state["playing"]:
                mci(f"pause {ALIAS}")

    def add():
        files = filedialog.askopenfilenames(parent=window, title="Add music",
            filetypes=[("Audio", "*.mp3 *.wav *.wma")])
        for path in files:
            path = os.path.normpath(path)
            songs.append(path)
            playlist.insert("end", os.path.basename(path))

    bar = ttk.Frame(window)
    bar.pack(pady=6)
    for text, action in (("Add", add), ("⏮", lambda: step(-1)), ("Play / Pause", toggle),
                         ("Stop", stop), ("⏭", lambda: step(1))):
        ttk.Button(bar, text=text, command=action).pack(side="left", padx=2)
    volume = tk.Scale(window, from_=0, to=100, orient="horizontal", label="Volume",
                      command=set_volume)
    volume.set(70)
    volume.pack(fill="x", padx=10, pady=(0, 8))

    def update():
        dragging = str(progress.state()).find("pressed") >= 0
        if state["playing"]:
            position = int(mci(f"status {ALIAS} position"))
            if mci(f"status {ALIAS} mode") == "stopped":
                if state["index"] + 1 < len(songs):
                    step(1)
                else:
                    stop()
            elif not dragging:
                progress.set(position)
                time_label.config(text=f"{clock(position)} / {clock(state['length'])}")
        window.after(400, update)

    playlist.bind("<Double-1>", lambda _event: play(playlist.curselection()[0])
                  if playlist.curselection() else None)
    progress.bind("<ButtonRelease-1>", seek)
    window.bind("<Destroy>", lambda e: close_song() if e.widget is window else None)
    update()
