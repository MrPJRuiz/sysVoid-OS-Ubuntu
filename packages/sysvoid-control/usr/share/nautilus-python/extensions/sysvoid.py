"""Lightweight Files integration. Keep disk access and prompts outside Nautilus."""
from pathlib import Path
import subprocess

import gi
gi.require_version("Nautilus", "4.1")
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GObject, Gtk, Nautilus


class SysVoidFiles(GObject.GObject, Nautilus.MenuProvider):
    def __init__(self):
        super().__init__()
        self.ui = Gio.Settings.new("org.gnome.desktop.interface")
        self.access = Gio.Settings.new("org.gnome.desktop.a11y.interface")
        self.css = Gtk.CssProvider()
        self.ui.connect("changed::color-scheme", self.style)
        self.ui.connect("changed::accent-color", self.style)
        self.access.connect("changed::high-contrast", self.style)
        self.style()
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def style(self, *_):
        if self.access.get_boolean("high-contrast"):
            self.css.load_from_data(b"")
            return
        dark = self.ui.get_string("color-scheme") == "prefer-dark"
        tint = "#9759e8" if self.ui.get_string("accent-color") == "purple" else "var(--accent-bg-color)"
        bg, panel, ink, accent = (("#110e19", "#20192d", "#f3effb", "#bfff40") if dark else
                                  ("#faf8ff", "#eee9f8", "#21172e", "#456700"))
        self.css.load_from_data(f"""
            window.nautilus-window {{
                --window-bg-color: {bg};
                --view-bg-color: {bg};
                --sidebar-bg-color: {panel};
                --headerbar-bg-color: {panel};
                --window-fg-color: {ink};
                --view-fg-color: {ink};
                --sidebar-fg-color: {ink};
                --headerbar-fg-color: {ink};
            }}
            .nautilus-window .navigation-sidebar row:selected {{
                background-color: color-mix(in srgb, {tint} 32%, {panel});
                color: {ink};
                box-shadow: inset 3px 0 {accent};
            }}
            .nautilus-window .navigation-sidebar row:selected image {{ color: {accent}; }}
            .nautilus-window headerbar button:checked {{ color: {accent}; }}
        """.encode())

    def get_file_items(self, files):
        if len(files) != 1:
            return []
        return self.items(files[0], False)

    def get_background_items(self, folder):
        return self.items(folder, True)

    def items(self, info, background):
        location = info.get_location()
        if not location or not location.is_native():
            return []
        path = location.get_path()
        if not path:
            return []
        folder = background or info.is_directory()
        def entry(action, title):
            item = Nautilus.MenuItem(name="SysVoid::" + action, label=title, tip=title)
            if action == "path":
                item.connect("activate", lambda *_: Gdk.Display.get_default().get_clipboard().set(path))
            else:
                item.connect("activate", lambda *_: subprocess.Popen(
                    ["/usr/bin/sysvoid-files", action, path]))
            return item

        result = []
        if not folder and Path(path).suffix.lower() in (".exe", ".msi"):
            result.extend([entry("windows", "Run with Windows Compatibility…"),
                           entry("install", "Install Windows Application…")])
        tools = Nautilus.Menu()
        parent = Nautilus.MenuItem(name="SysVoid::Tools", label="sysVoid", tip="File tools")
        parent.set_submenu(tools)
        tools.append_item(entry("path", "Copy Full Path"))
        tools.append_item(entry("terminal", "Open Terminal Here"))
        if not folder:
            tools.append_item(entry("checksum", "Calculate SHA-256 Checksum"))
            if (info.get_mime_type() or "").startswith("image/"):
                tools.append_item(entry("wallpaper", "Set as Wallpaper"))
        tools.append_item(entry("scan", "Scan for Malware…"))
        if folder:
            tools.append_item(entry("admin", "Open as Administrator…"))
        result.append(parent)
        return result
