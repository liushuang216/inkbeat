"""Select a shot without playback state, even when frames are requested out of order."""

from bisect import bisect_right
from dataclasses import dataclass
from itertools import pairwise
from math import isfinite
from typing import Callable

from ..core import Scene


@dataclass(frozen=True)
class Shot:
    """The callback receives the absolute musical beat, including fractional samples."""

    name: str
    start: float
    build: Callable[[float], Scene]

    def __post_init__(self):
        if (
            not self.name.strip()
            or not isfinite(self.start)
            or self.start < 0
            or not callable(self.build)
        ):
            raise ValueError("A shot needs a name, a nonnegative start beat and a callable")


class Director:
    """Each shot owns [start, next.start). The export length ends the final shot."""

    def __init__(self, *shots: Shot):
        if not shots or shots[0].start != 0:
            raise ValueError("The first shot must start at beat zero")
        if any(a.start >= b.start for a, b in pairwise(shots)):
            raise ValueError("Shot starting beats must strictly increase")
        if len({s.name for s in shots}) != len(shots):
            raise ValueError("Shot names must be unique")
        self._shots = shots
        self._starts = tuple(s.start for s in shots)

    @property
    def shots(self):
        return self._shots

    def at(self, beat: float) -> Shot:
        if not isfinite(beat) or beat < 0:
            raise ValueError("Use a nonnegative finite beat")
        return self._shots[bisect_right(self._starts, beat) - 1]

    def __call__(self, beat: float) -> Scene:
        return self.at(beat).build(beat)
