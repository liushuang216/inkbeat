"""Compose native camera presets in a single take, relative to the previous pose."""

from bisect import bisect_right
from math import atan2, degrees

import numpy as np

from ..library import lookup, number, resolve
from .camera import Target
from .composition import Framing


def duration_beats(value, bpm):
    if not isinstance(value, str) or not value.endswith(("s", "b")):
        raise ValueError("Use seconds or beats, e.g. 4s or 8b")
    length = number(float(value[:-1]), "duration", positive=True)
    return length * bpm / 60 if value.endswith("s") else length


def segments(moves, bpm):
    """Validate a flat JSON list without executing code or reading a scene."""
    number(bpm, "bpm", positive=True)
    if not isinstance(moves, list) or not moves:
        raise ValueError("Expected a nonempty JSON array of camera moves")
    result = []
    for index, row in enumerate(moves, 1):
        if not isinstance(row, dict) or not isinstance(row.get("camera"), str):
            raise ValueError(f"Move {index} requires a camera ID and duration")
        options = row.copy()
        name = options.pop("camera")
        duration = duration_beats(options.pop("duration", None), bpm)
        if index > 1 and {"lens", "az", "el"} & options.keys():
            raise ValueError(f"Move {index} inherits lens, az and el from the previous move")
        if "use" in options:
            raise ValueError("Use camera for the preset ID")
        spec = {"use": name if "/" in name else "camera/" + name, **options}
        resolve("camera", spec, duration=duration)
        result.append((duration, spec))
    return result


class Sequence:
    """Evaluate a series of moves about one anchor at a fixed render aspect."""

    def __init__(self, moves, *, target, framing, aspect, bpm=120):
        self.target = target
        self.aspect = number(aspect, "aspect", positive=True)
        self.starts = []
        self.parts = []
        self.duration = 0
        origin = Target(diameter=target.diameter)
        previous = None
        for duration, spec in segments(moves, bpm):
            self.starts.append(self.duration)
            rotation = np.eye(3)
            offset = np.zeros(3)
            if previous is not None:
                # Start with the actual projection, including off-axis framing and zoom.
                x, y, depth = previous.project(origin.center)
                fill = target.diameter * max(1, aspect) * previous.lens / (36 * depth)
                if not (0 <= x <= 1 and 0 <= y <= 1):
                    raise ValueError(
                        "Subject outside frame at join. End the sequence here or adjust the previous move"
                    )
                framing = Framing(fill, (x, y))
                if spec["use"] == "camera/dutch-angle":
                    # Enter a tilt smoothly rather than snapping to a static rotated pose.
                    angle = spec.get(
                        "angle", lookup(spec["use"]).parameters()["angle"]["default"]
                    )
                    spec = {"use": "camera/roll", "degrees": angle}
                spec["lens"] = previous.lens
                if "az" in lookup(spec["use"]).parameters():
                    side, _, back = previous.axes.T
                    spec["az"] = degrees(atan2(-side[0], side[1]))
                    spec["el"] = degrees(atan2(back[2], np.linalg.norm(back[:2])))
            move = resolve("camera", spec, duration=duration, target=origin, framing=framing)
            if previous is not None:
                first = move(0, aspect=aspect)
                # Presets such as truck and whip-pan have a non-neutral starting pose.
                rotation = previous.axes @ first.axes.T
                offset = previous.eye - rotation @ first.eye
            self.parts.append((move, rotation, offset))
            self.duration += duration
            previous = self(self.duration, aspect=aspect, target=origin.center)

    def __call__(self, beat, *, aspect, target=None):
        if aspect != self.aspect:
            raise ValueError("Build the sequence at the output aspect ratio")
        index = max(0, bisect_right(self.starts, number(beat, "beat")) - 1)
        move, rotation, offset = self.parts[index]
        cam = move(beat - self.starts[index], aspect=aspect)
        center = self.target.center if target is None else target
        return cam.with_pose(eye=center + offset + rotation @ cam.eye, axes=rotation @ cam.axes)
