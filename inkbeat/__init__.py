"""Inkbeat — Programmable cinematography for Blender."""

__version__ = "0.3.0a3"

from .animation import move, performance, rotate, scale, track
from .cinematography import Camera, camera, composition
from .cinematography.camera import Target
from .editing import Clock, Director, Shot, matching, rhythm, transitions
from .library import catalog, lookup

__all__ = [
    "Camera",
    "camera",
    "composition",
    "Target",
    "catalog",
    "lookup",
    "Clock",
    "performance",
    "rhythm",
    "matching",
    "transitions",
    "Director",
    "Shot",
    "move",
    "rotate",
    "scale",
    "track",
]
