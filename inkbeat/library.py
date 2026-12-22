"""Explicit, offline catalog. Only decorated built-ins can be called from JSON."""

import json
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from inspect import signature
from math import isfinite
from numbers import Real
from pathlib import Path
from typing import Callable


@lru_cache(maxsize=1)
def _court():
    # Native Blender and CPU previews use distinct scenes with the same presets.
    path = Path(__file__).with_name("projects") / "court.json"
    return json.loads(path.read_text(encoding="utf8"))


def number(value, label, *, positive=False):
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not isfinite(value)
        or (positive and value <= 0)
    ):
        raise ValueError(f"{label} must be a finite {'positive ' if positive else ''}number")
    return value


# These arguments are supplied by the shot compiler or the SDK, never by JSON options.
_CONTEXT = {"target", "framing", "duration"}


@dataclass(frozen=True)
class Technique:
    id: str
    title: str
    build: Callable
    avoid: str
    check: str

    def parameters(self):
        fields = {}
        for key, arg in signature(self.build).parameters.items():
            if key in _CONTEXT:
                continue
            fields[key] = {
                "type": "integer" if key in ("trim", "group", "direction") else "number",
                "unit": _UNITS[key],
            }
            if arg.default is None:
                fields[key]["derived_from"] = "composition.fill"
            else:
                fields[key]["default"] = arg.default
        return fields

    def describe(self):
        shots = self.shots()
        return dict(
            id=self.id,
            title=self.title,
            intent=self.build.__doc__,
            avoid=self.avoid,
            check=self.check,
            parameters=self.parameters(),
            example=shots[-1],
            court=deepcopy(_court().get(self.id)),
            shots=shots,
            preview=f"docs/clips/{self.id.replace('/', '-')}.mp4",
            source=f"{self.build.__module__}.{self.build.__name__}",
        )

    def shots(self):
        if not self.id.startswith("transition/"):
            return [self.example()]
        path = Path(__file__).with_name("projects") / "montage.json"
        timeline = json.loads(path.read_text(encoding="utf8"))["shots"]
        idx = next(
            (
                i
                for i, s in enumerate(timeline)
                if s.get("transition", {}).get("use") == self.id
            ),
            None,
        )
        if not idx:
            raise ValueError(f"Missing shot pair for {self.id} in montage.json")
        a, b = timeline[idx - 1 : idx + 1]
        a.pop("transition", None)
        a["beats"] = b["beats"] = 4
        return [a, b]

    def example(self):
        if self.id.startswith("transition/"):
            return self.shots()[1]
        category, name = self.id.split("/")
        shot = {"name": name, "beats": 8, "camera": {"use": "camera/still"}}
        if category == "rhythm":
            shot["camera"] = {"use": "camera/arc-in"}
        shot[category] = {"use": self.id}
        return shot

    def bind(self, options, **context):
        schema = self.parameters()
        for key, value in options.items():
            if key not in schema:
                raise ValueError(f"{self.id} has no parameter {key!r}")
            number(value, key)
        return self.build(**context, **options)


_UNITS = {
    "window": "beats",
    "direction": "sign",
    "group": "group ID",
    "trim": "group ID",
    "lens": "mm",
    "end_lens": "mm",
    "az": "deg",
    "el": "deg",
    "end_el": "deg",
    "angle": "deg",
    "degrees": "deg",
    "turns": "turns",
    "cycles": "cycles",
    "travel": "frame fraction",
    "height": "world units",
    "x": "screen width",
    "y": "screen height",
    "fill": "short side",
    "end_fill": "short side",
    "at": "shot fraction",
    "hold": "shot fraction",
    "shake": "multiplier",
}

_registry: dict[str, Technique] = {}


def preset(key, title, *, avoid, check):
    def register(func):
        if key in _registry:
            raise ValueError(f"Duplicate technique {key}")
        _registry[key] = Technique(key, title, func, avoid, check)
        return func

    return register


def catalog(query=""):
    """Search IDs, Chinese titles and guidance. No bpy or renderer initialization."""
    return [
        t
        for key, t in sorted(_registry.items())
        if query.casefold()
        in " ".join(
            (
                key,
                t.title,
                t.build.__doc__,
                t.avoid,
                t.check,
                _court().get(key, {}).get("note", ""),
            )
        ).casefold()
    ]


def lookup(key):
    if not isinstance(key, str) or key not in _registry:
        raise ValueError(f"Unknown technique {key!r}. See inkbeat catalog")
    return _registry[key]


def resolve(category, spec, **context):
    """Resolve a validated use-block, rejecting cross-category recipes."""
    if not isinstance(spec, dict) or "use" not in spec:
        raise ValueError(f"{category} requires an object with use")
    item = lookup(spec["use"])
    if not item.id.startswith(category + "/"):
        raise ValueError(f"Expected {category}, got {item.id}")
    return item.bind({k: v for k, v in spec.items() if k != "use"}, **context)
