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
        const density = this.settings.get_int('density');
        if (!density || Main.overview.visible ||
            (this.power.on_battery && !this.settings.get_boolean('battery')))
            return;
        for (const monitor of Main.layoutManager.monitors) {
            if (global.display.get_monitor_in_fullscreen(monitor.index))
                continue;
            const actor = new St.Widget({reactive: false, clip_to_allocation: true});
            actor.set_position(monitor.x, monitor.y);
            actor.set_size(monitor.width, monitor.height);
            // GNOME 51 keeps this group beneath the desktop icons and all clients.
            Main.layoutManager._backgroundGroup.add_child(actor);
            const drops = [];
            const count = Math.min(180, Math.round(monitor.width * monitor.height / 27000) * density);
            for (let i = 0; i < count; i++) {
                const speed = 180 + Math.random() * 380;
                const streak = new St.Widget({reactive: false, rotation_angle_z: 14,
                    style: 'background-color: #e8d6ff;', opacity: 35 + Math.floor(Math.random() * 70)});
                streak.set_size(1, Math.round(speed / 19));
                actor.add_child(streak);
                drops.push({streak, speed, x: Math.random() * monitor.width,
                    y: Math.random() * monitor.height});
            }
            this.layers.push({actor, drops, monitor});
        }
        if (!this.layers.length)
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
                d.y += d.speed * dt;
                d.x -= d.speed * dt * 0.25;
                if (d.y > m.height || d.x < 0) {
                    d.x = Math.random() * (m.width + m.height * 0.25);
                    d.y = -32;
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
        this.settings = null;
        this.power = null;
    }
}
