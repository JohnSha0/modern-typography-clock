# Modern Typography Clock

A modern, minimalist desktop typography clock with two native editions:

* **GNOME Edition (root directory):** GNOME Shell 46–50 extension (`Wayland` & `X11`) — renders behind application windows with `Anurati` + `Orbitron` typography and dynamic scaling.
* **[XFCE / X11 Edition (`xfce/`)](xfce/README.md)** *(`v1.0.0-xfce` release)*: Native Python 3 + GTK 3 + Cairo/Pango desktop widget for XFCE/X11 with private bundled fonts and 1-command autostart install.

## Screenshots

![Modern Typography Clock — Sci-Fi Space](assets/clock-scifi-space.png)
![Modern Typography Clock — Sci-Fi Glitch](assets/clock-scifi-glitch.png)
![Modern Typography Clock — XFCE Desktop](assets/xfce-clock.png)

## Preview Layout
```text
      WEDNESDAY
    03 JUNE 2026
    - 06:30 PM -
```

## GNOME Installation
```bash
mkdir -p ~/.local/share/gnome-shell/extensions/modernclock@gnome-port
cp -r extension.js stylesheet.css src fonts ~/.local/share/gnome-shell/extensions/modernclock@gnome-port/
gnome-extensions enable modernclock@gnome-port
```

## XFCE / X11 Installation
```bash
cd xfce
chmod +x install.sh
./install.sh
```
See [xfce/README.md](xfce/README.md) for configuration options.
