"""Reusable local transforms evaluated without playback state."""

from math import sin, tau

from ..library import number, preset
from .motion import move, rotate


@preset(
    "motion/turntable",
    "转台",
    avoid="同时同速同向绕拍会抵消相对旋转。",
    check="主体轴心与旋转中心重合。",
)
def turntable(*, duration, turns=1):
    """让主体绕自身竖轴旋转，循环展示不同侧面。"""
    number(duration, "duration", positive=True)
    return lambda b: rotate(z=360 * turns * b / duration)


@preset(
    "motion/hover", "悬浮", avoid="需要明确落脚点的表演。", check="周期交界位置和速度连续。"
)
def hover(*, duration, height=0.09, cycles=2):
    """上下小幅漂浮，叠加延迟的轻微倾斜。"""
    number(duration, "duration", positive=True)

    def transform(beat):
        phase = tau * cycles * beat / duration
        return move(z=height * sin(phase)) @ rotate(y=4 * sin(phase - 0.45))

    return transform
