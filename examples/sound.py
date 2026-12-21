"""A generated example score, independent of the renderer."""

import wave
from math import tau

import numpy as np


def score(path, bpm, notes=(0, 7, 12, 16, 4, 11, 14, 7)):
    """Make a soft struck-glass sound on each beat. No external recordings."""
    rate = 48000
    n = round(len(notes) * 60 / bpm * rate)
    sound = np.zeros(n)
    for i, note in enumerate(notes):
        if note is None:
            continue
        start = round(i * 60 / bpm * rate)
        u = np.arange(min(n - start, rate * 2)) / rate
        w = tau * 220 * 2 ** (note / 12) * u
        bell = (
            np.sin(w)
            + 0.28 * np.sin(w * 2.003) * np.exp(-6 * u)
            + 0.15 * np.sin(w * 3.98) * np.exp(-12 * u)
        )
        sound[start : start + len(u)] += (
            (0.44 if i % 2 == 0 else 0.28) * bell * np.exp(-4.8 * u) * (1 - np.exp(-650 * u))
        )
    fade = min(n, rate // 20)
    sound[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, rate, 0, "NONE", "NONE"))
        file.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
