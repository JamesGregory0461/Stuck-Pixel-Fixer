# dead_pixel.py

A tiny Python utility that covers a stuck or dead pixel with a black square overlay. Sits silently in the background, always on top, click-through enabled.

Built for Windows. No dependencies outside the Python standard library.

---

## Usage

### First time setup
```
python dead_pixel.py --config
```
This opens the configurator. You should see a black square appear on your screen.

1. Select your monitor from the dropdown
2. Use the sliders or arrow keys to position the square over your stuck pixel
3. Use the size slider to shrink it until it just covers the pixel
4. Click **Save & Lock** — the config window closes and the overlay stays running independently

### Run the overlay directly
```
python dead_pixel.py
```
Runs the silent overlay immediately using whatever position was last saved.

### Install to run on boot
Open the configurator (`--config`) and click **Install on Boot**. Uses the Windows Startup folder — no admin rights required.

### Uninstall from boot
Either click **Uninstall** in the configurator, or manually delete:
```
%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DeadPixelOverlay.bat
```

---

## Features

- Live positioning — the actual overlay square moves in real time as you adjust
- Multi-monitor support — monitor dropdown with per-screen coordinate bounds
- Click-through — clicks pass through the overlay via `WS_EX_TRANSPARENT`
- Re-asserts topmost every 2 seconds so nothing can cover it
- Config saved to `dead_pixel_config.json` next to the script

---

## Config file

`dead_pixel_config.json` is created automatically on first save. You can edit it manually if needed:

```json
{
  "x": 1920,
  "y": 540,
  "size": 3,
  "monitor": 1
}
```

`x` and `y` are absolute screen coordinates. `size` is the square's side length in pixels. `monitor` is the zero-indexed monitor number.

---

## Killing the overlay

The process runs as `pythonw.exe`. Find it in Task Manager and end it, or just reboot and don't reinstall.

---

## Requirements

- Windows (uses Win32 API via `ctypes`)
- Python 3.x with Tkinter (included in standard Python installs)
