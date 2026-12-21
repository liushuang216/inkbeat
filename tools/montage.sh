#!/bin/sh
# Run from the checkout root after installing Inkbeat.
set -eu
python -m examples.montage
python -m examples.montage --ink
for movie in montage montage-ink; do
    inkbeat check inkbeat/projects/montage.json "out/$movie.mp4"
    cp "out/$movie.mp4" "docs/$movie.mp4"
done
ffmpeg -v error -y -i docs/montage.mp4 \
    -vf "select='eq(n,22)+eq(n,142)+eq(n,226)+eq(n,328)+eq(n,392)',scale=320:180:flags=lanczos,tile=5x1" \
    -frames:v 1 -q:v 2 docs/montage.jpg
