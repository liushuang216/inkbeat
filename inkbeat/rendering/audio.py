"""FFmpeg audio input and duration policy for one soundtrack starting at beat zero."""

from pathlib import Path


def soundtrack_args(audio, output: Path, frames: int, fps: int) -> list[str]:
    """Use frame count as the master clock. Pad short audio and trim long audio."""
    if audio is None:
        return []
    source = Path(audio).resolve()
    if source == output:
        raise ValueError("Use a separate output file")
    return [
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:a",
        "aac",
        "-af",
        "apad",
        "-t",
        str(frames / fps),
    ]
