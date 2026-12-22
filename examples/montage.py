"""Sun Chaser • a 30-beat edit study and an original six-beat score."""

import argparse
import wave
from math import pi, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from inkbeat.portable import compile_project, template

project = compile_project(template("montage"))


def score(path):
    rate = 48000
    beat = 60 / project.clock.bpm
    mix = np.zeros((round(project.beats * beat * rate), 2))
    rng = np.random.default_rng(93)

    def add(at, y, pan=0):
        i = round(at * beat * rate)
        part = mix[i : i + len(y)]
        part += y[: len(part), None] * np.sqrt([0.5 - 0.42 * pan, 0.5 + 0.42 * pan])

    def note(at, key, length, level, pan=0, voice="bell"):
        t = np.arange(round(rate * length * beat)) / rate
        hz = 440 * 2 ** ((key - 69) / 12)
        w = tau * hz * t
        if voice == "pad":
            y = np.sin(w) + 0.48 * np.sin(w * 1.004) + 0.26 * np.sin(2 * w + 0.4)
            env = np.sin(np.pi * t / (length * beat)) ** 0.7
        elif voice == "bass":
            y = np.sin(w) + 0.23 * np.sin(2 * w) + 0.09 * np.sin(3 * w)
            env = (1 - np.exp(-65 * t)) * np.exp(-2.1 * t)
        else:
            y = (
                np.sin(w + 0.43 * np.exp(-5 * t) * np.sin(2 * w))
                + 0.18 * np.sin(2.005 * w)
                + 0.07 * np.sin(3.02 * w)
            )
            env = (1 - np.exp(-120 * t)) * np.exp(-3.45 * t)
        add(at, y * env * level * np.minimum(1, (length * beat - t) * 20), pan)

    # Answer each three-beat figure on the opposite side of the stereo field.
    chords = [
        (50, 57, 62, 66),
        (45, 57, 61, 64),
        (47, 54, 59, 62),
        (43, 55, 59, 62),
        (50, 57, 62, 66),
        (45, 57, 61, 64),
        (47, 54, 62, 66),
        (43, 55, 59, 62),
        (45, 57, 62, 64),
        (38, 54, 57, 62),
    ]
    lead = [
        (74, 78, 81),
        (85, 81, 76),
        (83, 78, 74),
        (79, 78, 74),
        (78, 81, 86),
        (85, 81, 76),
        (83, 86, 90),
        (88, 86, 83),
        (81, 76, 73),
        (74, 81, 86),
    ]
    for i, keys in enumerate(chords):
        b = i * 3
        for j, k in enumerate(keys[1:]):
            note(b, k, 4.2, 0.075, (j - 1) * 0.75, "pad")
        note(b, keys[0] - 12, 2.8, 0.34, 0, "bass")
        for j, key in enumerate(lead[i]):
            note(
                b + (0, 1.5, 2)[j],
                key,
                2.3,
                (0.31, 0.16, 0.22)[j],
                (0.4 if i % 2 else -0.4) * (j / 2 + 0.35),
            )
        if 1 < i < 8:
            for j, k in enumerate(keys[1:] * 2):
                note(b + j / 2, k, 1.1, 0.104, (-1) ** j * 0.55)
    for j in range(6, 27):
        t = np.arange(round(rate * 0.32)) / rate
        if j % 3 == 0:
            add(
                j, 0.42 * np.sin(tau * (50 * t + 1.6 * (1 - np.exp(-32 * t)))) * np.exp(-12 * t)
            )
        for h in (0, 0.5):
            if j >= 18 and h:
                continue
            noise = np.diff(rng.standard_normal(len(t) + 1))
            v = 0.037 if h else 0.024
            click = v * (noise * np.exp(-55 * t) + np.sin(2 * pi * 630 * t) * np.exp(-34 * t))
            add(j + h, click, 0.55 if h else -0.55)
    for b in (6, 12, 18, 24):
        t = np.arange(rate) / rate
        y = np.convolve(rng.standard_normal(rate), np.ones(28) / 28, mode="same")
        env = np.exp(-(((t - 0.5) / (0.13 if b == 12 else 0.22)) ** 2))
        add(b - 1, y * env * (1 - t) * 0.65, -0.78)
        add(b - 1, y * env * t * 0.65, 0.78)
    for delay, amount in [(0.167, 0.128), (0.274, 0.079), (0.39, 0.045)]:
        n = round(delay * rate)
        mix[n:] += mix[:-n, ::-1] * amount
    mix[-rate // 2 :] *= np.linspace(1, 0, rate // 2)[:, None]
    y = np.tanh(mix * 1.25)
    with wave.open(str(path), "wb") as f:
        f.setparams((2, 2, rate, len(y), "NONE", "NONE"))
        f.writeframes((y * 29000).astype("<i2").tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ink", action="store_true", help="Export a silhouette version")
    args = parser.parse_args()
    with TemporaryDirectory() as d:
        wav = Path(d) / "sun-chaser.wav"
        score(wav)
        if args.ink:
            print(
                project.render(
                    "out/montage-ink.mp4", style="silhouette", preset="preview", audio=wav
                )
            )
        else:
            print(project.render("out/montage.mp4", preset="smooth", audio=wav, vignette=0.14))
