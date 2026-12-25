# Modern Clock — XFCE / X11 Edition

A native Python 3 + GTK 3 + Cairo/Pango desktop typography clock for **XFCE / X11**, matching the custom Anurati + Orbitron design of the GNOME edition without requiring GNOME Shell.

![Modern Clock — XFCE / X11 Edition](../assets/xfce-clock.png)

## Features
* **Private local fonts:** Loads `Anurati.otf`, `orbitron-medium.otf`, `Poppins.ttf`, and `Dune_Rise.otf` at runtime via `libfontconfig` — no system font changes or `fc-cache` required.
* **Optical centering & auto-scaling:** Centers visible glyph bounds cleanly and scales across monitor resolutions.
* **Configurable layout:** Supports 12h/24h time, text or numeric date, screen position (`center`, `top-left`, `top-right`, `bottom-left`, `bottom-right`), scale, gaps, and subtle glitch flash.
* **Crash-safe runner:** `run-clock.sh` rotates logs and restarts cleanly if needed.

## Requirements
* Linux with X11 (XFCE4)
* Python 3 with PyGObject & Cairo (`python3-gi`, `python3-gi-cairo`, `gir1.2-gtk-3.0`, `gir1.2-pango-1.0`)

## Quick Install
```bash
chmod +x install.sh
./install.sh
```
This installs into `~/.local/share/modernclock-xfce/` and adds an XFCE autostart entry at `~/.config/autostart/modernclock-xfce.desktop`.

To run manually right away:
```bash
bash ~/.local/share/modernclock-xfce/run-clock.sh &
```

## Configuration
Edit `~/.config/modernclock-xfce/settings.json` (optional):
```json
{
  "use_24h": false,
  "date_format": "text",
  "position": "center",
  "offset_y": 370,
  "scale": 1.0,
  "glitch": true
}
```
