"""Three continuous camera movements, 6 + 6 + 4 beats, with a synthesized cue."""

from pathlib import Path
from tempfile import TemporaryDirectory

from inkbeat.portable import compile_project, template

from .sound import score


def main():
    project = compile_project(template("reveal"))
    with TemporaryDirectory() as folder:
        sound = Path(folder) / "chimes.wav"
        score(
            sound,
            project.clock.bpm,
            notes=(0, 7, 12, None, 16, 19, 24, None, 19, 16, 12, 7, 12, None, 0, None),
        )
        print(project.render("out/reveal.mp4", audio=sound, vignette=0.22, preset="smooth"))


if __name__ == "__main__":
    main()
