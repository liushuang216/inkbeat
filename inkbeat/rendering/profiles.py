"""Output controls are independent of camera paths and project timing."""

from dataclasses import dataclass

from ..renderers import FlatRenderer, SilhouetteRenderer, WorkbenchRenderer
from ..visual import STYLES, vignette


@dataclass(frozen=True)
class Quality:
    ss: int
    samples: int
    workbench_aa: str


QUALITY = {
    "draft": Quality(1, 1, "FXAA"),
    "preview": Quality(2, 1, "8"),
    "smooth": Quality(2, 3, "16"),
}


class Filtered:
    def __init__(self, base, apply):
        self.width, self.height, self.pixel_format = base.width, base.height, base.pixel_format
        self.base, self.apply = base, apply

    def render(self, scene):
        return self.apply(self.base.render(scene))


def renderer(
    width, height, *, backend="cpu", style="poster", preset="preview", light="flat", falloff=0
):
    if style not in STYLES or preset not in QUALITY:
        raise ValueError(f"Unknown style or quality preset: {style}, {preset}")
    look = STYLES[style]
    ss = QUALITY[preset].ss
    if backend == "workbench":
        if style == "silhouette":
            raise ValueError("Directed seams require --backend cpu")
        base = WorkbenchRenderer(
            width,
            height,
            light=light.upper(),
            palette=look.colors(linear=True),
            aa=QUALITY[preset].workbench_aa,
        )
    elif backend == "cpu":
        if light != "flat":
            raise ValueError("Studio and MatCap lighting require --backend workbench")
        if style == "silhouette":
            base = SilhouetteRenderer(width, height, ss=ss)
        else:
            base = FlatRenderer(width, height, ss=ss, palette=look.colors())
    else:
        raise ValueError(f"Unknown backend {backend}")
    return Filtered(base, vignette(width, height, falloff)) if falloff else base
