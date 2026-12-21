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

from ..core import Scene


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


@lru_cache(maxsize=32)
def _tables(lines, paper):
    """Expand the compact scene hints only for the native ink pass."""
    rules = np.zeros((256, 256), np.uint8)
    for back, front in lines:
        rules[back, front] = 1
    colors = np.zeros(256, np.uint8)
    colors[0] = 255
    for group in paper:
        colors[group] = 255
    rules.flags.writeable = colors.flags.writeable = False
    return rules, colors


class SilhouetteRenderer:
    """Depth-tested black and white frames, with optional directed seams."""

    pixel_format = "gray"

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

    def visibility(self, scene: Scene):
        """Return (reciprocal axial depth, group IDs) at supersampled resolution."""
        if not np.isclose(self.aspect, scene.camera.aspect):
            raise ValueError("Camera aspect must match renderer.width / renderer.height")
        lib = _native()
        ss = self.ss
        h, w = self.height * ss, self.width * ss
        depth = np.zeros((h, w), np.float32)
        labels = np.zeros((h, w), np.uint8)
        focal = scene.camera.lens * w / 36
        for mesh, m, group in scene.instances:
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
        return depth, labels

    def render(self, scene: Scene) -> np.ndarray:
        """Return a grayscale uint8 array (height, width)."""
        depth, labels = self.visibility(scene)
        h, w = labels.shape
        lib = _native()
        ss = self.ss
        out = np.empty((self.height, self.width), np.uint8)
        rules, colors = _tables(scene.lines, scene.paper)
        pen = self.pen * ss if scene.lines else 0.0
        lib.ink(
            w,
            h,
            depth,
            labels,
            rules,
            colors,
            pen,
            ss,
            np.empty_like(labels),
            out,
        )
        return 255 - out if scene.invert else out
