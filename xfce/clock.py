#!/usr/bin/python3
"""Modern Clock — XFCE Edition, native XFCE/X11 port."""
import argparse
import ctypes
import datetime
import fcntl
import json
import os
from pathlib import Path
import random
import signal
import sys

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo

ROOT = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "modernclock-xfce" / "settings.json"
DEFAULTS = dict(use_24h=False, date_format="text", position="center", offset_y=370,
                margin_x=60, margin_y=80, scale=1.0, day_date_gap=22, date_time_gap=20, glitch=True)
DAYS = "MONDAY TUESDAY WEDNESDAY THURSDAY FRIDAY SATURDAY SUNDAY".split()
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
POSITIONS = ("center", "top-left", "top-right", "bottom-left", "bottom-right")


def settings():
    result = DEFAULTS.copy()
    try:
        loaded = json.loads(CONFIG.read_text())
        if isinstance(loaded, dict):
            result.update({k: v for k, v in loaded.items() if k in result})
    except (OSError, ValueError):
        pass
    if result["position"] not in POSITIONS:
        result["position"] = "center"
    try:
        result["scale"] = max(.35, min(2., float(result["scale"])))
        result["offset_y"] = max(-1080, min(1080, int(result["offset_y"])))
        for k in ("margin_x", "margin_y"):
            result[k] = max(0, min(500, int(result[k])))
        for k in ("day_date_gap", "date_time_gap"):
            result[k] = max(0, min(100, int(result[k])))
    except (TypeError, ValueError):
        for k in ("scale", "offset_y", "margin_x", "margin_y", "day_date_gap", "date_time_gap"):
            result[k] = DEFAULTS[k]
    return result


def register_fonts():
    # Private fonts: no change to the system font configuration, no fc-cache needed.
    fc = ctypes.CDLL("libfontconfig.so.1")
    fc.FcConfigGetCurrent.restype = ctypes.c_void_p
    fc.FcConfigAppFontAddFile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    fc.FcConfigAppFontAddFile.restype = ctypes.c_int
    config = fc.FcConfigGetCurrent()
    for name in ("Anurati.otf", "orbitron-medium.otf", "Poppins.ttf", "Dune_Rise.otf"):
        font = ROOT / "fonts" / name
        if font.is_file() and not fc.FcConfigAppFontAddFile(config, os.fsencode(font)):
            print(f"Could not load font: {font}", file=sys.stderr)


def time_strings(now, cfg):
    date = (now.strftime("%d.%m.%Y") if cfg["date_format"] == "numeric"
            else f"{now.day:02} {MONTHS[now.month - 1]} {now.year}")
    time = now.strftime("%H:%M") if cfg["use_24h"] else (
        f"{now.hour % 12 or 12:02}:{now.minute:02} {'AM' if now.hour < 12 else 'PM'}")
    return DAYS[now.weekday()], date, f"- {time} -"


def render(now, cfg, width, height, flash=None):
    # Match the dynamic in-code styles (rather than the obsolete GNOME CSS).
    scale = height / 1080 * cfg["scale"]
    labels = time_strings(now, cfg)
    families = ("Anurati", "Orbitron", "Orbitron")

    def layouts(s):
        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1))
        sub = round(23 * s * 1.16)
        sizes = (round(86 * s * 1.32), round(sub * 1.40), round(sub * 1.25))
        spacing = (round(20 * s), round(4 * s), round(4 * s))
        rows = []
        for label, family, size, ls in zip(labels, families, sizes, spacing):
            layout = PangoCairo.create_layout(ctx)
            desc = Pango.FontDescription()
            desc.set_family(family)
            desc.set_absolute_size(max(1, size) * Pango.SCALE)
            layout.set_font_description(desc)
            layout.set_text(label, -1)
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_letter_spacing_new(ls * Pango.SCALE))
            layout.set_attributes(attrs)
            ink, logical = layout.get_pixel_extents()
            rows.append((layout, ink, logical))
        return rows

    rows = layouts(scale)
    pad = max(10, round(14 * scale))
    desired = max(r[1].width for r in rows) + pad * 2
    if desired > width - 2:
        scale *= (width - 2) / desired
        rows = layouts(scale)
        pad = max(10, round(14 * scale))
    gap1 = max(0, round(cfg["day_date_gap"] * scale))
    gap2 = max(0, round(cfg["date_time_gap"] * scale))
    ww = max(r[1].width for r in rows) + pad * 2
    hh = sum(r[1].height for r in rows) + gap1 + gap2 + pad * 2
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, ww, hh)
    cr = cairo.Context(surface)
    y = pad
    for i, (layout, ink, logical) in enumerate(rows):
        # Optical centre: centre the visible glyphs, not the font advance widths.
        cx, cy = (ww - ink.width) / 2 - ink.x, y - ink.y
        affected = flash and ((flash[0] == "day" and i == 0) or
                              (flash[0] == "time" and i == 2))
        phase = flash[1] if affected else -1

        def glyphs(dx=0, dy=0):
            cr.new_path()
            cr.move_to(cx + dx, cy + dy)
            PangoCairo.layout_path(cr, layout)

        if affected and phase != 1:
            # Brief RGB separation, then snap back without shifting the clock.
            shift = max(2, round((6 if i == 0 else 4) * scale))
            if phase == 2:
                shift = -shift
            glyphs(-shift, 0)
            cr.set_source_rgba(1, .12, .26, .90)
            cr.fill()
            glyphs(shift, 0)
            cr.set_source_rgba(.15, .90, 1, .90)
            cr.fill()

        glyphs()
        if i == 0:
            cr.set_source_rgba(0, 0, 0, .62)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            cr.set_line_width(max(1.3, 3 * scale))
            cr.stroke_preserve()
        color = ((1, .30, .30) if i == 0 else (.49, .98, 1)) if affected and phase == 1 else (1, 1, 1)
        cr.set_source_rgb(*color)
        cr.fill()
        if affected and phase == 2:
            # A short displaced horizontal scanline, always inside the same bounds.
            cr.save()
            cr.rectangle(0, y + ink.height * .36, ww, max(2, ink.height * .14))
            cr.clip()
            glyphs(-shift * 1.3, 0)
            cr.set_source_rgb(.49, .98, 1)
            cr.fill()
            cr.restore()
        y += ink.height + (gap1 if i == 0 else gap2)
    surface.flush()
    return surface


def visible_region(surface):
    """Binary shaped-window fallback for X11 when compositing is disabled."""
    return Gdk.cairo_region_create_from_surface(surface)


def position(cfg, width, height, ww, hh):
    scale = height / 1080
    mx, my = round(cfg["margin_x"] * scale), round(cfg["margin_y"] * scale)
    pos = cfg["position"]
    if pos == "center":
        x, y = (width - ww) // 2, (height - hh) // 2 + round(cfg["offset_y"] * scale)
    else:
        x = mx if pos.endswith("left") else width - ww - mx
        y = my if pos.startswith("top") else height - hh - my
    return max(0, min(width - ww, x)), max(0, min(height - hh, y))


class Clock:
    def __init__(self):
        self.screen = Gdk.Screen.get_default()
        self.display = Gdk.Display.get_default()
        self.window = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
        self.window.set_title("Modern Clock — XFCE Edition")
        # XFCE's desktop window can cover other DESKTOP windows. A normal
        # window in the below layer remains above the wallpaper.
        self.window.set_type_hint(Gdk.WindowTypeHint.NORMAL)
        self.window.set_keep_below(True)
        self.window.set_decorated(False)
        self.window.set_gravity(Gdk.Gravity.NORTH_WEST)
        self.window.set_skip_taskbar_hint(True)
        self.window.set_skip_pager_hint(True)
        self.window.set_accept_focus(False)
        self.window.set_focus_on_map(False)
        self.window.stick()
        self.window.set_app_paintable(True)
        visual = self.screen.get_rgba_visual()
        if visual:
            self.window.set_visual(visual)
        self.surface = None
        self.region = None
        self.key = None
        self.monitor_box = None
        self.target = (0, 0)
        self.flash = None
        self.next_kind = "time"
        self.next_glitch = GLib.get_monotonic_time() + 4_000_000
        self.window.connect("draw", self.draw)
        self.window.connect("destroy", Gtk.main_quit)
        self.window.connect("realize", self.apply_shape)
        self.window.connect("map", self.on_map)
        self.window.connect("configure-event", self.on_configure)
        self.screen.connect("composited-changed", self.refresh)
        self.screen.connect("monitors-changed", self.refresh)
        self.refresh()
        self.window.show_all()
        GLib.idle_add(self.correct_geometry)
        GLib.timeout_add(250, self.correct_geometry)
        GLib.timeout_add_seconds(1, self.tick)

    def refresh(self, *_):
        self.key = None
        self.tick(allow_glitch=False)

    def on_map(self, *_):
        self.correct_geometry()
        self.apply_shape()

    def correct_geometry(self):
        # Use a monitor-sized desktop layer, then position the rendered clock
        # on that layer. This avoids XFWM auto-placing a small widget window.
        if self.monitor_box:
            x, y, w, h = self.monitor_box
            self.window.move(x, y)
            self.window.resize(w, h)
            win = self.window.get_window()
            if win:
                win.move_resize(x, y, w, h)
                self.apply_shape()
                self.window.queue_draw()
        return GLib.SOURCE_REMOVE

    def on_configure(self, *_):
        self.apply_shape()
        self.window.queue_draw()
        return False

    def local_position(self):
        # Account for the real X11 window origin, not the requested one.
        win = self.window.get_window()
        if win:
            _, origin_x, origin_y = win.get_origin()
        elif self.monitor_box:
            origin_x, origin_y = self.monitor_box[:2]
        else:
            origin_x = origin_y = 0
        return self.target[0] - origin_x, self.target[1] - origin_y

    def apply_shape(self, *_):
        win = self.window.get_window()
        if not win or not self.surface or self.region is None:
            return
        x, y = self.local_position()
        if self.screen.is_composited() and self.screen.get_rgba_visual():
            win.shape_combine_region(None, 0, 0)
        else:
            win.shape_combine_region(self.region, x, y)
        # Desktop icons and mouse clicks pass through the entire widget.
        win.input_shape_combine_region(cairo.Region(), 0, 0)

    def draw(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        if self.surface:
            x, y = self.local_position()
            cr.set_operator(cairo.OPERATOR_OVER)
            cr.set_source_surface(self.surface, x, y)
            cr.paint()
        return True

    def advance_flash(self):
        if not self.flash:
            return GLib.SOURCE_REMOVE
        kind, phase = self.flash
        if phase < 2 and settings()["glitch"]:
            self.flash = (kind, phase + 1)
            self.tick(allow_glitch=False)
            return GLib.SOURCE_CONTINUE
        self.flash = None
        self.tick(allow_glitch=False)
        return GLib.SOURCE_REMOVE

    def tick(self, allow_glitch=True):
        cfg = settings()
        now = datetime.datetime.now()
        monitor = self.display.get_primary_monitor() or self.display.get_monitor(0)
        if not monitor:
            return GLib.SOURCE_CONTINUE
        geo = monitor.get_geometry()
        if not cfg["glitch"]:
            self.flash = None
            self.next_glitch = GLib.get_monotonic_time() + 4_000_000
        elif allow_glitch and self.flash is None and GLib.get_monotonic_time() >= self.next_glitch:
            kind = self.next_kind
            self.next_kind = "day" if kind == "time" else "time"
            self.flash = (kind, 0)
            # First flash occurs a few seconds after startup; subsequent
            # episodes are randomized and deliberately brief (270 ms).
            self.next_glitch = GLib.get_monotonic_time() + random.randint(18, 35) * 1_000_000
            GLib.timeout_add(90, self.advance_flash)
        box = (geo.x, geo.y, geo.width, geo.height)
        new_monitor = box != self.monitor_box
        if new_monitor:
            self.monitor_box = box
            self.window.set_default_size(geo.width, geo.height)
            self.window.set_size_request(geo.width, geo.height)
            self.window.resize(geo.width, geo.height)
            self.window.move(geo.x, geo.y)
        key = (time_strings(now, cfg), tuple(sorted(cfg.items())), box,
               self.flash, self.screen.is_composited())
        if key == self.key:
            return GLib.SOURCE_CONTINUE
        self.key = key
        self.surface = render(now, cfg, geo.width, geo.height, self.flash)
        self.region = visible_region(self.surface)
        ww, hh = self.surface.get_width(), self.surface.get_height()
        x, y = position(cfg, geo.width, geo.height, ww, hh)
        self.target = (geo.x + x, geo.y + y)
        if self.window.get_realized():
            if new_monitor:
                GLib.idle_add(self.correct_geometry)
            self.apply_shape()
            self.window.queue_draw()
        return GLib.SOURCE_CONTINUE


def preferences():
    cfg = settings()
    dlg = Gtk.Dialog(title="Modern Clock Settings")
    dlg.set_border_width(15)
    dlg.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Save", Gtk.ResponseType.OK)
    dlg.set_default_size(420, 360)
    grid = Gtk.Grid(column_spacing=20, row_spacing=12, margin=10)
    dlg.get_content_area().add(grid)

    def row(i, label, widget):
        grid.attach(Gtk.Label(label=label, xalign=0), 0, i, 1, 1)
        grid.attach(widget, 1, i, 1, 1)

    hour = Gtk.CheckButton()
    hour.set_active(cfg["use_24h"])
    row(0, "24-hour time", hour)
    date = Gtk.ComboBoxText()
    for k, label in (("text", "01 MAY 2026"), ("numeric", "01.05.2026")):
        date.append(k, label)
    date.set_active_id(cfg["date_format"])
    row(1, "Date format", date)
    pos = Gtk.ComboBoxText()
    for k in POSITIONS:
        pos.append(k, "Lower centre / offset" if k == "center" else k.replace("-", " ").title())
    pos.set_active_id(cfg["position"])
    row(2, "Position", pos)
    offset = Gtk.SpinButton.new_with_range(-500, 500, 10)
    offset.set_value(cfg["offset_y"])
    row(3, "Centre vertical offset (1080p)", offset)
    size = Gtk.SpinButton.new_with_range(.35, 2, .05)
    size.set_digits(2)
    size.set_value(cfg["scale"])
    row(4, "Size multiplier", size)
    day_gap = Gtk.SpinButton.new_with_range(0, 100, 1)
    day_gap.set_value(cfg["day_date_gap"])
    row(5, "Day → date spacing (1080p)", day_gap)
    time_gap = Gtk.SpinButton.new_with_range(0, 100, 1)
    time_gap.set_value(cfg["date_time_gap"])
    row(6, "Date → time spacing (1080p)", time_gap)
    glitch = Gtk.CheckButton()
    glitch.set_active(cfg["glitch"])
    row(7, "RGB glitch effects", glitch)
    dlg.show_all()
    if dlg.run() == Gtk.ResponseType.OK:
        cfg.update(use_24h=hour.get_active(), date_format=date.get_active_id(),
                   position=pos.get_active_id(), offset_y=offset.get_value_as_int(),
                   scale=size.get_value(), day_date_gap=day_gap.get_value_as_int(),
                   date_time_gap=time_gap.get_value_as_int(), glitch=glitch.get_active())
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        temp = CONFIG.with_suffix(".tmp")
        temp.write_text(json.dumps(cfg, indent=2) + "\n")
        temp.replace(CONFIG)
    dlg.destroy()


def lock_path():
    return Path(os.environ.get("XDG_RUNTIME_DIR", f"/tmp/modernclock-{os.getuid()}")) / "modernclock-xfce.lock"


def stop():
    path = lock_path()
    try:
        with open(path, "r+") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return  # No running instance.
            except BlockingIOError:
                pid = int(lock.read().strip())
                argv = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
                if os.fsencode(Path(__file__).resolve()) in argv:
                    os.kill(pid, signal.SIGTERM)
    except (OSError, ValueError):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preferences", action="store_true")
    parser.add_argument("--quit", action="store_true", help="Stop the running widget")
    parser.add_argument("--preview", type=Path, help="Render a PNG without an X display")
    parser.add_argument("--preview-glitch", choices=("day", "time"))
    parser.add_argument("--preview-screen", action="store_true")
    parser.add_argument("--width", type=int, default=1366)
    parser.add_argument("--height", type=int, default=768)
    args = parser.parse_args()
    if args.quit:
        stop()
        return
    register_fonts()
    if args.preview:
        cfg = settings()
        surface = render(datetime.datetime.now(), cfg, args.width, args.height, (args.preview_glitch, 0) if args.preview_glitch else None)
        # Exercise the compositor-free shape algorithm too.
        region = visible_region(surface)
        assert region.num_rectangles() > 0
        if args.preview_screen:
            canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, args.width, args.height)
            cr = cairo.Context(canvas)
            cr.set_source_rgb(.09, .13, .18)
            cr.paint()
            x, y = position(cfg, args.width, args.height, surface.get_width(), surface.get_height())
            cr.set_source_surface(surface, x, y)
            cr.paint()
            surface = canvas
        surface.write_to_png(str(args.preview))
        return
    if not Gtk.init_check()[0]:
        sys.exit("Modern Clock needs your XFCE graphical X11 session.")
    if args.preferences:
        preferences()
        return
    lock_file = lock_path()
    lock_file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = open(lock_file, "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(75)  # Another instance already owns the clock.
    lock.seek(0)
    lock.truncate()
    lock.write(str(os.getpid()))
    lock.flush()
    clock = Clock()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (Gtk.main_quit(), False)[1])
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: (Gtk.main_quit(), False)[1])
    Gtk.main()


if __name__ == "__main__":
    main()
