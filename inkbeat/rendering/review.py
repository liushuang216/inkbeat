"""Inspect the encoded artifact, independently of the framing preflight."""

import json
import subprocess
from pathlib import Path

import numpy as np


def check_movie(project, path):
    file = str(Path(path).resolve())
    meta = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", file]
        )
    )
    stream = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
    if not stream:
        raise ValueError("Missing video stream")
    errors = []
    size = (stream["width"], stream["height"])
    if size != project.size:
        errors.append(f"Size {size} differs from {project.size}")
    n, d = map(int, stream["avg_frame_rate"].split("/"))
    if not d or n != project.clock.fps * d:
        errors.append(f"Expected {project.clock.fps} fps")
    # Decode every frame instead of relying on an optional container count.
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-i",
        file,
        "-map",
        "0:v:0",
        "-vf",
        "scale=64:36",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    count = 0
    flat = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while frame := proc.stdout.read(64 * 36 * 3):
            if len(frame) != 64 * 36 * 3:
                raise ValueError("Incomplete frame")
            if np.ptp(np.frombuffer(frame, np.uint8).reshape(-1, 3), axis=0).max() < 5:
                flat.append(count)
            count += 1
        if proc.wait():
            raise ValueError("Movie decoding failed")
    if count != project.frames:
        errors.append(f"Expected {project.frames} frames, found {count}")
    warnings = []
    if flat:
        warnings.append(f"{len(flat)} nearly uniform frames. Review frames {flat[:12]}")
    return dict(
        frames=count,
        size=size,
        fps=stream["avg_frame_rate"],
        audio=any(s["codec_type"] == "audio" for s in meta["streams"]),
        errors=errors,
        warnings=warnings,
    )
