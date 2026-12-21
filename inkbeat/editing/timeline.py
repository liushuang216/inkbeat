"""Absolute beat and frame coordinates at constant tempo."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Clock:
    bpm: float = 120
    fps: int = 30

    def __post_init__(self):
        if (
            not isfinite(self.bpm)
            or self.bpm <= 0
            or not isinstance(self.fps, int)
            or self.fps < 1
        ):
            raise ValueError("Use positive BPM and a positive integer FPS")

    def beat(self, frame):
        return frame * self.bpm / (60 * self.fps)

    def frame(self, beat):
        """Round absolute positions, never sum rounded beat lengths."""
        return round(beat * (60 * self.fps) / self.bpm)
