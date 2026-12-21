#!/bin/sh
# Render the same eight beats in four styles. Run from a checkout with Blender.
set -eu
cd "$(dirname "$0")/.."
: "${BLENDER:=blender}"
folder=out/comparison
mkdir -p "$folder"
python -m examples.orrery --width 640 --fps 24 --out "$folder/ink.mp4"
for light in FLAT STUDIO MATCAP; do
    "$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
        -P examples/workbench.py -- --light "$light" --out "$folder/$light.mp4"
done
ffmpeg -v error -y \
    -i "$folder/ink.mp4" -i "$folder/FLAT.mp4" \
    -i "$folder/STUDIO.mp4" -i "$folder/MATCAP.mp4" \
    -filter_complex '[0:v][1:v]hstack[top];[2:v][3:v]hstack[bottom];[top][bottom]vstack[grid]' \
    -map '[grid]' -map 0:a:0 -c:a copy -c:v libx264 -pix_fmt yuv420p -crf 17 \
    -movflags +faststart "$folder/backends.mp4"
ffmpeg -v error -y -i "$folder/backends.mp4" -frames:v 1 -q:v 2 "$folder/backends.jpg"
