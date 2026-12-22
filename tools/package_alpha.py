"""Build the Blender kit, full trial, wheel and Skill from the same source snapshot."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from inkbeat import __version__
from inkbeat.cli import blender

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(".agents/skills/inkbeat")
ROOT_FILES = {
    "inkbeat.sh",
    "README.md",
    "README.en.md",
    "LICENSE",
    "pyproject.toml",
    "ROADMAP.md",
    "CONTRIBUTING.md",
    ".gitignore",
    ".editorconfig",
}
FOLDERS = {"inkbeat", "tests", "tools", "examples", "docs"}


def snapshot(dst):
    """Include uncommitted work, excluding Blender caches, raw renders and local settings."""
    paths = (
        subprocess.check_output(
            ["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT
        )
        .decode()
        .split("\0")
    )
    for name in sorted(filter(None, paths)):
        path = Path(name)
        if not (
            name in ROOT_FILES
            or path.is_relative_to(SKILL)
            or path.parts[0] in FOLDERS
            or name == ".github/workflows/ci.yml"
        ):
            continue
        if name not in ROOT_FILES and path.suffix not in {
            ".cpp",
            ".py",
            ".md",
            ".mp4",
            ".gif",
            ".jpg",
            ".png",
            ".json",
            ".html",
            ".js",
            ".yaml",
            ".yml",
            ".sh",
        }:
            continue
        src = ROOT / path
        if not src.exists() and not src.is_symlink():
            continue  # A tracked file removed from the working tree.
        if not src.is_file() or src.is_symlink():
            raise ValueError(f"Unexpected source entry {path}")
        (dst / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst / path)


def archive(folder, dst):
    with ZipFile(dst, "x", compression=ZIP_DEFLATED) as out:
        for f in sorted(folder.rglob("*")):
            if f.is_file():
                out.write(f, f.relative_to(folder.parent))


def blender_kit(trial, kit):
    """Only the shot library and Blender runner. No portable scene or renderer."""
    paths = [
        "inkbeat.sh",
        "docs/blender-dolly-zoom.mp4",
        "docs/blender-retake.mp4",
        "examples/sequence.json",
        "LICENSE",
        "inkbeat/__init__.py",
        "inkbeat/blender.py",
        "inkbeat/blender_cli.py",
        "inkbeat/_blender_scene.py",
        "inkbeat/_blender_animation.py",
        "inkbeat/_blender_timeline.py",
        "inkbeat/native.py",
        "inkbeat/library.py",
        "inkbeat/visibility.py",
        "inkbeat/projects/court.json",
        "inkbeat/projects/montage.json",
    ]
    for name in ("animation", "cinematography", "editing"):
        paths.extend(p.relative_to(trial) for p in (trial / "inkbeat" / name).glob("*.py"))
    if (trial / "examples/sun-court.blend").is_file():
        paths.append("examples/sun-court.blend")
    for path in paths:
        (kit / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(trial / path, kit / path)
    guide = (trial / "docs/blender-kit.md").read_text(encoding="utf8")
    (kit / "README.md").write_text(guide.replace("](../docs/", "](docs/"), encoding="utf8")
    shutil.copytree(trial / SKILL, kit / SKILL)


def prepare_court(src, dst):
    """Re-save only the staged example, then check serialized paths before zipping."""
    binary = blender()
    if not binary:
        raise ValueError("Set BLENDER to export the bundled example")
    subprocess.run(
        [
            binary,
            "-b",
            "-q",
            "--factory-startup",
            "--disable-autoexec",
            str(src.resolve(strict=True)),
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "tools/export_example.py"),
            "--",
            str(dst.resolve()),
        ],
        check=True,
    )
    raw = dst.read_bytes()
    if not raw.startswith(b"BLENDER"):
        raise ValueError("Expected an uncompressed example for path inspection")
    if any(
        directory in raw
        for directory in (b"/Users/", b"/home/", b"\\Users\\", str(Path.home()).encode())
    ):
        raise ValueError("The bundled example still contains a local user path")


def package(output, court):
    if output.exists():
        raise ValueError(f"Choose an unused --output directory, found {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp)
        deliver = root / "deliver"
        deliver.mkdir()
        trial = root / "trial" / "inkbeat"
        snapshot(trial)
        if court:
            prepare_court(court, trial / "examples/sun-court.blend")
        kit = root / "blender" / "inkbeat"
        blender_kit(trial, kit)
        archive(kit, deliver / f"inkbeat-{__version__}-blender.zip")
        build = root / "build"
        build.mkdir()
        for f in ("README.md", "LICENSE", "pyproject.toml"):
            shutil.copyfile(trial / f, build / f)
        shutil.copytree(trial / "inkbeat", build / "inkbeat")
        subprocess.run(
            ["uv", "build", "--wheel", "--out-dir", str(root / "wheel")], cwd=build, check=True
        )
        wheel = deliver / f"inkbeat-{__version__}-py3-none-any.whl"
        shutil.copyfile(root / "wheel" / wheel.name, wheel)
        with ZipFile(wheel) as z:
            expected = {
                f.relative_to(trial).as_posix(): f
                for f in (trial / "inkbeat").rglob("*")
                if f.is_file()
            }
            actual = {name for name in z.namelist() if name.startswith("inkbeat/")}
            if actual != expected.keys():
                raise ValueError(
                    f"Wheel and source file lists differ: {actual ^ expected.keys()}"
                )
            for name, f in expected.items():
                if z.read(name) != f.read_bytes():
                    raise ValueError(f"Wheel and source differ for {f}")
        shutil.copyfile(wheel, trial / wheel.name)
        skill = root / "standalone" / "inkbeat"
        shutil.copytree(trial / SKILL, skill)
        shutil.copyfile(trial / "LICENSE", skill / "LICENSE")
        archive(skill, deliver / f"inkbeat-{__version__}-skill.zip")
        archive(trial, deliver / f"inkbeat-{__version__}-trial.zip")
        sums = "".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n"
            for f in sorted(deliver.iterdir())
        )
        (deliver / "SHA256SUMS").write_text(sums, encoding="ascii")
        deliver.rename(output)
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / __version__)
    parser.add_argument(
        "--court", type=Path, help="Include the prepared Sun Court orbit .blend"
    )
    options = parser.parse_args()
    package(options.output.resolve(), options.court)
