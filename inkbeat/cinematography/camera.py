"""Random-access camera paths. All timing is in local beats, angles in degrees."""

from dataclasses import dataclass
from math import sin, tau
from typing import Callable

import numpy as np

from ..animation import ease
from ..library import number, preset
from .composition import Framing
from .projection import Camera


@dataclass(frozen=True)
class Target:
    """Center in world coordinates and a reference diameter in its image plane."""

    center: tuple[float, float, float] = (0, 0, 0)
    diameter: float = 2

    def __post_init__(self):
        if len(self.center) != 3 or not np.isfinite(self.center).all():
            raise ValueError("Use a finite 3D target")
        number(self.diameter, "diameter", positive=True)


@dataclass(frozen=True)
class Move:
    target: Target
    duration: float
    framing: Framing
    pose: Callable

    def __post_init__(self):
        if not isinstance(self.target, Target):
            object.__setattr__(self, "target", Target(tuple(self.target)))
        number(self.duration, "duration", positive=True)
        if not isinstance(self.framing, Framing):
            raise ValueError("Expected a Framing")
        # Fail on invalid lens / fill endpoints before starting a render.
        self(0)
        self(self.duration)

    def __call__(self, beat, *, aspect=16 / 9, target=None):
        """Sample a pose. Override the center to track an animated subject."""
        number(aspect, "aspect", positive=True)
        t = min(1, max(0, number(beat, "beat") / self.duration))
        opts = self.pose(ease(t), t)
        focus = self.target.center if target is None else target
        fill = number(opts.pop("fill", self.framing.fill), "fill", positive=True)
        span = self.target.diameter * max(1, aspect) / fill
        anchor = opts.pop("anchor", self.framing.anchor)
        pan = opts.pop("pan", 0)
        cam = Camera(focus, span, anchor=anchor, aspect=aspect, **opts)
        if not pan:
            return cam
        # Rotate about the optical center. The eye must not arc around the subject.
        opts["az"] = opts.get("az", -90) + pan
        turned = Camera(focus, span, anchor=anchor, aspect=aspect, **opts)
        return Camera(cam.eye - turned.eye + focus, span, anchor=anchor, aspect=aspect, **opts)


_REFERENCE = Target()
_CENTER = Framing()


@preset(
    "camera/dolly-zoom",
    "希区柯克变焦",
    avoid="缺乏纵深的纯色背景，或最近机位穿入主体。",
    check="比较首中尾的焦平面宽度、锚点和远景变化。",
)
def dolly_zoom(
    target=_REFERENCE, *, duration=8, framing=_CENTER, lens=35, end_lens=85, az=-90, el=0
):
    """主体投影稳定，背景伸缩，表现惊觉或压迫。"""
    return Move(
        target,
        duration,
        framing,
        lambda u, t: dict(lens=lens + (end_lens - lens) * u, az=az, el=el),
    )


@preset(
    "camera/still", "固定机位", avoid="主体动作被前景遮挡。", check="固定目标下首尾机位一致。"
)
def still(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=50, az=-90, el=0):
    """给表演留下不受镜头运动干扰的时间。"""
    return Move(target, duration, framing, lambda u, t: dict(lens=lens, az=az, el=el))


@preset(
    "camera/orbit", "环绕", avoid="狭窄空间内有近景挡住轨迹。", check="观察弧线中点和背面剪影。"
)
def orbit(
    target=_REFERENCE, *, duration=8, framing=_CENTER, lens=50, az=-135, el=12, degrees=90
):
    """围绕主体单向旋转，交代不同侧面的关系。"""
    return Move(
        target, duration, framing, lambda u, t: dict(lens=lens, az=az + degrees * u, el=el)
    )


def _approach(target, duration, framing, lens, az, el, end, factor, arc=0):
    start = framing.fill
    if end is None:
        end = start * factor
    number(end, "end_fill", positive=True)
    # Interpolate physical distance, which is inversely proportional to fill.
    return Move(
        target,
        duration,
        framing,
        lambda u, t: dict(
            lens=lens, az=az + arc * u, el=el, fill=1 / ((1 - u) / start + u / end)
        ),
    )


@preset(
    "camera/dolly-in",
    "推镜",
    avoid="没有为近景准备细节。",
    check="确认推进时前景和远景有视差。",
)
def dolly_in(
    target=_REFERENCE, *, duration=8, framing=_CENTER, lens=50, az=-90, el=0, end_fill=None
):
    """沿视轴接近，把注意力收在主体上。"""
    return _approach(target, duration, framing, lens, az, el, end_fill, 1.5)


@preset("camera/dolly-out", "拉镜", avoid="拉远后布景露出边界。", check="最后仍读得清主体。")
def dolly_out(
    target=_REFERENCE, *, duration=8, framing=_CENTER, lens=50, az=-90, el=0, end_fill=None
):
    """从主体退开，揭示环境尺度。"""
    return _approach(target, duration, framing, lens, az, el, end_fill, 0.5)


@preset(
    "camera/arc-in",
    "弧线推进",
    avoid="旋转和推进同时过猛。",
    check="看主体侧面展开是否与推进同向。",
)
def arc_in(
    target=_REFERENCE,
    *,
    duration=8,
    framing=_CENTER,
    lens=45,
    az=-146,
    el=9,
    degrees=56,
    end_fill=None,
):
    """绕到产品正面，同时缩短拍摄距离。"""
    return _approach(target, duration, framing, lens, az, el, end_fill, 1.4, degrees)


@preset(
    "camera/crane-up", "摇臂升镜", avoid="上方无空间或下方穿地。", check="高机位仍能分辨主体。"
)
def crane_up(
    target=_REFERENCE, *, duration=8, framing=_CENTER, lens=45, az=-90, el=-12, end_el=38
):
    """沿垂直弧线升高，持续瞄准主体。"""
    return Move(
        target,
        duration,
        framing,
        lambda u, t: dict(lens=lens, az=az, el=el + (end_el - el) * u),
    )


@preset(
    "camera/flyover", "越顶", avoid="需要地平线始终正立。", check="经过天顶时画面不能突然翻转。"
)
def flyover(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=32, az=-90, el=20):
    """连续越过主体上方，从另一侧看回。"""
    return crane_up(
        target, duration=duration, framing=framing, lens=lens, az=az, el=el, end_el=180 - el
    )


@preset(
    "camera/roll", "镜头翻滚", avoid="紧邻另一次强旋转。", check="旋转中心稳定，边缘没有露底。"
)
def roll(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=42, degrees=180):
    """绕光轴旋转，改变观众的方向感。"""
    return Move(target, duration, framing, lambda u, t: dict(lens=lens, roll=degrees * u))


@preset(
    "camera/dutch-angle",
    "荷兰角",
    avoid="需要水平参照的说明镜头。",
    check="画框倾斜后主体仍有重心。",
)
def dutch_angle(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=40, angle=-17):
    """保持倾斜构图，为静态场面制造不安。"""
    return Move(target, duration, framing, lambda u, t: dict(lens=lens, roll=angle))


def _translate(target, duration, framing, lens, x, y):
    a, b = framing.anchor
    return Move(
        target,
        duration,
        framing,
        lambda u, t: dict(lens=lens, anchor=(a + x * (0.5 - u), b + y * (0.5 - u))),
    )


@preset("camera/truck", "横移", avoid="主体与背景共面。", check="前景横穿比远景更快。")
def truck(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=45, travel=0.38):
    """保持朝向横向移动，用视差揭示空间。"""
    return _translate(target, duration, framing, lens, travel, 0)


@preset(
    "camera/pedestal",
    "垂直升降",
    avoid="顶部没有运动余量。",
    check="水平线方向不变，主体沿垂直方向移动。",
)
def pedestal(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=45, travel=0.32):
    """沿画面竖轴升高机位，保持视线水平。"""
    return _translate(target, duration, framing, lens, 0, -travel)


@preset(
    "camera/zoom",
    "定机变焦",
    avoid="需要真实的前后景视差。",
    check="居中时机位固定，背景和主体等比变化。",
)
def zoom(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=35, end_lens=54):
    """锁住机位，只改变视场角。"""
    number(lens, "lens", positive=True)

    def pose(u, t):
        ratio = 1 + u * (end_lens / lens - 1)
        return dict(
            lens=lens * ratio,
            fill=framing.fill * ratio,
            anchor=tuple(0.5 + (a - 0.5) * ratio for a in framing.anchor),
        )

    return Move(target, duration, framing, pose)


@preset(
    "camera/whip-pan",
    "甩镜",
    avoid="速度峰值正好压住关键表演。",
    check="过中点的方向能接住下一镜。",
)
def whip_pan(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=32, degrees=22):
    """机位固定，中间快速水平摇摄，留出两端停顿。"""
    return Move(
        target,
        duration,
        framing,
        lambda u, t: dict(lens=lens, pan=degrees * (ease((t - 0.32) / 0.36) - 0.5)),
    )


@preset(
    "camera/handheld",
    "手持跟拍",
    avoid="精确对位的转场或静物说明。",
    check="乱序取帧不改变振动轨迹。",
)
def handheld(target=_REFERENCE, *, duration=8, framing=_CENTER, lens=36, shake=1):
    """低幅度复合摆动，跟随每拍更新的目标。"""

    def pose(u, t):
        a, b = framing.anchor
        w = t * duration * tau
        return dict(
            lens=lens,
            roll=shake * 0.85 * sin(w * 0.61),
            anchor=(a + shake * 0.012 * sin(w * 0.77), b + shake * 0.017 * sin(w * 1.3)),
        )

    return Move(target, duration, framing, pose)
