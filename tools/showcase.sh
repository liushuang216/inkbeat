#!/bin/sh
# Run from the checkout root after installing Inkbeat.
set -eu
python -m examples.reveal
cp out/reveal.mp4 docs/reveal.mp4
# Start all three views at 35 mm. Match the final subject scale of zoom and dolly.
python - <<'COMPARE'
from inkbeat import template, compile_project
data=template()
data["size"]=[480,270]
data["shots"][0]["camera"]={"use":"camera/dolly-in","lens":35,"end_fill":0.52*54/35}
compile_project(data).render("out/push.mp4")
COMPARE
ffmpeg -v error -y -ss 4 -i docs/reveal.mp4 -frames:v 1 -q:v 2 docs/reveal.jpg
ffmpeg -v error -y -i docs/clips/camera-dolly-zoom.mp4 -i docs/clips/camera-zoom.mp4 \
    -i out/push.mp4 -filter_complex \
    "[0:v][1:v][2:v]hstack=inputs=3,pad=1440:330:0:0:color=0x101834,drawtext=text='DOLLY ZOOM':fontcolor=0x61e4cb:fontsize=21:x=240-tw/2:y=290,drawtext=text='ZOOM':fontcolor=0x61e4cb:fontsize=21:x=720-tw/2:y=290,drawtext=text='DOLLY IN':fontcolor=0x61e4cb:fontsize=21:x=1200-tw/2:y=290" \
    -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart docs/lenses.mp4
ffmpeg -v error -y -i docs/lenses.mp4 -vf 'fps=10,scale=768:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer' -loop 0 docs/lenses.gif
