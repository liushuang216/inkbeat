"""Frame backends. Native code is loaded only on the first silhouette render."""

from typing import Literal, Protocol

import numpy as np

from ..core import Scene
from .flat import FlatRenderer
from .silhouette import SilhouetteRenderer
from .workbench import WorkbenchRenderer


class FrameRenderer(Protocol):
    """One uint8 image per call. Height first, then width, then RGB if present."""

    width: int
    height: int
    pixel_format: Literal["gray", "rgb24"]

    def render(self, scene: Scene) -> np.ndarray: ...


__all__ = ["FrameRenderer", "FlatRenderer", "SilhouetteRenderer", "WorkbenchRenderer"]
