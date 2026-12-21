"""Eight beats, three rotating planes and a small synthesized bell score."""

import argparse
from math import cos, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from inkbeat import (
    Camera,
    Clock,
    Mesh,
    Renderer,
    Scene,
    box,
    move,
    ring,
    rotate,
    scale,
    sphere,
    video,
)

from .sound import score

ball = sphere(48)
bead = sphere(16)
rail = ring(1, 0.009, 192)
rim = ring(1, 0.026, 160)
bar = box()


def glint():
    # Four concave sides, filled as a triangle fan.
    p = [[0, 0, 0]]
    for t in np.arange(48) * tau / 48:
        p.append([cos(t) ** 3, 0, 1.45 * sin(t) ** 3])
    return Mesh(p, [[0, i + 1, (i + 1) % 48 + 1] for i in range(48)])


star = glint()


def shot(beat, lines=True):
    t = tau * beat / 8
    pulse = (0.5 + 0.5 * cos(tau * beat)) ** 5
    camera = Camera(
        span=9.75 - 0.34 * cos(t),
        az=-90 + 23 * sin(t),
        el=9 * cos(t),
        roll=4 * sin(2 * t),
        lens=52,
    )
    s = Scene(camera, lines=[(1, 2), (1, 3)] if lines else [], paper=[4])

    # Fixed stars behind the dial show the parallax of the camera arc.
    for i, (x, z, r) in enumerate(
        [
            (-3.61, 1.17, 0.15),
            (3.56, -1.13, 0.18),
            (-3.4, -1.47, 0.08),
            (2.86, 1.74, 0.09),
            (-4.18, 0.17, 0.052),
            (4.18, 0.52, 0.082),
            (-2.90, 1.67, 0.05),
            (2.61, -1.77, 0.048),
        ]
    ):
        k = 0.88 + 0.24 * sin(2 * t + i) + 0.35 * (0.5 + 0.5 * cos(tau * (beat + i) / 2)) ** 12
        s.add(star, move(x, 1.25, z) @ rotate(y=9 * sin(t + i)) @ scale(k * r))
        s.add(bead, move(x + 0.24, 1.23, z + 0.19) @ scale(0.028))

    # The dial ticks and cardinal finials share one rigid parent.
    dial = rotate(x=90 + 8 * sin(t), z=8 * sin(2 * t))
    s.add(rail, dial @ scale(1.72)).add(rail, dial @ scale(1.94))
    for i in range(60):
        length = 0.14 if i % 5 == 0 else 0.047
        s.add(
            bar,
            dial
            @ rotate(z=i * 6)
            @ move(1.83, 0, 0)
            @ scale(length, 0.032 if i % 5 == 0 else 0.017, 0.03),
        )
    for i in range(4):
        m = dial @ rotate(z=i * 90) @ move(2.04, 0, 0)
        s.add(bar, m @ rotate(z=45) @ scale(0.17, 0.17, 0.06))
        s.add(bead, m @ move(0.21, 0, 0) @ scale(0.035))

    # A white sphere writes depth as well. It carves a moving crescent while
    # leaving the nearer orbit free to travel across its face.
    s.add(ball, scale(0.98))
    s.add(ball, move(0.32 + 0.12 * sin(t), -0.56, 0.22 + 0.09 * cos(t)) @ scale(0.78), 4)
    s.add(star, move(0.34, -1.41, 0.22) @ rotate(y=45 * beat) @ scale(0.175 + 0.045 * pulse), 3)
    for i in range(2):
        plane = rotate(
            x=11 + 14 * sin(t + i * 2), y=(-1) ** i * 23 + 8 * sin(t), z=6 * cos(t + i)
        )
        radius = 2.9 - 0.56 * i
        s.add(rail, plane @ scale(radius), 2)
        phase = 45 * beat * (1 if i == 0 else -2) - 60 + 172 * i
        planet = plane @ rotate(z=phase) @ move(radius, 0, 0)
        s.add(ball, planet @ scale(0.27 if i == 0 else 0.17), 3)
        if i == 0:
            s.add(rim, planet @ rotate(x=26, y=30) @ scale(0.44), 3)
        for j in range(1, 4):
            s.add(
                bead,
                plane
                @ rotate(z=phase - (-1) ** i * j * 13)
                @ move(radius, 0, 0)
                @ scale(0.09 / j),
                2,
            )
    return s


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("out/orrery.mp4"))
    parser.add_argument("--bpm", type=float, default=120)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--samples", type=int, default=1)
    parser.add_argument("--no-lines", action="store_true")
    audio = parser.add_mutually_exclusive_group()
    audio.add_argument("--silent", action="store_true")
    audio.add_argument("--audio", type=Path)
    args = parser.parse_args()
    if args.width % 32 or args.width < 32 or not 20 <= args.bpm <= 400:
        parser.error("Use a positive multiple of 32 for width and BPM in 20..400")
    clock = Clock(args.bpm, args.fps)
    renderer = Renderer(args.width, args.width * 9 // 16, pen=args.width / 360)
    with TemporaryDirectory() as tmp:
        music = args.audio
        if not args.silent and music is None:
            music = Path(tmp) / "bell.wav"
            score(music, clock.bpm)
        print(
            video(
                args.out,
                renderer,
                lambda beat: shot(beat, not args.no_lines),
                beats=8,
                clock=clock,
                audio=music,
                samples=args.samples,
            )
        )


if __name__ == "__main__":
    main()
