"""A pendulum becomes a sun. Beat 4 matches both the center and the radius."""

from math import cos, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from inkbeat import (
    Camera,
    Director,
    Mesh,
    Renderer,
    Scene,
    Shot,
    box,
    match_disc,
    move,
    rotate,
    scale,
    track,
    video,
)
from inkbeat.animation import ease

from .sound import score


def disc():
    v = [[0, 0, 0]] + [[cos(a), 0, sin(a)] for a in np.arange(128) * tau / 128]
    return Mesh(v, [[0, i + 1, 1 + (i + 1) % 128] for i in range(128)])


def terrain(seed, height):
    # A silhouette strip. Each layer has real depth and moves with the camera.
    rng = np.random.default_rng(seed)
    points, faces = [], []
    peaks = np.array([0, 0.22, 0.65, 0.2, 0.43, 0.09, 0.14, 0.55, 0.24, 0.81, 0.23, 0.45, 0.08])
    peaks = np.roll(peaks, seed)
    for i, x in enumerate(np.linspace(-10, 10, 401)):
        z = height + np.interp(x, np.linspace(-5, 5, len(peaks)), peaks)
        z += (
            0.13 * sin(2.4 * x + seed)
            + 0.057 * cos(5.8 * x - seed)
            + rng.uniform(-0.014, 0.014)
        )
        points.extend([[x, 0, z], [x, 0, -6]])
        j = 2 * i
        if i:
            faces.extend([[j - 2, j - 1, j], [j, j - 1, j + 1]])
    return Mesh(points, faces)


def facing(cam, center):
    """Make a plane parallel to the image plane, preserving a circular outline."""
    m = move(*center)
    m[:3, :3] = cam.axes @ rotate(x=-90)[:3, :3]
    return m


circle, bar = disc(), box()
hills = [terrain(6, -0.94), terrain(13, -1.45), terrain(3, -1.94)]
wing = Mesh(
    [
        [0, 0, 0],
        [0.34, 0, 0.34],
        [0.68, 0, 0.42],
        [1, 0, 0.34],
        [0.58, 0, 0.29],
        [0.34, 0, 0.19],
    ],
    [[0, 1, 5], [5, 1, 4], [1, 2, 4], [2, 3, 4]],
)
radius = 0.34


def pendulum(b):
    push = ease((b - 2) / 2)
    cam = Camera(
        target=(0.26 * push, 0, -0.45 + 0.36 * push),
        span=7.6 - 4.6 * push,
        az=-109 + 28 * ease(b / 4),
        el=5 - 8 * push,
        lens=48,
    )
    (theta,) = track(b, [(0, -33), (1, 0), (2, 33), (3, 0), (3.53, -7), (4, 0), (4.5, -7)])
    arm = move(0, 0, 2.06) @ rotate(y=theta)
    center = (arm @ [0, 0, -2.24, 1])[:3]
    return cam, center, arm


def transfer():
    old, center, _ = pendulum(4)
    new = Camera(span=5, az=-90, lens=36)
    return match_disc(old, new, center, radius)


sun, sun_radius = transfer()


def swing(b):
    cam, center, arm = pendulum(b)
    s = Scene(cam)
    s.add(circle, facing(cam, center) @ scale(radius))
    # The cord withdraws through the top edge and the dial leaves the frame.
    gone = ease((b - 3) / 0.9)
    length = (1 - gone) * 3.65
    if length > 0:
        s.add(bar, arm @ move(0, 0, 1.41 - length / 2) @ scale(0.027, 0.027, length))
    for k in range(-12, 13):
        tick = move(0, 0, 2.06) @ rotate(y=k * 3) @ move(0, 0, -2.91 - 0.85 * gone)
        s.add(bar, tick @ scale(0.026, 0.03, 0.17 if k % 4 == 0 else 0.068))
    return s


def sunrise(b):
    t = ease((b - 4) / 4)
    cam = Camera(
        target=(-0.85 * t, 0, -0.76 * t), span=5 + 4 * t, az=-90 + 13 * t, lens=36 + 8 * t
    )
    s = Scene(cam, lines=[(1, 2), (2, 3), (1, 3)])
    s.add(circle, facing(cam, sun + [0, 0, 0.24 * t]) @ scale(sun_radius))
    for j, land in enumerate(hills):
        fall = 2.25 * (1 - ease((b - 4 - 0.2 * j) / 2.15))
        s.add(land, move(0, -0.6 - 0.75 * j, -fall), j + 1)
    for i in range(5):
        bird = move(
            -5.6 + 2.13 * (b - 4) - 0.41 * i, -1.2, 0.56 + 0.28 * sin(0.6 * b + i * 2.5)
        ) @ scale(0.14 + 0.02 * i)
        for side in (-1, 1):
            s.add(wing, bird @ scale(side, 1, 1) @ rotate(y=22 * sin(tau * b + i)), 3)
    return s


shot = Director(Shot("pendulum", 0, swing), Shot("sunrise", 4, sunrise))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "bells.wav"
        score(path, 120)
        print(video("out/match.mp4", Renderer(), shot, beats=8, audio=path))
