"""Z-up, column vectors, degrees. A camera at az=-90 looks along +Y."""

from dataclasses import dataclass
from math import cos, isfinite, radians, sin

import numpy as np


def move(x=0, y=0, z=0):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    return m


def scale(x, y=None, z=None):
    return np.diag([x, x if y is None else y, x if z is None else z, 1.0])


def rotate(x=0, y=0, z=0):
    """Apply X, then Y, then Z rotation."""
    a, b, c = map(radians, (x, y, z))
    sx, sy, sz = sin(a), sin(b), sin(c)
    cx, cy, cz = cos(a), cos(b), cos(c)
    m = np.eye(4)
    m[:3, :3] = [
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]
    return m


@dataclass(frozen=True)
class Clock:
    bpm: float = 120
    fps: int = 30

    def __post_init__(self):
        if (
            not isfinite(self.bpm)
            or self.bpm <= 0
            or not isinstance(self.fps, int)
            or self.fps < 1
        ):
            raise ValueError("Use positive BPM and a positive integer FPS")

    def beat(self, frame):
        return frame * self.bpm / (60 * self.fps)

    def frame(self, beat):
        """Round absolute positions, never sum rounded beat lengths."""
        return round(beat * (60 * self.fps) / self.bpm)


def track(beat, keys):
    """Cubic Hermite interpolation of (beat, value, ...) rows."""
    data = np.asarray(keys, dtype=float)
    if (
        data.ndim != 2
        or min(data.shape) < 2
        or not np.isfinite(data).all()
        or not np.all(np.diff(data[:, 0]) > 0)
    ):
        raise ValueError("Give at least two finite keys in increasing beat order")
    times = data[:, 0]
    i = int(np.clip(np.searchsorted(times, beat) - 1, 0, len(data) - 2))
    a, b, c, d = data[max(i - 1, 0)], data[i], data[i + 1], data[min(i + 2, len(data) - 1)]
    dt = c[0] - b[0]
    u = min(1.0, max(0.0, (beat - b[0]) / dt))
    incoming = (c - a) * dt / (c[0] - a[0])
    outgoing = (d - b) * dt / (d[0] - b[0])
    return (
        b + (c - b) * u * u * (3 - 2 * u) + u * (1 - u) * ((1 - u) * incoming - u * outgoing)
    )[1:]


class Camera:
    """Orbit a target while holding it at a normalized screen anchor."""

    def __init__(
        self,
        target=(0, 0, 0),
        span=6,
        az=-90,
        el=0,
        roll=0,
        lens=38,
        anchor=(0.5, 0.5),
        aspect=16 / 9,
    ):
        if (
            min(span, lens, aspect) <= 0
            or not np.isfinite([span, lens, aspect, az, el, roll, *anchor, *target]).all()
        ):
            raise ValueError("Use a finite camera and positive span, lens and aspect")
        self.aspect, self.lens = aspect, lens
        a, e = radians(az), radians(el)
        back = np.array([cos(a) * cos(e), sin(a) * cos(e), sin(e)])
        side = np.array([-sin(a), cos(a), 0])
        self.axes = np.column_stack((side, np.cross(back, side), back)) @ rotate(z=roll)[:3, :3]
        u, v = anchor
        self.distance = span * lens / 36
        self.eye = np.asarray(target) + self.axes @ [
            span * (0.5 - u),
            span * (v - 0.5) / aspect,
            self.distance,
        ]
        self.view = np.eye(4)
        self.view[:3, :3] = self.axes.T
        self.view[:3, 3] = -self.axes.T @ self.eye

    def project(self, point):
        """Return (u, v, depth). Top left is (0, 0), depth is axial."""
        x, y, z = self.axes.T @ (np.asarray(point) - self.eye)
        if z >= 0:
            raise ValueError("Point is behind the camera")
        q = self.lens / (-36 * z)
        return np.array([0.5 + x * q, 0.5 - y * q * self.aspect, -z])

    def unproject(self, u, v, depth=None):
        """Place a point at a chosen screen location on a camera-facing plane."""
        depth = self.distance if depth is None else depth
        if depth <= 0:
            raise ValueError("Depth must be positive")
        span = 36 * depth / self.lens
        return self.eye + self.axes @ [(u - 0.5) * span, (0.5 - v) * span / self.aspect, -depth]

    def match(self, previous, point, radius, depth=None):
        """Match the image position and size of a camera-facing disc."""
        if not np.isclose(self.aspect, previous.aspect) or radius <= 0:
            raise ValueError("Match requires the same aspect and a positive radius")
        u, v, old_depth = previous.project(point)
        depth = self.distance if depth is None else depth
        width_fraction = radius * previous.lens / (36 * old_depth)
        return self.unproject(u, v, depth), width_fraction * 36 * depth / self.lens
