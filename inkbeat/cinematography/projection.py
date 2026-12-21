"""A camera at az=-90 looks along +Y."""

from copy import copy
from math import cos, radians, sin

import numpy as np

from ..animation import rotate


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

    def with_pose(self, *, eye=None, axes=None, distance=None):
        """Keep this projection while changing the camera-to-world pose."""
        cam = copy(self)
        if eye is not None:
            cam.eye = np.asarray(eye, dtype=float)
        if axes is not None:
            cam.axes = np.asarray(axes, dtype=float)
        if distance is not None:
            cam.distance = distance
        if (
            cam.eye.shape != (3,)
            or cam.axes.shape != (3, 3)
            or not np.isfinite(cam.eye).all()
            or not np.isfinite(cam.distance)
            or cam.distance <= 0
            or not np.allclose(cam.axes.T @ cam.axes, np.eye(3))
            or np.linalg.det(cam.axes) < 0
        ):
            raise ValueError("Expected a finite camera with right-handed orthonormal axes")
        cam.view = np.eye(4)
        cam.view[:3, :3] = cam.axes.T
        cam.view[:3, 3] = -cam.axes.T @ cam.eye
        return cam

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
        from ..editing.transitions import match_disc

        return match_disc(previous, self, point, radius, depth)
