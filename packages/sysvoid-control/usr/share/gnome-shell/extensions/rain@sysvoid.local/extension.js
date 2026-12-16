import Cairo from 'cairo';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import UPower from 'gi://UPowerGlib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

function scene(now, weather) {
    if (weather) {
        if (weather.sunrise && Math.abs(now - weather.sunrise) < 3600)
            return 'dawn';
        if (weather.sunset && Math.abs(now - weather.sunset) < 3600)
            return 'sunset';
        return weather.day ? (weather.sunny ? 'sun' : 'day') : 'night';
    }
    const hour = new Date(now * 1000).getHours();
    if (hour < 6 || hour >= 20)
        return 'night';
    if (hour >= 11 && hour < 16)
        return 'sun';
    return hour < 8 ? 'dawn' : hour < 18 ? 'day' : 'sunset';
}

// Count display ticks against an absolute clock. Never replay missed frames.
function frameSlot(now, origin) {
    return Math.round((now - origin) * 60 / 1e6);
}

function setScene(name) {
    const base = 'file:///usr/share/backgrounds/sysvoid';
    const bg = new Gio.Settings({schema_id: 'org.gnome.desktop.background'});
    const uri = name ? base + '/' + name + '.png' : base + '.png';
    if (!Gio.File.new_for_uri(uri).query_exists(null))
        return;
    for (const key of ['picture-uri', 'picture-uri-dark']) {
        const old = bg.get_string(key);
        if (old !== uri && (old === base + '.png' || old.startsWith(base + '/')))
            bg.set_string(key, uri);
    }
}

const palettes = {
    dawn: ['default', 'pink', 'Yaru-magenta'],
    day: ['default', 'blue', 'Yaru-blue'],
    sun: ['default', 'teal', 'Yaru-prussiangreen'],
    sunset: ['prefer-dark', 'orange', 'Yaru-dark'],
    night: ['prefer-dark', 'purple', 'Yaru-purple-dark'],
};

function matchColors(settings, name) {
    const keys = ['color-scheme', 'accent-color', 'gtk-theme'];
    const ui = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
    const saved = settings.get_strv('manual-colors');
    if (name && !saved.length)
        settings.set_strv('manual-colors', keys.map(k => ui.get_string(k)));
    const values = palettes[name] ?? saved;
    values.forEach((v, i) => {
        if (i < keys.length && ui.get_string(keys[i]) !== v)
            ui.set_string(keys[i], v);
    });
    if (!name && saved.length)
        settings.set_strv('manual-colors', []);
}

// Small reusable textures keep sky motion independent of desktop resolution.
function sprite(parent, width, height, paint) {
    const area = new St.DrawingArea({reactive: false});
    area.set_size(width, height);
    area.connect('repaint', a => {
        const cr = a.get_context();
        try {
            paint(cr);
        } finally {
            cr.$dispose();
        }
    });
    parent.add_child(area);
    return area;
}

// All six 1672 x 941 rooftop paintings share the same mug rim.
function mugPosition(m, uri, mode) {
    const base = 'file:///usr/share/backgrounds/sysvoid';
    if (uri !== base + '.png' &&
        !Object.keys(palettes).some(name => uri === base + '/' + name + '.png'))
        return null;
    const sx = m.width / 1672;
    const sy = m.height / 941;
    const scale = {scaled: Math.min(sx, sy), zoom: Math.max(sx, sy),
        stretched: 1, centered: 1}[mode];
    if (!scale)
        return null;
    const dx = mode === 'stretched' ? sx : scale;
    const dy = mode === 'stretched' ? sy : scale;
    const x = m.width / 2 + (1452 - 836) * dx;
    const y = m.height / 2 + (559 - 470.5) * dy;
    return x < m.width && y < m.height ? {x, y, dx, dy} : null;
}

function mugSteam(actor, pos, sample = null) {
    if (!pos)
        return null;
    const {x, y, dx, dy} = pos;
    let time = 0;

    // Sample the fixed part of each wave once. Rotate it by the time phase at
    // paint time and reuse the two edges of each plume without allocating.
    const samples = Array.from({length: 49}, (_, k) => {
        const h = k / 48;
        return {h, sin: Math.sin(15 * h), cos: Math.cos(15 * h)};
    });
    const stops = Array.from({length: 13}, (_, k) => {
        const h = k / 12;
        return {h, sin: Math.sin(14 * h), cos: Math.cos(14 * h), alpha: 0.32 * Math.sin(Math.PI * h)};
    });
    const right = new Float64Array(samples.length);
    const steam = sprite(actor, Math.ceil(164 * dx), Math.ceil(184 * dy), cr => {
        sample?.();
        cr.scale(dx, dy);
        cr.translate(44, 184);
        // Traveling bands of vapor follow the painted plume and disperse aloft.
        for (let j = 0; j < 2; j++) {
            const fade = new Cairo.LinearGradient(0, 0, 0, -180);
            const pulseSin = Math.sin(j - time * 2.3);
            const pulseCos = Math.cos(j - time * 2.3);
            for (const stop of stops) {
                const pulse = 0.62 + 0.38 * (stop.sin * pulseCos + stop.cos * pulseSin);
                fade.addColorStopRGBA(stop.h, 0.98, 0.91, 1, stop.alpha * pulse);
            }
            cr.setSource(fade);
            const sin = Math.sin(j * 2 - time * 1.8);
            const cos = Math.cos(j * 2 - time * 1.8);
            for (let k = 0; k < samples.length; k++) {
                const p = samples[k];
                const drift = p.h * (60 + 19 * (p.sin * cos + p.cos * sin)) + 8 * j;
                const width = (3 + p.h * 9) * (1 + 0.35 * (p.cos * cos - p.sin * sin));
                cr.lineTo(drift - width, -180 * p.h);
                right[k] = drift + width;
            }
            for (let k = samples.length - 1; k >= 0; k--)
                cr.lineTo(right[k], -180 * samples[k].h);
            cr.fill();
        }
    });
    steam.set_position(Math.round(x - 44 * dx), Math.round(y - 184 * dy));
    return elapsed => {
        time += Math.min(elapsed, 0.2);
        steam.queue_repaint();
    };
}

function skyMotion(actor, m, name, wet, fog = false) {
    let clock = 0;
    const clouds = [];
    if (name !== 'sun' && (name !== 'night' || wet)) {
        for (let i = 0; i < 3; i++) {
            const cloud = sprite(actor, 440, 110, cr => {
                cr.scale(1, 0.32);
                for (const [x, y, r] of [[110, 215, 105], [190, 155, 150],
                    [270, 180, 120], [340, 210, 96]]) {
                    const g = new Cairo.RadialGradient(x, y, 0, x, y, r);
                    g.addColorStopRGBA(0, 1, 0.95, 1, wet ? 0.15 : 0.24);
                    g.addColorStopRGBA(1, 0.86, 0.87, 1, 0);
                    cr.setSource(g);
                    cr.paint();
                }
            });
            clouds.push(cloud);
        }
    }
    const mist = [];
    if (fog) {
        for (let i = 0; i < 3; i++) {
            const bank = sprite(actor, 680, 160, cr => {
                cr.scale(1, 0.23);
                const g = new Cairo.RadialGradient(340, 340, 0, 340, 340, 340);
                g.addColorStopRGBA(0, 0.85, 0.82, 0.97, 0.4);
                g.addColorStopRGBA(1, 0.7, 0.69, 0.88, 0);
                cr.setSource(g);
                cr.paint();
            });
            mist.push(bank);
        }
    }
    const bat = name === 'night';
    let star;
    let meteorDelay = 42 + Math.random() * 54;
    if (bat && !wet) {
        star = sprite(actor, 126, 50, cr => {
            const g = new Cairo.LinearGradient(0, 46, 120, 3);
            g.addColorStopRGBA(0, 0.7, 0.56, 1, 0.93);
            g.addColorStopRGBA(1, 1, 0.9, 1, 0);
            cr.setSource(g);
            cr.moveTo(3, 46);
            cr.lineTo(122, 2);
            cr.setLineWidth(1.5);
            cr.stroke();
        });
        star.hide();
    }
    const flock = [];
    let delay = 3 + Math.random() * 3;
    if (!wet && (bat || name === 'sun')) {
        for (let i = 0; i < 3; i++) {
            const animal = sprite(actor, 40, 32, cr => {
                const wing = Math.sin(clock * (bat ? 29 : 14) + i * 2);
                cr.translate(20, 16);
                cr.setSourceRGBA(0.055, 0.035, 0.12, 0.92);
                for (const sign of [-1, 1]) {
                    cr.save();
                    cr.scale(sign, 1);
                    cr.moveTo(0, 0);
                    cr.curveTo(5, -5, 10, -5 + wing * 8, 18, wing * 12);
                    if (bat) {
                        cr.curveTo(13, wing * 8, 12, 3, 11, 5);
                        cr.curveTo(8, 2, 6, 4, 5, 6);
                    }
                    cr.curveTo(6, wing * 2, 3, 1, 0, 4);
                    cr.fill();
                    cr.restore();
                }
            });
            animal.hide();
            flock.push(animal);
        }
    }
    return dt => {
        clock += dt;
        clouds.forEach((c, i) => c.set_position(
            ((m.width + 440) * (i + 0.5) / 3 + clock * (6 + i * 4)) % (m.width + 440) - 440,
            Math.round(m.height * (0.02 + i * 0.068))));
        mist.forEach((bank, i) => bank.set_position(
            ((m.width + 680) * i / 3 + clock * (12 + 3 * i)) % (m.width + 680) - 680,
            Math.round(m.height * (0.49 + i * 0.08))));
        let shooting = false;
        if (star) {
            meteorDelay -= dt;
            if (meteorDelay < -1.6) {
                star.hide();
                meteorDelay = 80 + Math.random() * 100;
            } else if (meteorDelay < 0) {
                const t = -meteorDelay / 1.6;
                star.set_position(m.width * 0.45 - 310 * t, m.height * 0.05 + t * 114);
                star.opacity = Math.round(Math.sin(t * Math.PI) * 210);
                star.show();
                shooting = true;
            }
        }
        if (!flock.length)
            return;
        delay -= dt;
        if (delay > 0)
            return shooting;
        const duration = bat ? 8 : 13;
        if (-delay > duration) {
            flock.forEach(a => a.hide());
            delay = 60 + Math.random() * 90;
            return;
        }
        flock.forEach((a, i) => {
            a.show();
            const x = -50 - delay / duration * (m.width + 240) - i * 62;
            const y = m.height * (0.15 + i * 0.026) +
                Math.sin(clock * (bat ? 3 : 0.8) + i) * (bat ? 25 : 10);
            a.set_position(x, y);
            a.queue_repaint();
        });
        return true;
    };
}

export default class Rain extends Extension {
    enable() {
        this.settings = this.getSettings();
        // Only a separately provisioned personal image has a city file.
        // Seed once, before connecting signals. A later opt-out always wins.
        if (!this.settings.get_boolean('personal-applied') &&
            new Gio.Credentials().get_unix_user() === 1000) {
            const file = Gio.File.new_for_path('/usr/share/sysvoid/personal-city.json');
            if (file.query_exists(null)) {
                try {
                    const [, bytes] = file.load_contents(null);
                    const city = JSON.parse(new TextDecoder().decode(bytes));
                    if (Array.isArray(city) && city.length === 3 && typeof city[0] === 'string' &&
                        Number.isFinite(city[1]) && Math.abs(city[1]) <= 90 &&
                        Number.isFinite(city[2]) && Math.abs(city[2]) <= 180 &&
                        !this.settings.get_user_value('city') &&
                        this.settings.set_boolean('personal-applied', true))
                        this.settings.set_string('city', JSON.stringify(city));
                } catch {
                    // Invalid local provisioning must never prevent the desktop loading.
                }
            }
        }
        this.power = UPower.Client.new();
        this.layers = [];
        this.signals = [];
        const watch = (object, signal) => {
            this.signals.push([object, object.connect(signal, () => this.reset())]);
        };
        for (const key of ['city', 'density', 'battery', 'effect', 'match-colors'])
            watch(this.settings, 'changed::' + key);
        this.background = new Gio.Settings({schema_id: 'org.gnome.desktop.background'});
        this.ui = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});
        // Defer changes made by setScene itself until the current reset finishes.
        const changed = () => {
            if (!this.pending)
                this.pending = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => {
                    this.pending = 0;
                    this.reset();
                    return GLib.SOURCE_REMOVE;
                });
        };
        for (const key of ['picture-uri', 'picture-uri-dark', 'picture-options'])
            this.signals.push([this.background, this.background.connect('changed::' + key, changed)]);
        this.signals.push([this.ui, this.ui.connect('changed::color-scheme', changed)]);
        watch(this.power, 'notify::on-battery');
        watch(Main.layoutManager, 'monitors-changed');
        watch(global.display, 'in-fullscreen-changed');
        watch(Main.sessionMode, 'updated');
        watch(Main.overview, 'showing');
        watch(Main.overview, 'hidden');
        this.clock = GLib.timeout_add_seconds(GLib.PRIORITY_LOW, 60, () => {
            if (!this.city && this.settings.get_string('effect') === 'Day cycle' &&
                scene(GLib.get_real_time() / 1e6, null) !== this.lastScene)
                this.reset();
            return GLib.SOURCE_CONTINUE;
        });
        this.reset();
    }

    stopWeather() {
        if (this.refresh)
            GLib.Source.remove(this.refresh);
        this.refresh = 0;
        this.worker?.force_exit();
        this.worker = null;
        this.conditions = null;
        this.city = null;
    }

    updateWeather() {
        if (!this.worker) {
            try {
                const flags = Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE;
                const job = Gio.Subprocess.new(['/usr/bin/sysvoid-themes', '--weather'], flags);
                this.worker = job;
                job.communicate_utf8_async(this.city + '\n', null, (_, result) => {
                    if (this.worker !== job)
                        return;
                    this.worker = null;
                    try {
                        const [, output] = job.communicate_utf8_finish(result);
                        if (job.get_successful())
                            this.conditions = JSON.parse(output);
                    } catch {
                        // Keep recent conditions during short outages.
                    }
                    this.reset();
                });
            } catch {
                this.conditions = null;
                this.reset();
            }
        }
        return GLib.SOURCE_CONTINUE;
    }

    clear() {
        if (this.timeline) {
            this.timeline.stop();
            this.timeline.disconnect(this.frameSignal);
            this.timeline = null;
        }
        if (this.timer) {
            GLib.Source.remove(this.timer);
            this.timer = 0;
        }
        for (const layer of this.layers)
            layer.actor.destroy();
        this.layers = [];
    }

    reset() {
        this.clear();
        const city = this.settings.get_string('city');
        if (city !== this.city) {
            this.stopWeather();
            this.city = city;
            if (city) {
                this.updateWeather();
                this.refresh = GLib.timeout_add_seconds(GLib.PRIORITY_LOW, 900, () => this.updateWeather());
            }
        }
        const now = GLib.get_real_time() / 1e6;
        const age = now - this.conditions?.time;
        const current = age >= -900 && age < 3600 ? this.conditions : null;
        const manual = this.settings.get_string('effect');
        const cycle = Boolean(city) || manual === 'Day cycle';
        this.effect = cycle ? current?.effect ?? 'Still' : manual;
        if (cycle || this.lastScene) {
            this.lastScene = cycle ? scene(now, current) : null;
            setScene(this.lastScene);
        }
        matchColors(this.settings, cycle && this.settings.get_boolean('match-colors') ? this.lastScene : null);
        const density = this.settings.get_int('density');

        const dark = this.ui.get_string('color-scheme') === 'prefer-dark';
        const uri = this.background.get_string(dark ? 'picture-uri-dark' : 'picture-uri');
        const mode = this.background.get_string('picture-options');
        const motion = density &&
            (!this.power.on_battery || this.settings.get_boolean('battery'));
        if (Main.sessionMode.isLocked || (!motion && !current?.cloudy) || Main.overview.visible)
            return;
        for (const monitor of Main.layoutManager.monitors) {
            if (global.display.get_monitor_in_fullscreen(monitor.index))
                continue;
            const actor = new St.Widget({reactive: false, clip_to_allocation: true});
            actor.set_position(monitor.x, monitor.y);
            actor.set_size(monitor.width, monitor.height);
            // GNOME 51 keeps this group beneath the desktop icons and all clients.
            Main.layoutManager._backgroundGroup.add_child(actor);
            if (current?.cloudy) {
                const light = new St.Widget({reactive: false, opacity: current.day ? 100 : 50,
                    style: `background-gradient-direction:vertical; background-gradient-start:#293755; background-gradient-end:#687495;`});
                light.set_size(monitor.width, monitor.height);
                actor.add_child(light);
            }
            const drops = [];
            if (!motion) {
                this.layers.push({actor, drops, monitor});
                continue;
            }
            // Opt-in local measurement counts actual Cairo redraws, not timer calls.
            const measure = monitor.index === 0 && GLib.file_test(
                GLib.get_user_runtime_dir() + '/sysvoid-measure-wallpaper', GLib.FileTest.EXISTS);
            let start = 0;
            let paints = 0;
            const steam = mugSteam(actor, mugPosition(monitor, uri, mode), measure ? () => {
                const now = GLib.get_monotonic_time();
                if (!start)
                    start = now;
                else if (now - start >= 10000000) {
                    console.log('sysVoid wallpaper redraws/s: ' + ((paints + 1) * 1e6 / (now - start)).toFixed(2));
                    paints = 0;
                    start = now;
                } else {
                    paints++;
                }
            } : null);
            const sky = cycle && steam ? skyMotion(actor, monitor, this.lastScene,
                current?.cloudy ?? false, current?.fog ?? false) : null;
            const count = this.effect === 'Still' ? 0 : Math.min(180, Math.round(monitor.width * monitor.height / 27000) * density);
            for (let i = 0; i < count; i++) {
                const rain = this.effect === 'Rain';
                const glow = this.effect === 'Fireflies';
                const speed = rain ? 180 + Math.random() * 380 : 14 + Math.random() * 42;
                const streak = new St.Widget({reactive: false, rotation_angle_z: 14,
                    style: glow ? 'background-color:#bcff39; border-radius:4px;' :
                        'background-color:#e8d6ff; border-radius:2px;', opacity: 35 + Math.floor(Math.random() * 70)});
                const size = Math.round(speed / 20) + 1;
                streak.set_size(rain ? 1 : size, rain ? Math.round(speed / 19) : size);
                actor.add_child(streak);
                drops.push({streak, speed, x: Math.random() * monitor.width,
                    y: Math.random() * monitor.height});
            }
            this.layers.push({actor, drops, monitor, sky, steam});
        }
        if (!motion || !this.layers.length)
            return;
        if (!this.layers.some(layer => layer.steam || layer.drops.length))
            return;
        this.startFrames();
    }

    startFrames() {
        this.check = 0;
        const origin = GLib.get_monotonic_time();
        this.last = origin;
        let previous = -1;
        this.timeline = new Clutter.Timeline({actor: global.stage, duration: 1000, repeat_count: -1});
        this.frameSignal = this.timeline.connect('new-frame', () => {
            const now = GLib.get_monotonic_time();
            const slot = frameSlot(now, origin);
            if (slot <= previous)
                return;
            previous = slot;
            this.schedule(now);
        });
        this.timeline.start();
    }

    schedule(now) {
        const elapsed = (now - this.last) / 1e6;
        const dt = Math.min(0.1, elapsed);
        this.last = now;
        if (now >= this.check) {
            this.check = now + 750000;
            const windows = global.get_window_actors().filter(w => w.visible && w.meta_window.showing_on_its_workspace());
            for (const {actor, monitor: m} of this.layers) {
                const covered = windows.some(w => {
                    if (w.meta_window.is_skip_taskbar())
                        return false;
                    const r = w.meta_window.get_frame_rect();
                    return r.x <= m.x && r.y <= m.y + 64 &&
                        r.x + r.width >= m.x + m.width && r.y + r.height >= m.y + m.height - 100;
                });
                actor.visible = !covered;
            }
        }
        let active = false;

        for (const {actor, drops, sky, steam, monitor: m} of this.layers) {
            if (!actor.visible)
                continue;
            active = true;
            steam?.(dt);
            sky?.(dt);
            for (const d of drops) {
                if (this.effect === 'Fireflies') {
                    d.y -= d.speed * dt * 0.4;
                    d.x += Math.cos(now / 900000 + d.speed) * dt * 12;
                    d.streak.opacity = Math.round(115 + 85 * Math.sin(now / 450000 + d.speed));
                    if (d.y < 0 || d.x < 0 || d.x > m.width) {
                        d.y = m.height;
                        d.x = Math.random() * m.width;
                    }
                } else {
                    d.y += d.speed * dt;
                    d.x -= d.speed * dt * 0.25;
                    if (d.y > m.height || d.x < 0) {
                        d.x = Math.random() * (m.width + m.height * 0.25);
                        d.y = -32;
                    }
                }
                d.streak.set_position(d.x, d.y);
            }
        }
        if (active)
            return;
        // Covered desktops need only a visibility check, not a running frame clock.
        this.timeline?.stop();
        this.timeline?.disconnect(this.frameSignal);
        this.timeline = null;
        this.timer = GLib.timeout_add(GLib.PRIORITY_LOW, 800, () => {
            this.timer = 0;
            // Probe visibility without constructing another timeline while covered.
            this.check = 0;
            this.last = GLib.get_monotonic_time();
            this.schedule(this.last);
            if (!this.timer && this.layers.length)
                this.startFrames();
            return GLib.SOURCE_REMOVE;
        });
    }

    disable() {
        if (this.clock)
            GLib.Source.remove(this.clock);
        this.clock = 0;
        if (this.pending)
            GLib.Source.remove(this.pending);
        this.pending = 0;
        this.background = this.ui = null;
        for (const [obj, id] of this.signals)
            obj.disconnect(id);
        this.clear();
        this.stopWeather();
        matchColors(this.settings, null);
        this.settings = null;
        this.power = null;
    }
}
