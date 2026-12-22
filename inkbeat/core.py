"""Geometry and camera for a single instant. No native or encoding state."""

from copy import copy
from typing import NamedTuple

import numpy as np

from .cinematography.projection import Camera
from .mesh import Mesh, box

_UNIT_BOX = box()


class Instance(NamedTuple):
    mesh: Mesh
    transform: np.ndarray
    group: int


def _group(g):
    if not isinstance(g, int) or not 1 <= g <= 255:
        raise ValueError("Group ID must be an integer in 1..255")
    return g


class Scene:
    """A fresh draw list per frame. Meshes can be shared across all frames."""

    def __init__(self, camera=None, *, lines=(), paper=(), invert=False, subject=None):
        self.camera = Camera() if camera is None else camera
        self.subject = subject
        self.invert = invert
        self._items: list[Instance] = []
        self.lines = tuple((_group(b), _group(f)) for b, f in lines)
        if any(b == f for b, f in self.lines):
            raise ValueError("A seam requires two different groups")
        self.paper = tuple(_group(g) for g in paper)

    def copy(self, *, camera=None):
        """Fork the draw list, sharing immutable transforms and geometry."""
        result = copy(self)
        result._items = self._items.copy()
        if camera is not None:
            result.camera = camera
        return result

    @property
    def instances(self):
        """Iterate over world transforms in submission order."""
        return iter(self._items)

    def add_box(self, transform, group=1):
        """Instance the shared unit box for foreground geometry."""
        return self.add(_UNIT_BOX, transform, group)

    def add(self, mesh, transform=None, group=1):
        if not isinstance(mesh, Mesh):
            raise TypeError("Expected an inkbeat.portable.Mesh")
        m = np.eye(4) if transform is None else np.array(transform, dtype=float, copy=True)
        if m.shape != (4, 4) or not np.isfinite(m).all():
            raise ValueError("Expected a finite 4×4 transform")
        m.flags.writeable = False
        self._items.append(Instance(mesh, m, _group(group)))
        return self
