"""Run inside Blender with -b --factory-startup -P examples/workbench.py."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main(args):
    # Blender's bundled Python does not add the script's parent project to sys.path.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from examples.orrery import shot
    from examples.sound import score
    from inkbeat import Clock
    from inkbeat.portable import video
    from inkbeat.renderers import WorkbenchRenderer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--light", choices=["FLAT", "STUDIO", "MATCAP"], default="STUDIO")
    parser.add_argument("--out", type=Path, default=Path("out/workbench.mp4"))
    parser.add_argument("--beats", type=float, default=8)
    options = parser.parse_args(args)
    palette = {
        0: (0.018, 0.036, 0.075),
        1: (0.91, 0.65, 0.27),
        2: (0.18, 0.63, 0.75),
        3: (1.0, 0.28, 0.14),
        4: (0.04, 0.095, 0.18),
    }
    if options.light == "MATCAP":
        # A single ceramic finish makes the surface normals easy to inspect.
        palette = {0: (0.105, 0.13, 0.16), 1: (0.86, 0.81, 0.72)}
    renderer = WorkbenchRenderer(640, 360, light=options.light, palette=palette)
    clock = Clock(bpm=120, fps=24)
    with TemporaryDirectory() as tmp:
        audio = Path(tmp) / "bell.wav"
        score(audio, clock.bpm)
        print(video(options.out, renderer, shot, clock=clock, beats=options.beats, audio=audio))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
