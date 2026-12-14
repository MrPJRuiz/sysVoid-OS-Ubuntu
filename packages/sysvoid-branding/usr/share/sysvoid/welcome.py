"""First-login introduction. Closing it continues upstream setup."""
from pathlib import Path
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk, Gdk


def activate(app):
    window = Gtk.ApplicationWindow(application=app, title="sysVoid OS")
    window.set_default_size(740, 420)
    window.set_resizable(False)
    header = Gtk.HeaderBar()
    header.set_title_widget(Gtk.Label(label="Setup"))
    window.set_titlebar(header)
    css = Gtk.CssProvider()
    css.load_from_string("""
        window, headerbar { background: #15111d; color: #faf7ff; }
        .action { background: #b9ff31; color: #10150b; font-weight: bold;
                  padding: 10px 24px; border-radius: 10px; }
        .action:hover { background: #ceff70; }
        .banner {
            background: radial-gradient(ellipse at 30% 50%, #352051, #141326 64%, #0b0d18);
            border-bottom: 1px solid #624581;
        }
        .intro { font-size: 20px; font-weight: bold; }
        .detail { color: #d5c9e2; }
    """)
    Gtk.StyleContext.add_provider_for_display(
        Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    banner = Gtk.CenterBox()
    banner.add_css_class("banner")
    banner.set_size_request(740, 320)
    banner.set_vexpand(True)
    hero = Gtk.Picture.new_for_filename(str(Path(__file__).with_name("setup.png")))
    hero.set_content_fit(Gtk.ContentFit.CONTAIN)
    hero.set_size_request(520, 174)
    hero.set_can_shrink(True)
    hero.set_margin_start(100)
    hero.set_margin_end(100)
    banner.set_center_widget(hero)
    layout.append(banner)
    footer = Gtk.Box(spacing=24)
    footer.set_margin_start(26)
    footer.set_margin_end(26)
    footer.set_margin_top(22)
    footer.set_margin_bottom(22)
    copy = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True)
    for text, style in (("Welcome to sysVoid <span foreground='#b9ff31'>OS</span>", "intro"),
                        ("Continue to sysVoid <span foreground='#b9ff31'>OS</span> setup to choose your preferences.", "detail")):
        label = Gtk.Label(label=text, xalign=0, use_markup=True)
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
