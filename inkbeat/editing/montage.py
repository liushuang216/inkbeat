"""Time-local edits applied to a pair of 3D shots before either is rendered."""

from dataclasses import dataclass
from math import atan, exp, log
from typing import Callable

import numpy as np

from ..animation import ease, move, rotate, scale
from ..library import number, preset
from ..mesh import box


@dataclass(frozen=True)
class Transition:
    """Bind once at the cut. A bound edit takes a scene and a signed beat offset."""

    name: str
    before: float
    after: float
    bind: Callable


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

    return Transition("match-motion" if velocity else "match-shape", 0, window, bind)


@preset(
    "transition/match-shape",
    "形状匹配",
    avoid="两个参照物的外形或视角相差很大。",
    check="叠看切点两侧，核对圆心与直径，再看回到原构图的过程。",
)
def match_shape(window=1.5):
    """对齐前后两个主体的投影位置和尺度，把落日接成车灯。"""
    return _match(window, False)


@preset(
    "transition/match-motion",
    "动作匹配",
    avoid="两镜运动方向相反，或用静止的轴心作标记。",
    check="跟住两端标记，检查转轴、主轮廓和旋转方向是否连续。",
)
def match_motion(window=1.0):
    """匹配运动点的位置和速度，让两根轮辐接成螺旋桨。"""
    return _match(window, True)


_PANEL = box()


@preset(
    "transition/occlusion",
    "遮挡转场",
    avoid="前景缺少来源，或主运动方向和遮挡冲突。",
    check="切换时前景完全盖住画面，两侧移动方向一致。",
)
def occlusion(window=1.5, direction=-1, group=9, trim=7):
    """让近处的立柱掠过镜头，在遮挡最满的一刻换景。"""
    number(window, "window", positive=True)
    if type(direction) is not int or direction not in (-1, 1):
        raise ValueError("direction must be -1 or 1")
    if any(type(g) is not int or not 1 <= g <= 255 for g in (group, trim)):
        raise ValueError("group and trim must be integers from 1 to 255")

    def bind(outgoing, incoming, cut, previous_length):
        def apply(scene, delta, incoming):
            t = delta / window
            if abs(t) >= 0.5:
                return scene
            s = scene.copy()
            cam = s.camera
            depth = 0.05
            width = 36 * depth / cam.lens
            m = move(*cam.unproject(0.5 + direction * 2.32 * t, 0.5, depth))
            m[:3, :3] = cam.axes
            # Thin geometry in the camera's near field. Vertical edges stay
            # registered under arbitrary roll, aspect and focal-length changes.
            m = m @ scale(width, width / cam.aspect, depth)
            s.add(_PANEL, m @ scale(1.06, 1.12, 0.01), group)
            for side in (-1, 1):
                for x, w in [(0.475, 0.009), (0.449, 0.002)]:
                    s.add(_PANEL, m @ move(side * x, 0, 0.009) @ scale(w, 1.1, 0.003), trim)
            return s

        return apply

    return Transition("occlusion", window / 2, window / 2, bind)


@preset(
    "transition/whip-pan",
    "甩镜衔接",
    avoid="快速扫过时仍有需要读清的内容。",
    check="左右半程的扫动方向相同，峰值在切点，随后平稳接住下一主体。",
)
def whip_pan(window=1.6, travel=0.85):
    """机位绕光心加速扫过画外，换景后同向减速落到目标。"""
    number(window, "window", positive=True)
    number(travel, "travel")
    if not 0 < abs(travel) <= 2:
        raise ValueError("Use a nonzero travel within two frame widths")

    def bind(outgoing, incoming, cut, previous_length):
        def apply(scene, delta, incoming):
            t = 1 - 2 * abs(delta) / window
            if t <= 0:
                return scene
            cam = scene.camera
            amount = travel * (-1 if incoming else 1) * t * t * (1.5 - 0.5 * t)
            angle = atan(amount * 36 / cam.lens)
            axes = cam.axes @ rotate(y=-np.degrees(angle))[:3, :3]
            return scene.copy(camera=cam.with_pose(axes=axes))

        return apply

    return Transition("whip-pan", window / 2, window / 2, bind)
