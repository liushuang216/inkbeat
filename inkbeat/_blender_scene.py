"""Execute a validated scene request in Blender and return a plain data report."""

import json
import os
import tempfile
from pathlib import Path

from ._blender_animation import describe, prepare, sources
from ._blender_timeline import (
    bind_range,
    bindings,
    check_owner,
    check_range,
    curve_signature,
    cuts,
    sample_cuts,
)


def _collections(scene):
    """Offer the scene root as a valid target, including GLB imports without subcollections."""
    groups = {c.name: c for c in scene.collection.children_recursive}
    root = scene.collection
    key = root.name
    while key in groups:
        key = "/" + key
    return {key: root, **groups}


def _render_objects(scene):
    """Names linked through at least one render-enabled view layer and collection."""
    names = set()

    def visit(layer):
        if layer.exclude or layer.collection.hide_render:
            return
        names.update(obj.name for obj in layer.collection.objects)
        for child in layer.children:
            visit(child)

    for layer in scene.view_layers:
        if layer.use:
            visit(layer.layer_collection)
    return names


def _enabled(obj, linked):
    return obj.name in linked and not obj.hide_render and obj.visible_camera


def _read_shot(camera):
    value = camera.get("inkbeat_shot") if camera else None
    if isinstance(value, str):
        try:
            shot = json.loads(value)
            return shot if isinstance(shot, dict) else None
        except ValueError:
            return None
    return None


def inventory(scene):
    import bpy

    groups = {
        c: key
        for key, c in _collections(scene).items()
        if any(o.type == "MESH" for o in c.all_objects)
    }
    linked = _render_objects(scene)
    animation = {ob: describe(ob) for ob in sources(scene.objects)}
    return {
        "animations": list(animation.values()),
        "blender": bpy.app.version_string,
        "scene": scene.name,
        "fps": scene.render.fps / scene.render.fps_base,
        "frames": [scene.frame_start, scene.frame_end],
        "camera": scene.camera.name if scene.camera else None,
        "active_shot": _read_shot(scene.camera),
        "objects": [
            dict(
                name=obj.name,
                type=obj.type,
                collections=[groups[c] for c in obj.users_collection if c in groups],
                render_enabled=_enabled(obj, linked),
                animated=any(
                    animation[o]["action"] or animation[o]["nla"] for o in sources([obj])
                ),
                animation_sources=[o.name for o in sources([obj])],
                **({"bones": list(obj.pose.bones.keys())} if obj.type == "ARMATURE" else {}),
            )
            for obj in scene.objects
        ],
        "collections": list(groups.values()),
        "camera_cuts": [m.frame for m in cuts(scene)],
        "bindings": bindings(scene),
        "shots": {
            obj.name: take
            for obj in scene.objects
            if obj.type == "CAMERA" and (take := _read_shot(obj))
        },
    }


def subject(scene, config):
    import bpy

    from inkbeat import Target
    from inkbeat.blender import mesh_bounds

    diameter = config["diameter"]
    if config["collection"] is not None:
        key = config["collection"]
        collection = _collections(scene).get(key)
        if collection is None:
            raise ValueError(f"No collection {key!r} in the active scene")
        meshes = [obj for obj in collection.all_objects if obj.type == "MESH"]
        linked = _render_objects(scene)
        # A GLB may contain a hidden helper collection outside the actor's bounds.
        meshes = [obj for obj in meshes if _enabled(obj, linked)] or meshes
    else:
        key = config["target"]
        obj = scene.objects.get(key)
        if obj is None:
            raise ValueError(f"Unknown target {key!r}. Run inspect first")
        bone = config["bone"]
        if bone or obj.type == "EMPTY":
            if bone and (obj.type != "ARMATURE" or obj.pose.bones.get(bone) is None):
                raise ValueError(f"Cannot find pose bone {bone!r} on {key!r}")
            if not diameter:
                raise ValueError("A bone or empty requires --diameter in scene units")

            def point():
                evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                matrix = evaluated.matrix_world
                if bone:
                    matrix = matrix @ evaluated.pose.bones[bone].matrix
                return Target(tuple(matrix.translation), diameter)

            # A rig's skin can be in front of the bone by design.
            return point, set()
        if obj.type != "MESH":
            raise ValueError("Use a mesh, --collection, an empty, or --target Rig --bone NAME")
        meshes = [obj]
    if not meshes:
        raise ValueError(f"No mesh objects in collection {key!r}")

    def sample():
        measured = mesh_bounds(meshes)
        return Target(measured.center, diameter or measured.diameter)

    return sample, {obj.name for obj in meshes}


def review(scene, camera, sample, subjects, allowed, visible_meshes, frames):
    """Trace the line to the reference point, independently of the framing solver."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector

    from inkbeat.visibility import record

    events = []
    linked = _render_objects(scene)
    for first, last in allowed:
        if first not in frames or last not in frames:
            raise ValueError("Occlusion allowance must be inside the Blender shot range")
    if not subjects and allowed:
        raise ValueError("Center obstruction checks require a mesh or collection")
    for frame in frames:
        scene.frame_set(frame)
        center = Vector(sample().center)
        u, v, depth = world_to_camera_view(scene, camera, center)
        if visible_meshes and not any(
            _enabled(scene.objects[key], linked) for key in visible_meshes
        ):
            record(events, frame, "subject_render_disabled")
        elif not camera.data.clip_start <= depth <= camera.data.clip_end:
            record(events, frame, "center_clipped")
        elif not (0 <= u <= 1 and 0 <= v <= 1):
            record(events, frame, "center_outside")
        elif subjects:
            eye = camera.matrix_world.translation
            ray = center - eye
            hit, _, _, _, obstacle, _ = scene.ray_cast(
                bpy.context.evaluated_depsgraph_get(),
                eye,
                ray.normalized(),
                distance=ray.length,
            )
            if hit and obstacle.name not in subjects:
                record(
                    events,
                    frame,
                    "center_blocked",
                    blocker=obstacle.name,
                    allowed=any(a <= frame <= b for a, b in allowed),
                )
    return dict(
        method="center_ray" if subjects else "center_projection",
        frames=len(frames),
        events=events,
    )


def save_copy(dst, *, compress=True):
    """Remap Blender-relative assets in the destination directory and never replace a file."""
    import bpy

    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() or dst.is_symlink():
        raise ValueError("Output already exists")
    handle, path = tempfile.mkstemp(dir=dst.parent, suffix=".blend")
    os.close(handle)
    try:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.context.preferences.filepaths.file_preview_type = "NONE"
        # Blender persists the last file-browser location, even with factory startup.
        for screen in bpy.data.screens:
            for area in screen.areas:
                for space in area.spaces:
                    if space.type == "FILE_BROWSER" and space.params:
                        space.params.directory = b"//"
        status = bpy.ops.wm.save_as_mainfile(
            filepath=path,
            relative_remap=True,
            check_existing=False,
            copy=True,
            compress=compress,
        )
        if "FINISHED" not in status or not os.path.getsize(path):
            raise RuntimeError("Blender could not save a copy")
        os.link(path, dst)
    finally:
        Path(path).unlink(missing_ok=True)


def _existing_shot(scene, request, fps):
    from .native import update_take

    camera = scene.objects.get(request["name"])
    saved = _read_shot(camera)
    if not saved or camera.type != "CAMERA" or "inkbeat" not in saved:
        raise ValueError("Use an Inkbeat camera name from inspect.shots")
    try:
        start = saved["start"]
        end = start + round(saved["beats"] * 60 * fps / saved["bpm"]) - 1
        if end != saved.get("end", end):
            raise ValueError("Shot frame rate changed. Use apply --range")
        if not isinstance(start, int) or not isinstance(end, int):
            raise ValueError("Invalid stored frame interval")
        check_owner(scene, camera, [start, end])
        config = update_take(saved, request)
        if round(config["beats"] * 60 * fps / config["bpm"]) != end - start + 1:
            raise ValueError(
                "Updated timing must fit the original frames. Use apply --range to reframe"
            )
        # Never loop or trim the subject a second time when rebaking its camera.
        return camera, dict(
            config,
            frames=[start, end],
            output=request["output"],
            name=camera.name,
        )
    except (KeyError, TypeError, ZeroDivisionError, IndexError) as exc:
        raise ValueError(
            "Incomplete shot metadata. Use apply --range to create a new shot"
        ) from exc


def _path(config, target, beats, render, warnings):
    from .cinematography.sequence import Sequence
    from .library import resolve

    framing = resolve("composition", config["composition"])
    if config["sequence"]:
        aspect = (
            render.resolution_x
            * render.pixel_aspect_x
            / (render.resolution_y * render.pixel_aspect_y)
        )
        return Sequence(
            config["sequence"], target=target, framing=framing, aspect=aspect, bpm=config["bpm"]
        )
    shot = resolve("camera", config["camera"], target=target, duration=beats, framing=framing)
    preset = config["camera"]["use"]
    if "end_fill" in config["camera"]:
        direction = -1 if preset == "camera/dolly-out" else 1
        delta = config["camera"]["end_fill"] - shot.framing.fill
        if direction * delta <= 0:
            warnings.append(
                f"{preset}: explicit --end-fill cancels or reverses the default move"
            )
    return shot


def apply_camera(scene, config):
    from inkbeat import __version__
    from inkbeat.blender import bake_camera

    original = scene.frame_current, scene.frame_subframe
    fps = scene.render.fps / scene.render.fps_base
    existing = None
    if config["operation"] == "update":
        existing, config = _existing_shot(scene, config, fps)
    elif config["name"] and config["name"] in scene.objects:
        raise ValueError("Camera name already in use. Choose another name or use update --shot")

    unbound = []
    frames = config["frames"]
    count = round(config["beats"] * 60 * fps / config["bpm"])
    if frames:
        before = sample_cuts(scene, frames)
        start, last = frames
        if config["sequence"] and count != last - start + 1:
            raise ValueError(f"Sequence spans {count} frames, requested {last - start + 1}")
        count = last - start + 1
    else:
        start = config["start"] if config["start"] is not None else scene.frame_start
        markers = cuts(scene)
        if markers and not config["single_take"]:
            raise ValueError(
                "Camera cuts detected. Use --range FIRST:LAST or --single-take to detach cuts in the copy"
            )
        for marker in markers:
            unbound.append(marker.frame)
            marker.camera = None
    if count < 1 or start < 0 or start + count > 1048574:
        raise ValueError("Choose a nonempty shot within Blender's frame range")
    scene.frame_set(start)
    sample, subjects = subject(scene, config)
    for name in config["subject_meshes"]:
        obj = scene.objects.get(name)
        if obj is None or obj.type != "MESH":
            raise ValueError(f"Unknown subject mesh {name!r}")
        subjects.add(name)
    objects = [scene.objects[name] for name in sorted(subjects)]
    if config["target"]:
        objects.append(scene.objects[config["target"]])
    motion = dict(config, animation="keep", root_bone=None) if existing else config
    start, count, animation, warnings = prepare(scene, objects, motion, start, count)
    scene.frame_set(start)
    last = start + count - 1
    target = sample()
    beats = config["beats"]
    if not existing and (config["animation"] == "trim" or (frames and not config["sequence"])):
        beats = count * config["bpm"] / (60 * fps)
    shot = _path(config, target, beats, scene.render, warnings)
    boundaries = [
        start + round(b * 60 * fps / config["bpm"]) for b in getattr(shot, "starts", [0])
    ]
    if len(set(boundaries)) != len(boundaries) or boundaries[-1] > last:
        raise ValueError("Each move must span at least one frame")
    follow = sample if config["tracking"] == "follow" else None
    camera = bake_camera(
        shot,
        follow=follow,
        start=start,
        bpm=config["bpm"],
        name=config["name"] or "Inkbeat",
        existing=existing,
    )
    if config["name"] and camera.name != config["name"]:
        raise ValueError(f"Blender could not use the requested camera name {config['name']!r}")
    take = {
        k: config[k]
        for k in (
            "target",
            "collection",
            "bone",
            "subject_meshes",
            "camera",
            "sequence",
            "composition",
            "tracking",
            "animation",
            "root_bone",
            "bpm",
            "allowed",
        )
    }
    take.update(
        inkbeat=__version__,
        start=start,
        end=last,
        beats=beats,
        diameter=target.diameter,
        move_starts=boundaries,
    )
    camera["inkbeat_shot"] = json.dumps(take, ensure_ascii=False, allow_nan=False)
    edits = dict(added=[], rebound=[])
    if not frames:
        scene.camera = camera
        scene.frame_start = start
        scene.frame_end = last
        scene.use_preview_range = False
    elif not existing:
        edits = bind_range(scene, camera, frames, before)

    visible_meshes = set(config["subject_meshes"]) or subjects
    measured = review(
        scene,
        camera,
        sample,
        subjects,
        config["allowed"],
        visible_meshes,
        range(start, last + 1),
    )
    if frames:
        scene.frame_set(original[0], subframe=original[1])
    else:
        scene.frame_set(start)
    warnings += [
        e["issue"] + f" ({e['start']}–{e['end']})"
        for e in measured["events"]
        if not e["allowed"]
    ]
    if unbound:
        warnings.append("Existing camera markers were unbound in the copy")
    camera["inkbeat_curves"] = curve_signature(camera)
    save_copy(Path(config["output"]))
    return dict(
        output=config["output"],
        camera=camera.name,
        shot=take,
        animation=animation,
        tracking=config["tracking"],
        fps=fps,
        frames=[start, last],
        scene_frames=[scene.frame_start, scene.frame_end],
        bindings=bindings(scene),
        marker_edits=edits,
        reference_diameter=target.diameter,
        unbound_camera_frames=unbound,
        visibility=measured,
        warnings=warnings,
    )


def execute(config):
    """Load only the requested input. A model starts in an empty Blender scene."""
    import bpy

    src = config["scene"]
    if Path(src).suffix.lower() == ".glb":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        opened = bpy.ops.import_scene.gltf(filepath=src)
    else:
        opened = bpy.ops.wm.open_mainfile(filepath=src, load_ui=False, use_scripts=False)
    if "FINISHED" not in opened:
        raise ValueError(f"Could not load {src!r}")
    scene = bpy.context.scene
    if config["operation"] == "inspect":
        return inventory(scene)
    if config["operation"] == "preview":
        return preview(scene, config)
    return apply_camera(scene, config)


def preview(scene, config):
    """Use the scene's cameras and Blender's own renderer and movie encoder."""
    import bpy

    if config["frames"]:
        check_range(scene, config["frames"])
        scene.frame_start, scene.frame_end = config["frames"]
        scene.frame_set(scene.frame_start)
    if scene.camera is None:
        raise ValueError("This scene has no active camera. Run apply first")
    if not bpy.app.build_options.codec_ffmpeg:
        raise ValueError("Preview requires a Blender build with FFmpeg support")
    dst = Path(config["output"])
    r = scene.render
    engine = config["engine"]
    width = config["width"]
    aspect = r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y)
    height = 2 * round(width / aspect / 2)
    if not 32 <= height <= 8192:
        raise ValueError("Preview height must be in 32..8192. Change --width or scene aspect")
    r.engine = {"workbench": "BLENDER_WORKBENCH", "eevee": "BLENDER_EEVEE", "cycles": "CYCLES"}[
        engine
    ]
    if engine == "cycles":
        scene.cycles.samples = 6
        scene.cycles.device = "CPU"
    elif engine == "workbench":
        scene.display.render_aa = "FXAA"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    # The review movie always shows the camera, never a VSE edit or compositor file output.
    r.use_sequencer = False
    r.use_compositing = False
    r.use_border = False
    r.use_multiview = False
    r.use_file_extension = True
    scene.frame_step = 1
    scene.use_preview_range = False
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.audio_codec = "NONE"
    r.ffmpeg.constant_rate_factor = "HIGH"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".inkbeat-") as folder:
        r.filepath = str(Path(folder) / "preview")
        status = bpy.ops.render.render(animation=True)
        clips = list(Path(folder).glob("*.mp4"))
        if "FINISHED" not in status or len(clips) != 1 or not clips[0].stat().st_size:
            raise RuntimeError("Blender did not produce a single MP4")
        os.link(clips[0], dst)
    return dict(
        output=str(dst),
        engine=engine,
        size=[width, height],
        fps=r.fps / r.fps_base,
        frames=[scene.frame_start, scene.frame_end],
    )
