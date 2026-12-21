"""Image-space operations, independent of the scene graph."""

import numpy as np

from ..library import number


def vignette(width, height, strength):
    if not 0 <= number(strength, "vignette") <= 1:
        raise ValueError("vignette must be between 0 and 1")
    y, x = np.ogrid[-1 : 1 : height * 1j, -1 : 1 : width * 1j]
    gain = (1 - strength * ((x * x + y * y) / 2) ** 1.5).astype(np.float32)

    def apply(frame):
        return np.rint(frame * (gain if frame.ndim == 2 else gain[..., None])).astype(np.uint8)

    return apply
