"""First-login introduction. Closing it continues upstream setup."""
from pathlib import Path
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk, Gdk


def activate(app):
    window = Gtk.ApplicationWindow(application=app, title="sysVoid OS")
    window.set_default_size(740, 504)
    window.set_resizable(False)
    css = Gtk.CssProvider()
    css.load_from_string("""
        window, headerbar { background: #15111d; color: #faf7ff; }
        .action { background: #b9ff31; color: #10150b; font-weight: bold;
                  padding: 10px 24px; border-radius: 10px; }
        .action:hover { background: #ceff70; }
        .intro { font-size: 20px; font-weight: bold; }
        .detail { color: #d5c9e2; }
    """)
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    wallpaper = Path("/usr/share/backgrounds/sysvoid.png")
    hero = Gtk.Picture.new_for_filename(str(wallpaper if wallpaper.is_file()
                                              else Path(__file__).with_name("wordmark.svg")))
    hero.set_content_fit(Gtk.ContentFit.COVER if wallpaper.is_file() else Gtk.ContentFit.CONTAIN)
    hero.set_size_request(740, 390)
    hero.set_vexpand(True)
    layout.append(hero)
    footer = Gtk.Box(spacing=24)
    footer.set_margin_start(26)
    footer.set_margin_end(26)
    footer.set_margin_top(22)
    footer.set_margin_bottom(22)
    copy = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True)
    for text, style in (("Welcome to sysVoid OS", "intro"),
                        ("Continue to Ubuntu setup to choose your preferences.", "detail")):
        label = Gtk.Label(label=text, xalign=0)
        label.add_css_class(style)
        copy.append(label)
    footer.append(copy)
    button = Gtk.Button(label="Continue", valign=Gtk.Align.CENTER)
    button.add_css_class("action")
    button.connect("clicked", lambda *_: window.close())
    footer.append(button)
    layout.append(footer)
    window.set_child(layout)
    window.set_default_widget(button)
    window.present()
    button.grab_focus()


if __name__ == "__main__":
    app = Gtk.Application(application_id="org.sysvoid.Welcome",
                          flags=Gio.ApplicationFlags.NON_UNIQUE)
    app.connect("activate", activate)
    raise SystemExit(app.run(None))
