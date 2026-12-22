import customtkinter as ctk
from PIL import Image


# ==========================================
# GPU DATABASE
# ==========================================

GPU_DATABASE = {
    "BlueForce": [
        "BlueForce AGX 190",
        "BlueForce AGX 180",
        "BlueForce AGX 170",
        "BlueForce AGX 160",
        "BlueForce AGX 150"
    ],

    "Quadro": [
        "Quadro Q9000",
        "Quadro Q8000",
        "Quadro Q7000",
        "Quadro Q6000"
    ],

    "AGX Pro": [
        "AGX Pro 9900",
        "AGX Pro 9800",
        "AGX Pro 9700",
        "AGX Pro 9600"
    ],

    "Titan": [
        "Titan X90",
        "Titan X80",
        "Titan X70"
    ]
}


# ==========================================
# BACKGROUND IMAGE PATHS
# ==========================================

MAIN_BACKGROUND = (
    "C://Users//LEGION//OneDrive//Desktop//Nswift GPU Drivers//Nswift_logo.png"
)

INSTALL_BACKGROUND = (
    "C://Users//LEGION//OneDrive//Desktop//Nswift GPU Drivers//2nd_image.png"
)


# ==========================================
# APPEARANCE
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ==========================================
# MAIN WINDOW
# ==========================================

root = ctk.CTk()
root.title("Nswift GPU Driver Installer")

width = 800
height = 600

# Remove title bar from first window
root.overrideredirect(True)

# Center window
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()

x = (screen_width - width) // 2
y = (screen_height - height) // 2

root.geometry(f"{width}x{height}+{x}+{y}")

# Escape closes application from first window
root.bind("<Escape>", lambda event: root.destroy())


# ==========================================
# FIRST WINDOW BACKGROUND
# ==========================================

main_image = Image.open(MAIN_BACKGROUND)

main_bg_image = ctk.CTkImage(
    light_image=main_image,
    dark_image=main_image,
    size=(width, height)
)

main_bg_label = ctk.CTkLabel(
    root,
    image=main_bg_image,
    text="",
    width=width,
    height=height
)

main_bg_label.place(x=0, y=0)


# ==========================================
# TITLE
# ==========================================

title_lbl = ctk.CTkLabel(
    root,
    text="Nswift GPU Driver Installer",
    font=("Arial", 26, "bold"),
    text_color="white",
    fg_color="#222222",
    corner_radius=10
)

title_lbl.place(
    relx=0.5,
    y=40,
    anchor="n"
)


# ==========================================
# UPDATE GPU MODELS
# ==========================================

def update_gpu_models(selected_series):

    models = GPU_DATABASE[selected_series]

    gpu_model_menu.configure(values=models)
    gpu_model_menu.set(models[0])


# ==========================================
# GPU SERIES
# ==========================================

series_label = ctk.CTkLabel(
    root,
    text="Select GPU Series",
    font=("Arial", 17, "bold"),
    text_color="white",
    fg_color="#222222",
    corner_radius=6
)

series_label.place(x=250, y=180)

gpu_series_menu = ctk.CTkOptionMenu(
    root,
    values=list(GPU_DATABASE.keys()),
    width=300,
    height=40,
    command=update_gpu_models
)

gpu_series_menu.place(x=250, y=215)


# ==========================================
# GPU MODEL
# ==========================================

model_label = ctk.CTkLabel(
    root,
    text="Select GPU Model",
    font=("Arial", 17, "bold"),
    text_color="white",
    fg_color="#222222",
    corner_radius=6
)

model_label.place(x=250, y=280)

gpu_model_menu = ctk.CTkOptionMenu(
    root,
    values=GPU_DATABASE["BlueForce"],
    width=300,
    height=40
)

gpu_model_menu.place(x=250, y=315)

# Default selections
gpu_series_menu.set("BlueForce")
gpu_model_menu.set("BlueForce AGX 190")


# ==========================================
# INSTALLATION WINDOW
# ==========================================

installation_window = None


def open_installation_window():

    global installation_window

    # Prevent duplicate installation windows
    if (
        installation_window is not None
        and installation_window.winfo_exists()
    ):
        installation_window.lift()
        return

    selected_series = gpu_series_menu.get()
    selected_model = gpu_model_menu.get()

    # Create installation window
    win = ctk.CTkToplevel(root)
    installation_window = win

    win.title("Nswift Driver Installation")
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.configure(fg_color="#101820")
    win.resizable(False, False)

    # Do not use win.transient(root) here because
    # the main window will be hidden.

    # ======================================
    # RETURN TO FIRST WINDOW
    # ======================================

    progress_job = None

    def finish_installation():
        nonlocal progress_job

        # Cancel pending progress updates
        if progress_job is not None:
            try:
                win.after_cancel(progress_job)
            except Exception:
                pass

            progress_job = None

        # Close second window
        win.destroy()

        # Show first window again
        root.deiconify()
        root.lift()
        root.focus_force()

    # Close button also returns to first window
    win.protocol(
        "WM_DELETE_WINDOW",
        finish_installation
    )

    # Escape returns to first window
    win.bind(
        "<Escape>",
        lambda event: finish_installation()
    )

    # ======================================
    # SECOND WINDOW BACKGROUND
    # ======================================

    try:
        install_image = Image.open(INSTALL_BACKGROUND)

        install_bg_image = ctk.CTkImage(
            light_image=install_image,
            dark_image=install_image,
            size=(width, height)
        )

        install_bg_label = ctk.CTkLabel(
            win,
            image=install_bg_image,
            text="",
            width=width,
            height=height
        )

        install_bg_label.place(x=0, y=0)

        # Maintain image reference
        win.install_bg_image = install_bg_image

    except Exception as error:
        print("Background image error:", error)

    # ======================================
    # INSTALLATION TITLE
    # ======================================

    install_title = ctk.CTkLabel(
        win,
        text="Nswift Driver Installation",
        font=("Arial", 28, "bold"),
        text_color="white",
        fg_color="#222222",
        corner_radius=10
    )

    install_title.place(
        relx=0.5,
        y=75,
        anchor="center"
    )

    # ======================================
    # SELECTED GPU
    # ======================================

    gpu_info = ctk.CTkLabel(
        win,
        text=(
            f"GPU Series: {selected_series}\n"
            f"Installing driver for:\n"
            f"Nswift {selected_model}"
        ),
        font=("Arial", 20),
        text_color="#00BFFF",
        fg_color="#222222",
        corner_radius=10,
        justify="center"
    )

    gpu_info.place(
        relx=0.5,
        y=190,
        anchor="center"
    )

    # ======================================
    # INSTALLATION STATUS
    # ======================================

    status_label = ctk.CTkLabel(
        win,
        text="Preparing installation...",
        font=("Arial", 16),
        text_color="white",
        fg_color="#222222",
        corner_radius=8
    )

    status_label.place(
        relx=0.5,
        y=310,
        anchor="center"
    )

    # ======================================
    # PROGRESS BAR
    # ======================================

    progress_bar = ctk.CTkProgressBar(
        win,
        width=500,
        height=20,
        corner_radius=10,
        progress_color="#00BFFF"
    )

    progress_bar.place(
        relx=0.5,
        y=370,
        anchor="center"
    )

    progress_bar.set(0)

    # ======================================
    # PERCENTAGE
    # ======================================

    percent_label = ctk.CTkLabel(
        win,
        text="0%",
        font=("Arial", 20, "bold"),
        text_color="white",
        fg_color="#222222",
        corner_radius=8
    )

    percent_label.place(
        relx=0.5,
        y=420,
        anchor="center"
    )

    # ======================================
    # FINISH BUTTON
    # ======================================

    finish_button = ctk.CTkButton(
        win,
        text="Finish",
        font=("Arial", 17, "bold"),
        width=180,
        height=45,
        corner_radius=10,
        command=finish_installation
    )

    # The Finish button appears at 100%.

    # ======================================
    # INSTALLATION SIMULATION
    # ======================================

    progress = 0

    def update_progress():

        nonlocal progress, progress_job

        progress_job = None

        if not win.winfo_exists():
            return

        progress += 1

        progress_bar.set(progress / 100)

        percent_label.configure(
            text=f"{progress}%"
        )

        if progress < 20:
            status_label.configure(
                text="Preparing installation..."
            )

        elif progress < 45:
            status_label.configure(
                text="Checking GPU compatibility..."
            )

        elif progress < 75:
            status_label.configure(
                text="Extracting driver files..."
            )

        elif progress < 100:
            status_label.configure(
                text="Configuring driver components..."
            )

        else:
            status_label.configure(
                text="Installation simulation completed!"
            )

            finish_button.place(
                relx=0.5,
                y=500,
                anchor="center"
            )

            return

        progress_job = win.after(
            80,
            update_progress
        )

    # ======================================
    # SHOW SECOND WINDOW
    # ======================================

    def show_installation():

        if not win.winfo_exists():
            return

        # Hide first window
        root.withdraw()

        # Ensure second window is visible
        win.deiconify()
        win.lift()
        win.focus_force()

    # Show installation window after creation
    win.after(200, show_installation)

    # Start progress simulation
    progress_job = win.after(
        500,
        update_progress
    )


# ==========================================
# INSTALL BUTTON
# ==========================================

install_btn = ctk.CTkButton(
    root,
    text="Install Driver",
    font=("Arial", 17, "bold"),
    width=220,
    height=45,
    corner_radius=12,
    command=open_installation_window
)

install_btn.place(
    relx=0.5,
    y=420,
    anchor="center"
)


# ==========================================
# RUN APPLICATION
# ==========================================

root.mainloop()