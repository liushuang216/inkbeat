"""Explicit, offline catalog. Only decorated built-ins can be called from JSON."""

from dataclasses import dataclass
from inspect import signature
from math import isfinite
from numbers import Real
from typing import Callable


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

    def describe(self):
        fields = {}
        for key, arg in signature(self.build).parameters.items():
            if key in _CONTEXT:
                continue
            fields[key] = {"type": "number", "default": arg.default, "unit": _UNITS[key]}
        return dict(
            id=self.id,
            title=self.title,
            intent=self.build.__doc__,
            avoid=self.avoid,
            check=self.check,
            parameters=fields,
            example=self.example(),
            preview=f"docs/clips/{self.id.replace('/', '-')}.mp4",
            source=f"{self.build.__module__}.{self.build.__name__}",
        )

    def example(self):
        category, name = self.id.split("/")
        shot = {"name": name, "beats": 8, "camera": {"use": "camera/still"}}
        if category == "rhythm":
            shot["camera"] = {"use": "camera/arc-in"}
        shot[category] = {"use": self.id}
        return shot

    def bind(self, options, **context):
        schema = self.describe()["parameters"]
        for key, value in options.items():
            if key not in schema:
                raise ValueError(f"{self.id} has no parameter {key!r}")
            number(value, key)
        return self.build(**context, **options)


_UNITS = {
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
        in " ".join((key, t.title, t.build.__doc__, t.avoid, t.check)).casefold()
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
