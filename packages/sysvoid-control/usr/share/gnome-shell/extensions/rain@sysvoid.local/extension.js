import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import UPower from 'gi://UPowerGlib';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export default class Rain extends Extension {
    enable() {
        this.settings = this.getSettings();
        this.power = UPower.Client.new();
        this.layers = [];
        this.signals = [];
        const watch = (object, signal) => {
            this.signals.push([object, object.connect(signal, () => this.reset())]);
        };
        watch(this.settings, 'changed');
        watch(this.power, 'notify::on-battery');
        watch(Main.layoutManager, 'monitors-changed');
        watch(global.display, 'in-fullscreen-changed');
        watch(Main.overview, 'showing');
        watch(Main.overview, 'hidden');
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
            }
        }
        return GLib.SOURCE_CONTINUE;
    }

    clear() {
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
        const age = GLib.get_real_time() / 1e6 - this.conditions?.time;
        const current = age >= -900 && age < 3600 ? this.conditions : null;
        this.effect = city ? current?.effect ?? 'Still' : this.settings.get_string('effect');
        const daylight = current ? current.day : (new Date().getHours() >= 7 && new Date().getHours() < 19);
        const sky = daylight ? (current?.cloudy ? '#8996b8' : '#ffcc99') : '#120d31';
        const horizon = daylight ? '#7bcaff' : '#332060';
        const density = this.settings.get_int('density');
        // Prefer static art on guests without a DRM render node. A manual density wins.
        const software = !GLib.file_test('/dev/dri/renderD128', GLib.FileTest.EXISTS);
        const motion = density && this.effect !== 'Still' &&
            !(software && !this.settings.get_user_value('density')) &&
            (!this.power.on_battery || this.settings.get_boolean('battery'));
        if ((!motion && !city) || Main.overview.visible)
            return;
        for (const monitor of Main.layoutManager.monitors) {
            if (global.display.get_monitor_in_fullscreen(monitor.index))
                continue;
            const actor = new St.Widget({reactive: false, clip_to_allocation: true});
            actor.set_position(monitor.x, monitor.y);
            actor.set_size(monitor.width, monitor.height);
            // GNOME 51 keeps this group beneath the desktop icons and all clients.
            Main.layoutManager._backgroundGroup.add_child(actor);
            if (city) {
                const light = new St.Widget({reactive: false, opacity: daylight ? 78 : 45,
                    style: `background-gradient-direction:vertical; background-gradient-start:${sky}; background-gradient-end:${horizon};`});
                light.set_size(monitor.width, monitor.height);
                actor.add_child(light);
            }
            const drops = [];
            if (!motion) {
                this.layers.push({actor, drops, monitor});
                continue;
            }
            const count = Math.min(180, Math.round(monitor.width * monitor.height / 27000) * density);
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
            this.layers.push({actor, drops, monitor});
        }
        if (!motion || !this.layers.length)
            return;
        this.last = GLib.get_monotonic_time();
        this.check = 0;
        this.schedule();
    }

    schedule() {
        const now = GLib.get_monotonic_time();
        const dt = Math.min(0.1, (now - this.last) / 1e6);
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
        for (const {actor, drops, monitor: m} of this.layers) {
            if (!actor.visible)
                continue;
            active = true;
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
                d.streak.set_position(Math.round(d.x), Math.round(d.y));
            }
        }
        this.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT_IDLE, active ? 50 : 800, () => {
            this.timer = 0;
            this.schedule();
            return GLib.SOURCE_REMOVE;
        });
    }

    disable() {
        for (const [obj, id] of this.signals)
            obj.disconnect(id);
        this.clear();
        this.stopWeather();
        this.settings = null;
        this.power = null;
    }
}
