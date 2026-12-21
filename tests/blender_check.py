"""Run with Blender --factory-startup. Check native camera motion against the SDK."""

import sys
from pathlib import Path


def check():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import bpy
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view

    from inkbeat import camera, composition
    from inkbeat.blender import bake_camera, bounds

    scene = bpy.context.scene
    saved = scene.camera
    cube = scene.objects["Cube"]
    cube.keyframe_insert(data_path="location", frame=1)
    cube.location.x = 4
    cube.keyframe_insert(data_path="location", frame=97)
    scene.frame_set(1)
    target = bounds(cube)
    assert target.diameter == 2
    path = camera.dolly_zoom(target, duration=8, framing=composition.thirds())
    obj = bake_camera(path, follow=cube)
    assert scene.camera == saved and scene.frame_current == 1
    for frame in (1, 25, 49, 73, 97):
        scene.frame_set(frame)
        expected = path((frame - 1) / 12, target=cube.matrix_world.translation)
        np.testing.assert_allclose(obj.matrix_world, np.linalg.inv(expected.view), atol=1e-5)
        np.testing.assert_allclose(obj.data.lens, expected.lens, atol=1e-5)
        center = world_to_camera_view(scene, obj, cube.matrix_world.translation)
        np.testing.assert_allclose([center.x, 1 - center.y], [1 / 3, 1 / 3], atol=1e-5)
    print("Blender target, existing camera, tracking and keyframes OK")


if __name__ == "__main__":
    check()
