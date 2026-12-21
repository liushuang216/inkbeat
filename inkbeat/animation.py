"""Z-up, column vectors and rotations in degrees."""

from math import cos, radians, sin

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


def ease(t):
    """Smoothstep across the unit interval with an exact hold outside it."""
    u = min(1, max(0, t))
    return u * u * (3 - 2 * u)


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
