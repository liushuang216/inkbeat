"""Inkbeat — beat-driven 3D animation."""

from .animation import move, rotate, scale, track
from .camera import Camera
from .core import Scene
from .director import Director, Shot
from .mesh import Mesh, box, ring, sphere
from .renderers import FrameRenderer, SilhouetteRenderer
from .timeline import Clock
from .transitions import match_disc
from .video import video

Renderer = SilhouetteRenderer

__all__ = [
    "Camera",
    "Clock",
    "Director",
    "Shot",
    "FrameRenderer",
    "SilhouetteRenderer",
    "match_disc",
    "Mesh",
    "Renderer",
    "Scene",
    "box",
    "move",
    "ring",
    "rotate",
    "scale",
    "sphere",
    "track",
    "video",
]
