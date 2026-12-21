"""Compatibility imports for the original CPU renderer and draw list."""

from .core import Scene
from .renderers import SilhouetteRenderer as Renderer

__all__ = ["Renderer", "Scene"]
