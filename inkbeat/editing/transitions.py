"""Shot transitions with foreground geometry or camera rotation."""

from dataclasses import dataclass
from math import atan
from typing import Callable

import numpy as np

from ..animation import move, rotate, scale
from ..library import number, preset


@dataclass(frozen=True)
class Transition:
    """Bind once at the cut. A bound edit takes a scene and a signed beat offset."""

    name: str
    before: float
    after: float
    bind: Callable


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
            s.add_box(m @ scale(1.06, 1.12, 0.01), group)
            for side in (-1, 1):
                for x, w in [(0.475, 0.009), (0.449, 0.002)]:
                    s.add_box(m @ move(side * x, 0, 0.009) @ scale(w, 1.1, 0.003), trim)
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
