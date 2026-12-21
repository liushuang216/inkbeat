"""Stream frames directly to FFmpeg. Staging prevents half-written exports."""

import subprocess
from bisect import bisect_right
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from ..editing.timeline import Clock
from ..renderers import FrameRenderer
from .audio import soundtrack_args


def _checked_frame(image, shape):
    if not isinstance(image, np.ndarray) or image.dtype != np.uint8 or image.shape != shape:
        raise ValueError(f"Expected a uint8 renderer frame of shape {shape}")
    return image


def _exposure(clock, frame, offsets, cuts):
    """Truncate the shutter at edit boundaries, even for sub-frame cuts."""
    center = clock.beat(frame)
    index = bisect_right(cuts, center)
    beats = (clock.beat(max(0, frame + offset)) for offset in offsets)
    return [beat for beat in beats if bisect_right(cuts, beat) == index] or [center]


def video(
    path,
    renderer: FrameRenderer,
    shot,
    *,
    beats,
    clock=None,
    audio=None,
    samples=1,
    shutter=0.5,
):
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
    pixel_format = getattr(renderer, "pixel_format", "gray")
    if pixel_format not in ("gray", "rgb24"):
        raise ValueError("Use gray or rgb24 frames")
    shape = (renderer.height, renderer.width) + ((3,) if pixel_format == "rgb24" else ())
    music = soundtrack_args(audio, path, count, clock.fps)
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        pixel_format,
        "-s",
        f"{renderer.width}x{renderer.height}",
        "-r",
        str(clock.fps),
        "-i",
        "pipe:0",
    ]
    cmd += music
    # Some arm64 x264 builds corrupt chroma in B-frames of tiny RGB thumbnails.
    if pixel_format == "rgb24" and min(renderer.width, renderer.height) < 32:
        cmd += ["-bf", "0"]
    cmd += ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    offsets = ((np.arange(samples) + 0.5) / samples - 0.5) * shutter
    cuts = getattr(shot, "cut_beats", ())
    with TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder) / "movie.mp4"
        with subprocess.Popen([*cmd, str(temp)], stdin=subprocess.PIPE) as proc:
            try:
                for frame in range(count):
                    if samples == 1:
                        img = _checked_frame(renderer.render(shot(clock.beat(frame))), shape)
                    else:
                        acc = np.zeros(shape, np.float32)
                        exposure = _exposure(clock, frame, offsets, cuts)
                        for beat in exposure:
                            acc += _checked_frame(renderer.render(shot(beat)), shape)
                        img = np.rint(acc / len(exposure)).astype(np.uint8)
                    proc.stdin.write(img.tobytes())
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError("FFmpeg failed to encode the video")
            except BaseException:
                proc.kill()
                raise
        temp.replace(path)
    return path
