"""Small versioned data format for built-in stages. No code loading from JSON."""

import json
from pathlib import Path

import numpy as np

from ..cinematography.camera import Target
from ..editing import Clock, Director, Shot
from ..library import number, resolve
from ..mesh import Mesh
from .observatory import observatory
from .project import Project

TEMPLATES = ("dolly-zoom", "reveal", "montage")


def template(name="dolly-zoom"):
    if name not in TEMPLATES:
        raise ValueError(f"Unknown template {name!r}")
    return json.loads(Path(__file__).with_name(name + ".json").read_text(encoding="utf8"))


def _fields(data, keys, required):
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    extra = set(data) - set(keys.split())
    missing = set(required.split()) - data.keys()
    if extra:
        raise ValueError(f"Unknown field(s): {', '.join(sorted(extra))}")
    if missing:
        raise ValueError(f"Missing field(s): {', '.join(sorted(missing))}")


def _shot(data, start, aspect, mesh):
    if isinstance(data, dict) and "stage" in data:
        _fields(data, "name beats stage transition", "name beats stage")
    else:
        _fields(
            data, "name beats camera composition motion rhythm transition", "name beats camera"
        )
    if not isinstance(data["name"], str):
        raise ValueError("name must be a string")
    duration = number(data["beats"], "beats", positive=True)
    edit = resolve("transition", data["transition"]) if "transition" in data else None
    if "stage" in data:
        from .journey import STAGES

        if mesh is not None:
            raise ValueError("The mesh replacement belongs to the observatory set only")
        stage = data["stage"]
        if not isinstance(stage, str) or stage not in STAGES:
            raise ValueError(f"Unknown stage {stage!r}")

        def take(beat):
            return STAGES[stage]((beat - start) * 6 / duration, aspect)

        return Shot(data["name"], start, take, edit)
    framing = resolve("composition", data.get("composition", {"use": "composition/center"}))
    path = resolve("camera", data["camera"], framing=framing, duration=duration)
    motion = resolve("motion", data["motion"], duration=duration) if "motion" in data else None
    rhythm = resolve("rhythm", data["rhythm"], duration=duration) if "rhythm" in data else None

    def build(beat):
        local = beat - start
        t = rhythm(local) if rhythm else local
        transform = motion(t) if motion else np.eye(4)
        cam = path(t, aspect=aspect, target=transform[:3, 3])
        return observatory(cam, start + t, transform, mesh)

    return Shot(data["name"], start, build, edit)


def _model(root, filename):
    if not isinstance(filename, str):
        raise ValueError("mesh must name a local .npz")
    path = (root / filename).resolve()
    if not path.is_relative_to(root.resolve()) or path.suffix != ".npz" or not path.is_file():
        raise ValueError("mesh must be an existing .npz inside the project directory")
    mesh = Mesh.load(path)
    lo, hi = mesh.vertices.min(axis=0), mesh.vertices.max(axis=0)
    diameter = float(max(hi - lo))
    if not diameter:
        raise ValueError("Empty mesh extent")
    return Mesh((mesh.vertices - (lo + hi) / 2) * (2 / diameter), mesh.faces)


def compile_project(data, *, root=Path(".")):
    _fields(data, "version size bpm fps mesh shots", "version shots")
    if type(data["version"]) is not int or data["version"] != 1:
        raise ValueError("Expected project version 1")
    if not isinstance(data["shots"], list) or not data["shots"]:
        raise ValueError("Give a non-empty shots array")
    bpm = number(data.get("bpm", 120), "bpm", positive=True)
    fps = data.get("fps", 24)
    if type(fps) is not int:
        raise ValueError("fps must be an integer")
    clock = Clock(bpm, fps)
    size = data.get("size", [960, 540])
    if (
        not isinstance(size, list)
        or len(size) != 2
        or not all(type(n) is int and n > 0 for n in size)
    ):
        raise ValueError("Expected size [width, height]")
    mesh = _model(Path(root), data["mesh"]) if "mesh" in data else None
    shots = []
    start = 0
    for i, item in enumerate(data["shots"]):
        try:
            shots.append(_shot(item, start, size[0] / size[1], mesh))
        except ValueError as exc:
            raise ValueError(f"shots[{i}]: {exc}") from exc
        start += item["beats"]
    return Project(Director(*shots), start, clock, size, Target())


def _unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"Duplicate JSON field {k!r}")
        obj[k] = v
    return obj


def load_project(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf8"), object_pairs_hook=_unique)
    return compile_project(data, root=path.parent)
