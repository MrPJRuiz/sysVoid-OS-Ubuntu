#!/bin/bash
# Exercise the extension's actual Cairo drawing code without a running shell.
set -eu
cd "$(dirname "$0")/.."
js=$(mktemp --suffix=.js)
trap 'rm -f "$js" "$js.a.png" "$js.b.png"' EXIT
sed -n '1p; /^function scene/,/^export default/{ /^export default/!p; }' packages/sysvoid-control/usr/share/gnome-shell/extensions/rain*/extension.js > "$js"
cat >> "$js" <<'JS'
function check(value) { if (!value) throw Error('Sky test failed'); }
for (const [hour, expected] of [[5,'night'],[6,'dawn'],[8,'day'],[11,'sun'],[16,'day'],[18,'sunset'],[20,'night']])
    check(scene(new Date(2026, 5, 1, hour).getTime() / 1000, null) === expected);
for (const hz of [30, 60, 75, 120, 144, 165, 240]) {
    const slots = new Set();
    for (let i = 0; i <= hz * 10; i++)
        slots.add(frameSlot(Math.round(i * 1e6 / hz), 0));
    check(slots.size === Math.min(60, hz) * 10 + 1);
}
const ui = {'accent-color':'green', 'gtk-theme':'Yaru', 'color-scheme':'default'};
const Gio = {Settings: class {
    get_string(k) {return ui[k];}
    set_string(k,v) {ui[k]=v;}
}};
let saved = [];
const prefs = {get_strv:()=>saved, set_strv:(_,v)=>{saved=v;}};
check(scene(10, {day:true, sunny:true}) === 'sun');
check(scene(10, {day:true, sunny:false}) === 'day');
check(scene(10, {day:false, sunny:true}) === 'night');
matchColors(prefs, 'sun');
check(ui['accent-color'] === 'teal');
matchColors(prefs, 'night');
check(ui['color-scheme'] === 'prefer-dark');
matchColors(prefs, null);
check(ui['accent-color'] === 'green' && !saved.length);
const St = {DrawingArea: class {
    connect(_, f) {this.paint=f;}
    set_size(w,h) {this.surface=new Cairo.ImageSurface(Cairo.Format.ARGB32,w,h);}
    get_context() {return new Cairo.Context(this.surface);}
    queue_repaint() {this.paint(this);}
    show() {}
    hide() {}
    set_position(x,y) {check(Number.isFinite(x+y));}
}};
const actor={add_child:a=>a.queue_repaint()};
const base = 'file:///usr/share/backgrounds/sysvoid';
const monitor = {width:1672,height:941};
check(!mugPosition(monitor, 'file:///custom.png', 'scaled'));
check(!mugPosition({width:900,height:1600}, base+'.png', 'zoom'));
for (const suffix of ['', ...Object.keys(palettes).map(n => '/' + n)]) {
    const uri = base + suffix + '.png';
    const pos = mugPosition(monitor, uri, 'scaled');
    check(pos.x === 1452 && pos.y === 559);
    const wide = mugPosition({width:2200,height:941}, uri, 'scaled');
    check(wide.x === 1716 && wide.y === 559);
    let area;
    let paints = 0;
    const tick = mugSteam({add_child:a=>{area=a;}}, pos, () => paints++);
    let trig = 0;
    const sin = Math.sin, cos = Math.cos;
    Math.sin = x => {trig++; return sin(x);};
    Math.cos = x => {trig++; return cos(x);};
    for (let i=0;i<60;i++) tick(1/60);
    Math.sin = sin;
    Math.cos = cos;
    check(trig <= 60 * 8);
    check(paints === 60);
    if (!suffix) {
        tick(0.1);
        area.surface.writeToPNG(ARGV[0]);
        area.set_size(164,184);
        tick(0.2);
        area.surface.writeToPNG(ARGV[1]);
    }
    for (let i=0;i<60;i++) tick(0.1);
}
for (const name of Object.keys(palettes)) {
    for (const wet of [true,false]) {
        const tick=skyMotion(actor,{width:1920,height:1080},name,wet,wet);
        let frames=0;
        for(let i=0;i<2100;i++) if(tick(0.05)) frames++;
        check((frames>0) === (!wet && ['sun','night'].includes(name)));
    }
}
print('PASS mug placement and steam, sky motion, Cairo rendering and color restoration');
JS
gjs -m "$js" "$js.a.png" "$js.b.png"
if cmp -s "$js.a.png" "$js.b.png"; then
    echo "Steam frames did not change" >&2
    exit 1
fi
echo "PASS distinct steam frames"

# Exercise the real suspend/resume path with a virtual monitor and no compositor.
echo 'const layer = {' > "$js"
sed -n '/^    schedule(now) {/,/^    }$/p' packages/sysvoid-control/usr/share/gnome-shell/extensions/rain*/extension.js >> "$js"
cat >> "$js" <<'JS'
};
let covered = true, resumed = 0, pending, stopped = 0;
const monitor = {x:0, y:0, width:1920, height:1080};
const actor = {visible:true};
const global = {get_window_actors: () => covered ? [{visible:true, meta_window:{
    showing_on_its_workspace:()=>true, is_skip_taskbar:()=>false, get_frame_rect:()=>monitor
}}] : []};
const GLib = {get_monotonic_time:()=>100, timeout_add:(_,ms,fn)=>{pending=fn;return 1;}};
Object.assign(layer, {last:0, check:0, layers:[{actor, monitor, drops:[]}],
    timeline:{stop(){stopped++;}, disconnect(){}}, startFrames(){resumed++;}});
layer.schedule(100);
for (let i=0; i<20; i++) pending();
if (stopped !== 1 || resumed || actor.visible) throw Error("covered wallpaper kept running");
covered = false;
pending();
if (!actor.visible || resumed !== 1) throw Error("wallpaper failed to resume");
print("PASS covered wallpaper stays suspended and resumes once");
JS
gjs -m "$js"
