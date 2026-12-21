"""Inkbeat — Programmable Cinematography & Animation Toolkit."""

from . import camera
from .animation import move, performance, rotate, scale, track
from .cinematography import Camera, composition
from .cinematography.camera import Target
from .core import Scene
from .director import Director, Shot
from .editing import montage, rhythm
from .library import catalog, lookup
from .mesh import Mesh, box, ring, sphere
from .projects import Project, compile_project, load_project, template
from .renderers import FrameRenderer, SilhouetteRenderer
from .timeline import Clock
from .transitions import match_disc
from .video import video

Renderer = SilhouetteRenderer

__all__ = [
    "Camera",
    "camera",
    "composition",
    "Target",
    "catalog",
    "lookup",
    "Project",
    "compile_project",
    "load_project",
    "template",
    "Clock",
    "performance",
    "rhythm",
    "montage",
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
