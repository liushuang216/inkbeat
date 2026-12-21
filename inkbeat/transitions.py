"""Match a point and a projected size between two different camera setups."""

import numpy as np


def match_disc(previous, current, point, radius, depth=None):
    """Return the world center and radius of a camera-facing disc in current."""
    if (
        not np.isclose(current.aspect, previous.aspect)
        or not np.isfinite(radius)
        or radius <= 0
    ):
        raise ValueError("Match requires the same aspect and a positive finite radius")
    u, v, old_depth = previous.project(point)
    depth = current.distance if depth is None else depth
    width_fraction = radius * previous.lens / (36 * old_depth)
    return current.unproject(u, v, depth), width_fraction * 36 * depth / current.lens
