"""Optional Python stages and geometry renderers for procedural studies and tests."""

from .core import Scene
from .mesh import Mesh, box, ring, sphere
from .projects import Project, compile_project, load_project, template
from .renderers import FrameRenderer, SilhouetteRenderer
from .rendering import video

__all__ = [
    "Scene",
    "Mesh",
    "box",
    "ring",
    "sphere",
    "Project",
    "compile_project",
    "load_project",
    "template",
    "FrameRenderer",
    "SilhouetteRenderer",
    "video",
]
