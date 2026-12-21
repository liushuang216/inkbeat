"""Opaque swatches on the same Z buffer as the silhouette backend."""

import numpy as np

from .silhouette import SilhouetteRenderer, _native


class FlatRenderer(SilhouetteRenderer):
    """Render sRGB byte triples by group, with group 0 as the background."""

    pixel_format = "rgb24"

    def __init__(self, width=960, height=540, *, palette, ss=2, near=0.01):
        super().__init__(width, height, ss=ss, near=near)
        if 0 not in palette or 1 not in palette:
            raise ValueError("Palette requires groups 0 and 1")
        self.colors = np.empty((3, 256), np.uint8)
        for group, rgb in palette.items():
            if (
                type(group) is not int
                or not 0 <= group <= 255
                or len(rgb) != 3
                or not all(type(c) is int and 0 <= c <= 255 for c in rgb)
            ):
                raise ValueError("Expected byte group IDs and RGB triples")
        for i in range(256):
            self.colors[:, i] = palette.get(i, palette[1])

    def render(self, scene):
        depth, labels = self.visibility(scene)
        if self.ss == 1:
            return self.colors.T[labels]
        h, w = labels.shape
        channels = np.empty((3, self.height, self.width), np.uint8)
        rules = np.zeros((256, 256), np.uint8)
        scratch = np.empty_like(labels)
        for color, out in zip(self.colors, channels, strict=True):
            _native().ink(w, h, depth, labels, rules, color, 0, self.ss, scratch, out)
        return np.moveaxis(channels, 0, -1).copy()
