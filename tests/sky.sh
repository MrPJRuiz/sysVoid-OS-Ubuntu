#!/bin/bash
# Exercise the extension's actual Cairo drawing code without a running shell.
set -eu
cd "$(dirname "$0")/.."
js=$(mktemp --suffix=.js)
trap 'rm -f "$js"' EXIT
sed -n '1p; /^function scene/,/^export default/{ /^export default/!p; }' packages/sysvoid-control/usr/share/gnome-shell/extensions/rain*/extension.js > "$js"
cat >> "$js" <<'JS'
function check(value) { if (!value) throw Error('Sky test failed'); }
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
for (const name of Object.keys(palettes)) {
    for (const wet of [true,false]) {
        const tick=skyMotion(actor,{width:1920,height:1080},name,wet);
        let frames=0;
        for(let i=0;i<1100;i++) if(tick(0.05)) frames++;
        check((frames>0) === (!wet && ['sun','night'].includes(name)));
    }
}
print('PASS sky motion, Cairo rendering and color restoration');
JS
gjs -m "$js"
