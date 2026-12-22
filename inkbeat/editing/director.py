"""Select a shot without playback state, even when frames are requested out of order."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from itertools import pairwise
from math import isfinite
from typing import TYPE_CHECKING, Callable

from .transitions import Transition

if TYPE_CHECKING:
    from ..core import Scene


@dataclass(frozen=True)
class Shot:
    """The callback receives the absolute musical beat, including fractional samples."""

    name: str
    start: float
    build: Callable[[float], Scene]
    transition: Transition | None = None

    def __post_init__(self):
        if self.transition is not None and not isinstance(self.transition, Transition):
            raise ValueError("Use an Inkbeat transition on the incoming shot")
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
        if shots[0].transition is not None:
            raise ValueError("A transition belongs to the incoming shot after the first")
        self._edits = [[] for _ in shots]
        for i, (left, right) in enumerate(pairwise(shots)):
            edit = right.transition
            if edit is None:
                continue
            occupied = left.transition.after if left.transition else 0
            if right.start - left.start + 1e-10 < occupied + edit.before:
                raise ValueError(f"{left.name}: transition windows overlap or exceed the shot")
            apply = edit.bind(left.build, right.build, right.start, right.start - left.start)
            if edit.before:
                self._edits[i].append((right.start, apply, False))
            self._edits[i + 1].append((right.start, apply, True))

    @property
    def shots(self):
        return self._shots

    @property
    def cut_beats(self):
        """First beat owned by each incoming shot, in timeline order."""
        return self._starts[1:]

    def at(self, beat: float) -> Shot:
        if not isfinite(beat) or beat < 0:
            raise ValueError("Use a nonnegative finite beat")
        return self._shots[bisect_right(self._starts, beat) - 1]

    def sample(self, index, beat):
        """Sample one side of an edit, including its exact limiting pose."""
        scene = self.shots[index].build(beat)
        for cut, apply, incoming in self._edits[index]:
            scene = apply(scene, beat - cut, incoming)
        return scene

    def __call__(self, beat: float) -> Scene:
        if not isfinite(beat) or beat < 0:
            raise ValueError("Use a nonnegative finite beat")
        return self.sample(bisect_right(self._starts, beat) - 1, beat)
