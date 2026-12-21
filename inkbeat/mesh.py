"""Indexed triangles and a few reusable shapes. The unit ring lies in XY."""

import numpy as np


class Mesh:
    def __init__(self, vertices, faces):
        v = np.array(vertices, dtype=np.float32, order="C", copy=True)
        f = np.asarray(faces)
        if v.ndim != 2 or v.shape[1] != 3 or len(v) == 0 or not np.isfinite(v).all():
            raise ValueError("Expected finite N×3 vertices")
        if (
            f.ndim != 2
            or f.shape[1] != 3
            or len(f) == 0
            or f.dtype.kind not in "iu"
            or f.min() < 0
            or f.max() >= len(v)
        ):
            raise ValueError("Expected M×3 integer faces with valid vertex indices")
        self.vertices = v
        self.faces = np.array(f, dtype=np.int32, order="C", copy=True)
        self.vertices.flags.writeable = self.faces.flags.writeable = False

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            return cls(data["vertices"], data["faces"])


def box():
    verts = np.array([[x, y, z] for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)]) / 2
    quads = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
    return Mesh(verts, [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def _surface(x, y, z, loop):
    points = np.stack(np.broadcast_arrays(x, y, z), axis=-1)
    index = np.arange(points.size // 3).reshape(points.shape[:2])
    a = index if loop else index[:-1]
    b = np.roll(index, -1, axis=0) if loop else index[1:]
    c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
    faces = np.stack([a, d, b, d, c, b], axis=-1).reshape(-1, 3)
    return Mesh(points.reshape(-1, 3), faces)


def sphere(n=40):
    """Unit radius."""
    if n < 6:
        raise ValueError("Use at least 6 segments")
    a = np.arange(n) * 2 * np.pi / n
    b = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)[:, None]
    return _surface(np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b), False)


def ring(radius=1, wire=0.025, n=128, sides=10):
    if n < 3 or sides < 3 or not radius > wire > 0:
        raise ValueError("Use radius > wire > 0 and at least 3 segments per axis")
    a = np.arange(n) * 2 * np.pi / n
    b = np.arange(sides)[:, None] * 2 * np.pi / sides
    r = radius + wire * np.cos(b)
    return _surface(r * np.cos(a), r * np.sin(a), wire * np.sin(b), True)
