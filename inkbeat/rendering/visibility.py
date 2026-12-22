"""Geometry checks independent of material color, lighting and video encoding."""

import numpy as np

from ..core import Scene
from ..renderers import SilhouetteRenderer
from ..visibility import record


def measure(project, groups, allowed):
    """Compare in-frame subject coverage alone and with other opaque geometry."""
    if any(type(g) is not int or not 1 <= g <= 255 for g in groups):
        raise ValueError("Visibility group IDs must be integers from 1 to 255")
    for first, last in allowed:
        if not 0 <= first <= last < project.frames:
            raise ValueError(f"Use inclusive frame ranges within 0..{project.frames - 1}")
    selected = np.zeros(256, dtype=bool)
    selected[list(groups)] = True
    renderer = SilhouetteRenderer(*project.size, ss=1)
    events = []
    worst = None
    for frame in range(project.frames):
        scene = project(project.clock.beat(frame))
        alone = Scene(scene.camera)
        for item in scene.instances:
            if selected[item.group]:
                alone.add(*item)
        if next(alone.instances, None) is None:
            record(events, frame, "group_missing")
            continue
        size = int(np.count_nonzero(renderer.visibility(alone)[1]))
        if not size:
            record(events, frame, "outside_or_too_small")
            continue
        visible = int(np.count_nonzero(selected[renderer.visibility(scene)[1]]))
        ratio = visible / size
        if worst is None or ratio < worst["fraction"]:
            worst = dict(frame=frame, fraction=ratio, visible=visible, projected=size)
        if not visible:
            record(
                events,
                frame,
                "fully_occluded",
                allowed=any(a <= frame <= b for a, b in allowed),
            )
    return dict(groups=sorted(set(groups)), frames=project.frames, worst=worst, events=events)
