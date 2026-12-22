"""Camera marker ownership for edits to an existing Blender timeline."""


def cuts(scene):
    return sorted((m for m in scene.timeline_markers if m.camera), key=lambda m: m.frame)


def bindings(scene):
    return [dict(frame=m.frame, marker=m.name, camera=m.camera.name) for m in cuts(scene)]


def check_range(scene, frames):
    start, end = frames
    if not scene.frame_start <= start <= end <= scene.frame_end:
        raise ValueError(
            f"Requested frames {start}:{end} outside scene {scene.frame_start}:{scene.frame_end}"
        )


def sample_cuts(scene, frames):
    """Evaluate each constant-camera interval including the lead-in before the first cut."""
    check_range(scene, frames)
    start, end = frames
    points = {scene.frame_start, start}
    if end < scene.frame_end:
        points.add(end + 1)
    markers = cuts(scene)
    if len({m.frame for m in markers}) != len(markers):
        raise ValueError("Resolve duplicate camera cuts on the same frame before editing")
    points.update(m.frame for m in markers if scene.frame_start <= m.frame <= scene.frame_end)
    result = {}
    for frame in sorted(points):
        scene.frame_set(frame)
        result[frame] = scene.camera
    return result


def curve_signature(camera):
    """Detect hand edits to the keys we would replace, ignoring unrelated properties."""
    from hashlib import sha256

    from ._blender_animation import _curves

    fingerprint = sha256()
    for owner in (camera, camera.data):
        curves = _curves(owner.animation_data)
        for curve in sorted(curves, key=lambda c: (c.data_path, c.array_index)):
            if curve.data_path not in {"location", "rotation_quaternion", "lens"}:
                continue
            if curve.modifiers or curve.lock:
                raise ValueError("Modified or locked camera curves. Use apply --range")
            fingerprint.update(f"{curve.data_path}[{curve.array_index}]".encode())
            for key in curve.keyframe_points:
                fingerprint.update(
                    repr(
                        (key.co[:], key.interpolation, key.handle_left[:], key.handle_right[:])
                    ).encode()
                )
    return fingerprint.hexdigest()


def check_owner(scene, camera, frames):
    """Refuse to rebake a shared camera or a shot whose cut boundaries have changed."""
    import bpy

    start, end = frames
    for frame, active in sample_cuts(scene, frames).items():
        if (start <= frame <= end) != (active == camera):
            raise ValueError("Camera cuts no longer match this shot. Use apply --range instead")
    if (
        camera.data.type != "PERSP"
        or camera.data.sensor_fit != "HORIZONTAL"
        or camera.data.sensor_width != 36
        or camera.data.shift_x
        or camera.data.shift_y
        or camera.library
        or camera.data.library
        or len(camera.users_scene) != 1
        or camera.data.users != 1
        or camera.constraints
        or camera.parent
        or camera.rotation_mode != "QUATERNION"
    ):
        raise ValueError("Expected an independent, unrigged Inkbeat camera. Use apply --range")
    # Blender may put transform keys and lens keys in separate slots of one Action.
    actions = set()
    for owner in (camera, camera.data):
        ad = owner.animation_data
        if not ad or not ad.action or not ad.action_slot or ad.nla_tracks or ad.drivers:
            raise ValueError("Camera animation is shared or edited. Use apply --range")
        actions.add(ad.action)
    for users in bpy.data.user_map(subset=actions).values():
        if users - {camera, camera.data}:
            raise ValueError("Camera animation is shared. Use apply --range")
    if "inkbeat_curves" in camera and camera["inkbeat_curves"] != curve_signature(camera):
        raise ValueError(
            "Inkbeat camera keys were manually changed. Use apply --range to keep them"
        )


def bind_range(scene, camera, frames, original):
    """Reuse named camera markers and resume the correct prior schedule at end + 1."""
    start, end = frames
    markers = cuts(scene)
    by_frame = {m.frame: m for m in markers}
    additions = []
    rebound = []
    if scene.tool_settings.lock_markers:
        raise ValueError("Unlock timeline markers before applying a range")

    def add(frame, obj):
        if not obj:
            raise ValueError("No original camera to restore outside the requested range")
        marker = scene.timeline_markers.new(f"Inkbeat {frame} · {obj.name}", frame=frame)
        marker.camera = obj
        additions.append(frame)

    # Blender also uses the earliest bound marker for frames *before* it.
    if start > scene.frame_start and not any(f < start for f in by_frame):
        add(scene.frame_start, original[scene.frame_start])
    if start not in by_frame:
        add(start, camera)
    for marker in markers:
        if start <= marker.frame <= end:
            rebound.append(
                dict(frame=marker.frame, marker=marker.name, previous=marker.camera.name)
            )
            marker.camera = camera
    if end < scene.frame_end and end + 1 not in by_frame:
        add(end + 1, original[end + 1])
    for frame, active in sample_cuts(scene, frames).items():
        expected = camera if start <= frame <= end else original[frame]
        if not expected or active != expected:
            raise ValueError(f"Could not preserve camera schedule at frame {frame}")
    return dict(added=additions, rebound=rebound)
