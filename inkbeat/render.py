"""Small ctypes bridge to the CPU triangle renderer."""

import ctypes as ct
import os
import platform
import subprocess
import sys
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .mesh import Mesh
from .motion import Camera


@lru_cache(maxsize=1)
def _native():
    source = Path(__file__).with_name("raster.cpp")
    compiler = os.environ.get("CXX", "c++")
    tag = f"{platform.machine()}-{sys.platform}-{compiler}-v1"
    digest = sha256(source.read_bytes() + tag.encode()).hexdigest()[:24]
    cache = Path(os.environ.get("INKBEAT_CACHE", Path.home() / ".cache" / "inkbeat")).resolve()
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    mac = sys.platform == "darwin"
    path = cache / (digest + (".dylib" if mac else ".so"))
    if not path.exists():
        with TemporaryDirectory(dir=cache) as tmp:
            compiled = Path(tmp) / path.name
            try:
                subprocess.run(
                    [
                        compiler,
                        "-std=c++17",
                        "-O3",
                        "-fPIC",
                        "-dynamiclib" if mac else "-shared",
                        str(source),
                        "-o",
                        str(compiled),
                    ],
                    check=True,
                )
            except FileNotFoundError as e:
                raise RuntimeError("Install a C++17 compiler or set CXX to its path") from e
            os.replace(compiled, path)
    lib = ct.CDLL(str(path))
    i, d, b = ct.c_int, ct.c_double, ct.c_uint8

    def arr(dtype):
        return np.ctypeslib.ndpointer(dtype, flags=("C_CONTIGUOUS", "ALIGNED"))

    u8, f32 = arr(np.uint8), arr(np.float32)
    lib.draw.argtypes = [i, i, d, d, f32, u8, i, f32, i, arr(np.int32), arr(np.float64), b]
    lib.draw.restype = i
    lib.ink.argtypes = [i, i, f32, u8, u8, u8, d, i, u8, u8]
    lib.ink.restype = None
    return lib


def _group(g):
    if not isinstance(g, int) or not 1 <= g <= 255:
        raise ValueError("Group ID must be an integer in 1..255")
    return g


class Scene:
    """A fresh draw list per frame. Meshes can be shared across all frames."""

    def __init__(self, camera=None, *, lines=(), paper=(), invert=False):
        self.camera = Camera() if camera is None else camera
        self.invert = invert
        self._items = []
        self._rules = np.zeros((256, 256), np.uint8)
        for back, front in lines:
            if back == front:
                raise ValueError("A seam requires two different groups")
            self._rules[_group(back), _group(front)] = 1
        self._colors = np.zeros(256, np.uint8)
        self._colors[0] = 255
        for g in paper:
            self._colors[_group(g)] = 255

    def add(self, mesh, transform=None, group=1):
        if not isinstance(mesh, Mesh):
            raise TypeError("Expected an inkbeat.Mesh")
        m = np.eye(4) if transform is None else np.array(transform, dtype=float, copy=True)
        if m.shape != (4, 4) or not np.isfinite(m).all():
            raise ValueError("Expected a finite 4×4 transform")
        self._items.append((mesh, m, _group(group)))
        return self


class Renderer:
    def __init__(self, width=960, height=540, *, ss=2, pen=1.5, near=0.01):
        if (
            not all(isinstance(i, int) and i > 0 for i in (width, height, ss))
            or ss > 8
            or width * height * ss * ss > 2**28
        ):
            raise ValueError("Invalid dimensions or sampling factor")
        if not 0 <= pen <= 32 or not 1e-8 <= near <= 1e8:
            raise ValueError("Use pen in 0..32 and a positive near plane")
        self.width, self.height, self.ss = width, height, ss
        self.pen, self.near = pen, near
        self.aspect = width / height

    def render(self, scene):
        """Return a grayscale uint8 array (height, width)."""
        if not np.isclose(self.aspect, scene.camera.aspect):
            raise ValueError("Camera aspect must match renderer.width / renderer.height")
        lib = _native()
        ss = self.ss
        h, w = self.height * ss, self.width * ss
        depth = np.zeros((h, w), np.float32)
        labels = np.zeros((h, w), np.uint8)
        focal = scene.camera.lens * w / 36
        for mesh, m, group in scene._items:
            view = np.ascontiguousarray(scene.camera.view @ m, dtype=np.float64)
            verts, faces = mesh.vertices, mesh.faces
            if (
                verts.shape[1:] != (3,)
                or faces.shape[1:] != (3,)
                or max(len(verts), len(faces)) > (2**31 - 1) // 3
                or view.shape != (4, 4)
            ):
                raise ValueError("Invalid mesh or camera")
            code = lib.draw(
                w,
                h,
                focal,
                self.near,
                depth,
                labels,
                len(verts),
                verts,
                len(faces),
                faces,
                view,
                group,
            )
            if code:
                raise RuntimeError(f"Geometry failed rasterization (error {code})")
        out = np.empty((self.height, self.width), np.uint8)
        pen = self.pen * ss if scene._rules.any() else 0.0
        lib.ink(
            w,
            h,
            depth,
            labels,
            scene._rules,
            scene._colors,
            pen,
            ss,
            np.empty_like(labels),
            out,
        )
        return 255 - out if scene.invert else out
