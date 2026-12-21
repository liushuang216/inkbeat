"""Sun Chaser. A miniature railway, biplane and coastline for the edit studies.

Coordinates are Z-up. The locomotive and airplane travel nose-first along +X.
All objects are meshes. Camera paths and the edit layer are independent.
"""

from collections import defaultdict
from functools import lru_cache
from math import cos, pi, sin, tau

import numpy as np

from ..animation import ease, move, rotate, scale
from ..cinematography.camera import Target
from ..cinematography.projection import Camera
from ..core import Scene
from ..mesh import Mesh, box, ring, sphere

CUBE = box()
BALL = sphere(16)
HOOP = ring(wire=0.012, n=96, sides=5)
X = rotate(y=90)
Y = rotate(x=90)


@lru_cache(None)
def cylinder(top=1, n=48):
    verts = []
    faces = []
    for i in range(n):
        a = tau * i / n
        x, y = cos(a), sin(a)
        verts.extend([(x, y, -0.5), (top * x, top * y, 0.5)])
        j = 2 * i
        k = 2 * ((i + 1) % n)
        faces.extend([(j, k, j + 1), (j + 1, k, k + 1)])
        if 0 < i < n - 1:
            faces.extend([(0, k, j), (1, j + 1, k + 1)])
    return Mesh(verts, faces)


class Model:
    """Batch static parts by swatch to keep scene submission inexpensive."""

    def __init__(self):
        self.parts = defaultdict(list)

    def add(self, mesh, m, g):
        self.parts[g].append((mesh.vertices @ m[:3, :3].T + m[:3, 3], mesh.faces))

    def rect(self, g, x, y, z, w, d, h):
        self.add(CUBE, move(x, y, z) @ scale(w, d, h), g)

    def tube(self, g, x, y, z, r, h, axis=None, top=1, n=48):
        m = move(x, y, z)
        if axis is not None:
            m = m @ axis
        self.add(cylinder(top, n), m @ scale(r, r, h), g)

    def oval(self, g, x, y, z, w, d, h):
        self.add(BALL, move(x, y, z) @ scale(w, d, h), g)

    def poly(self, g, y, points):
        self.parts[g].append(
            (
                np.array([(x, y, z) for x, z in points]),
                np.array([(0, j, j + 1) for j in range(1, len(points) - 1)]),
            )
        )

    def batch(self):
        out = []
        for g, parts in self.parts.items():
            verts = []
            faces = []
            i = 0
            for v, f in parts:
                verts.append(v)
                faces.append(f + i)
                i += len(v)
            out.append((Mesh(np.concatenate(verts), np.concatenate(faces)), g))
        return out


def draw(scene, model, m=None):
    for part, g in model:
        scene.add(part, m, g)


def line(model, g, a, b, r):
    v = np.subtract(b, a)
    if abs(v[1]) > 1e-9:
        raise ValueError("Planar rod needs a constant Y")
    model.add(
        CUBE,
        move(*np.mean([a, b], axis=0))
        @ rotate(y=-np.degrees(np.arctan2(v[2], v[0])))
        @ scale(np.linalg.norm(v), r, r),
        g,
    )


def pine(m, x, y, z, h, g):
    m.rect(g, x, y, z + h * 0.3, 0.04 * h, 0.03 * h, 0.6 * h)
    for j in range(3):
        w = h * (0.22 - 0.04 * j)
        base = z + h * (0.14 + j * 0.19)
        m.poly(g, y - 0.02 * j, [(x - w, base), (x, base + 0.48 * h), (x + w, base)])


def ridge(m, y, z, seed, g, relief=1):
    rng = np.random.default_rng(seed)

    def level(t):
        return z + relief * (
            0.58 * cos(t * 0.69 + seed) + 0.33 * cos(t * 1.7 + seed) + 0.7 * sin(0.31 * t)
        )

    right = level(-40)
    for i in range(-80, 80):
        a = i * 0.5
        b = a + 0.5
        left = right
        right = level(b) + rng.uniform(-0.19, 0.19) * relief
        m.poly(g, y, [(a, -20), (a, left), (b, right), (b, -20)])


def sky(m, y, levels):
    low = -40
    for z, g in levels:
        m.rect(g, 0, y, (z + low) * 0.5, 190, 0.01, z - low + 0.002)
        low = z


def clouds(m, seed, y, z, g, spread=6):
    rng = np.random.default_rng(seed)
    for _i in range(20):
        x = rng.uniform(-25, 25)
        height = z + rng.uniform(-spread / 2, spread / 2)
        w = rng.uniform(0.5, 3.4)
        m.oval(g, x, y, height, w, 0.025, 0.027 * w)
        for _j in range(4):
            m.oval(
                g,
                x + rng.uniform(-0.7, 0.7) * w,
                y,
                height + 0.02 * w,
                0.25 * w,
                0.022,
                w * rng.uniform(0.02, 0.095),
            )


@lru_cache(None)
def coast():
    m = Model()
    sky(m, 15, [(0.8, 10), (2.3, 11), (4.1, 12), (6.3, 13), (8.6, 14), (11, 15), (40, 16)])
    clouds(m, 2, 9, 3.55, 35, 4.2)
    clouds(m, 23, 11, 6.6, 13, 2.6)
    ridge(m, 7, -1.2, 4, 36, 0.56)
    ridge(m, 4, -1.36, 25, 37, 0.56)
    return m.batch()


@lru_cache(None)
def sea(night):
    m = Model()
    if not night:
        m.rect(14, 0, 2, -9.05, 110, 0.04, 16)
    rng = np.random.default_rng(45)
    for _j in range(370):
        x = rng.uniform(-20, 20)
        z = rng.uniform(-7.5, -1.06)
        color = rng.choice([19, 49, 30, 17] if night else [13, 15, 36, 37])
        m.rect(int(color), x, 1.89, z, rng.uniform(0.11, 1.46), 0.02, rng.uniform(0.008, 0.064))
    return m.batch()


def reflection(s, t, x, night):
    for j in range(34):
        width = 0.06 + (0.95 + j * 0.025) * (0.5 + 0.47 * sin(13 * j + t * 2))
        pos = x + sin(j * 27 + t * 1.4) * (0.25 + j * 0.016)
        s.add(
            CUBE,
            move(pos, 1.69, -1.07 - j * 0.083) @ scale(width, 0.012, 0.016 + j * 0.0013),
            (21, 22, 43)[j % 3] if night else (11, 10, 23)[j % 3],
        )


@lru_cache(None)
def sunset_land():
    m = Model()
    m.tube(34, 0, 0, 1.28, 1.21, 0.018, Y, n=128)
    for rad in [1.32, 1.37]:
        m.add(HOOP, move(0, 0.02, 1.28) @ Y @ scale(rad, rad, 0.7), 10)
    for j in range(24):
        a = 15 * j
        m.add(
            CUBE,
            move(0, 0.14, 1.28)
            @ rotate(y=a)
            @ move(z=1.52)
            @ scale(0.013, 0.01, 0.11 if j % 3 else 0.21),
            10,
        )
    for side in [-1, 1]:
        z = -1.69
        m.rect(16, side * 8.4, -0.46, -2.12, 9.16, 0.05, 0.87)
        m.poly(
            16,
            -0.46,
            [(side * 3.8, z), (side * 6, z + 1.45), (side * 13, z + 2), (side * 13, z)],
        )
        for j in range(22):
            x = side * (4.0 + j * 0.21)
            pine(
                m,
                x,
                -0.55,
                z + min(1.54, j * 0.125) - 0.07,
                0.31 + 0.36 * (1 + sin(j * 16)),
                16,
            )
        m.rect(29, side * 8.8, -5, -5.2, 10.16, 0.11, 4.76)
        for j in range(19):
            pine(m, side * (3.92 + j * 0.245), -5, -3.27, 1.1 + 0.91 * (1 + cos(5.4 * j)), 29)
    return m.batch()


@lru_cache(None)
def sail():
    m = Model()
    # Rigging and sails on a small fishing boat.
    m.poly(28, -0.37, [(-0.75, -0.13), (0.78, -0.13), (0.55, -0.35), (-0.5, -0.35)])
    m.rect(28, 0, -0.39, 0.61, 0.04, 0.05, 1.55)
    m.poly(23, -0.41, [(-0.075, 0.01), (-0.75, 0.04), (-0.075, 1.27)])
    m.poly(11, -0.42, [(0.055, 0.01), (0.55, 0.01), (0.055, 0.84)])
    m.poly(25, -0.4, [(0, 1.38), (0.36, 1.3), (0, 1.22)])
    return m.batch()


def sunset(t, aspect):
    k = ease(t / 6)
    cam = Camera(
        target=(-2.02 * (1 - k), 0, 0.11 + 1.17 * k),
        span=(9.3 - 2.75 * k) * max(1, aspect),
        lens=38 + 16 * k,
        aspect=aspect,
    )
    s = Scene(
        cam,
        subject=Target((0, 0, 1.28), 2.42),
        paper=(10, 11, 12, 13, 14, 15, 16, 24, 32, 33, 35),
    )
    draw(s, coast())
    draw(s, sea(False))
    reflection(s, t, 0, False)
    draw(s, sunset_land())
    draw(
        s,
        sail(),
        move(-2.2 + 0.29 * t, -0.6, -1.65 + 0.025 * sin(t * 4)) @ rotate(y=3 * sin(t * 2)),
    )
    for j in range(5):
        x = -4.45 + t * 1.62 - j * 0.34
        z = 1.93 + 0.28 * sin(t * 0.74) - abs(j - 1) * 0.095
        for side in [-1, 1]:
            wing = move(x, -1.2, z) @ rotate(y=side * (-23 + 30 * sin(t * 5 + j)))
            s.add(CUBE, wing @ move(x=side * 0.052) @ scale(0.122, 0.018, 0.03), 28)
            s.add(
                CUBE,
                wing
                @ move(x=side * 0.11)
                @ rotate(y=side * 32)
                @ move(x=side * 0.04)
                @ scale(0.093, 0.014, 0.017),
                28,
            )
    if t > 4.45:
        # A train lamp bezel enters from the sides and crops the landscape
        # to the sun. The inner aperture closes exactly at the edit.
        u = (t - 4.45) / 1.55
        radius = 1.21 + (1 - u) ** 2 * 8 * max(1, aspect)
        m = move(0, -0.5 * cam.distance, 1.28) @ scale(radius * 0.5)
        draw(s, bezel(), m)
        s.add(surround(11), m, 16)
    return s


@lru_cache(None)
def bezel():
    m = Model()
    for r, r2, g in [
        (1, 1.13, 24),
        (1.13, 1.2, 33),
        (1.2, 1.33, 32),
        (1.33, 1.5, 29),
        (1.5, 1.85, 30),
        (1.85, 2.04, 29),
        (2.04, 2.41, 26),
        (2.41, 2.56, 25),
        (2.56, 2.73, 28),
    ]:
        for i in range(128):
            m.poly(
                g,
                0,
                [
                    (q * cos(a * tau / 128), q * sin(a * tau / 128))
                    for q, a in [(r, i), (r2, i), (r2, i + 1), (r, i + 1)]
                ],
            )
    for j in range(20):
        m.tube(
            33, 2.35 * cos(j * pi / 10), -0.02, 2.35 * sin(j * pi / 10), 0.076, 0.012, Y, n=10
        )
    return m.batch()


def surround(outer):
    angles = np.arange(128) * tau / 128
    ring = np.stack([np.cos(angles), np.zeros(128), np.sin(angles)], axis=1)
    a = np.arange(128)
    b = (a + 1) % 128
    return Mesh(
        np.vstack([ring * 2.73, ring * outer]),
        np.vstack([np.stack([a, a + 128, b], axis=1), np.stack([b, a + 128, b + 128], axis=1)]),
    )


LAMP = (3.674, 0, 2.72)
# The leading wheel and the aircraft use the same rotor in shaft coordinates.
# Local +X points at the lens. The two reference frames differ by a similarity.
AXLE = (2.33, -1.35, 1.01)
GEAR = 0.41
CLOSE = 3.96
STRIPE = 1.43
START = 0.6
PIN = 0.52


@lru_cache(None)
def locomotive():
    m = Model()
    m.rect(29, -0.92, 0, 1.22, 8.46, 1.96, 0.66)
    m.rect(25, -0.9, 0, 1.74, 8.64, 2.18, 0.25)
    m.rect(32, -0.9, 0, 1.91, 8.62, 2.21, 0.09)
    m.tube(30, 0.12, 0, 2.72, 1.04, 5.47, X)
    for sign in [-1, 1]:
        m.tube(31, 0.12, sign * 0.74, 3.426, 0.063, 5.1, X)
        m.tube(18, 0.12, sign * 0.98, 2.47, 0.074, 5.1, X)
    m.tube(17, 2.88, 0, 2.72, 1.12, 0.59, X)
    for x in [-2.12, -0.4, 1.47, 2.64, 3.17]:
        m.tube(32, x, 0, 2.72, 1.085, 0.1, X)
        m.tube(33, x + 0.041, 0, 2.72, 1.09, 0.045, X)
    for g, r, x in [
        (28, 1.09, 3.22),
        (25, 1.01, 3.26),
        (26, 0.91, 3.3),
        (29, 0.84, 3.32),
        (30, 0.77, 3.34),
    ]:
        m.tube(g, x, 0, 2.72, r, 0.071, X)
    for j in range(20):
        a = j * pi / 10
        m.tube(33, 3.325, 0.965 * cos(a), 2.72 + 0.965 * sin(a), 0.032, 0.03, X, n=10)
    for g, r, x in [
        (29, 0.595, 3.42),
        (32, 0.525, 3.5),
        (33, 0.475, 3.56),
        (24, 0.44, 3.6),
        (34, 0.388, 3.645),
    ]:
        m.tube(g, x, 0, 2.72, r, 0.058, X, n=96)
    for side in (-1, 1):
        m.tube(33, 0.08, side * 1.075, 2.87, 0.046, 5.21, X)
        m.tube(28, 0.08, side * 1.072, 2.27, 0.091, 5.21, X)
        for x in (-1.8, 0.1, 1.88):
            m.rect(32, x, side * 1.05, 2.69, 0.07, 0.11, 0.39)
        m.tube(32, 3.29, side * 0.86, 1.81, 0.185, 0.22, X)
        m.tube(23, 3.43, side * 0.86, 1.81, 0.141, 0.072, X)
    # Cab, window openings and brass trim.
    m.rect(26, -3.52, 0, 2.99, 2.66, 2.25, 2.22)
    m.rect(25, -3.5, 0, 3.32, 2.64, 2.29, 1.57)
    for side in (-1, 1):
        for x in [-4.14, -3.04]:
            m.rect(33, x, side * 1.16, 3.41, 0.9, 0.07, 1.08)
            m.rect(17, x, side * 1.2, 3.41, 0.76, 0.055, 0.94)
            m.rect(19, x, side * 1.24, 3.39, 0.65, 0.04, 0.78)
            m.rect(33, x, side * 1.27, 3.39, 0.046, 0.04, 0.78)
        m.rect(32, -2.14, side * 0.59, 3.5, 0.08, 0.98, 1.02)
        m.rect(18, -2.07, side * 0.59, 3.48, 0.1, 0.84, 0.9)
        m.rect(33, -3.5, side * 1.16, 2.26, 2.55, 0.03, 0.05)
    m.rect(28, -3.52, 0, 4.21, 3.03, 2.64, 0.27)
    m.rect(24, -3.52, 0, 4.09, 3.0, 2.64, 0.053)
    m.tube(25, -0.96, 0, 3.69, 0.39, 0.75)
    m.oval(32, -0.96, 0, 4.06, 0.41, 0.41, 0.27)
    for x in [-0.14, 0.38]:
        m.tube(33, x, 0, 3.85, 0.142, 0.59)
    m.tube(29, 1.77, 0, 4.12, 0.33, 1.1, top=1.43)
    m.tube(25, 1.77, 0, 4.49, 0.46, 0.17)
    m.tube(32, 1.77, 0, 4.67, 0.53, 0.14)
    m.tube(28, 1.77, 0, 4.79, 0.575, 0.12)
    # Pilot and couplers.
    m.rect(28, 3.36, 0, 1.34, 0.48, 2.43, 0.41)
    m.rect(25, 3.98, 0, 0.29, 0.22, 2.53, 0.14)
    for j in range(-6, 7):
        line(m, 25, (3.38, j * 0.184, 1.32), (3.98, j * 0.184, 0.29), 0.091)
    m.rect(32, 3.66, 0, 1.33, 0.26, 0.6, 0.21)
    for car in (-8.6, -15.9, -23.2):
        m.rect(28, car, 0, 1.2, 7.26, 1.94, 0.49)
        m.rect(26, car, 0, 2.59, 6.96, 2.18, 2.37)
        m.rect(33, car, 0, 2.95, 6.96, 2.21, 1.25)
        m.rect(29, car, 0, 3.92, 7.2, 2.43, 0.32)
        for i in range(7):
            m.rect(18, car + i - 3, 0, 2.96, 0.78, 2.24, 0.94)
            m.rect(21, car + i - 3, 0, 3.08, 0.67, 2.26, 0.57)
        for x in [-2.46, -1.43, 1.43, 2.46]:
            m.tube(29, car + x, 0, 0.61, 0.54, 2.34, Y)
    return m.batch()


@lru_cache(None)
def wheel():
    m = Model()
    for g, y, r in [(29, 0, 0.94), (32, -0.09, 0.878), (25, -0.12, 0.829), (28, -0.14, 0.748)]:
        m.tube(g, 0, y, 0, r, 0.11, Y, n=72)
    for j in range(12):
        m.add(CUBE, rotate(y=30 * j) @ move(0, -0.213, 0.45) @ scale(0.077, 0.047, 0.65), 25)
    m.tube(26, 0, -0.237, 0, 0.261, 0.1, Y)
    m.tube(33, 0, -0.296, 0, 0.158, 0.042, Y)
    for j in range(12):
        m.tube(
            33, 0.855 * cos(j * pi / 6), -0.191, 0.855 * sin(j * pi / 6), 0.014, 0.016, Y, n=6
        )
    return m.batch()


@lru_cache(None)
def trackside():
    m = Model()
    for side in [-1, 1]:
        m.rect(29, 0, side, 0.033, 158, 0.32, 0.17)
        m.rect(31, 0, side, 0.098, 158, 0.23, 0.068)
    for x in range(-100, 60):
        m.rect(28, x, 0, -0.16, 0.47, 3.35, 0.25)
        m.rect(29, x, 0, -0.48, 0.93, 3.57, 0.61)
    return m.batch()


@lru_cache(None)
def countryside(front):
    m = Model()
    sky(m, 30, [(4, 35), (6, 36), (11, 37), (15, 38), (26, 39), (45, 16)])
    ridge(m, 14, 2.9, 16, 38, 1.7)
    ridge(m, 9, 1.83, 3, 16, 0.87)
    if front:
        # Distant ground and mountains facing the train's nose.
        for i in range(-20, 21):
            m.oval(38, -22, 2 * i, 0.35, 3, 3, 3 + 1.62 * sin(2.73 * i))
        m.rect(37, -33, 0, 3, 0.2, 125, 15)

        m.rect(38, -33, 0, 17, 0.2, 125, 13)
        m.rect(39, -33, 0, 32, 0.2, 125, 17)
    return m.batch()


@lru_cache(None)
def forest():
    m = Model()
    for j in range(-56, 70):
        pine(m, j * 0.69, 5, -1.6, 2.8 + 1.15 * sin(5.6 * j) + 0.55 * cos(2.04 * j), 17)
    return m.batch()


def train(t, aspect, front):
    phase = pi * (t - 6) + START
    # One revolution per second at 120 BPM. Rail velocity equals rim velocity.
    advance = t * pi * 0.94
    ax = PIN * sin(phase)
    az = PIN * cos(phase)
    # Pull the wheel face clear of the other crank pins and sleepers as its
    # rim flies past the lens. Keep the camera attached to this moving axis.
    center = np.array(AXLE)
    if not front:
        center[1] -= 0.50 * ease((t - 4.76) / 1.23)
    axle = move(*center) @ rotate(z=-90) @ scale(GEAR)
    if front:
        k = ease(min(1, t / 5.4))
        h = 1.98 + 5.02 * k
        c = Camera(
            target=(3.65 - 3.58 * k, 0, 2.72 - 0.45 * k),
            span=h * max(1, aspect),
            az=-25 * ease(t / 6),
            el=6 * k,
            lens=46 - 9 * k,
            aspect=aspect,
        )
        subject = Target(LAMP, 0.776)
    else:
        # Finish the orbit before the leading wheel fills the frame. Stay on
        # its axle while the two counterweights take over the composition.
        k = ease((t - 1.1) / 3.65)
        h = 7.4 - (7.4 - GEAR * CLOSE) * ease((t - 1.28) / 4.68)
        c = Camera(
            target=tuple((1 - k) * np.array([-0.91, 0, 2.41]) + k * center),
            span=h * max(1, aspect),
            az=-66 - 24 * ease(t / 4.58),
            el=7 * (1 - k),
            lens=47,
            aspect=aspect,
        )
        subject = None
    s = Scene(
        c,
        subject=subject,
        paper=(11, 13, 16, 19, 21, 23, 24, 31, 32, 33, 35, 36, 37, 38, 39, 45, 47, 50, 51),
        lines=((28, 25),),
    )
    draw(s, countryside(front), move(x=-t * 0.57))
    draw(s, forest(), move(x=-advance * 0.85))
    draw(s, trackside(), move(x=-advance))
    draw(s, locomotive())
    if front and t < 1.05:
        # Reveal the rest of the engine from the exact same lamp rim.
        w = 1 - ease(t / 1.05)
        m = move(*LAMP) @ rotate(z=90) @ scale(0.388)
        s.add(surround(2.731 + 8.27 * w**3), m, 16)
        draw(s, bezel(), m @ move(y=(1 - w) * 1.24))

    for x in (-3.84, -1.79, 0.27, 2.33):
        draw(s, wheel(), move(x, -0.98, 1.01) @ rotate(y=np.degrees(phase)))
        draw(s, wheel(), move(x, 0.98, 1.01) @ rotate(z=180))
        if x != AXLE[0]:
            s.add(
                cylinder(), move(x + ax, -1.48, 1.01 + az) @ Y @ scale(0.188, 0.188, 0.06), 29
            )
            s.add(
                cylinder(), move(x + ax, -1.522, 1.01 + az) @ Y @ scale(0.118, 0.118, 0.025), 33
            )
    # The coupling rod joins the three drivers. The pilot wheel runs free.
    s.add(CUBE, move(-1.785 + ax, -1.405, 1.01 + az) @ scale(4.12, 0.107, 0.147), 31)
    s.add(CUBE, move(-1.785 + ax, -1.462, 1.04 + az) @ scale(4.12, 0.019, 0.028), 23)
    wheel_shell(s, axle, phase, -2 if front else t - 6)
    opening = 0.025 if front else 0.025 + 0.975 * ease((t - 3.84) / 1.36)
    mark = rotor(s, axle, phase, opening)
    if not front:
        s.subject = Target(tuple(mark), 0.28 * GEAR)
    for j in range(25):
        u = (j + t * 4) % 25
        r = 0.14 + 0.057 * u
        s.add(
            BALL,
            move(1.77 - 0.46 * u, 0.04, 4.92 + 0.15 * u + 0.27 * sin(u * 0.5 + t))
            @ scale(r * 1.45, r, r),
            47 if j % 4 else 45,
        )
    # A pair of slimmer piers establishes the bridge before the main occluder.
    for j in range(2):
        position = (
            1.86 - (t - 3.35 - 0.81 * j) * 1.63
            if front
            else 1.65 - (t - 1.12 - 0.72 * j) * 1.66
        )
        if -0.3 < position < 1.3:
            w = c.distance * 0.32 * 36 / c.lens
            pose = move(*c.unproject(position, 0.5, c.distance * 0.32))
            pose[:3, :3] = c.axes
            s.add(CUBE, pose @ scale(w * 0.033, 2 * w / aspect, w * 0.011), 9)
            s.add(
                CUBE,
                pose
                @ move(w * 0.009, 0, w * 0.009)
                @ scale(w * 0.003, 2 * w / aspect, w * 0.004),
                7,
            )
    return s


def engine(t, aspect):
    return train(t, aspect, True)


def express(t, aspect):
    return train(t, aspect, False)


@lru_cache(None)
def aircraft():
    m = Model()
    # Tapered crimson fuselage, cowl, exhaust slots and a glass windscreen.
    m.tube(25, -0.86, 0, 0, 0.19, 4.98, X, top=3.37)
    m.tube(26, 1.47, 0, 0, 0.687, 0.91, X)
    m.tube(33, 1.15, 0, 0, 0.698, 0.09, X)
    m.tube(25, 1.54, 0, 0, 0.71, 0.65, X)
    for g, r, x in [(24, 0.734, 1.9), (29, 0.622, 1.94), (30, 0.52, 1.98), (28, 0.339, 2.01)]:
        m.tube(g, x, 0, 0, r, 0.084, X)
    for j in range(12):
        m.add(
            CUBE,
            move(2.04, 0, 0) @ rotate(x=30 * j) @ move(z=0.46) @ scale(0.09, 0.11, 0.27),
            29,
        )
    m.oval(28, -0.48, 0, 0.46, 0.6, 0.35, 0.17)
    m.oval(22, -0.09, 0, 0.52, 0.22, 0.32, 0.35)
    m.oval(29, -0.6, 0, 0.61, 0.249, 0.227, 0.269)
    m.oval(33, -0.578, 0, 0.647, 0.235, 0.231, 0.076)
    # Two slightly staggered wings. Spanwise stripes and struts read in silhouette.
    for top, z in enumerate([-0.36, 1.04]):
        x = 0.18 + top * 0.32
        m.rect(26, x, 0, z - 0.045, 1.23, 7.92, 0.105)
        m.rect(25, x, 0, z + 0.035, 1.24, 7.92, 0.081)
        m.tube(24, x + 0.616, 0, z, 0.066, 7.97, Y, n=12)
        for side in [-1, 1]:
            m.oval(25, x, side * 3.96, z, 0.62, 0.44, 0.095)
            for cy, w in [(3.07, 0.34), (3.46, 0.14)]:
                m.rect(23, x, side * cy, z, 1.26, w, 0.207)
            m.tube(33, x, side * 4.28, z + 0.05, 0.071, 0.13)
    for side in [-1, 1]:
        for x in [-0.18, 0.64]:
            line(m, 29, (x, side * 2.66, -0.34), (x + 0.33, side * 2.66, 1.08), 0.072)
            line(m, 29, (x, side * 0.36, 0), (x + 0.2, side * 0.36, 1.07), 0.05)
            line(m, 29, (x, side * 0.56, -0.38), (0.79, side * 0.56, -1.04), 0.065)
        for x, z, d in [(1.5, 0.05, 0.15), (1.74, 0.05, 0.08)]:
            m.rect(28, x, side * 0.708, z, d, 0.04, 0.19)
        m.tube(29, 0.71, side * 0.61, -1.12, 0.28, 0.19, Y, n=24)
        m.tube(33, 0.71, side * 0.61, -1.12, 0.131, 0.21, Y, n=24)
        m.tube(26, 0.71, side * 0.61, -1.12, 0.074, 0.23, Y, n=20)
    m.oval(26, -2.94, 0, 0.21, 0.59, 0.102, 0.73)
    m.oval(25, -2.96, 0, 0.22, 0.57, 0.108, 0.64)
    m.rect(23, -2.94, 0, 0.42, 0.91, 0.23, 0.098)
    m.oval(25, -2.8, 0, 0.05, 0.55, 1.27, 0.09)
    m.tube(33, -2.52, 0, 0, 0.253, 0.14, X)
    return m.batch()


@lru_cache(2)
def propeller(opening=1):
    """The heavy pair of opposing spokes is also the wooden airscrew."""
    m = Model()
    for j in range(2):
        r = rotate(x=180 * j)
        m.add(BALL, r @ move(0.068, 0, 0.85) @ scale(0.06, 0.226 * opening, 0.89), 29)
        m.add(
            BALL,
            r @ move(0.08, 0.033 * opening, 0.87) @ scale(0.053, 0.153 * opening, 0.74),
            30,
        )
        for z, w, h, g in [(STRIPE, 0.306, 0.16, 50), (1.272, 0.37, 0.04, 50)]:
            m.add(CUBE, r @ move(0.135, 0, z) @ scale(0.021, w, h), g)
    m.tube(29, 0.088, 0, 0, 0.421, 0.14, X)
    m.tube(50, 0.156, 0, 0, 0.347, 0.051, X)
    m.tube(25, 0.184, 0, 0, 0.296, 0.046, X)
    m.oval(50, 0.213, 0, 0, 0.087, 0.198, 0.198)
    return m.batch()


def rotor(scene, axle, phase, opening=1):
    shaft = axle @ rotate(x=-np.degrees(phase))
    draw(scene, propeller(opening), shaft)
    return (shaft @ [0.1455, 0, STRIPE, 1])[:3]


def arc_band(start, end, inside, outside):
    """Annular sector perpendicular to +X."""
    angles = np.linspace(start, end, max(3, int((end - start) * 32) + 1))
    i = np.arange(len(angles) - 1) * 2
    a = np.repeat(angles, 2)
    radii = np.tile([inside, outside], len(angles))
    verts = np.column_stack((np.zeros(len(a)), radii * np.sin(a), radii * np.cos(a)))
    faces = np.vstack(
        [np.stack([i, i + 2, i + 1], axis=1), np.stack([i + 1, i + 2, i + 3], axis=1)]
    )
    return Mesh(verts, faces)


@lru_cache(None)
def rim():
    m = Model()
    for a, b, g in [
        (1.81, 1.85, 29),
        (1.85, 1.9, 50),
        (1.9, 2.09, 26),
        (2.09, 2.16, 50),
        (2.16, 2.29, 29),
    ]:
        m.add(arc_band(0, tau, a, b), move(x=-0.024), g)
    for i in range(12):
        angle = i * pi / 6
        m.tube(50, -0.014, 2 * sin(angle), 2 * cos(angle), 0.034, 0.008, X, n=10)
    return m.batch()


def shutter(t, phase, extent):
    """Two curved vanes sweep outwards, in the wake of the painted tips."""
    # Keep the opening on the blade near the hub. At larger radii let it
    # lag, as if the tips had pulled two curls out of the face of the wheel.
    radius = np.linspace(0.001, extent, 61)
    sweep = sin(pi * t)
    start = phase - sweep * (0.02 + 0.68 * np.clip((radius - 1.35) / 2.6, 0, 1) ** 1.45)
    end = START + pi + sweep * (0.64 - 0.39 * np.minimum(radius, 4))
    a = np.linspace(start, end, 65)
    verts = np.column_stack(
        (np.zeros(a.size), (radius * np.sin(a)).ravel(), (radius * np.cos(a)).ravel())
    )
    i = np.arange(a.size).reshape(a.shape)[:-1, :-1].ravel()
    j = i + len(radius)
    faces = np.vstack([np.stack([i, j, i + 1], axis=1), np.stack([i + 1, j, j + 1], axis=1)])
    return Mesh(verts, faces)


def wheel_shell(scene, axle, phase, t):
    """Let the tyre travel past the lens, then open the wheel behind its blades."""
    span = CLOSE * max(1, scene.camera.aspect)
    cover = 1.06 * np.hypot(span, span / scene.camera.aspect) / 2
    size = 1 + (cover / 1.81 - 1) * ease((t + 1.05) / 1.05)
    spinning = axle @ rotate(x=-np.degrees(phase))
    if t < 0:
        draw(scene, rim(), spinning @ scale(1, size, size))
    # The gaps narrow and travel out with the rim. Only two gold bearings
    # remain on the face when the surrounding train leaves the picture.
    close = ease((t + 1.93) / 1.59)
    if close < 1:
        for j in range(12):
            a = j * pi / 6
            gap = arc_band(
                a + 0.089 + 0.12 * close,
                a + pi / 6 - 0.089 - 0.12 * close,
                0.385 + 1.415 * close,
                1.816,
            )
            scene.add(gap, spinning @ move(x=-0.033) @ scale(1, size, size), 28)
    if t <= 0:
        scene.add(
            cylinder(n=128),
            axle @ move(x=-0.05) @ X @ scale(1.86 * size, 1.86 * size, 0.012),
            51,
        )
    else:
        sector = shutter(t, phase, 1.86 * size)
        for i in range(2):
            scene.add(sector, axle @ move(x=-0.044) @ rotate(x=180 * i), 51)


@lru_cache(None)
def cloudbank():
    m = Model()
    rng = np.random.default_rng(354)
    for _j in range(52):
        x, z = rng.uniform(-39, 35), rng.uniform(-6, -3.81)
        for g, h in [(43, 0), (47, 0.37), (45, 0.52)]:
            m.oval(g, x, 4 + h, z + h, 2.11, 1.29, 1.28)
    return m.batch()


@lru_cache(None)
def airspace():
    m = Model()

    clouds(m, 200, 12, 0.7, 45, 3.5)
    clouds(m, 234, 9, 4.77, 47, 2.5)
    ridge(m, 11, -2.02, 1, 41, 1.71)
    for j in range(120):
        a = j * 2.39
        m.oval(22, 21 * cos(a), 10, 5 + 3.3 * sin(7 * a), 0.031, 0.03, 0.031)
    return m.batch()


@lru_cache(None)
def panorama():
    # Shared horizon, continuous around the moving camera even in a fast pan.
    m = Model()
    low = -240
    for high, g in [
        (-4.25, 18),
        (-3, 45),
        (-2, 47),
        (-0.9, 43),
        (1, 42),
        (3.3, 41),
        (6, 40),
        (240, 17),
    ]:
        for j in range(96):
            points = [
                (32 * cos(tau * i / 96), 32 * sin(tau * i / 96), z)
                for i, z in [(j, low), (j + 1, low), (j + 1, high), (j, high)]
            ]
            m.parts[g].append((np.array(points), np.array([(0, 1, 2), (0, 2, 3)])))
        low = high
    return m.batch()


def plane(s, t, base, reveal=False):
    phase = START + pi * t + 0.84 * max(0, t - 1) ** 2
    draw(s, aircraft(), base)
    axle = base @ move(2.14, 0, 0)
    if reveal and t < 1:
        wheel_shell(s, axle, phase, t)
    return rotor(s, axle, phase)


def flight(t, aspect):
    k = ease((t - 0.48) / (4.5 - 0.48))
    sweep = ease((t - 0.96) / 4.16)
    # Match the whole rotating face first, including the central axis.
    # Hold yaw through the sweep, then pull away into the banking shot.
    h = CLOSE + (9.23 - CLOSE) * ease((t - 0.22) / 4.28)
    c = Camera(
        target=(2.14 - 2.22 * sweep + 0.63 * ease((t - 4) / 2), 0, 0.23 * k),
        span=h * max(1, aspect),
        az=-61 * sweep,
        el=8 * sweep - 6 * ease((t - 3) / 3),
        roll=6 * sin(sweep * pi),
        lens=47 - 12 * k,
        aspect=aspect,
    )
    s = Scene(c, paper=(17, 18, 34, 40, 41, 42, 43, 45, 46, 47, 22, 50, 51), lines=((25, 29),))
    draw(s, panorama(), move(*c.eye))
    draw(s, airspace(), move(-t * 0.82, 0, 0))
    draw(s, cloudbank(), move(-t * 1.5, 0, 0))
    for i in range(22):
        w = 1.42 + 0.76 * sin(i * 17)
        x = (i * 14.6 - 3.7 * t) % 36 - 18
        z = sin(i * 2.46) * 4.65
        if abs(z) > 1.85:
            s.add(CUBE, move(x, -1.7, z) @ scale(w, 0.03, 0.026), 46 if i % 3 else 22)
    bank = 13 * sin(t * 1.32) * sweep + 27 * ease((t - 4.1) / 1.8)
    base = move(x=1.89 * ease((t - 4.3) / 1.62), z=sweep * 0.41 * sin(1.6 * t)) @ rotate(
        x=bank, y=-6 * sin(t) * sweep
    )
    pin = plane(s, t, base, reveal=True)
    s.subject = Target(tuple(pin), 0.28)
    return s


@lru_cache(None)
def island():
    m = Model()
    for j in range(16):
        x = j * 0.37 - 2.76
        height = 1.34 - 0.19 * x * x + 0.12 * sin(7 * j)
        m.poly(
            29,
            -0.55,
            [
                (x - 0.62, -1.95),
                (x - 0.32, -1.66 + height * 0.9),
                (x + 0.14, -1.58 + height),
                (x + 0.64, -1.95),
            ],
        )
    for j in range(9):
        m.rect(
            19 if j % 3 else 20,
            1.16 * sin(j * 3.5),
            -1.45,
            -1.957 - j * 0.067,
            1.27 + 0.68 * cos(5 * j),
            0.016,
            0.027,
        )
    for x in [-1.6, -1.23, -0.87, 1.2, 1.54, 1.81]:
        pine(m, x, -0.86, -1.05, 0.76 + 0.46 * cos(x * 3.1), 17)
    m.rect(45, -0.8, -0.74, -0.37, 0.93, 0.61, 0.59)
    m.poly(26, -1.06, [(-1.46, -0.16), (-0.73, 0.32), (-0.006, -0.16)])
    for x in [-1.06, -0.76, -0.52]:
        m.rect(10, x, -1.06, -0.38, 0.119, 0.17, 0.15)
    for j, g in enumerate([23, 25, 23, 25, 23]):
        r = 0.623 - j * 0.057
        m.tube(g, 0, 0, -0.288 + 0.47 * j, r, 0.472, top=(r - 0.057) / r)
    for j in range(3):
        m.rect(16, 0, -0.574 + 0.078 * j, 0.061 + 0.64 * j, 0.13, 0.08, 0.19)
    m.tube(17, 0, 0, 1.937, 0.58, 0.18)
    m.tube(33, 0, 0, 2.04, 0.545, 0.08)
    m.tube(10, 0, 0, 2.33, 0.368, 0.54)
    for j in range(8):
        m.tube(29, 0.4 * cos(pi * j / 4), 0.4 * sin(pi * j / 4), 2.33, 0.026, 0.58, n=8)
    m.tube(16, 0, 0, 2.62, 0.52, 0.121)
    m.tube(25, 0, 0, 2.85, 0.535, 0.42, top=0.09)
    m.tube(33, 0, 0, 3.16, 0.025, 0.4)
    m.oval(10, 0, 0, 3.36, 0.059, 0.059, 0.059)
    m.tube(34, 0, -0.47, 2.33, 0.194, 0.07, Y)
    return m.batch()


@lru_cache(None)
def stars():
    m = Model()
    rng = np.random.default_rng(220)
    for i in range(232):
        x, z = rng.uniform(-31, 31), rng.uniform(1.7, 9.3)
        r = rng.uniform(0.009, 0.03)
        m.tube(22, x, 7, z, r, 0.04, Y, n=6)
        if i % 8 == 0:
            m.rect(23, x, 6.98, z, r * 0.74, 0.021, r * 6)
            m.rect(23, x, 6.98, z, r * 4, 0.021, r * 0.68)
    # Crescent with an actual opening, so the sky remains visible through it.
    for i in range(64):
        a = -0.82 * pi + i * 0.021 * pi
        b = a + 0.021 * pi

        def point(t, r):
            return (-3.85 + r * cos(t), 3.7 + r * sin(t))

        def inner(j):
            return 1.18 - 0.63 * sin(j * pi / 64)

        m.poly(
            22,
            4.4,
            [point(a, 1.18), point(b, 1.18), point(b, inner(i + 1)), point(a, inner(i))],
        )
    return m.batch()


@lru_cache(None)
def light():
    m = Model()
    for inner, w, g in [(2.14, 2.89, 43), (0.94, 2.15, 47), (0, 0.95, 46)]:
        for side in [-1, 1]:
            m.poly(g, 0, [(0, 0), (22, w * side), (22, inner * side)])
    return m.batch()


def beacon(t, aspect):
    k = 1 - (1 - t / 6) ** 2
    c = Camera(
        target=(-0.17 - 0.69 * k, 0, 0.745 + 0.14 * k),
        span=(9.94 - 2.5 * k) * max(1, aspect),
        az=-90,
        el=2 * (1 - k),
        lens=37 + 7 * k,
        aspect=aspect,
    )
    s = Scene(
        c,
        subject=Target((0, -0.47, 2.33), 0.388),
        paper=(17, 18, 40, 41, 42, 43, 45, 47, 10, 34),
        lines=((25, 29),),
    )
    draw(s, panorama(), move(*c.eye))
    draw(s, stars())
    draw(s, sea(True))
    draw(s, island())
    reflection(s, t, 0, True)
    # Rotate two nested fans behind the lamp. Both remain open to the horizon.
    a = pi * (0.02 + 0.94 * ease((t - 0.48) / 4.92))
    shaft = move(0, 0.17, 2.33) @ rotate(z=np.degrees(a)) @ scale(1, 1, 0.82)
    draw(s, light(), shaft)
    spark = 0.14 + 0.075 * sin(t * 3) + 0.24 * ease((t - 5.36) / 0.64)
    s.add(BALL, move(0, -0.52, 2.33) @ scale(spark), 34)
    for angle in [0, 90]:
        s.add(CUBE, move(0, -0.57, 2.33) @ rotate(y=angle) @ scale(0.022, 0.025, spark * 4), 34)
    if t > 1.1:
        u = (t - 1.1) / 4.9
        plane(
            s,
            t,
            move(-11 + 21 * u, 1.7 + u, 2.56 + 0.78 * sin(5 * u))
            @ rotate(z=16, x=17 * cos(5 * u))
            @ scale(0.21 - 0.1 * u),
        )
    return s


STAGES = {
    "sunset": sunset,
    "engine": engine,
    "express": express,
    "flight": flight,
    "beacon": beacon,
}
