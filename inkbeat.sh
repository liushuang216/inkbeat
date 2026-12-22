#!/bin/sh
# Keep the caller's working directory for asset, output and report paths.
set -eu
case "$0" in
    */*) base=${0%/*} ;;
    *) base=. ;;
esac
if [ -z "${BLENDER:-}" ]; then
    if command -v blender >/dev/null 2>&1; then
        BLENDER=blender
    elif [ -x /Applications/Blender.app/Contents/MacOS/Blender ]; then
        BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    else
        echo "Set BLENDER to the Blender executable." >&2
        exit 2
    fi
fi
exec "$BLENDER" -b -q --factory-startup --disable-autoexec --python-exit-code 1 \
    -P "$base/inkbeat/blender_cli.py" -- "$@"
