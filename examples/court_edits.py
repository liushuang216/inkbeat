"""Two-shot Sun Court studies. The same clock hand and tip continue into the wind rotor."""

from math import cos, pi, sin, tau

from inkbeat import Camera, Director, Shot, Target
from inkbeat.animation import ease
from inkbeat.library import resolve
from inkbeat.portable import Scene

from .court_props import cylinder, empty, helmet
from .sun_court import block

EAR = (0, -0.176, 1.238)
HUB = (0, 0, 1.8)
RADIUS = 1.22
CUT = 4
FPB = 12


def angle(t):
    # One revolution per four beats at the handoff. Then the rotor picks up speed.
    return 0.62 + tau * (t + 0.62 * max(0, t - 1) ** 2)


def pose(stage, t, aspect, stride):
    """Local t is measured in four-beat takes. Markers are in world coordinates."""
    u = ease(t)
    if stage == "headset":
        # The dolly finishes on the axis of the right earpiece.
        zoom = ease(t**1.6)
        cam = Camera(
            (0, -0.176 * u, 1.228 + 0.01 * u),
            span=0.88 - 0.774 * zoom,
            az=-62 - 28 * u,
            el=5 * (1 - u),
            lens=56,
            aspect=aspect,
        )
        return Scene(cam, subject=Target(EAR, 0.112))
    if stage in ("clock", "turbine"):
        v = t + (stage == "turbine")
        pull = ease(v)
        swing = ease(v - 1)
        span = 2.37 + 3.89 * pull + 1.32 * swing
        cam = Camera(HUB, span=span, lens=35, az=-90 + 21 * swing, el=-5 * swing, aspect=aspect)
        if stage == "clock":
            mark = Target(HUB, 2 * RADIUS)
        else:
            mark = tip(v)
        return Scene(cam, subject=mark)
    if stage not in ("crossing", "return"):
        raise ValueError(f"Unknown court stage {stage}")
    y = stride * (1.5 - 1.5 * (t + (stage == "return"))) - 0.078
    target = (0, y, 0.93)
    if stage == "crossing":
        cam = Camera(
            target, span=4.58, az=-157, el=4, lens=28, anchor=(0.42, 0.5), aspect=aspect
        )
    else:
        target = (0, y, 1.19)
        cam = Camera(
            target, span=3.46 - 0.55 * u, az=-110 + 20 * u, el=-3, lens=37, aspect=aspect
        )
    return Scene(cam, subject=Target(target, 1.84))


def tip(v):
    a = angle(v)
    return Target((0.89 * sin(a), -0.138, HUB[2] + 0.89 * cos(a)), 0.104)


def director(config, stride):
    left, right = config["stages"]
    transition = resolve("transition", config["transition"])

    def before(b):
        s = pose(left, b / CUT, 16 / 9, stride)
        if left == "clock":
            s.subject = tip(b / CUT)
        return s

    def after(b):
        return pose(right, (b - CUT) / CUT, 16 / 9, stride)

    return Director(Shot(left, 0, before), Shot(right, CUT, after, transition=transition))


def visibility(obj, frame, hidden):
    for key in ("hide_render", "hide_viewport"):
        setattr(obj, key, hidden)
        obj.keyframe_insert(data_path=key, frame=frame)


def show_after(objects, visible):
    for obj in objects:
        if obj.type != "MESH":
            continue
        for f, hidden in ((47, visible), (48, not visible)):
            visibility(obj, f, hidden)


def clockwork(center, scale, first, last):
    import bpy

    m = bpy.data.materials
    root = empty("Bearing", center)
    root.scale = (scale,) * 3
    disc = empty("Enamel dial", (0, 0, 0))
    disc.parent = root

    def plate(name, r, y, d, color):
        o = cylinder(name, (0, y, 0), r, d, m[color], min(0.015, d * 0.18), "Y")
        o.parent = disc

    plate("Porcelain surround", 1.42, 0.109, 0.18, "Ceramic")
    plate("Tangerine bezel", 1.22, 0, 0.105, "Signal orange")
    plate("Champagne lip", 1.044, -0.05, 0.026, "Brushed brass")
    plate("Clock face", 1.003, -0.063, 0.024, "Petrol")
    ticks = []
    for i in range(60):
        a = tau * i / 60
        major = i % 5 == 0
        tick = block(
            "Index",
            (0.914 * sin(a), -0.079, 0.914 * cos(a)),
            (0.028 if major else 0.009, 0.012, 0.103 if major else 0.043),
            m["Ceramic" if major else "Brushed brass"],
            0.003,
        )
        tick.rotation_euler.y = a
        tick.parent = disc
        ticks.append(tick)
    # Retract the dial behind a rotating hand. Two blades unfold from behind it.
    spokes = []
    for i in (0, -1, 1):
        spoke = empty("Vane", (0, -0.108 + 0.022 * abs(i), 0))
        spoke.parent = root
        face = block("Needle", (0, 0, 0.475), (0.078, 0.038, 0.90), m["Signal orange"], 0.014)
        face.parent = spoke
        pad = cylinder("Tip", (0, -0.03, 0.89), 0.052, 0.036, m["Brushed brass"], 0.008, "Y")
        pad.parent = spoke
        blade = block("Blade", (0, 0.021, 0.522), (0.206, 0.029, 0.83), m["Ceramic"], 0.012)
        blade.parent = spoke
        stripe = block(
            "Blade band", (0, 0.001, 0.802), (0.207, 0.017, 0.05), m["Signal orange"], 0.006
        )
        stripe.parent = blade
        stripe.location = (0, -0.015, 0.278)
        spokes.append((i, spoke, blade))
    for r, y, depth, mat in (
        (0.188, -0.14, 0.086, "Brushed brass"),
        (0.12, -0.188, 0.045, "Signal orange"),
        (0.052, -0.22, 0.025, "Petrol"),
    ):
        cap = cylinder("Cap", (0, y, 0), r, depth, m[mat], 0.008, "Y")
        cap.parent = root
    if scale > 0.1:
        mast = cylinder("Mast", (0, 0.254, 0.905), 0.077, 1.81, m["Petrol"])
        mast.parent = root
        mast.location.z = -0.895
        cylinder("Socket", (0, 0.254, 0.093), 0.32, 0.19, m["Brushed brass"])
        cylinder("Axle", (0, 0.125, 1.80), 0.083, 0.60, m["Brushed brass"], 0.01, "Y")
    for f in range(97):
        v = first + (last - first) * f / 96
        opening = ease((v - 1) / 0.48)
        if scale < 0.1 and f <= 48:
            for i, tick in enumerate(ticks):
                tick.scale = (0.001 + 0.999 * ease((f - 24 - i / 4) / 8),) * 3
                tick.keyframe_insert(data_path="scale", frame=f)
        disc.scale = (1 - 0.999 * opening,) * 3
        disc.keyframe_insert(data_path="scale", frame=f)
        for i, spoke, blade in spokes:
            if scale < 0.1:
                spoke.scale = (0.001 + 0.999 * ease((f - 27) / 15),) * 3
                spoke.keyframe_insert(data_path="scale", frame=f)
            spoke.rotation_euler.y = angle(v) + tau * i * ease((v - 1) / 0.39) / 3
            spoke.keyframe_insert(data_path="rotation_euler", frame=f)
            blade.scale.x = 0.002 + opening
            blade.location.x = -0.108 * opening
            blade.keyframe_insert(data_path="location", frame=f)
            blade.keyframe_insert(data_path="scale", frame=f)
    return root


def cover(edit, config, cameras):
    """Bind the near field in each camera's local space to prevent motion blur across a cut."""
    import bpy
    from mathutils import Matrix

    masks = []
    options = config["transition"]
    materials = {}
    for group, name, color in [
        (options["group"], "Stone", (0.67, 0.568, 0.46, 1)),
        (options["trim"], "Gold", (0.405, 0.205, 0.061, 1)),
    ]:
        mat = bpy.data.materials.new("Column | " + name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.new("ShaderNodeEmission")
        shader.inputs["Color"].default_value = color
        mat.node_tree.links.new(
            shader.outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"]
        )
        materials[group] = mat
    end = None
    for f in range(96):
        result = edit(f / FPB)
        for i, part in enumerate(result.instances):
            if i >= len(masks):
                pair = []
                for side, cam in enumerate(cameras):
                    o = block("Passing column", (0, 0, 0), (1, 1, 1), materials[part.group])
                    o.parent = cam
                    o.visible_shadow = False
                    o.visible_glossy = False
                    o.visible_diffuse = False
                    enter = f if not side else 48
                    for when, hidden in ((enter - 1, True), (enter, False)):
                        visibility(o, when, hidden)
                    pair.append(o)
                masks.append(pair)
            loc, _, scale = Matrix((result.camera.view @ part.transform).tolist()).decompose()
            for o in masks[i]:
                o.location = loc * 18
                o.scale = scale * 18
                for prop in ("location", "scale"):
                    o.keyframe_insert(data_path=prop, frame=f)
            end = f + 1
    if end is None:
        raise ValueError("Occlusion shorter than a frame")
    for pair in masks:
        for o, exit_frame in zip(pair, [48, end], strict=True):
            visibility(o, exit_frame, True)


def pair(scene, config):
    import bpy

    from inkbeat.blender import bake_camera

    from .court_props import resample

    left, right = config["stages"]
    rail = scene.objects["Tracking reference"]
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    scene.frame_set(0)
    stride = (rail.location.y + 0.078) / 1.5
    edit = director(config, stride)
    if left == "headset":
        holder = helmet(scene)
        holder.rotation_euler.z = -pi / 2
        cylinder("Display column", (0, 0, 0.536), 0.255, 1.076, bpy.data.materials["Petrol"])
        cylinder(
            "Display rim",
            (0, 0, 1.065),
            0.257,
            0.02,
            bpy.data.materials["Brushed brass"],
            0.004,
        )
        old = set(scene.objects)
        clockwork(EAR, 0.056 / RADIUS, -1, 1)
        ear_parts = set(scene.objects) - old
        show_after(
            [
                *holder.children,
                *ear_parts,
                scene.objects["Display column"],
                scene.objects["Display rim"],
            ],
            False,
        )
        old = set(scene.objects)
        clockwork(HUB, 1, -1, 1)
        show_after(set(scene.objects) - old, True)
    elif left in ("clock", "turbine"):
        old = set(scene.objects)
        clockwork(HUB, 1, 0 if left == "clock" else 1, 2 if left == "clock" else 3)
        if left == "turbine":
            show_after(set(scene.objects) - old, False)
            show_after(rig.children, True)
            resample([rig, rail], [max(0, i - 48) for i in range(97)])

        else:
            for o in rig.children:
                o.hide_render = True
                o.hide_set(True)
    cameras = []
    for i, stage in enumerate((left, right)):
        start = i * CUT

        def path(beat, *, target, aspect, index=i, offset=start):
            return edit.sample(index, offset + beat).camera

        path.duration = CUT
        cam = bake_camera(path, bpm=120, start=start * FPB, name="Court | " + stage)
        cameras.append(cam)
        if config["transition"]["use"] == "transition/whip-pan":
            for fc in cam.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
                fc.extrapolation = "LINEAR"
                for point in fc.keyframe_points:
                    point.interpolation = "LINEAR"
            scene.render.motion_blur_shutter = 0.62
        cam.data.clip_start = 0.01
        cam.data.dof.use_dof = False
        scene.timeline_markers.new(stage, frame=start * FPB).camera = cam
        if not i:
            scene.camera = cam
    if config["transition"]["use"] == "transition/occlusion":
        cover(edit, config, cameras)
    scene.frame_set(0)
