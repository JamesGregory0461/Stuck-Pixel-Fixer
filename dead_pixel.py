"""
dead_pixel.py — all-in-one stuck pixel hider
─────────────────────────────────────────────────
python dead_pixel.py           →  silent black pixel overlay (boot mode)
python dead_pixel.py --config  →  GUI configurator
─────────────────────────────────────────────────
No dependencies outside the Python standard library.
"""

import tkinter as tk
from tkinter import ttk
import json, os, sys, subprocess, ctypes
from ctypes import wintypes
from pathlib import Path

CONFIG_PATH   = Path(__file__).parent / "dead_pixel_config.json"
SHORTCUT_NAME = "DeadPixelOverlay"
PROCESS_TITLE = "Dead Pixel Overlay"

# Win32 constants for click-through
GWL_EXSTYLE      = -20
WS_EX_LAYERED    = 0x00080000
WS_EX_TRANSPARENT = 0x00000020


# ── monitor enumeration ───────────────────────────────────────────────────────

def get_monitors():
    """Returns list of (x, y, w, h) for each monitor in display order."""
    monitors = []

    def callback(hmonitor, hdc, lprect, lparam):
        r = lprect.contents
        monitors.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    MonitorEnumProc = ctypes.WINFUNCTYPE(
        ctypes.c_bool,
        ctypes.c_ulong, ctypes.c_ulong,
        ctypes.POINTER(wintypes.RECT),
        ctypes.c_double
    )
    ctypes.windll.user32.EnumDisplayMonitors(None, None, MonitorEnumProc(callback), 0)
    return monitors if monitors else [(0, 0, 1920, 1080)]


# ── click-through ─────────────────────────────────────────────────────────────

def make_clickthrough(hwnd):
    """Sets WS_EX_LAYERED | WS_EX_TRANSPARENT on the window so clicks pass through."""
    style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongW(
        hwnd, GWL_EXSTYLE, style | WS_EX_LAYERED | WS_EX_TRANSPARENT
    )


# ── helpers ───────────────────────────────────────────────────────────────────

def load_config():
    defaults = {"x": 0, "y": 0, "size": 9, "monitor": 0}
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            data = json.load(f)
        defaults.update(data)
    return defaults

def save_config(x, y, size, monitor):
    with open(CONFIG_PATH, "w") as f:
        json.dump({"x": x, "y": y, "size": size, "monitor": monitor}, f)

def get_bat_path():
    startup = Path(os.environ["APPDATA"]) / r"Microsoft\Windows\Start Menu\Programs\Startup"
    return startup / f"{SHORTCUT_NAME}.bat"

def install_startup():
    try:
        pythonw = Path(sys.executable).parent / "pythonw.exe"
        bat = get_bat_path()
        bat.parent.mkdir(parents=True, exist_ok=True)
        bat.write_text(f'@echo off\nstart "" "{pythonw}" "{Path(__file__).resolve()}"\n')
        return "✓ Installed to startup"
    except Exception as e:
        return f"✗ {e}"

def uninstall_startup():
    bat = get_bat_path()
    if bat.exists():
        bat.unlink()
        return "✓ Removed from startup"
    return "✗ Not currently installed"


# ── silent overlay (boot mode) ────────────────────────────────────────────────

def run_silent():
    cfg = load_config()
    x, y, size = cfg["x"], cfg["y"], cfg["size"]
    half = size // 2

    root = tk.Tk()
    root.title(PROCESS_TITLE)          # shows in Task Manager as "Dead Pixel Overlay"
    root.overrideredirect(True)
    root.configure(bg="black")
    root.geometry(f"{size}x{size}+{x - half}+{y - half}")
    root.attributes("-topmost", True)
    root.lift()

    # Click-through — apply after window is mapped
    def apply_clickthrough():
        hwnd = ctypes.windll.user32.FindWindowW(None, PROCESS_TITLE)
        if hwnd:
            make_clickthrough(hwnd)
    root.after(100, apply_clickthrough)

    def keep_on_top():
        root.attributes("-topmost", True)
        root.lift()
        root.after(2000, keep_on_top)

    keep_on_top()
    root.mainloop()


# ── configurator GUI ──────────────────────────────────────────────────────────

def run_configurator():
    cfg = load_config()
    monitors = get_monitors()

    root = tk.Tk()
    root.title("Dead Pixel — Config")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    mon_idx  = tk.IntVar(value=min(cfg["monitor"], len(monitors) - 1))
    var_x    = tk.IntVar(value=cfg["x"])
    var_y    = tk.IntVar(value=cfg["y"])
    var_size = tk.IntVar(value=cfg["size"])
    step_var = tk.IntVar(value=1)

    def current_monitor():
        return monitors[mon_idx.get()]

    # ── black square overlay ──────────────────────────────────────────────────
    sq = tk.Toplevel(root)
    sq.overrideredirect(True)
    sq.attributes("-topmost", True)
    sq.configure(bg="black")

    def refresh_square(*_):
        size = var_size.get()
        half = size // 2
        sq.geometry(f"{size}x{size}+{var_x.get() - half}+{var_y.get() - half}")
        try:
            lbl_pos.config(text=f"({var_x.get()},  {var_y.get()})  —  {size}×{size} px")
        except NameError:
            pass

    refresh_square()

    def on_monitor_change(*_):
        mx, my, mw, mh = current_monitor()
        # Re-centre the square on the new monitor
        cx, cy = mx + mw // 2, my + mh // 2
        var_x.set(cx)
        var_y.set(cy)
        sl_x.config(from_=mx, to=mx + mw - 1)
        sl_y.config(from_=my, to=my + mh - 1)
        refresh_square()

    def nudge(axis, sign):
        s = step_var.get()
        mx, my, mw, mh = current_monitor()
        if axis == "x":
            var_x.set(max(mx, min(mx + mw - 1, var_x.get() + sign * s)))
        else:
            var_y.set(max(my, min(my + mh - 1, var_y.get() + sign * s)))
        refresh_square()

    def on_key(e):
        {"Left":  lambda: nudge("x", -1),
         "Right": lambda: nudge("x",  1),
         "Up":    lambda: nudge("y", -1),
         "Down":  lambda: nudge("y",  1)}.get(e.keysym, lambda: None)()
    root.bind("<Key>", on_key)
    root.focus_force()

    # ── layout ────────────────────────────────────────────────────────────────
    P = dict(padx=12, pady=5)

    tk.Label(root,
             text="You should see a black square on screen.\n"
                  "Select your monitor, position the square over your stuck\n"
                  "pixel, shrink it to fit, then Save & Lock.",
             justify="left", wraplength=370).pack(**P)

    # Monitor selector
    mf = tk.Frame(root)
    mf.pack(fill="x", padx=12, pady=4)
    tk.Label(mf, text="Monitor:", width=14, anchor="w").pack(side="left")
    mon_labels = [f"Monitor {i+1}  ({w}×{h} at {x},{y})"
                  for i, (x, y, w, h) in enumerate(monitors)]
    mon_combo = ttk.Combobox(mf, values=mon_labels, state="readonly", width=32)
    mon_combo.current(mon_idx.get())
    mon_combo.pack(side="left", padx=4)

    def on_combo_select(e):
        mon_idx.set(mon_combo.current())
        on_monitor_change()
    mon_combo.bind("<<ComboboxSelected>>", on_combo_select)

    mx0, my0, mw0, mh0 = current_monitor()

    # X / Y sliders
    xf = tk.Frame(root)
    xf.pack(fill="x", padx=12, pady=2)
    tk.Label(xf, text="X  (horizontal)", width=14, anchor="w").pack(side="left")
    tk.Button(xf, text="◀", width=2, command=lambda: nudge("x", -1)).pack(side="left")
    sl_x = tk.Scale(xf, from_=mx0, to=mx0+mw0-1, orient="horizontal",
                    variable=var_x, command=refresh_square, showvalue=False, length=220)
    sl_x.pack(side="left", padx=3)
    tk.Button(xf, text="▶", width=2, command=lambda: nudge("x",  1)).pack(side="left")

    yf = tk.Frame(root)
    yf.pack(fill="x", padx=12, pady=2)
    tk.Label(yf, text="Y  (vertical)", width=14, anchor="w").pack(side="left")
    tk.Button(yf, text="▲", width=2, command=lambda: nudge("y", -1)).pack(side="left")
    sl_y = tk.Scale(yf, from_=my0, to=my0+mh0-1, orient="horizontal",
                    variable=var_y, command=refresh_square, showvalue=False, length=220)
    sl_y.pack(side="left", padx=3)
    tk.Button(yf, text="▼", width=2, command=lambda: nudge("y",  1)).pack(side="left")

    # Size slider
    sf2 = tk.Frame(root)
    sf2.pack(fill="x", padx=12, pady=2)
    tk.Label(sf2, text="Size (px):", width=14, anchor="w").pack(side="left")
    tk.Button(sf2, text="−", width=2,
              command=lambda: (var_size.set(max(1, var_size.get()-1)), refresh_square())).pack(side="left")
    tk.Scale(sf2, from_=1, to=30, orient="horizontal", variable=var_size,
             command=refresh_square, showvalue=False, length=220).pack(side="left", padx=3)
    tk.Button(sf2, text="+", width=2,
              command=lambda: (var_size.set(min(30, var_size.get()+1)), refresh_square())).pack(side="left")

    # Arrow step
    sf = tk.Frame(root)
    sf.pack(fill="x", padx=12, pady=(2, 0))
    tk.Label(sf, text="Arrow step:", width=14, anchor="w").pack(side="left")
    for v in (1, 5, 10):
        tk.Radiobutton(sf, text=f"{v} px", variable=step_var, value=v).pack(side="left")

    lbl_pos = tk.Label(root, text="", font=("Courier", 10), fg="#222")
    lbl_pos.pack(pady=6)
    refresh_square()

    lbl_status = tk.Label(root, text="", fg="green")
    lbl_status.pack()

    def flash(msg, ok=True):
        lbl_status.config(text=msg, fg="green" if ok else "#c00")
        root.after(3000, lambda: lbl_status.config(text=""))

    def on_save():
        save_config(var_x.get(), var_y.get(), var_size.get(), mon_idx.get())
        pythonw = Path(sys.executable).parent / "pythonw.exe"
        launcher = str(pythonw) if pythonw.exists() else sys.executable
        subprocess.Popen(
            [launcher, str(Path(__file__).resolve())],
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )
        root.destroy()

    bf = tk.Frame(root)
    bf.pack(pady=10)
    tk.Button(bf, text="Save & Lock", width=14, command=on_save).pack(side="left", padx=4)
    tk.Button(bf, text="Install on Boot", width=14,
              command=lambda: flash(install_startup())).pack(side="left", padx=4)
    tk.Button(bf, text="Uninstall", width=10,
              command=lambda: flash(uninstall_startup())).pack(side="left", padx=4)

    root.mainloop()


# ── entry ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if "--config" in sys.argv:
        run_configurator()
    else:
        run_silent()
