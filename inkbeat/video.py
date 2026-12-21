"""Stream frames directly to FFmpeg. Staging prevents half-written exports."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .motion import Clock


def video(path, renderer, shot, *, beats, clock=None, audio=None, samples=1, shutter=0.5):
    """Call shot(absolute_beat) at each sample. Sound starts at beat 0."""
    if not isinstance(samples, int) or not 1 <= samples <= 64 or not 0 <= shutter <= 1:
        raise ValueError("Use 1..64 temporal samples and shutter in 0..1")
    clock = Clock() if clock is None else clock
    count = clock.frame(beats)
    if count < 1 or renderer.width % 2 or renderer.height % 2:
        raise ValueError("Require at least one frame and even dimensions for H.264")
    path = Path(path).resolve()
    if path.suffix.lower() != ".mp4":
        raise ValueError("Output path must end in .mp4")
    if audio is not None and Path(audio).resolve() == path:
        raise ValueError("Use a separate output file")
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "-s",
        f"{renderer.width}x{renderer.height}",
        "-r",
        str(clock.fps),
        "-i",
        "pipe:0",
    ]
    if audio is not None:
        cmd += [
            "-i",
            str(Path(audio).resolve()),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:a",
            "aac",
            "-af",
            "apad",
            "-t",
            str(count / clock.fps),
        ]
    cmd += ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    offsets = ((np.arange(samples) + 0.5) / samples - 0.5) * shutter
    with TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "movie.mp4"
        with subprocess.Popen([*cmd, str(temp)], stdin=subprocess.PIPE) as proc:
            try:
                for frame in range(count):
                    if samples == 1:
                        img = renderer.render(shot(clock.beat(frame)))
                    else:
                        acc = np.zeros((renderer.height, renderer.width), np.float32)
                        for offset in offsets:
                            acc += renderer.render(shot(clock.beat(max(0, frame + offset))))
                        img = np.rint(acc / samples).astype(np.uint8)
                    proc.stdin.write(img.tobytes())
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError("FFmpeg failed to encode the video")
            except BaseException:
                proc.kill()
                raise
        temp.replace(path)
    return path
