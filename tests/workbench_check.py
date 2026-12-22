"""Run in Blender with --python-exit-code 1. Test projection, colors and cleanup."""

import sys
from pathlib import Path


def check():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import bpy
    import numpy as np

    from inkbeat import Camera, move, scale
    from inkbeat.portable import Scene, sphere
    from inkbeat.renderers import WorkbenchRenderer

    def snapshot():
        names = ("scenes", "meshes", "objects", "images", "cameras", "worlds")
        return {key: set(getattr(bpy.data, key).keys()) for key in names}

    saved = snapshot()
    target = (1.7, -1.1, 0.2)
    cam = Camera(target=target, az=-32, el=19, roll=13, anchor=(0.32, 0.67), span=6)
    scene = Scene(cam).add(sphere(), move(*target) @ scale(0.24), group=2)
    for light in ("FLAT", "STUDIO", "MATCAP"):
        rgb = WorkbenchRenderer(
            320, 180, light=light, palette={0: (0, 0, 0), 2: (1, 0.12, 0.04)}
        ).render(scene)
        assert rgb.shape == (180, 320, 3) and rgb.dtype == np.uint8
        y, x = np.nonzero(rgb[:, :, 0] > 50)
        assert 350 < len(x) < 650, (light, len(x))
        u, v, _ = cam.project(target)
        np.testing.assert_allclose(
            [x.mean() + 0.5, y.mean() + 0.5], [320 * u, 180 * v], atol=1.25
        )
        assert snapshot() == saved, "unexpected leftover Blender data"
        print(light, "projection and cleanup OK")


if __name__ == "__main__":
    check()
