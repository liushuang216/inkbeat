"""Native Blender study. See docs/sun-court.md for the CC0 assets and commands."""

import json
import sys
from math import cos, pi, sin
from pathlib import Path


def shots(target):
    from inkbeat import camera, composition

    full = composition.center(fill=0.755)
    return {
        "01 Orbit": camera.orbit(
            target, duration=8, framing=full, lens=31, az=-76, degrees=162, el=7
        ),
        "02 Crane": camera.crane_up(
            target,
            duration=8,
            framing=composition.center(fill=0.57),
            lens=26,
            az=-50,
            el=-9,
            end_el=67,
        ),
        "03 Dolly zoom": camera.dolly_zoom(
            target, duration=8, framing=full, lens=17, end_lens=88, az=-90
        ),
    }


def surface(name, color, rough=0.45, metal=0, texture=0):
    import bpy

    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    link = m.node_tree.links.new
    p = n.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (*color, 1)
    if texture:
        noise = n.new("ShaderNodeTexNoise")
        noise.location = (-560, 100)
        noise.inputs["Scale"].default_value = texture
        noise.inputs["Detail"].default_value = 3
        xyz = n.new("ShaderNodeTexCoord")
        xyz.location = (-800, 100)
        link(xyz.outputs["Object"], noise.inputs["Vector"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.location = (-280, 220)
        for el, factor in zip(ramp.color_ramp.elements, [0.72, 1.14], strict=True):
            el.color = (*(c * factor for c in color), 1)
        link(noise.outputs["Fac"], ramp.inputs[0])
        link(ramp.outputs[0], p.inputs["Base Color"])
        bump = n.new("ShaderNodeBump")
        bump.location = (-250, -180)
        bump.inputs["Distance"].default_value = 0.022 if metal else 0.002
        bump.inputs["Strength"].default_value = 0.38
        link(noise.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs[0], p.inputs["Normal"])
    return m


def finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Soft arris", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod.harden_normals = True
    return obj


def block(name, loc, dimensions, mat, bevel=0):
    import bpy
    from mathutils import Matrix

    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((*dimensions, 1)))
    return finish(obj, name, mat, bevel)


def ring(name, loc, radius, width, depth, mat):
    import bpy

    v = []
    faces = []
    n = 128
    for i in range(n):
        a = 2 * pi * i / n
        for d, r in [(-1, radius), (1, radius), (1, radius - width), (-1, radius - width)]:
            v.append((cos(a) * r, d * depth / 2, sin(a) * r))
        for j in range(4):
            k = (j + 1) % 4
            a0 = 4 * i
            a1 = 4 * ((i + 1) % n)
            faces.append((a0 + j, a1 + j, a1 + k, a0 + k))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return finish(obj, name, mat, 0.035)


def court(s):
    import bpy
    from mathutils import Vector

    ivory = surface("Limestone", (0.74, 0.62, 0.48), texture=4)
    floor = surface("Honed travertine", (0.54, 0.45, 0.345), 0.31, texture=7)
    rust = surface("Vermilion", (0.67, 0.087, 0.022), 0.32, 0.16)
    blue = surface("Petrol", (0.018, 0.104, 0.122), 0.38, 0.12)
    jet = surface("Shadow gap", (0.045, 0.043, 0.039))
    brass = surface("Brushed brass", (0.64, 0.325, 0.085), 0.32, 0.76)
    pool = surface("Rippled pool", (0.028, 0.29, 0.39), 0.125, 0.48, 2.2)
    block("Water", (0, 0, -0.28), (80, 80, 0.1), pool)
    block("Causeway", (0, 0, -0.33), (3.36, 43, 0.42), jet)
    for i in range(-15, 16):
        for j in [-1, 1]:
            block("Paving", (j * 0.84, 1.4 * i, -0.076), (1.674, 1.394, 0.152), floor, 0.004)
    for j in [-1, 1]:
        block("Inlay", (j * 1.52, 0, 0.0008), (0.024, 43, 0.002), brass)
        block("Inlay", (j * 1.59, 0, 0.0007), (0.063, 43, 0.002), blue)
        block("Pool edge", (j * 5.6, 0, -0.17), (3, 46, 0.7), ivory, 0.025)
        for i in range(-6, 7):
            y = i * 3.55 + 0.68
            x = j * 4.92
            block("Colonnade", (x, y, 3.25), (0.95, 1.07, 6.25), ivory, 0.035)
            block("Plinth", (x, y, 0.32), (0.99, 1.11, 0.31), blue, 0.018)
            block("Fillet", (x, y, 0.51), (0.97, 1.09, 0.052), brass, 0.008)
        block("Lintel", (j * 4.92, 0, 6.48), (1.13, 46, 0.4), ivory, 0.03)
        for i in range(6):
            block(
                "Bleachers",
                (j * (8 + i * 0.69), 0, i * 0.28 - 0.52),
                (0.694, 46, 1.3),
                ivory,
                0.015,
            )
        block("Screen wall", (j * 13, 0, 2.05), (0.46, 46, 5.1), blue, 0.02)
        for i in range(-8, 9):
            block("Fins", (j * 12.58, i * 2.4, 2.5), (0.55, 0.34, 5.8), rust, 0.025)
    for sign in (-1, 1):
        ring("Sun gate", (0, sign * 8.2, 2.30), 3.47, 0.54, 0.94, rust)
        ring("Brass reveal", (0, sign * 8.82, 2.30), 3.10, 0.2, 0.33, brass)
        block("Gallery", (0, sign * 15, 2.55), (17, 1, 6.1), ivory, 0.08)
        block("Door", (0, sign * 14.45, 2.29), (2.65, 0.16, 4.58), blue, 0.025)
        block("Door seam", (0, sign * 14.35, 2.29), (0.045, 0.04, 4.58), brass)
    world = bpy.data.worlds.new("Daylight")
    s.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.48, 0.7, 1, 1)
    bg.inputs[1].default_value = 0.76
    bpy.ops.object.light_add(type="SUN", location=(-4, -5, 9))
    sun = bpy.context.object
    sun.rotation_euler = Vector((0.68, 0.53, -1)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 5.4
    sun.data.color = (1, 0.828, 0.64)
    sun.data.angle = 0.073


def walker(s, src):
    import bpy
    from mathutils import Vector

    bpy.ops.import_scene.gltf(filepath=str(src))
    rig = next(o for o in bpy.context.selected_objects if o.type == "ARMATURE")
    body = max(
        (o for o in bpy.context.selected_objects if o.type == "MESH"),
        key=lambda o: len(o.data.vertices),
    )
    for o in list(bpy.context.selected_objects):
        if o.type == "MESH" and o != body:
            bpy.data.objects.remove(o, do_unlink=True)
    rig.animation_data.use_nla = False
    act = rig.animation_data.action
    length = act.frame_range[1]
    # Keep the forward displacement only. Close the small lateral and vertical drift at each stride.
    s.frame_set(0)
    start = rig.pose.bones["pelvis"].head.copy()
    s.frame_set(int(length), subframe=length % 1)
    distance = start.y - rig.pose.bones["pelvis"].head.y
    pelvis = rig.data.bones["pelvis"]
    delta = pelvis.matrix_local.to_3x3().inverted() @ Vector((0, -distance, 0))
    for fc in act.layers[0].strips[0].channelbags[0].fcurves:
        points = fc.keyframe_points
        if len(points) < 2:
            continue
        move = fc.data_path == 'pose.bones["pelvis"].location'
        offset = delta[fc.array_index] if move else 0
        drift = points[-1].co.y - points[0].co.y - offset
        for p in points:
            t = p.co.x / length
            p.co = (32 * t, p.co.y - drift * t)
            p.interpolation = "LINEAR"
        fc.update()
        mod = fc.modifiers.new("CYCLES")
        mod.mode_before = mod.mode_after = "REPEAT_OFFSET" if move else "REPEAT"
    # Measure the support foot on the deformed mesh. Keep the tracking rail independent
    # of the few millimetres of height correction at each step.
    rig.location = (0, distance * 1.5, 0)
    lift = []
    for f in range(32):
        s.frame_set(f)
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        lift.append(-min((ev.matrix_world @ Vector(v)).z for v in ev.bound_box))
    for f in range(-1, 98):
        rig.location.z = (
            lift[(f - 1) % 32] + 4 * lift[f % 32] + lift[(f + 1) % 32]
        ) / 6 - 0.0008
        rig.keyframe_insert(data_path="location", index=2, frame=f)
    s.frame_set(0)
    suit = surface("Marigold | suit", (0.995, 0.156, 0.013), 0.37, 0.08)
    black = surface("Carbon | textile", (0.011, 0.021, 0.033), 0.52)
    white = surface("Ceramic", (0.86, 0.87, 0.81), 0.25, 0.13)
    glass = surface("Smoked visor", (0.008, 0.034, 0.06), 0.12, 0.75)
    body.data.materials.clear()
    body.data.materials.append(suit)
    # Evaluate the stripes per shading point in the undeformed T-pose.
    rest = body.data.attributes.new("Pattern", "FLOAT_VECTOR", "POINT")
    for vert in body.data.vertices:
        rest.data[vert.index].vector = vert.co
    for face in body.data.polygons:
        face.use_smooth = True
    nodes = suit.node_tree.nodes
    wire = suit.node_tree.links.new
    coords = nodes.new("ShaderNodeAttribute")
    coords.attribute_name = "Pattern"
    coords.location = (-1050, 0)
    split = nodes.new("ShaderNodeSeparateXYZ")
    split.location = (-850, 0)
    wire(coords.outputs["Vector"], split.inputs[0])
    x = nodes.new("ShaderNodeMath")
    x.operation = "ABSOLUTE"
    x.location = (-670, -160)
    wire(split.outputs[0], x.inputs[0])
    z = nodes.new("ShaderNodeMath")
    z.operation = "MULTIPLY"
    z.inputs[1].default_value = 0.5
    z.location = (-670, 170)
    wire(split.outputs[2], z.inputs[0])
    ink = (0.01, 0.019, 0.03, 1)
    fire = (0.95, 0.109, 0.007, 1)
    pearl = (0.846, 0.836, 0.756, 1)

    def bands(channel, pos, stops):
        node = nodes.new("ShaderNodeValToRGB")
        node.location = (-470, pos)
        wire(channel, node.inputs[0])
        ramp = node.color_ramp
        ramp.interpolation = "CONSTANT"
        ramp.elements.remove(ramp.elements[1])
        ramp.elements[0].color = stops[0][1]
        for place, color in stops[1:]:
            ramp.elements.new(place).color = color
        return node.outputs[0]

    torso = bands(
        z.outputs[0],
        200,
        [
            (0, ink),
            (0.019, fire),
            (0.046, ink),
            (0.084, pearl),
            (0.093, ink),
            (0.246, fire),
            (0.252, ink),
            (0.496, pearl),
            (0.508, ink),
            (0.52, fire),
            (0.685, pearl),
            (0.707, fire),
            (0.756, ink),
        ],
    )
    arms = bands(
        x.outputs[0],
        -255,
        [
            (0, fire),
            (0.305, pearl),
            (0.343, fire),
            (0.575, pearl),
            (0.62, ink),
            (0.644, fire),
            (0.655, ink),
        ],
    )
    mask = nodes.new("ShaderNodeMath")
    mask.operation = "GREATER_THAN"
    mask.inputs[1].default_value = 0.26
    mask.location = (-460, -34)
    wire(x.outputs[0], mask.inputs[0])
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (-155, 160)
    wire(mask.outputs[0], mix.inputs[0])
    wire(torso, mix.inputs[1])
    wire(arms, mix.inputs[2])
    wire(mix.outputs[0], nodes["Principled BSDF"].inputs["Base Color"])
    # Build the helmet in rest space so it follows the original head joint.
    rig.data.pose_position = "REST"
    s.frame_set(0)
    bpy.context.view_layer.update()

    def helmet(name, loc, scale, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=48, ring_count=24, location=rig.location + Vector(loc)
        )
        o = finish(bpy.context.object, name, mat)
        o.scale = scale
        for face in o.data.polygons:
            face.use_smooth = True
        bpy.context.view_layer.update()
        matrix = o.matrix_world.copy()
        o.parent = rig
        o.parent_type = "BONE"
        o.parent_bone = "Head"
        bpy.context.view_layer.update()
        o.matrix_world = matrix

    helmet("Shell", (0, 0.002, 1.677), (0.15, 0.164, 0.169), white)
    helmet("Seal", (0, -0.052, 1.68), (0.151, 0.157, 0.118), black)
    helmet("Visor", (0, -0.06, 1.681), (0.15, 0.157, 0.108), glass)
    enamel = surface("Signal orange", (0.92, 0.112, 0.009), 0.24, 0.18)
    for j in (-1, 1):
        helmet("Headset", (j * 0.15, 0, 1.675), (0.02, 0.056, 0.056), enamel)
        helmet("Inset", (j * 0.167, 0, 1.675), (0.007, 0.033, 0.033), black)
    rig.data.pose_position = "POSE"
    s.frame_set(0)
    anchor = block("Tracking reference", (0, 0, 0.93), (0.015,) * 3, black)
    anchor.hide_render = True
    anchor.display_type = "WIRE"
    # A smooth rail follows the root's forward motion without inheriting the head bob.
    for i in range(97):
        anchor.location.y = distance * (1.5 - i / 32) - 0.078
        anchor.keyframe_insert(data_path="location", frame=i)
    s.frame_set(0)
    return anchor


def build_stage(src):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    r = s.render
    r.fps = 24
    r.engine = "CYCLES"
    r.resolution_x = 1280
    r.resolution_y = 720
    r.resolution_percentage = 100
    r.use_persistent_data = True
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 97
    s.frame_start = 0
    s.frame_end = 95
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.33
    s.cycles.samples = 8
    s.cycles.use_animated_seed = False
    s.cycles.max_bounces = 2
    s.cycles.diffuse_bounces = 1
    s.cycles.glossy_bounces = 1
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_quality = "FAST"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    anchor = walker(s, src)
    court(s)
    return s, anchor


def build(src):
    from inkbeat import Target
    from inkbeat.blender import bake_camera

    s, anchor = build_stage(src)
    cameras = []
    for name, path in shots(Target((0, 0, 0.93), diameter=1.84)).items():
        cam = bake_camera(path, follow=anchor, bpm=120, start=0, name=name)
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = anchor
        cam.data.dof.aperture_fstop = 4.0
        cameras.append(cam)
    s.camera = cameras[0]
    s.frame_set(0)
    return s, cameras


def write_tracks(scene, cameras, out):
    """Read back the actual baked keys. The local player draws the camera relative to the rail."""
    current = scene.frame_current
    tracks = []
    try:
        for cam in cameras:
            track = []
            for frame in range(scene.frame_start, scene.frame_end + 1):
                scene.frame_set(frame)
                center = cam.data.dof.focus_object.matrix_world.translation
                relative = cam.matrix_world.translation - center
                track.append([round(float(v), 5) for v in (*relative, center.z, cam.data.lens)])
            tracks.append(track)
    finally:
        scene.frame_set(current)
    out.write_text(
        "// Camera relative to focus (x,y,z), focus height, lens in mm.\n"
        + "const tracks = "
        + json.dumps(tracks, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )


def main():
    import argparse

    import bpy

    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--percent", type=int, default=100)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.dest.resolve()
    out.mkdir(parents=True, exist_ok=True)
    dst = out / "Sun Court.blend"
    if dst.exists():
        parser.error("Choose a new output folder.")
    scene, cams = build(args.src.resolve())
    scene.cycles.samples = args.samples
    scene.render.resolution_percentage = args.percent
    scene.render.filepath = "//frames/"
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = cams[0]
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
    write_tracks(scene, cams, out / "sun-court-poses.js")
    bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True)
    if args.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        if not any(d.type == "METAL" for d in devices):
            parser.error("No Metal device. Omit --metal to render on CPU.")
        for device in devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"
    if args.test or args.render:
        for n, cam in enumerate(cams, 1):
            scene.camera = cam
            if args.test:
                for f in [0, 48, 95]:
                    scene.frame_set(f)
                    scene.render.filepath = str(out / f"test{n}_{f}.jpg")
                    bpy.ops.render.render(write_still=True)
            if args.render:
                scene.render.filepath = str(out / f"cam{n}" / "frame_")
                bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    main()
