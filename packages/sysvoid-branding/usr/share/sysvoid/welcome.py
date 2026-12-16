"""First-login introduction. Closing it continues upstream setup."""
from pathlib import Path
import json
import runpy
from concurrent.futures import ThreadPoolExecutor
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk, Gdk, GLib


def location(window):
    """Ask once in the installed user's session. Closing always skips."""
    helper = Path("/usr/bin/sysvoid-themes")
    directory = Path("/usr/share/gnome-shell/extensions/rain@sysvoid.local/schemas")
    if not helper.exists() or not (directory / "gschemas.compiled").exists():
        window.close()
        return
    source = Gio.SettingsSchemaSource.new_from_directory(
        str(directory), Gio.SettingsSchemaSource.get_default(), False)
    settings = Gio.Settings.new_full(source.lookup("org.sysvoid.rain", False), None, None)
    if settings.get_string("city"):
        window.close()
        return
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for side in ("top", "bottom", "start", "end"):
        getattr(page, "set_margin_" + side)(32)
    title = Gtk.Label(label="Use your city for live wallpaper?", xalign=0)
    title.add_css_class("intro")
    page.append(title)
    for line in ("The wallpaper, light or dark mode and accents follow the sky. See moving clouds, rain and snow.",
                 "Search sends your city name to Open-Meteo. If you enable weather, your desktop "
                 "sends the city's approximate coordinates every 15 minutes. No GPS needed.",
                 "Skip to use the local day cycle without weather. You can change this later in Theme Studio."):
        label = Gtk.Label(label=line, xalign=0, wrap=True, max_width_chars=72)
        label.add_css_class("detail")
        page.append(label)
    row = Gtk.Box(spacing=12)
    entry = Gtk.Entry(placeholder_text="City or nearby town", hexpand=True, max_length=80)
    search = Gtk.Button(label="Search")
    row.append(entry)
    row.append(search)
    page.append(row)
    choices = Gtk.ComboBoxText()
    for cell in choices.get_cells():
        cell.set_property("max-width-chars", 55)
        cell.set_property("ellipsize", 3)
    page.append(choices)
    hint = Gtk.Label(label="Locations by GeoNames", xalign=0, wrap=True)
    page.append(hint)
    actions = Gtk.Box(spacing=12, halign=Gtk.Align.END)
    skip = Gtk.Button(label="Skip")
    skip.connect("clicked", lambda *_: window.close())
    actions.append(skip)
    use = Gtk.Button(label="Enable live weather", sensitive=False)
    use.add_css_class("action")
    actions.append(use)
    page.append(actions)
    pool = ThreadPoolExecutor(max_workers=1)

    def complete(task):
        search.set_sensitive(True)
        entry.set_sensitive(True)
        try:
            matches = task.result()
            for city in matches:
                choices.append(json.dumps(city), city[0])
            hint.set_text("Select your city above." if matches else "No results. Try a nearby town.")
        except Exception:
            hint.set_text("Search unavailable. Try again or skip and set it up later.")
        return False

    def lookup(*_):
        name = entry.get_text().strip()
        if len(name) < 2 or not search.get_sensitive():
            hint.set_text("Enter at least two characters.")
            return
        choices.remove_all()
        entry.set_sensitive(False)
        search.set_sensitive(False)
        hint.set_text("Finding cities…")
        cities = runpy.run_path(str(helper))["cities"]
        pool.submit(cities, name).add_done_callback(lambda task: GLib.idle_add(complete, task))

    def enable(*_):
        city = choices.get_active_id()
        if not city:
            return
        if settings.set_string("city", city):
            Gio.Settings.sync()
            window.close()
        else:
            hint.set_text("Weather is unavailable on this account. Choose Skip to continue.")

    entry.connect("changed", lambda *_: choices.remove_all())
    entry.connect("activate", lookup)
    search.connect("clicked", lookup)
    choices.connect("changed", lambda *_: use.set_sensitive(choices.get_active_id() is not None))
    use.connect("clicked", enable)
    window.set_default_widget(None)
    window.set_child(page)
    entry.grab_focus()


def layout_choice(window):
    source = Gio.SettingsSchemaSource.get_default()
    schema = source.lookup("org.gnome.shell.extensions.dash-to-dock", True)
    if not schema:
        location(window)
        return
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for edge in ("start", "end", "top", "bottom"):
        getattr(page, "set_margin_" + edge)(30)
    title = Gtk.Label(label="Choose a desktop layout", xalign=0)
    title.add_css_class("intro")
    page.append(title)
    page.append(Gtk.Label(label="After setup, open Start with Alt + Space. Choose Finish setup for apps, games, file import and backups.", wrap=True, xalign=0, max_width_chars=64))
    def choose(position, wide, size):
        dock = Gio.Settings.new_full(schema, None, None)
        dock.delay()
        dock.set_string("dock-position", position)
        dock.set_boolean("extend-height", wide)
        dock.set_boolean("dock-fixed", True)
        dock.set_int("dash-max-icon-size", size)
        dock.apply()
        Gio.Settings.sync()
        location(window)
    for text, pos, wide, size in (
            ("sysVoid   ·   Compact floating dock", "BOTTOM", False, 44),
            ("Taskbar   ·   Full width along the bottom", "BOTTOM", True, 38),
            ("Large dock   ·   Larger icons centered below", "BOTTOM", False, 60),
            ("Left   ·   Vertical dock for wide screens", "LEFT", False, 44)):
        button = Gtk.Button(label=text)
        button.connect("clicked", lambda _, p=pos, w=wide, n=size: choose(p, w, n))
        page.append(button)
    skip = Gtk.Button(label="Keep current layout")
    skip.connect("clicked", lambda *_: location(window))
    page.append(skip)
    window.set_default_widget(None)
    window.set_child(page)
    skip.grab_focus()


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
    button.connect("clicked", lambda *_: layout_choice(window))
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
