"""Palette values are display-referred sRGB bytes, shared with Blender."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    name: str
    palette: tuple[tuple[int, int, int], ...] = ()

    def colors(self, *, linear=False):
        def convert(x):
            c = x / 255
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        if linear:
            return {i: tuple(map(convert, rgb)) for i, rgb in enumerate(self.palette)}
        return dict(enumerate(self.palette))


def swatches(name, *colors):
    return Style(name, tuple(tuple(bytes.fromhex(s)) for s in colors))


STYLES = {
    s.name: s
    for s in (
        Style("silhouette"),
        swatches(
            "poster",
            "101834",
            "ffe9af",
            "ff7054",
            "61e4cb",
            "425faf",
            "253873",
            "1b2854",
            "ffb656",
            "fdf9e9",
            "121c39",
        ),
        swatches(
            "dawn",
            "ffe8c3",
            "24304c",
            "d93950",
            "1e807d",
            "dc7558",
            "f39d72",
            "ffc596",
            "a62a49",
            "fff7dd",
            "592f53",
        ),
    )
}
