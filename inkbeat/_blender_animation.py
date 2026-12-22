"""Inspect Blender's animation owners and retime only explicitly requested shots."""

from math import ceil, floor


def sources(objects):
    """Include the rig, parents and shape keys even when the mesh has no action."""
    pending = list(objects)
    visited = set()
    while pending:
        obj = pending.pop()
        if not obj or obj in visited:
            continue
        visited.add(obj)
        if obj.animation_data:
            yield obj
        if hasattr(obj, "parent"):
            pending.append(obj.parent)
            if obj.type == "MESH":
                pending.extend([obj.find_armature(), obj.data.shape_keys])


def _curves(ad):
    action = ad.action
    if not action or not ad.action_slot:
        return []
    return [
        curve
        for layer in action.layers
        for strip in layer.strips
        if (bag := strip.channelbag(ad.action_slot))
        for curve in bag.fcurves
        if not curve.mute and curve.keyframe_points
    ]


def _repeating(curve):
    return any(
        mod.type == "CYCLES"
        and not mod.mute
        and not mod.use_restricted_range
        and mod.mode_after != "NONE"
        and mod.cycles_after == 0
        for mod in curve.modifiers
    )


def describe(owner):
    ad = owner.animation_data
    tracks = list(ad.nla_tracks) if ad.use_nla else []
    solo = any(t.is_solo for t in tracks)
    nla = [
        dict(track=t.name, name=strip.name, frames=[strip.frame_start, strip.frame_end])
        for t in tracks
        if not t.mute and (not solo or t.is_solo)
        for strip in t.strips
        if not strip.mute
    ]
    curves = _curves(ad) if not solo else []
    action = None
    if curves:
        spans = [c.range() for c in curves]
        action = dict(
            name=ad.action.name,
            frames=[min(a for a, b in spans), max(b for a, b in spans)],
            repeating=all(_repeating(c) for c in curves),
        )
    return dict(owner=owner.name, kind=owner.bl_rna.identifier, action=action, nla=nla)


def _ground_motion(scene, owner, bone_name, curves, first, last):
    """Keep ground travel without accumulating the vertical bob of each stride."""
    from mathutils import Vector

    if getattr(owner, "type", None) != "ARMATURE" or bone_name not in owner.pose.bones:
        raise ValueError(f"Unknown motion bone {bone_name!r} on {owner.name!r}")
    bone = owner.pose.bones[bone_name]
    path = bone.path_from_id("location")
    xyz = {c.array_index: c for c in curves if c.data_path == path}
    if set(xyz) != {0, 1, 2}:
        raise ValueError("--root-bone needs three keyed location channels")
    scene.frame_set(floor(first), subframe=first - floor(first))
    basis = bone.bone.matrix_local
    if bone.parent:
        basis = bone.parent.matrix @ bone.parent.bone.matrix_local.inverted() @ basis
    basis = (owner.matrix_world @ basis).to_3x3()
    delta = basis @ Vector([xyz[i].evaluate(last) - xyz[i].evaluate(first) for i in range(3)])
    delta.z = 0
    local = basis.inverted() @ delta
    return {xyz[i]: local[i] for i in range(3)}


def _loop(scene, owner, info, root):
    """Copy a single active action before applying Blender's native Cycles modifiers."""
    ad = owner.animation_data
    action = ad.action
    if (
        not info["action"]
        or info["nla"]
        or len(action.layers) != 1
        or len(action.layers[0].strips) != 1
        or ad.use_tweak_mode
        or ad.action_blend_type != "REPLACE"
    ):
        raise ValueError("Loop needs one active Replace action without a mixed NLA stack")
    first, last = info["action"]["frames"]
    if last - first < 1:
        raise ValueError("Loop needs an action spanning at least one frame")
    slot = ad.action_slot.identifier
    ad.action = action.copy()
    ad.action_slot = next(s for s in ad.action.slots if s.identifier == slot)
    curves = _curves(ad)
    if any(c.modifiers or c.lock for c in curves):
        raise ValueError("Loop requires unlocked action curves without existing modifiers")
    offsets = _ground_motion(scene, owner, root, curves, first, last) if root else {}
    for curve in curves:
        # Each FCurve repeats its own range. Pad shortened channels to the same period.
        a, b = curve.range()
        if a > first:
            curve.keyframe_points.insert(first, curve.evaluate(first))
        if b < last:
            curve.keyframe_points.insert(last, curve.evaluate(last))
        if curve in offsets:
            # Close the residual bob and pose drift, keeping the requested planar motion.
            drift = curve.evaluate(last) - curve.evaluate(first) - offsets[curve]
            for key in curve.keyframe_points:
                key.co.y -= drift * (key.co.x - first) / (last - first)
                key.interpolation = "LINEAR"
        curve.update()
        mod = curve.modifiers.new("CYCLES")
        mod.mode_before = mod.mode_after = "REPEAT_OFFSET" if curve in offsets else "REPEAT"
    owner.update_tag()


def prepare(scene, objects, config, start, count):
    """Compare shot bounds to keyed ranges, not the default scene playback range."""
    mode = config["animation"]
    last = start + count - 1
    owners = sorted(sources(objects), key=lambda ob: (ob.bl_rna.identifier, ob.name))
    details = [describe(ob) for ob in owners]
    limited = []
    for owner, info in zip(owners, details, strict=True):
        parts = list(info["nla"])
        if action := info["action"]:
            if action["repeating"]:
                continue
            parts.append(action)
        if not parts:
            continue
        low = floor(min(p["frames"][0] for p in parts))
        high = ceil(max(p["frames"][1] for p in parts))
        if high > low:
            limited.append((owner, info, low, high))
    warnings = []
    if mode == "warn":
        for owner, _, lo, hi in limited:
            if start < lo or last > hi:
                warnings.append(
                    f"{owner.name}: animation spans frames {lo}–{hi}, requested {start}–{last}. Check for a held pose or use --animation trim or loop"
                )
    elif mode == "trim":
        if not limited:
            raise ValueError("No finite subject animation to trim to")
        start = max(start, max(row[2] for row in limited))
        last = min(last, min(row[3] for row in limited))
        if last < start:
            raise ValueError("Shot and subject animation have no overlapping frames")
    elif mode == "loop":
        if len(limited) != 1:
            raise ValueError(
                "Loop needs exactly one finite subject action. Select a single animated subject"
            )
        owner, info, _, _ = limited[0]
        _loop(scene, owner, info, config["root_bone"])
    return (
        start,
        last - start + 1,
        dict(policy=mode, sources=details, root_bone=config["root_bone"]),
        warnings,
    )
