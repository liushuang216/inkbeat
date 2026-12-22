#!/bin/sh
# Run from the repository root after installing the package.
set -eu
mkdir -p docs
python -m examples.orrery --width 1280 --fps 60 --samples 2 --out docs/orrery.mp4
python -m examples.match_cut
cp out/match.mp4 docs/match.mp4
preview() {
    ffmpeg -v error -y -i "docs/$1.mp4" \
      -vf "fps=20,scale=$2:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=32[p];[b][p]paletteuse=dither=none" \
      -loop 0 "docs/$1.gif"
}
preview orrery 560
preview match 448
python - <<'PY' | ffmpeg -v error -y -f rawvideo -pix_fmt gray -s 960x270 -i pipe:0 -frames:v 1 docs/lines.png
import sys
import numpy as np
from inkbeat import Camera, move, scale
from inkbeat.portable import SilhouetteRenderer, Scene, sphere
r = SilhouetteRenderer(480, 270, pen=4, ss=4)
ball = sphere(80)
def render(lines):
    s = Scene(Camera(span=4.6),lines=lines)
    s.add(ball, move(-.36,0,0))
    s.add(ball, move(.30,-1.28,0) @ scale(.47), 2)
    return r.render(s)
sys.stdout.buffer.write(np.hstack((render([]),render([(1,2)]))).tobytes())
PY
