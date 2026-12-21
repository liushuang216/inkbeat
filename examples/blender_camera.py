"""Blender -P examples/blender_camera.py -- Cube out/camera.blend"""

import sys
from pathlib import Path


def main(name, output):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import bpy

    from inkbeat import camera
    from inkbeat.blender import bake_camera, bounds

    dst = Path(output).resolve()
    if dst.suffix != ".blend" or dst.exists():
        raise ValueError("Choose a new .blend path")
    scene = bpy.context.scene
    scene.frame_set(scene.frame_start)
    subject = scene.objects[name]
    path = camera.dolly_zoom(target=bounds(subject), duration=8)
    scene.camera = bake_camera(path, follow=subject, bpm=120)
    scene.frame_end = (
        scene.frame_start + round(4 * scene.render.fps / scene.render.fps_base) - 1
    )
    dst.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), copy=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1 :])
