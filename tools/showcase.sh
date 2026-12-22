#!/bin/sh
# From the repository root, after preparing the CC0 walk.
set -eu
: "${BLENDER:=blender}"
walk=${1:-out/court/walk.glb}
dest=${2:-out/court/study}
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 \
    -P examples/court_study.py -- "$walk" "$dest"
python -m tools.court_reel --study "$dest"
