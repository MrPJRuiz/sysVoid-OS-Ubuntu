#!/bin/bash
# Run as the desktop user in a disposable, freshly installed development VM.
set -euo pipefail
# Prevent FFmpeg terminal reads from suspending a timed test.
exec </dev/null
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
java -version
javac -version
echo 'class Check { public static void main(String[] a) { if (Runtime.version().feature()!=27) throw new AssertionError(); } }' >Check.java
javac Check.java
java Check
echo 'PASS Java compile and execution'
ffmpeg -version | sed -n '1p'
ffmpeg -v error -f lavfi -i testsrc2=size=128x96:rate=12 -f lavfi -i sine -t 1 -c:v libx264 -c:a aac sample.mp4
ffmpeg -xerror -v error -i sample.mp4 -f null -
for plugin in avdec_h264 avdec_h265 avdec_aac opusdec vorbisdec flacdec; do
    gst-inspect-1.0 "$plugin" >/dev/null
done
gst-launch-1.0 -q filesrc location=sample.mp4 ! decodebin name=d d. ! queue ! videoconvert ! fakesink d. ! queue ! audioconvert ! fakesink
echo 'PASS H.264 and AAC round trip with FFmpeg and GStreamer'
dpkg-query -W mesa-vulkan-drivers:amd64 mesa-vulkan-drivers:i386 linux-firmware-amd-graphics libavcodec-extra62:amd64 libavcodec-extra62:i386
test "$(gsettings get org.gnome.desktop.interface enable-animations)" = false
test "$(gsettings get org.gnome.nautilus.preferences thumbnail-limit)" = 'uint64 10'
echo 'PASS GNOME desktop defaults'
systemctl --failed --no-pager
systemd-analyze
free -h
