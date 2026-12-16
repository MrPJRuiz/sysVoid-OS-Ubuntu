#!/bin/bash
# Exercise installed software codecs without a network, GPU or external samples.
set -euo pipefail
# Prevent FFmpeg terminal reads from suspending a timed test.
exec </dev/null
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

# Preserve transparency and every channel when crossing between PNG implementations.
for depth in 8 16; do
    raw="rgba${depth}"
    magick -size 128x96 gradient:purple-lime -alpha set -channel A -evaluate set 55% +channel \
        -depth "$depth" -endian LSB rgba:"$raw"
    fmt=rgba
    if [[ $depth == 16 ]]; then fmt=rgba64le; fi
    ffmpeg -v error -f rawvideo -pixel_format "$fmt" -video_size 128x96 -i "$raw" -frames:v 1 "test$depth.png"
    magick "test$depth.png" -depth "$depth" -endian LSB rgba:decoded
    cmp "$raw" decoded
    echo "PASS PNG RGBA $depth-bit lossless"
done
for ext in gif bmp tga; do
    magick test8.png "image.$ext"
    test "$(magick "image.$ext" -format '%wx%h' info:)" = 128x96
    echo "PASS $ext"
done

video() {
    local codec=$1 encoder=$2 fmt=$3 file=$4
    shift 4
    ffmpeg -v error -f lavfi -i testsrc2=size=128x96:rate=12 -frames:v 12 \
        -pix_fmt "$fmt" -c:v "$encoder" "$@" "$file"
    local result
    result=$(ffprobe -v error -count_frames -select_streams v:0 \
        -show_entries stream=codec_name,pix_fmt,nb_read_frames -of csv=p=0 "$file" | cut -d, -f1-3)
    test "$result" = "$codec,$fmt,12" || { echo "Unexpected stream $result" >&2; exit 1; }
    ffmpeg -xerror -v error -i "$file" -f null -
    echo "PASS $codec $fmt ($encoder) 12 frames"
}
for fmt in yuv420p yuv420p10le; do
    video hevc libx265 "$fmt" "$fmt.mp4" -preset ultrafast -tag:v hvc1 -x265-params log-level=error
    gst-launch-1.0 -q filesrc location="$fmt.mp4" ! qtdemux ! h265parse ! avdec_h265 ! videoconvert ! fakesink
    echo "PASS GStreamer HEVC $fmt"
done
video h264 libx264 yuv420p h264.mp4 -preset ultrafast
video vp8 libvpx yuv420p vp8.webm -deadline realtime
video vp9 libvpx-vp9 yuv420p vp9.webm -deadline realtime
video av1 libaom-av1 yuv420p av1.mkv -cpu-used 8
video mpeg2video mpeg2video yuv420p mpeg2.mkv
video mpeg4 mpeg4 yuv420p mpeg4.mp4
video ffv1 ffv1 yuv420p lossless.mkv
video mjpeg mjpeg yuvj420p mjpeg.avi
video prores prores_ks yuv422p10le prores.mov -profile:v 2
