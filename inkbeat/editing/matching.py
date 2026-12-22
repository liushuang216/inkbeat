"""Align screen-space reference points across an authored cut."""

from math import exp, log

import numpy as np

from ..animation import ease
from ..library import number, preset
from .transitions import Transition


def disc(previous, current, point, radius, depth=None):
    """Return the world center and radius of a camera-facing disc in current."""
    if (
        not np.isclose(current.aspect, previous.aspect)
        or not np.isfinite(radius)
        or radius <= 0
    ):
        raise ValueError("Match requires the same aspect and a positive finite radius")
    u, v, old_depth = previous.project(point)
    depth = current.distance if depth is None else depth
    width_fraction = radius * previous.lens / (36 * old_depth)
    return current.unproject(u, v, depth), width_fraction * 36 * depth / current.lens


def screen_mark(scene):
    """Projected center and log-width of a marked reference plane."""
    if scene.subject is None:
        raise ValueError("Match edits need Scene(subject=Target(...)) on both sides")
    cam = scene.camera
    u, v, depth = cam.project(scene.subject.center)
    return np.array([u, v, log(scene.subject.diameter * cam.lens / (36 * depth))])


def _match(window, velocity):
    number(window, "window", positive=True)

    def bind(outgoing, incoming, cut, previous_length):
        left, right = outgoing(cut), incoming(cut)
        if not np.isclose(left.camera.aspect, right.camera.aspect):
            raise ValueError("Match requires identical camera aspects")
        a, b = screen_mark(left), screen_mark(right)
        slope = np.zeros(3)
        if velocity:
            # Second-order one-sided derivatives never read outside either take.
            h = min(1e-4, window / 4, previous_length / 4)

            def rate(build, at, step):
                return (
                    -3 * at
                    + 4 * screen_mark(build(cut + step))
                    - screen_mark(build(cut + 2 * step))
                ) / (2 * step)

            slope = rate(outgoing, a, -h) - rate(incoming, b, h)

        def apply(scene, delta, incoming):
            if delta < 0 or delta >= window:
                return scene
            t = delta / window
            # Hermite residual is exactly zero with zero slope at release.
            u, v, w = (
                screen_mark(scene) + (a - b) * (1 - ease(t)) + slope * delta * (1 - t) ** 2
            )
            cam = scene.camera
            depth = scene.subject.diameter * cam.lens / (36 * exp(w))
            eye = cam.eye + scene.subject.center - cam.unproject(u, v, depth)
            return scene.copy(camera=cam.with_pose(eye=eye, distance=depth))

        return apply

    return Transition("motion" if velocity else "projection", 0, window, bind)


@preset(
    "transition/projection",
    "投影位置与尺度匹配",
    avoid="两个参照物的外形或视角相差很大。",
    check="叠看切点两侧，核对圆心与直径，再看回到原构图的过程。",
)
def projection(window=1.5):
    """对齐两个参考点的投影位置和参考直径，轮廓由创作者选择。"""
    return _match(window, False)


@preset(
    "transition/motion",
    "运动标记匹配",
    avoid="两镜运动方向相反，或用静止的轴心作标记。",
    check="跟住两端标记，检查转轴、主轮廓和旋转方向是否连续。",
)
def motion(window=1.0):
    """匹配屏幕上标记的位置、投影尺度及二者的变化率。"""
    return _match(window, True)
