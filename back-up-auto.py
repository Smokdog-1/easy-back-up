import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox

# modern dark palette
BG = "#0f172a"        # main background
SURFACE = "#1e293b"   # cards and panels
BORDER = "#334155"    # thin borders
TEXT = "#f8fafc"      # main text
MUTED = "#94a3b8"     # secondary text
ACCENT = "#3b82f6"    # main accent (blue)
ACCENT_HOVER = "#60a5fa"
DANGER = "#f87171"
SUCCESS = "#34d399"
WARNING = "#fbbf24"

source = ""
backup = ""
full_backup = ""
incremental_backup = ""
differential_backup = ""
log_box = None
source_label = None
backup_label = None

# this function draws a rounded rectangle on a canvas
# tkinter has no built-in rounded shapes, so we use a smooth polygon
def round_rect(canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1,
        x2 - radius, y1, x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2, x2 - radius, y2,
        x1 + radius, y2, x1, y2, x1, y2 - radius,
        x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)

# this is a simple modern rounded button drawn on a canvas
# because the standard tk button looks old and flat
class ModernButton(tk.Canvas):
    def __init__(self, parent, text, command, color, hover, text_color="white",
                 width=200, height=42, radius=12, font=("Segoe UI", 10, "bold")):
        super().__init__(parent, width=width, height=height, bg=parent.cget("bg"),
                         highlightthickness=0, bd=0, cursor="hand2")
        self.command = command
        self.color = color
        self.hover = hover
        self.shape = round_rect(self, 1, 1, width - 1, height - 1, radius, fill=color, outline="")
        self.create_text(width // 2, height // 2, text=text, fill=text_color, font=font)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)

    # when the mouse is over the button we change its color
    def on_enter(self, event):
        self.itemconfig(self.shape, fill=self.hover)

    # when the mouse leaves we bring the original color back
    def on_leave(self, event):
        self.itemconfig(self.shape, fill=self.color)

    # when the user clicks we just run the function connected to the button
    def on_click(self, event):
        self.command()

# this function cuts a long path in the middle so it fits in a label
def short_path(path, limit=60):
    if len(path) <= limit:
        return path
    half = limit // 2
    return path[:half - 2] + "..." + path[-(half - 1):]

# this function prints a message in the GUI log window
# if there is no window yet, it prints to the console
def log(message):
    if log_box is not None:
        tag = ()
        lower = message.lower()
        if "error" in lower:
            tag = ("error",)
        elif "completed" in lower:
            tag = ("success",)
        elif "no changed" in lower:
            tag = ("warning",)
        log_box.config(state="normal")
        log_box.insert("end", message + "\n", tag)
        log_box.see("end")
        log_box.config(state="disabled")
    else:
        print(message)

# this function clears all messages from the log window
def clear_log():
    if log_box is not None:
        log_box.config(state="normal")
        log_box.delete("1.0", "end")
        log_box.config(state="disabled")

# this function checks if the file is new or changed
# it compares size and modification time with the reference file, None means no reference
def is_changed(path, reference):
    if reference is None:
        # no reference means the file is new
        return True
    info = os.stat(path)
    reference_info = os.stat(reference)
    return info.st_size != reference_info.st_size or info.st_mtime_ns != reference_info.st_mtime_ns

# this function looks for a file with the same relative name in the folders from "locations"
# it returns the first found path, and if the file is nowhere then it returns None
def find_reference(name, locations):
    for folder in locations:
        candidate = os.path.join(folder, name)
        if os.path.isfile(candidate):
            return candidate
    return None

# this function copies one file to the "destination" folder and keeps the dates
# if needed it creates missing folders on the way
def copy_file(path, name, destination):
    new_file = os.path.join(destination, name)
    os.makedirs(os.path.dirname(new_file), exist_ok=True)
    shutil.copy2(path, new_file)

# this function looks for files changed since the full backup and copies only one
# that is the file that was changed last (it has the newest modification time)
def copy_last_changed():
    # first we clear the old differential backup
    if os.path.exists(differential_backup):
        shutil.rmtree(differential_backup)
    # here we collect all changed and new files
    changed = []
    for folder, dirs, files in os.walk(source):
        for file in files:
            path = os.path.join(folder, file)
            name = os.path.relpath(path, source)
            # we compare with the copy in FULL (if it is missing then the reference is None)
            reference = os.path.join(full_backup, name)
            if not os.path.isfile(reference):
                reference = None
            if is_changed(path, reference):
                changed.append((os.stat(path).st_mtime_ns, name, path))
    # if nothing changed we copy nothing
    if not changed:
        log("No changed files!")
        return
    # we take only one file - the one with the biggest modification time
    _, name, path = max(changed)
    copy_file(path, name, differential_backup)

# this function copies to "destination" only the files that changed or are new
# "locations" is a list of folders where we look for a reference (e.g. INCREMENTAL and FULL)
def copy_changes(destination, locations):
    # we go through all files in the source folder
    for folder, dirs, files in os.walk(source):
        for file in files:
            path = os.path.join(folder, file)
            name = os.path.relpath(path, source)
            # we look for a reference and copy if the file is new or changed
            reference = find_reference(name, locations)
            if is_changed(path, reference):
                copy_file(path, name, destination)

# this function handles the button that selects the source folder
def choose_source():
    global source
    folder = filedialog.askdirectory(title="Select source folder")
    if folder:
        source = folder
        source_label.config(text=short_path(source), fg=TEXT)
        log("Selected source folder: " + source)

# this function handles the button that selects the backup folder
def choose_backup():
    global backup, full_backup, incremental_backup, differential_backup
    folder = filedialog.askdirectory(title="Select backup folder")
    if folder:
        backup = folder
        os.makedirs(backup, exist_ok=True)
        full_backup = backup + r"\FULL"
        incremental_backup = backup + r"\INCREMENTAL"
        differential_backup = backup + r"\DIFFERENTIAL"
        backup_label.config(text=short_path(backup), fg=TEXT)
        log("Selected backup folder: " + backup)

# this function handles the full backup button
def run_full_backup():
    if not source or not os.path.isdir(source):
        messagebox.showwarning("Warning", "First select a valid source folder!")
        return
    if not backup:
        messagebox.showwarning("Warning", "First select the backup folder!")
        return
    try:
        # we remove old copies so no old files are left
        for folder in [full_backup, incremental_backup, differential_backup]:
            if os.path.exists(folder):
                shutil.rmtree(folder)
        # we copy the whole source folder to FULL
        shutil.copytree(source, full_backup)
        log("Full backup completed!")
        messagebox.showinfo("Done", "Full backup completed!")
    except OSError as error:
        log("Full backup error: " + str(error))
        messagebox.showerror("Error", "Could not perform the full backup:\n" + str(error))

# this function handles the incremental backup button
def run_incremental_backup():
    if not os.path.isdir(full_backup):
        messagebox.showwarning("Warning", "First make a full backup!")
        return
    try:
        copy_changes(incremental_backup, [incremental_backup, full_backup])
        log("Incremental backup completed!")
        messagebox.showinfo("Done", "Incremental backup completed!")
    except OSError as error:
        log("Incremental backup error: " + str(error))
        messagebox.showerror("Error", "Could not perform the incremental backup:\n" + str(error))

# this function handles the differential backup button
def run_differential_backup():
    if not os.path.isdir(full_backup):
        messagebox.showwarning("Warning", "First make a full backup!")
        return
    try:
        copy_last_changed()
        log("Differential backup completed!")
        messagebox.showinfo("Done", "Differential backup completed!")
    except OSError as error:
        log("Differential backup error: " + str(error))
        messagebox.showerror("Error", "Could not perform the differential backup:\n" + str(error))

# this helper mixes two hex colors, t goes from 0 to 1
def blend_color(color1, color2, t):
    c1 = color1.lstrip("#")
    c2 = color2.lstrip("#")
    r1, g1, b1 = int(c1[0:2], 16), int(c1[2:4], 16), int(c1[4:6], 16)
    r2, g2, b2 = int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"

# this function shows a modern animated splash screen before the main window
def show_splash():
    splash = tk.Tk()
    splash.overrideredirect(True)
    width = 620
    height = 360
    x = (splash.winfo_screenwidth() - width) // 2
    y = (splash.winfo_screenheight() - height) // 2
    splash.geometry(f"{width}x{height}+{x}+{y}")

    canvas = tk.Canvas(splash, width=width, height=height, highlightthickness=0, bd=0)
    canvas.pack()

    # vertical gradient background (dark navy to deep blue)
    for line in range(height):
        t = line / (height - 1)
        color = blend_color("#0b1220", "#1e3a8a", t)
        canvas.create_line(0, line, width, line, fill=color)

    # soft decorative circles in the corners
    canvas.create_oval(430, -140, 780, 210, fill="#3b82f6", outline="", stipple="gray25")
    canvas.create_oval(-180, 220, 210, 610, fill="#60a5fa", outline="", stipple="gray25")

    # logo square in the middle
    round_rect(canvas, 278, 48, 342, 112, 18, fill=ACCENT, outline="#bfdbfe", width=1)
    canvas.create_text(310, 80, text="BC", fill="white", font=("Segoe UI", 18, "bold"))

    canvas.create_text(310, 162, text="BACKUP COPIES", fill=TEXT, font=("Segoe UI", 30, "bold"))
    canvas.create_text(310, 202, text="Fast and simple file backups", fill="#bfdbfe", font=("Segoe UI", 12))

    # three pill badges for the backup types
    labels = ["Full", "Incremental", "Differential"]
    start_x = 76
    badge_w = 148
    badge_h = 34
    for index, label in enumerate(labels):
        left = start_x + index * (badge_w + 12)
        round_rect(canvas, left, 240, left + badge_w, 240 + badge_h, 17,
                   fill="#0f172a", outline=ACCENT, width=1)
        canvas.create_text(left + badge_w // 2, 240 + badge_h // 2, text=label,
                           fill="#bfdbfe", font=("Segoe UI", 9, "bold"))

    # animated loading bar at the bottom
    bar_start = width // 2 - 120
    bar_end = width // 2 + 120
    bar_y = height - 28
    canvas.create_line(bar_start, bar_y, bar_end, bar_y, width=4, fill="#1e293b", capstyle="round")
    progress = canvas.create_line(bar_start, bar_y, bar_start + 4, bar_y, width=4,
                                  fill="#60a5fa", capstyle="round")

    def grow(step=0):
        t = min(1.0, step / 48)
        canvas.coords(progress, bar_start, bar_y, bar_start + 4 + (bar_end - bar_start - 4) * t, bar_y)
        if t < 1.0:
            splash.after(50, lambda: grow(step + 1))

    # fade in the splash screen smoothly
    alpha = 0.0

    def fade_in():
        nonlocal alpha
        alpha = min(1.0, alpha + 0.08)
        try:
            splash.attributes("-alpha", alpha)
        except tk.TclError:
            pass
        if alpha < 1.0:
            splash.after(18, fade_in)

    try:
        splash.attributes("-alpha", 0.0)
    except tk.TclError:
        pass
    splash.after(30, fade_in)
    splash.after(100, grow)
    splash.after(2650, splash.destroy)
    splash.mainloop()

# this helper creates one modern card panel and returns its inner frame
def make_card(parent, title):
    card = tk.Frame(parent, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
    card.pack(fill="x", pady=(0, 12))
    inner = tk.Frame(card, bg=SURFACE)
    inner.pack(fill="x", padx=16, pady=12)
    tk.Label(inner, text=title.upper(), font=("Segoe UI", 8, "bold"), fg=MUTED, bg=SURFACE).pack(anchor="w")
    return inner

# this function builds the main program window with buttons and the log
def build_window():
    global log_box, source_label, backup_label
    root = tk.Tk()
    root.title("Backup Copies")
    width = 760
    height = 680
    x = (root.winfo_screenwidth() - width) // 2
    y = (root.winfo_screenheight() - height) // 2
    root.geometry(f"{width}x{height}+{x}+{y}")
    root.minsize(700, 620)
    root.configure(bg=BG)

    container = tk.Frame(root, bg=BG, padx=24, pady=20)
    container.pack(fill="both", expand=True)

    # header with logo and title
    header = tk.Frame(container, bg=BG)
    header.pack(fill="x", pady=(0, 18))

    logo = tk.Canvas(header, width=46, height=46, bg=BG, highlightthickness=0, bd=0)
    logo.pack(side="left", padx=(0, 12))
    round_rect(logo, 0, 0, 46, 46, 14, fill=ACCENT, outline="")
    logo.create_text(23, 23, text="BC", fill="white", font=("Segoe UI", 13, "bold"))

    titles = tk.Frame(header, bg=BG)
    titles.pack(side="left")
    tk.Label(titles, text="Backup Copies", font=("Segoe UI", 20, "bold"), fg=TEXT, bg=BG).pack(anchor="w")
    tk.Label(titles, text="Simple and modern backup manager", font=("Segoe UI", 10), fg=MUTED, bg=BG).pack(anchor="w")

    # source folder card
    source_card = make_card(container, "Source folder")
    source_row = tk.Frame(source_card, bg=SURFACE)
    source_row.pack(fill="x", pady=(6, 0))
    source_label = tk.Label(source_row, text="Not selected", font=("Segoe UI", 11), fg=MUTED,
                            bg=SURFACE, anchor="w")
    source_label.pack(side="left", fill="x", expand=True)
    ModernButton(source_row, "Choose folder", choose_source, color="#334155", hover="#475569",
                 width=138, height=34, radius=10, font=("Segoe UI", 9, "bold")).pack(side="right")

    # backup folder card
    backup_card = make_card(container, "Backup folder")
    backup_row = tk.Frame(backup_card, bg=SURFACE)
    backup_row.pack(fill="x", pady=(6, 0))
    backup_label = tk.Label(backup_row, text="Not selected", font=("Segoe UI", 11), fg=MUTED,
                            bg=SURFACE, anchor="w")
    backup_label.pack(side="left", fill="x", expand=True)
    ModernButton(backup_row, "Choose folder", choose_backup, color="#334155", hover="#475569",
                 width=138, height=34, radius=10, font=("Segoe UI", 9, "bold")).pack(side="right")

    # action buttons row
    tk.Label(container, text="RUN BACKUP", font=("Segoe UI", 8, "bold"), fg=MUTED, bg=BG).pack(anchor="w")
    actions = tk.Frame(container, bg=BG)
    actions.pack(fill="x", pady=(6, 14))
    ModernButton(actions, "Full backup", run_full_backup, color="#2563eb", hover="#3b82f6",
                 width=220, height=44, radius=12).pack(side="left", padx=(0, 12))
    ModernButton(actions, "Incremental backup", run_incremental_backup, color="#7c3aed", hover="#8b5cf6",
                 width=220, height=44, radius=12).pack(side="left", padx=(0, 12))
    ModernButton(actions, "Differential backup", run_differential_backup, color="#0d9488", hover="#14b8a6",
                 width=220, height=44, radius=12).pack(side="left")

    # activity log card
    log_card = tk.Frame(container, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
    log_card.pack(fill="both", expand=True, pady=(0, 12))
    log_inner = tk.Frame(log_card, bg=SURFACE)
    log_inner.pack(fill="both", expand=True, padx=16, pady=12)

    log_header = tk.Frame(log_inner, bg=SURFACE)
    log_header.pack(fill="x")
    tk.Label(log_header, text="ACTIVITY LOG", font=("Segoe UI", 8, "bold"), fg=MUTED, bg=SURFACE).pack(side="left")
    ModernButton(log_header, "Clear", clear_log, color="#334155", hover="#475569",
                 width=72, height=26, radius=9, font=("Segoe UI", 8, "bold")).pack(side="right")

    text_frame = tk.Frame(log_inner, bg="#0b1220", highlightbackground=BORDER, highlightthickness=1)
    text_frame.pack(fill="both", expand=True, pady=(8, 0))
    log_box = tk.Text(text_frame, height=8, bg="#0b1220", fg="#cbd5e1", insertbackground=TEXT,
                      relief="flat", bd=0, font=("Consolas", 10), padx=10, pady=8,
                      highlightthickness=0, state="disabled", wrap="word")
    scrollbar = tk.Scrollbar(text_frame, command=log_box.yview, bg=SURFACE, troughcolor="#0b1220",
                             activebackground="#475569", relief="flat", bd=0, width=12)
    log_box.config(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    log_box.pack(side="left", fill="both", expand=True)
    log_box.tag_config("error", foreground=DANGER)
    log_box.tag_config("success", foreground=SUCCESS)
    log_box.tag_config("warning", foreground=WARNING)

    # footer with a short note and the exit button
    footer = tk.Frame(container, bg=BG)
    footer.pack(fill="x")
    tk.Label(footer, text="Python + Tkinter - no external libraries", font=("Segoe UI", 9),
             fg=MUTED, bg=BG).pack(side="left")
    ModernButton(footer, "Exit", root.destroy, color="#334155", hover="#475569",
                 width=100, height=36, radius=11, font=("Segoe UI", 9, "bold")).pack(side="right")

    log("Ready. Select the source and backup folders to start.")
    root.mainloop()

show_splash()
build_window()
