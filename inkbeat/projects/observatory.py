"""An original kinetic astrolabe above a valley. Real depth for lens comparisons."""

from functools import lru_cache
from math import cos, sin, tau

import numpy as np

from ..animation import move, rotate, scale
from ..cinematography.camera import Target
from ..core import Scene
from ..mesh import Mesh, box, ring, sphere


def fan(radii):
    vs = [[0, 0, 0]]
    n = len(radii)
    for i, r in enumerate(radii):
        a = i * tau / n
        vs.append([r * cos(a), 0, r * sin(a)])
    return Mesh(vs, [[0, i + 1, 1 + (i + 1) % n] for i in range(n)])


def ridge(seed, base):
    rng = np.random.default_rng(seed)
    verts = []
    faces = []
    for i, x in enumerate(np.linspace(-42, 42, 421)):
        z = (
            base
            + 0.66 * sin(0.77 * x + seed)
            + 0.38 * cos(1.8 * x + seed)
            + rng.uniform(-0.13, 0.13)
        )
        verts.extend([[x, 0, -14], [x, 0, z]])
        if i:
            a = 2 * i
            faces.extend([[a - 2, a, a + 1], [a - 2, a + 1, a - 1]])
    return Mesh(verts, faces)


@lru_cache(maxsize=1)
def geometry():
    b = box()
    orb = sphere(24)
    thin = ring(wire=0.009, n=120, sides=6)
    hoop = ring(wire=0.023, n=128, sides=8)
    star = fan([1, 0.22, 0.5, 0.22] * 4)
    dot = fan([1] * 112)
    back = []
    hero = []
    rng = np.random.default_rng(301)
    for i in range(250):
        x, y, z = rng.uniform([-24, 9, -1], [24, 28, 10])
        back.append(
            (
                star if i % 7 == 0 else dot,
                move(x, y, z) @ scale(rng.uniform(0.012, 0.049) * (2 if i % 7 == 0 else 1)),
                8,
            )
        )
    back.append((dot, move(4.24, 13, 2.56) @ scale(0.94), 2))
    for r in (1.04, 1.14):
        back.append((thin, move(4.24, 13, 2.56) @ rotate(x=90) @ scale(r), 7))
    for i, (y, z, g) in enumerate([(14, -2.3, 5), (9, -2.52, 4), (5, -2.75, 6)]):
        back.append((ridge(i + 11, z), move(0, y, 0), g))
    for i in range(4):
        # Receding pairs of gate posts mark the sides of the valley.
        y = 4 * i - 1.2
        for side in (-1, 1):
            x = side * (2.87 + 1.21 * i)
            base = move(x, y, 0)
            back.extend(
                [
                    (b, base @ scale(0.32, 0.55, 14), 9),
                    (b, base @ move(-side * 0.12, -0.29, 0) @ scale(0.021, 0.02, 14), 7),
                    (b, base @ move(-side * 0.075, -0.29, 0) @ scale(0.01, 0.02, 14), 4),
                    (
                        b,
                        base
                        @ move(-side * 0.48, 0, 1.88)
                        @ rotate(y=side * 46)
                        @ scale(2.0, 0.20, 0.12),
                        9,
                    ),
                    (b, base @ move(-side * 0.63, 0, 1.74) @ scale(0.012, 0.012, 0.57), 1),
                    (star, base @ move(-side * 0.63, 0, 1.43) @ scale(0.065, 0.1, 0.15), 1),
                ]
            )
    face = rotate(x=90)
    hero.extend(
        [
            (hoop, face, 1),
            (thin, face @ scale(0.915), 7),
            (thin, face @ scale(0.41), 3),
            (dot, scale(0.328), 9),
            (star, move(y=-0.055) @ scale(0.85), 1),
            (star, move(y=-0.08) @ scale(0.48), 7),
            (orb, move(y=-0.11) @ scale(0.115), 2),
            (orb, move(y=-0.223) @ scale(0.033), 8),
        ]
    )
    for j in range(48):
        m = rotate(y=j * 7.5) @ move(z=0.86)
        hero.append((b, m @ scale(0.012, 0.03, 0.094 if j % 3 == 0 else 0.035), 1))
    return back, hero, orb, hoop, thin


def observatory(camera, beat, transform, mesh=None):
    """The foreground subject is about two world units across, centered at the origin."""
    back, hero, orb, hoop, thin = geometry()
    s = Scene(camera, paper=[4, 5, 7], lines=[(1, 2), (3, 1), (7, 1)])
    s.subject = Target(tuple(transform[:3, 3]))
    for part, m, g in back:
        s.add(part, m, g)
    if mesh is not None:
        return s.add(mesh, transform)
    for part, m, g in hero:
        s.add(part, transform @ m, g)
    for i, sign in enumerate((1, -1)):
        path = transform @ rotate(y=sign * 32, x=sign * 28) @ scale(1.28 - 0.07 * i)
        s.add(thin, path, 3)
        angle = beat * tau / 8 + sign * 0.43 + i * 2.83
        s.add(orb, path @ move(cos(angle), sin(angle), 0) @ scale(0.062), 2 if i else 3)
    return s
