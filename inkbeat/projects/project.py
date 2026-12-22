"""The same project can be sampled, inspected and rendered by Python and the CLI."""

from bisect import bisect_left
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Callable

import numpy as np

from ..cinematography.camera import Target
from ..core import Scene
from ..editing import Clock, Director
from ..editing.matching import screen_mark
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
                if shot.transition and shot.start + shot.transition.after > self.beats + 1e-10:
                    raise ValueError(f"{shot.name}: transition exceeds the project")
                if shot.start >= self.beats:
                    raise ValueError(f"{shot.name} starts outside the timeline")

    @property
    def frames(self):
        return self.clock.frame(self.beats)

    @property
    def cut_beats(self):
        return self.build.cut_beats if isinstance(self.build, Director) else ()

    def __call__(self, beat):
        return self.build(beat)

    def _first_frame(self, beat):
        """Find the first output sample owned by the new shot, including fractional cuts."""
        return bisect_left(range(self.frames), beat, key=self.clock.beat)

    def edits(self):
        """Measure geometric handoffs in output pixels, separately from artistic review."""
        if not isinstance(self.build, Director):
            return []
        director = self.build
        reports = []
        for i, shot in enumerate(director.shots):
            edit = shot.transition
            if edit is None:
                continue
            cut = shot.start
            entry = dict(
                name=edit.name,
                beat=cut,
                frame=self._first_frame(cut),
                start=cut - edit.before,
                end=cut + edit.after,
            )
            if edit.name in ("projection", "motion"):

                def mark(index, time):
                    u, v, w = screen_mark(director.sample(index, time))
                    return np.array(
                        [u * self.size[0], v * self.size[1], np.exp(w) * self.size[0]]
                    )

                a, b = mark(i - 1, cut), mark(i, cut)
                entry["center_error_px"] = float(np.linalg.norm(a[:2] - b[:2]))
                entry["diameter_error_px"] = float(abs(a[2] - b[2]))
                if edit.name == "motion":
                    h = min(1e-4, edit.after / 4, (cut - director.shots[i - 1].start) / 4)
                    left = (3 * a - 4 * mark(i - 1, cut - h) + mark(i - 1, cut - 2 * h)) / (
                        2 * h
                    )
                    right = (-3 * b + 4 * mark(i, cut + h) - mark(i, cut + 2 * h)) / (2 * h)
                    entry["velocity_error_px_per_beat"] = float(
                        np.linalg.norm(left[:2] - right[:2])
                    )
                    entry["velocity_px_per_beat"] = right[:2].tolist()
            reports.append(entry)
        return reports

    def validate(self, *, visibility_groups=(), allow_occlusion=()):
        """Check five poses per shot. Optionally measure every output frame by group."""
        takes = (
            [
                (s.name, s.start, partial(self.build.sample, i))
                for i, s in enumerate(self.build.shots)
            ]
            if isinstance(self.build, Director)
            else [("main", 0, self.build)]
        )
        summary = []
        warnings = []
        aspect = self.size[0] / self.size[1]
        for i, (name, start, build) in enumerate(takes):
            end = takes[i + 1][1] if i + 1 < len(takes) else self.beats
            if self._first_frame(start) >= self._first_frame(end):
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
        report = dict(
            frames=self.frames,
            fps=self.clock.fps,
            size=self.size,
            shots=summary,
            edits=self.edits(),
            warnings=warnings,
        )
        if visibility_groups:
            from ..rendering.visibility import measure

            visibility = measure(self, visibility_groups, allow_occlusion)
            report["visibility"] = visibility
            for event in visibility["events"]:
                if not event["allowed"]:
                    warnings.append(f"frames {event['start']}–{event['end']}: {event['issue']}")
        elif allow_occlusion:
            raise ValueError("An occlusion allowance requires visibility groups")
        return report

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
