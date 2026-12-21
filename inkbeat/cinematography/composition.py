"""Screen-space rules. Fill measures a reference diameter on the shorter side."""

from dataclasses import dataclass

from ..library import number, preset


@dataclass(frozen=True)
class Framing:
    fill: float = 0.52
    anchor: tuple[float, float] = (0.5, 0.5)

    def __post_init__(self):
        number(self.fill, "fill", positive=True)
        if len(self.anchor) != 2 or not all(0 <= number(a, "anchor") <= 1 for a in self.anchor):
            raise ValueError("Use an anchor in the unit square")


@preset(
    "composition/center",
    "居中",
    avoid="主体和背景重心都偏向同一侧。",
    check="检查中心轴是否与布景对齐。",
)
def center(fill=0.52):
    """用对称空间强调单个主体。"""
    return Framing(fill)


@preset(
    "composition/thirds",
    "三分法",
    avoid="运动方向指向画外。",
    check="看移动方向的留白是否足够。",
)
def thirds(fill=0.48, x=1 / 3, y=1 / 3):
    """把视觉焦点放在三分线交点，可镜像至右下。"""
    return Framing(fill, (x, y))


@preset(
    "composition/negative-space",
    "留白",
    avoid="画面一侧已经有密集细节。",
    check="确认空侧能容纳下一镜的物体或文字。",
)
def negative_space(fill=0.38, x=0.73):
    """把主体移向一侧，留出标题或入画空间。"""
    return Framing(fill, (x, 0.5))


@preset(
    "composition/headroom", "头顶留空", avoid="以脚底为跟踪点。", check="旋转时头部不碰上沿。"
)
def headroom(fill=0.64, y=0.57):
    """主体重心下移，为向上动作留出空间。"""
    return Framing(fill, (0.5, y))


@preset("composition/wide", "远景", avoid="小屏上的关键动作。", check="缩小预览仍能找到主体。")
def wide(fill=0.24):
    """先交代主体和环境的关系。"""
    return Framing(fill)


@preset(
    "composition/full", "全景", avoid="动态范围超出参考直径。", check="上下沿留出运动余量。"
)
def full(fill=0.76):
    """看清完整轮廓和动作落点。"""
    return Framing(fill)


@preset(
    "composition/medium",
    "中景",
    avoid="需要看脚步或产品底部。",
    check="确认裁切没有落在关节上。",
)
def medium(fill=1.30, y=0.72):
    """以全身中心为基准，把注意力移向上半部。"""
    return Framing(fill, (0.5, y))


@preset(
    "composition/close-up", "特写", avoid="未经校准的近裁面。", check="检查边缘裁切与前后遮挡。"
)
def close_up(fill=1.5):
    """靠近选定细节，允许主体越过画框。"""
    return Framing(fill)


@preset(
    "composition/diagonal",
    "对角线起点",
    avoid="运动轨迹经过最近的画角。",
    check="下一动作朝对角留白展开。",
)
def diagonal(fill=0.31, x=0.23, y=0.73):
    """让主体从左下角引导视线走向右上。"""
    return Framing(fill, (x, y))


@preset(
    "composition/custom",
    "指定锚点",
    avoid="把世界坐标当作屏幕坐标。",
    check="核对横竖画幅和投影中心。",
)
def custom(fill=0.52, x=0.5, y=0.5):
    """把交接点精确放在归一化屏幕坐标。"""
    return Framing(fill, (x, y))
