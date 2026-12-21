"""The same project can be sampled, inspected and rendered by Python and the CLI."""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from ..cinematography.camera import Target
from ..core import Scene
from ..editing import Clock, Director
from ..library import number
from ..rendering import QUALITY, renderer, video


@dataclass(frozen=True)
class Project:
    build: Callable[[float], Scene]
    beats: float
    clock: Clock = Clock(fps=24)
    size: tuple[int, int] = (960, 540)
    target: Target | None = None

    def __post_init__(self):
        number(self.beats, "beats", positive=True)
        if not callable(self.build) or self.frames < 1:
            raise ValueError("A project needs a scene builder and at least one frame")
        if (
            not isinstance(self.size, (tuple, list))
            or len(self.size) != 2
            or not all(type(n) is int and 4 <= n <= 16384 and n % 2 == 0 for n in self.size)
        ):
            raise ValueError("size must be two even integers from 4 to 16384")
        if self.size[0] * self.size[1] * 4 > 2**28:
            raise ValueError("Resolution exceeds preview sampling budget")
        object.__setattr__(self, "size", tuple(self.size))
        if isinstance(self.build, Director):
            for shot in self.build.shots:
                if shot.start >= self.beats:
                    raise ValueError(f"{shot.name} starts outside the timeline")

    @property
    def frames(self):
        return self.clock.frame(self.beats)

    def __call__(self, beat):
        return self.build(beat)

    def validate(self):
        """Inspect five poses per shot, including both mathematical cut endpoints."""
        takes = (
            [(s.name, s.start, s.build) for s in self.build.shots]
            if isinstance(self.build, Director)
            else [("main", 0, self.build)]
        )
        summary = []
        warnings = []
        aspect = self.size[0] / self.size[1]
        for i, (name, start, build) in enumerate(takes):
            end = takes[i + 1][1] if i + 1 < len(takes) else self.beats
            if self.clock.frame(start) >= self.clock.frame(end):
                raise ValueError(f"{name}: shorter than one frame on this clock")
            centers = []
            fills = []
            for beat in np.linspace(start, end, 5):
                scene = build(float(beat))
                if not isinstance(scene, Scene) or next(scene.instances, None) is None:
                    raise ValueError(f"{name} at {beat:g}: empty scene")
                cam = scene.camera
                if not np.isclose(cam.aspect, aspect):
                    raise ValueError(f"{name}: camera aspect must match project size")
                subject = scene.subject or self.target
                if subject is not None:
                    u, v, d = cam.project(subject.center)
                    centers.append((float(u), float(v)))
                    fills.append(float(subject.diameter * cam.lens * max(1, aspect) / (36 * d)))
            row = dict(name=name, start=start, end=end)
            if centers:
                row.update(center=centers, fill=fills)
                if any(not (0 <= u <= 1 and 0 <= v <= 1) for u, v in centers):
                    warnings.append(f"{name}: reference center leaves the frame")
                if max(fills) > 1:
                    warnings.append(f"{name}: check intentional cropping")
            summary.append(row)
        return dict(
            frames=self.frames,
            fps=self.clock.fps,
            size=self.size,
            shots=summary,
            warnings=warnings,
        )

    def render(
        self,
        path,
        *,
        backend="cpu",
        style="poster",
        preset="preview",
        light="flat",
        vignette=0,
        audio=None,
    ):
        self.validate()
        out = renderer(
            *self.size,
            backend=backend,
            style=style,
            preset=preset,
            light=light,
            falloff=vignette,
        )
        return video(
            Path(path),
            out,
            self,
            beats=self.beats,
            clock=self.clock,
            audio=audio,
            samples=QUALITY[preset].samples,
        )
