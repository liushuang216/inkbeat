"""Reallocate time around an accent without changing the shot's duration."""

from ..library import number, preset


@preset(
    "rhythm/impact-hold",
    "冲击停顿",
    avoid="切点两侧都在快速移动。",
    check="停顿结束后不倒放，镜头总拍数保持不变。",
)
def impact_hold(*, duration, at=0.65, hold=0.12):
    """按镜头时长比例停住一小段，给动作落点留时间。"""
    number(duration, "duration", positive=True)
    if not 0 <= at < 1 or not 0 <= hold < 1 or at + hold > 1:
        raise ValueError("Use at and hold in [0,1) with at + hold <= 1")

    def retime(beat):
        return (beat - min(hold * duration, max(0, beat - at * duration))) / (1 - hold)

    return retime
