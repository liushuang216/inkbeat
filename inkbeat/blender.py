"""Apply Inkbeat moves to native Blender scenes without baking meshes or materials."""

from .cinematography.camera import Target
from .editing import Clock


def bounds(obj):
    """World-space bounds of a single evaluated mesh in the active Blender scene."""
    import bpy
    from mathutils import Vector

    if obj.type != "MESH":
        raise ValueError("Use a mesh object as the framing reference")
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    low, high = ([fn(axis) for axis in zip(*points, strict=True)] for fn in (min, max))
    return Target(
        tuple((a + b) / 2 for a, b in zip(low, high, strict=True)),
        max(b - a for a, b in zip(low, high, strict=True)),
    )


def bake_camera(path, *, follow=None, bpm=120, start=None, name="Inkbeat"):
    """Keyframe a new camera in the active scene. Leave activation and saving to the caller."""
    import bpy
    import numpy as np
    from mathutils import Matrix

    scene = bpy.context.scene
    r = scene.render
    aspect = r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y)
    start = scene.frame_start if start is None else start
    fps = r.fps / r.fps_base
    clock = Clock(bpm=bpm, fps=r.fps)
    count = round(path.duration * 60 * fps / clock.bpm)
    if count < 1:
        raise ValueError("Camera move must last at least one frame")
    original = scene.frame_current, scene.frame_subframe
    data = bpy.data.cameras.new(name)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.rotation_mode = "QUATERNION"
    previous = None
    try:
        # One extra key on the cut preserves the exact endpoint for the next move.
        for i in range(count + 1):
            if follow is not None:
                scene.frame_set(start + i)
                center = bounds(follow).center
            else:
                center = None
            beat = path.duration if i == count else i * bpm / (60 * fps)
            sample = path(beat, aspect=aspect, target=center)
            matrix = Matrix(np.linalg.inv(sample.view).tolist())
            rotation = matrix.to_quaternion()
            if previous is not None and previous.dot(rotation) < 0:
                rotation.negate()
            previous = rotation
            obj.location = matrix.translation
            obj.rotation_quaternion = rotation
            data.lens = sample.lens
            if abs(data.lens - sample.lens) > 1e-4:
                raise ValueError("Lens is outside Blender's supported range")
            for prop in ("location", "rotation_quaternion"):
                obj.keyframe_insert(data_path=prop, frame=start + i)
            data.keyframe_insert(data_path="lens", frame=start + i)
        return obj
    except BaseException:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.cameras.remove(data)
        raise
    finally:
        scene.frame_set(original[0], subframe=original[1])
