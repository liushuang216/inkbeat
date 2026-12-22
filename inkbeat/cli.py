"""Offline CLI for Inkbeat projects and the technique library."""

import argparse
import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__, native
from .library import catalog, lookup
from .projects import TEMPLATES, Project, compile_project, load_project, template
from .projects.schema import project_schema
from .rendering import QUALITY
from .rendering.review import check_movie
from .visibility import intervals
from .visual import STYLES


def blender():
    mac = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    return shutil.which(os.environ.get("BLENDER", "blender")) or (
        str(mac) if "BLENDER" not in os.environ and mac.is_file() else None
    )


def parser():
    cli = argparse.ArgumentParser(prog="inkbeat", description=__doc__)
    cli.add_argument("--version", action="version", version=f"Inkbeat {__version__}")
    sub = cli.add_subparsers(dest="action", required=True)
    native.register(
        sub.add_parser(
            "blender", help="Inspect .blend or .glb, add a camera, or preview a .blend as MP4"
        )
    )
    sub.add_parser("schema", help="Print the JSON Schema for shot.json")
    p = sub.add_parser("doctor", help="Locate optional and required programs")
    p.add_argument("--for", dest="route", choices=["cpu", "blender"], default="cpu")
    p = sub.add_parser("catalog", help="Find a technique by ID, name or creative intent")
    p.add_argument("query", nargs="?", default="")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("init", help="Create an editable shot.json")
    p.add_argument("directory", type=Path)
    base = p.add_mutually_exclusive_group()
    base.add_argument("--template", choices=TEMPLATES, default=TEMPLATES[0])
    base.add_argument("--use", help="Start with a shot or transition pair from the catalog")
    p.add_argument("--camera", help="Camera ID for the first shot")
    p.add_argument("--composition", help="Composition ID for the first shot")
    for cmd, desc in [
        ("validate", "Check a project without rendering"),
        ("check", "Decode a movie and compare it to its project"),
        ("render", "Export the project to MP4"),
    ]:
        p = sub.add_parser(cmd, help=desc)
        p.add_argument("project", type=Path, help="shot.json or its parent folder")
        p.add_argument(
            "--python",
            action="store_true",
            help="Execute a trusted .py file exporting project = Project(...)",
        )
        if cmd == "validate":
            p.add_argument(
                "--visibility-group",
                action="append",
                type=int,
                default=[],
                help="Measure visibility of a group on every frame. Repeat for a union",
            )
            p.add_argument(
                "--allow-occlusion",
                action="append",
                default=[],
                metavar="FIRST:LAST",
                help="Allow full occlusion on inclusive zero-based output frames",
            )
            p.add_argument("--strict", action="store_true", help="Exit 1 on warnings")
        if cmd == "check":
            p.add_argument("movie", type=Path)
        if cmd == "render":
            p.add_argument("-o", "--out", required=True, type=Path)
            p.add_argument("--backend", choices=["cpu", "workbench"], default="cpu")
            p.add_argument("--style", choices=sorted(STYLES), default="poster")
            p.add_argument("--preset", choices=sorted(QUALITY), default="preview")
            p.add_argument("--light", choices=["flat", "studio", "matcap"], default="flat")
            p.add_argument("--vignette", type=float, default=0)
            p.add_argument("--audio", type=Path)
    return cli


def show(data):
    print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))


def read_input(args):
    src = args.project
    if args.python:
        if src.suffix != ".py" or not src.is_file():
            raise ValueError("--python requires a trusted .py file")
        project = runpy.run_path(str(src.resolve())).get("project")
        if not isinstance(project, Project):
            raise ValueError("The Python entry must define project = Project(...)")
        return project
    if src.suffix == ".py":
        raise ValueError("Pass --python only for a trusted script. JSON is the default")
    return load_project(src / "shot.json" if src.is_dir() else src)


def run(args, argv, inside_blender):
    if args.action == "blender":
        show(native.run(argv[1:], blender()))
        return 0
    if args.action == "schema":
        show(project_schema())
        return 0
    if args.action == "catalog":
        items = catalog(args.query)
        if not items:
            raise ValueError(f"No matches for {args.query!r}")
        if args.json:
            show([i.describe() for i in items])
        elif any(i.id == args.query for i in items):
            show(lookup(args.query).describe())
        else:
            for i in items:
                print(f"{i.id:30} {i.title}   {i.build.__doc__}")
        return 0
    if args.action == "doctor":
        env = dict(
            python=sys.executable,
            cxx=shutil.which(os.environ.get("CXX", "c++")),
            ffmpeg=shutil.which("ffmpeg"),
            ffprobe=shutil.which("ffprobe"),
            blender=blender(),
        )
        show(env)
        required = ("blender",) if args.route == "blender" else ("cxx", "ffmpeg", "ffprobe")
        return int(not all(env[k] for k in required))
    if args.action == "init":
        data = template(args.template)
        if args.use:
            data["shots"] = lookup(args.use).shots()
        for k in ["camera", "composition"]:
            if value := getattr(args, k):
                data["shots"][0][k] = {"use": value}
        for shot in data["shots"]:
            for field in ("camera", "composition", "motion", "rhythm", "transition"):
                if field in shot:
                    block = shot[field]
                    for key, meta in lookup(block["use"]).parameters().items():
                        if "default" in meta:
                            block.setdefault(key, meta["default"])
        compile_project(data).validate()
        dst = args.directory / "shot.json"
        dst.parent.mkdir(exist_ok=True, parents=True)
        with dst.open("x", encoding="utf8") as f:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print(dst)
        return 0
    if args.action == "render" and args.backend == "workbench" and not inside_blender:
        if args.style == "silhouette":
            raise ValueError("Directed seams require --backend cpu")
        # A Python project can have side effects. Execute it only in Blender.
        if not args.python:
            read_input(args).validate()
        binary = blender()
        if not binary:
            raise ValueError("Set BLENDER to the Blender executable")
        script = Path(__file__).with_name("blender_cli.py")
        return subprocess.call(
            [
                binary,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(script),
                "--",
                *argv,
            ]
        )
    project = read_input(args)
    if args.action == "validate":
        report = project.validate(
            visibility_groups=args.visibility_group,
            allow_occlusion=intervals(args.allow_occlusion),
        )
        show(report)
        return int(args.strict and bool(report["warnings"]))
    if args.action == "check":
        result = check_movie(project, args.movie)
        show(result)
        return int(bool(result["errors"]))
    print(
        project.render(
            args.out,
            backend=args.backend,
            style=args.style,
            preset=args.preset,
            light=args.light,
            vignette=args.vignette,
            audio=args.audio,
        )
    )
    return 0


def main(argv=None, *, inside_blender=False):
    argv = sys.argv[1:] if argv is None else argv
    args = parser().parse_args(argv)
    try:
        return run(args, argv, inside_blender)
    except (
        OSError,
        ValueError,
        RuntimeError,
        OverflowError,
        subprocess.CalledProcessError,
    ) as e:
        print(f"inkbeat: {e}", file=sys.stderr)
        return 2
