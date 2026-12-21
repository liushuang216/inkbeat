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
            "ffde83",
            "ffab61",
            "fa7656",
            "ca5363",
            "8a4066",
            "51365f",
            "302a53",
            "181d3a",
            "183652",
            "23607a",
            "31899b",
            "67c7bf",
            "c7eee1",
            "fff4cf",
            "ffa537",
            "eb492f",
            "b72f38",
            "732943",
            "311e39",
            "15172e",
            "30415a",
            "718397",
            "ca8747",
            "ffd887",
            "fffadf",
            "ffca82",
            "df7064",
            "a2445e",
            "543e73",
            "342e60",
            "243163",
            "243e79",
            "39568c",
            "547fac",
            "83abbf",
            "ffc1a3",
            "ffe5b1",
            "8f91bd",
            "237183",
            "164559",
            "ffd887",
            "eb492f",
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
            "fff3c2",
            "ffc181",
            "ff9463",
            "f5847d",
            "d9807d",
            "ba808a",
            "946485",
            "54436b",
            "254367",
            "427b8c",
            "61b2b4",
            "98d7c6",
            "e1fcdb",
            "fff5ea",
            "f39030",
            "c62f43",
            "982b45",
            "72294a",
            "312947",
            "1e243a",
            "415673",
            "8193af",
            "cc7562",
            "ffc782",
            "fffded",
            "ffd699",
            "e9a4a0",
            "c98681",
            "a991ac",
            "8783ac",
            "556396",
            "6b87ac",
            "8d9ec7",
            "adb5ce",
            "c2cfe1",
            "ffe4af",
            "fff5df",
            "e2a5a1",
            "5ba9ad",
            "22717d",
            "ffc782",
            "f39030",
        ),
    )
}
