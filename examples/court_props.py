"""Native props made from the walker and the existing materials in Sun Court."""


def empty(name, location):
    import bpy

    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = location
    o.empty_display_size = 0.09
    return o


def cylinder(name, location, radius, depth, mat, edge=0.01, axis="Z"):
    from math import pi

    import bpy

    from examples.sun_court import finish

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=96, radius=radius, depth=depth, location=location
    )
    o = finish(bpy.context.object, name, mat, edge)
    if axis == "Y":
        o.rotation_euler.x = pi / 2
    return o


def helmet(scene):
    """Detach the real helmet in rest pose. Preserve the head joint in the source rig."""
    import bpy
    from mathutils import Vector

    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    rig.data.pose_position = "REST"
    scene.frame_set(0)
    bpy.context.view_layer.update()
    pivot = empty("Display mount", (0, 0, 1.24))
    for o in list(rig.children):
        if o.parent_type != "BONE":
            o.hide_render = True
            o.hide_set(True)
            continue
        m = o.matrix_world.copy()
        m.translation -= rig.location + Vector((0, 0, 1.677))
        o.parent = pivot
        o.parent_type = "OBJECT"
        o.matrix_basis = m
    rig.hide_set(True)
    return pivot


def display(scene, config):
    import bpy
    from mathutils import Matrix

    from inkbeat.library import resolve

    holder = helmet(scene)
    animate = resolve("motion", config["motion"], duration=8)
    mats = bpy.data.materials
    floating = config["motion"]["use"] == "motion/hover"
    top = 0.89 if floating else 1.075
    cylinder("Plinth", (0, 0, (top - 0.046) / 2), 0.26, top - 0.046, mats["Petrol"])
    cylinder("Gold rim", (0, 0, top - 0.043), 0.262, 0.012, mats["Brushed brass"], 0.002)
    cylinder("Turntable", (0, 0, top - 0.02), 0.271, 0.04, mats["Ceramic"], 0.005)
    for f in range(97):
        m = Matrix(animate(f / 12).tolist())
        holder.location = m.translation
        holder.location.z += 1.24
        holder.rotation_euler = m.to_euler("XYZ", holder.rotation_euler)
        for prop in ("location", "rotation_euler"):
            holder.keyframe_insert(data_path=prop, frame=f)
    return empty("Focus | plinth", (0, 0, 1.20))


def retime(scene, config, cam):
    """Resample the walk, the rig lift, focus and camera curves on one musical clock."""
    from inkbeat.library import resolve

    time = resolve("rhythm", config["rhythm"], duration=8)
    times = [12 * time(i / 12) for i in range(97)]
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    resample([rig, scene.objects["Tracking reference"], cam, cam.data], times)
    scene.frame_set(0)


def resample(objects, times):
    for obj in objects:
        action = obj.animation_data.action
        for fc in action.layers[0].strips[0].channelbags[0].fcurves:
            values = [fc.evaluate(t) for t in times]
            for mod in list(fc.modifiers):
                fc.modifiers.remove(mod)
            points = fc.keyframe_points
            points.clear()
            points.add(len(values))
            for i, v in enumerate(values):
                points[i].co = (i, v)
                points[i].interpolation = "LINEAR"
            fc.update()
