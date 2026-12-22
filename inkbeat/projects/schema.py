"""Emit editor and agent completion data from the same registry as the compiler."""

from ..library import catalog
from .journey import STAGES


def record(properties, required):
    return {
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": properties,
    }


def project_schema():
    """JSON Schema covers structure. The compiler adds time, asset and pose checks."""
    motion = {}
    for item in catalog():
        info = item.describe()
        prefix = item.id.split("/")[0]
        args = {"use": {"const": item.id}}
        for key, details in info["parameters"].items():
            args[key] = {
                "description": details["unit"],
                "type": details["type"],
            }
            if "default" in details:
                args[key]["default"] = details["default"]
            if key in {"lens", "end_lens", "fill", "end_fill", "window"}:
                args[key]["exclusiveMinimum"] = 0
            if item.id == "transition/whip-pan" and key == "travel":
                args[key].update({"minimum": -2, "maximum": 2, "not": {"const": 0}})
            if key == "direction":
                args[key]["enum"] = [-1, 1]
            if key in ("group", "trim"):
                args[key].update(minimum=1, maximum=255)
            if key in {"x", "y"}:
                args[key].update(minimum=0, maximum=1)
            if key in {"hold", "at"}:
                args[key].update(minimum=0, exclusiveMaximum=1)
        recipe = record(args, ["use"])
        recipe.update(title=item.title, description=info["intent"])
        motion.setdefault(prefix, {"oneOf": []})["oneOf"].append(recipe)
    positive = {"type": "number", "exclusiveMinimum": 0}
    shot = record(
        {
            "name": {"type": "string", "pattern": r"\S"},
            "beats": positive,
            "stage": {"enum": sorted(STAGES)},
            **motion,
        },
        ["name", "beats"],
    )
    shot["oneOf"] = [
        {"required": ["camera"], "not": {"required": ["stage"]}},
        {
            "required": ["stage"],
            "not": {
                "anyOf": [
                    {"required": [k]} for k in ("camera", "composition", "motion", "rhythm")
                ]
            },
        },
    ]
    project = record(
        {
            "version": {"const": 1},
            "bpm": positive,
            "fps": {"type": "integer", "minimum": 1},
            "mesh": {"type": "string", "pattern": r"\.npz$"},
            "size": {
                "type": "array",
                "minItems": 2,
                "maxItems": 2,
                "items": {"type": "integer", "multipleOf": 2, "minimum": 4, "maximum": 16384},
            },
            "shots": {"type": "array", "minItems": 1, "items": shot},
        },
        ["version", "shots"],
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Inkbeat shot.json",
        **project,
    }
