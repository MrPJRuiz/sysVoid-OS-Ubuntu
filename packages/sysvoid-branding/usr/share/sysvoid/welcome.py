"""First-login introduction. Closing it continues upstream setup."""
from pathlib import Path
import json
import subprocess
import time
import sys
import runpy
from concurrent.futures import ThreadPoolExecutor
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk, Gdk, GLib


def page_for(window, title, description):
    window.set_default_widget(None)
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    for edge in ("start", "end", "top", "bottom"):
        getattr(page, "set_margin_" + edge)(24)
    heading = Gtk.Label(label=title, xalign=0)
    heading.add_css_class("intro")
    page.append(heading)
    page.append(Gtk.Label(label=description, wrap=True, xalign=0, max_width_chars=68))
    window.set_child(page)
    return page


def action(page, text, callback, primary=False):
    button = Gtk.Button(label=text)
    if primary:
        button.add_css_class("action")
    button.connect("clicked", lambda *_: callback())
    page.append(button)
    return button


def applications(window):
    helper = Path(__file__).with_name("app_choices.py")
    api = runpy.run_path(str(helper))
    page = page_for(window, "Choose your apps",
                    "Get desktop shortcuts for this account. System packages are shared and may need administrator approval. Downloads require a connection.")
    choices = {}
    for key, (title, detail, *_) in api["APPS"].items():
        choice = Gtk.CheckButton(label=title + "  ·  " + detail)
        page.append(choice)
        choices[key] = choice
    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=70)
    page.append(status)
    buttons = Gtk.Box(spacing=12, halign=Gtk.Align.END)
    page.append(buttons)
    skip = action(buttons, "Skip", window.close)

    def install():
        selected = [k for k, v in choices.items() if v.get_active()]
        if not selected:
            window.close()
            return
        page.set_sensitive(False)
        status.set_text("Installing apps… Complete any administrator or vendor prompts.")
        def finish(task):
            page.set_sensitive(True)
            failed = selected if task.exception() else task.result()
            for key in choices:
                choices[key].set_active(key in failed)
            if failed:
                status.set_text("Could not finish " + ", ".join(api["APPS"][k][0] for k in failed)
                                + ". Check your connection, permissions and desktop folder, then retry.")
                skip.set_label("Finish later")
            else:
                window.close()
            return False
        pool = ThreadPoolExecutor(max_workers=1)
        pool.submit(api["install"], selected).add_done_callback(lambda t: GLib.idle_add(finish, t))
    action(buttons, "Install selected", install, True)


def clock(window):
    page = page_for(window, "Check your date and time",
                    "The desktop uses your time zone to switch between day and night. Changing the system clock affects everyone.")
    now = Gtk.Label(xalign=0)
    page.append(now)
    def refresh():
        time.tzset()
        now.set_text(time.strftime("%A, %B %d, %Y   ·   %H:%M %Z  (UTC%z)"))
        return window.get_child() == page
    refresh()
    GLib.timeout_add_seconds(2, refresh)
    action(page, "Date & Time settings", lambda: subprocess.Popen(["gnome-control-center", "datetime"]))
    action(page, "Continue", lambda: layout_choice(window), True)


def consent(window):
    services = Gio.Settings.new("org.gnome.system.location")
    enabled_here = False
    def clear():
        if enabled_here:
            services.set_boolean("enabled", False)
            Gio.Settings.sync()
        directory = Path("/usr/share/gnome-shell/extensions/rain@sysvoid.local/schemas")
        if (directory / "gschemas.compiled").exists():
            source = Gio.SettingsSchemaSource.new_from_directory(
                str(directory), Gio.SettingsSchemaSource.get_default(), False)
            settings = Gio.Settings.new_full(source.lookup("org.sysvoid.rain", False), None, None)
            settings.set_boolean("personal-applied", True)
            settings.set_string("city", "")
            Gio.Settings.sync()
    def skip():
        clear()
        applications(window)
    def manual():
        clear()
        location(window)
    page = page_for(window, "Allow approximate location?",
                    "Turn on Location Services for your account so apps can request your location. The wallpaper asks once and sends rounded coordinates to Open-Meteo every 15 minutes. Turn off weather in Theme Studio or manage location in Settings.")
    status = Gtk.Label(xalign=0, wrap=True)
    page.append(status)
    page.append(Gtk.LinkButton.new_with_label("https://beacondb.net/privacy", "Location provider privacy policy"))
    def detect():
        nonlocal enabled_here
        if not services.get_boolean("enabled"):
            if not services.set_boolean("enabled", True):
                manual()
                return
            enabled_here = True
            Gio.Settings.sync()
        allow.set_sensitive(False)
        status.set_text("Waiting for Location Services…")
        def query():
            data = subprocess.check_output(["/usr/bin/python3", "-I", str(Path(__file__).with_name("locate.py"))],
                                           timeout=20, stderr=subprocess.DEVNULL)
            return json.loads(data)
        def done(task):
            if window.get_child() != page:
                return False
            if task.exception():
                clear()
                location(window, unavailable=True)
            else:
                location(window, detected=task.result())
            return False
        pool = ThreadPoolExecutor(max_workers=1)
        pool.submit(query).add_done_callback(lambda t: GLib.idle_add(done, t))
    allow = action(page, "Allow · Turn on Location Services", detect, True)
    action(page, "Don’t allow · Enter ZIP or city instead", manual)
    action(page, "Use local time only", skip)


def location(window, detected=None, unavailable=False):
    """Ask once in the installed user's session. Closing always skips."""
    helper = Path("/usr/bin/sysvoid-themes")
    directory = Path("/usr/share/gnome-shell/extensions/rain@sysvoid.local/schemas")
    if not helper.exists() or not (directory / "gschemas.compiled").exists():
        applications(window)
        return
    source = Gio.SettingsSchemaSource.new_from_directory(
        str(directory), Gio.SettingsSchemaSource.get_default(), False)
    settings = Gio.Settings.new_full(source.lookup("org.sysvoid.rain", False), None, None)
    if detected and settings.set_string("city", json.dumps(detected)):
        Gio.Settings.sync()
        applications(window)
        return
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for side in ("top", "bottom", "start", "end"):
        getattr(page, "set_margin_" + side)(32)
    title = Gtk.Label(label="Choose a city for live weather", xalign=0)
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
    entry = Gtk.Entry(placeholder_text="ZIP code or City, State", hexpand=True, max_length=80)
    search = Gtk.Button(label="Search")
    row.append(entry)
    row.append(search)
    page.append(row)
    choices = Gtk.ComboBoxText()
    for cell in choices.get_cells():
        cell.set_property("max-width-chars", 55)
        cell.set_property("ellipsize", 3)
    page.append(choices)
    hint = Gtk.Label(label="Location unavailable. Enter a ZIP or city." if unavailable else "Locations by GeoNames", xalign=0, wrap=True)
    page.append(hint)
    actions = Gtk.Box(spacing=12, halign=Gtk.Align.END)
    skip = Gtk.Button(label="Skip")
    skip.connect("clicked", lambda *_: applications(window))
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
            hint.set_text("Enter a ZIP code or city name.")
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
            applications(window)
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
        consent(window)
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
        consent(window)
    for text, pos, wide, size in (
            ("sysVoid   ·   Compact floating dock", "BOTTOM", False, 44),
            ("Taskbar   ·   Full width along the bottom", "BOTTOM", True, 38),
            ("Large dock   ·   Larger icons centered below", "BOTTOM", False, 60),
            ("Left   ·   Vertical dock for wide screens", "LEFT", False, 44)):
        button = Gtk.Button(label=text)
        button.connect("clicked", lambda _, p=pos, w=wide, n=size: choose(p, w, n))
        page.append(button)
    skip = Gtk.Button(label="Keep current layout")
    skip.connect("clicked", lambda *_: consent(window))
    page.append(skip)
    window.set_default_widget(None)
    window.set_child(page)
    skip.grab_focus()


def activate(app):
    window = Gtk.ApplicationWindow(application=app, title="sysVoid OS")
    window.set_default_size(800, 540)
    window.set_resizable(True)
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
    if sys.argv[1:] == ["--apps"]:
        applications(window)
        window.present()
        return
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
    button.connect("clicked", lambda *_: clock(window))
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
    raise SystemExit(app.run([sys.argv[0]]))
