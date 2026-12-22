"""Command interface for a scene in Blender's own Python process."""

import json
import subprocess
import tempfile
from pathlib import Path

from .cinematography.sequence import duration_beats, segments
from .library import number, resolve
from .visibility import intervals

_CAMERA_ARGS = ("lens end_lens az el end_el degrees angle end_fill travel shake").split()
_FRAME_ARGS = ("fill", "x", "y")


def register(sub):
    commands = sub.add_subparsers(dest="operation", required=True)
    inspect = commands.add_parser("inspect", help="List targets and scene timing as JSON")
    inspect.add_argument("scene", type=Path, help="Trusted .blend scene or .glb asset")
    apply = commands.add_parser("apply", help="Add a camera to a take or timeline range")
    update = commands.add_parser(
        "update", help="Rebake an Inkbeat camera by name in a new copy"
    )
    update.add_argument("scene", type=Path)
    update.add_argument("-o", "--output", type=Path, required=True)
    update.add_argument("--shot", required=True, help="Camera object name from inspect")
    update.add_argument("--segment", type=int, help="1-based move to edit within a sequence")
    apply.add_argument("--name", help="Unique name for this new camera")
    mode = apply.add_mutually_exclusive_group()
    mode.add_argument(
        "--range", metavar="FIRST:LAST", help="Replace only these inclusive scene frames"
    )
    mode.add_argument(
        "--single-take",
        action="store_true",
        help="Allow removing camera bindings in a standalone take",
    )
    for command in (apply, update):
        preset = command.add_mutually_exclusive_group(required=command is apply)
        preset.add_argument("--camera", help="Camera ID, e.g. orbit or camera/orbit")
        preset.add_argument("--sequence", type=Path, help="JSON array of continuous moves")
        command.add_argument("--composition", help="Composition ID or thirds-left/right")
        command.add_argument("--tracking", choices=("auto", "fixed", "follow"))
        for arg in _CAMERA_ARGS + list(_FRAME_ARGS):
            command.add_argument("--" + arg.replace("_", "-"), type=float)
    apply.add_argument("scene", type=Path, help="Trusted .blend scene or .glb asset")
    apply.add_argument("-o", "--output", type=Path, required=True)
    subject = apply.add_mutually_exclusive_group(required=True)
    subject.add_argument("--target", help="Mesh, empty or armature object name")
    subject.add_argument("--collection", help="Measure all mesh objects in a collection")
    apply.add_argument("--bone", help="Pose bone on the target armature, requires --diameter")
    apply.add_argument(
        "--subject-mesh",
        action="append",
        default=[],
        help="Identify a visible subject mesh for render checks, in addition to the tracking reference for rays",
    )
    apply.add_argument("--diameter", type=float, help="Fixed reference size in scene units")
    apply.add_argument("--start", type=int, help="First native frame, default scene start")
    apply.add_argument("--duration", help="Duration in seconds (4s) or beats (8b)")
    apply.add_argument("--bpm", type=float, default=120)
    apply.add_argument(
        "--animation",
        choices=("warn", "keep", "trim", "loop"),
        default="warn",
        help="When a shot extends beyond the subject's animation, warn, keep, trim the shot or repeat a simple action",
    )
    apply.add_argument(
        "--root-bone",
        help="Accumulate this pose bone's ground displacement when looping a walk",
    )
    apply.add_argument(
        "--allow-occlusion",
        action="append",
        default=[],
        metavar="FIRST:LAST",
        help="Planned center obstruction, inclusive Blender frame numbers",
    )
    preview = commands.add_parser(
        "preview", help="Render the active camera to a new silent MP4"
    )
    preview.add_argument("scene", type=Path, help="Trusted .blend with a camera")
    preview.add_argument(
        "--range", metavar="FIRST:LAST", help="Preview only this inclusive range"
    )
    preview.add_argument("-o", "--output", type=Path, required=True)
    preview.add_argument(
        "--engine", choices=("workbench", "eevee", "cycles"), default="workbench"
    )
    preview.add_argument(
        "--width", type=int, default=640, help="Even output width, preserves aspect"
    )
    return commands


def spec(category, key, args, fields):
    options = {
        field: getattr(args, field) for field in fields if getattr(args, field) is not None
    }
    if category == "composition" and key in ("thirds-left", "thirds-right"):
        options.setdefault("x", 1 / 3 if key == "thirds-left" else 2 / 3)
        options.setdefault("y", 0.5)
        key = "thirds"
    return {"use": key if "/" in key else category + "/" + key, **options}


def frame_range(value):
    if value is None:
        return None
    first, last = intervals([value])[0]
    if first < 0 or last > 1048573:
        raise ValueError("Choose a range inside Blender's frame limits")
    return [first, last]


def tracking_mode(choice, camera):
    if choice in ("fixed", "follow"):
        return choice
    if choice != "auto":
        raise ValueError("Invalid tracking mode")
    locked = camera and camera["use"] in {"camera/still", "camera/zoom", "camera/whip-pan"}
    return "fixed" if locked else "follow"


def update_take(saved, changes):
    """Patch only explicitly provided fields. Recompile sequence joins after any change."""
    from copy import deepcopy

    take = deepcopy(saved)
    bpm = number(take["bpm"], "bpm", positive=True)
    index = changes["segment"]
    moves = take.get("sequence")
    camera = changes["preset"]
    options = changes["options"]
    if changes["sequence"] is not None:
        if index is not None or options:
            raise ValueError("Specify all moves in --sequence")
        moves = changes["sequence"]
    elif index is not None:
        if not moves or not 1 <= index <= len(moves):
            raise ValueError("--segment must identify an existing move, starting at 1")
        row = moves[index - 1]
        if camera and camera["use"].removeprefix("camera/") != row["camera"].removeprefix(
            "camera/"
        ):
            row = {"camera": camera["use"], "duration": row["duration"]}
        moves[index - 1] = {**row, **options}
    elif camera or not moves:
        moves = None
        old = take.get("camera")
        if old and camera and old["use"] == camera["use"]:
            camera = old
        take["camera"] = {**(camera or old), **options}
    elif options:
        raise ValueError("Choose --segment to edit parameters of a sequence")
    take["sequence"] = moves
    if moves is not None:
        take["camera"] = None
        take["beats"] = sum(d for d, _ in segments(moves, bpm))
    composition = changes["framing"] or take["composition"]
    if composition["use"] == take["composition"]["use"]:
        composition = {**take["composition"], **composition}
    take["composition"] = {**composition, **changes["frame_options"]}
    framing = resolve("composition", take["composition"])
    if moves is None:
        resolve("camera", take["camera"], duration=take["beats"], framing=framing)
    take["tracking"] = tracking_mode(changes["tracking"] or take["tracking"], take["camera"])
    return take


def request(args):
    src = args.scene.resolve(strict=True)
    if src.suffix.lower() not in (".blend", ".glb") or not src.is_file():
        raise ValueError("Supply an existing .blend or .glb file")
    data = {"scene": str(src), "operation": args.operation}
    if args.operation == "inspect":
        return data
    dst = args.output
    suffix = ".mp4" if args.operation == "preview" else ".blend"
    if dst.suffix.lower() != suffix or dst.exists() or dst.is_symlink():
        raise ValueError(f"Choose a new {suffix} output path. Existing files are protected")
    frames = frame_range(getattr(args, "range", None))
    if args.operation == "preview":
        if src.suffix.lower() != ".blend":
            raise ValueError("Run apply on the GLB first to create a camera and .blend")
        if not 64 <= args.width <= 4096 or args.width % 2:
            raise ValueError("Use an even preview width from 64 to 4096")
        return dict(
            data, output=str(dst.resolve()), engine=args.engine, width=args.width, frames=frames
        )
    moves = None
    if args.sequence is not None:
        moves = json.loads(args.sequence.read_text(encoding="utf8"))
        if not isinstance(moves, list):
            raise ValueError("--sequence expects a JSON array")
    options = {
        field: getattr(args, field)
        for field in _CAMERA_ARGS
        if getattr(args, field) is not None
    }
    if args.operation == "update":
        if src.suffix.lower() != ".blend":
            raise ValueError("Update requires a .blend with an Inkbeat camera")
        return dict(
            data,
            output=str(dst.resolve()),
            name=args.shot,
            segment=args.segment,
            preset=spec("camera", args.camera, args, ()) if args.camera else None,
            options=options,
            sequence=moves,
            tracking=args.tracking,
            framing=spec("composition", args.composition, args, ())
            if args.composition
            else None,
            frame_options={
                field: getattr(args, field)
                for field in _FRAME_ARGS
                if getattr(args, field) is not None
            },
        )
    if frames:
        if src.suffix.lower() != ".blend" or args.duration or args.start is not None:
            raise ValueError("--range requires a .blend and replaces --start and --duration")
        if args.animation in ("loop", "trim"):
            raise ValueError(
                "--range preserves the original animation and exact interval. Use warn or keep"
            )
    if args.name is not None and not args.name.strip():
        raise ValueError("Choose a nonempty camera name")
    if args.bone and not args.target:
        raise ValueError("--bone requires --target ARMATURE")
    if args.root_bone and args.animation != "loop":
        raise ValueError("--root-bone requires --animation loop")
    if args.diameter is not None:
        number(args.diameter, "diameter", positive=True)
    bpm = number(args.bpm, "bpm", positive=True)
    composition = spec("composition", args.composition or "center", args, _FRAME_ARGS)
    framing = resolve("composition", composition)
    if moves is not None:
        if options or args.duration or args.animation == "trim":
            raise ValueError(
                "Set timing and camera options inside --sequence. Trimming is not supported"
            )
        beats = sum(d for d, _ in segments(moves, bpm))
        camera = None
    else:
        beats = duration_beats(args.duration or "8b", bpm)
        camera = spec("camera", args.camera, args, _CAMERA_ARGS)
        resolve("camera", camera, duration=beats, framing=framing)
    data.update(
        name=args.name,
        frames=frames,
        single_take=args.single_take,
        sequence=moves,
        tracking=tracking_mode(args.tracking or "auto", camera),
        animation=args.animation,
        root_bone=args.root_bone,
        output=str(dst.resolve()),
        target=args.target,
        collection=args.collection,
        bone=args.bone,
        subject_meshes=args.subject_mesh,
        diameter=args.diameter,
        start=args.start,
        bpm=bpm,
        beats=beats,
        camera=camera,
        composition=composition,
        allowed=intervals(args.allow_occlusion),
    )
    return data


def run(argv, binary):
    """Keep Blender progress output separate from the CLI's JSON result."""
    if not binary:
        raise ValueError("Set BLENDER to the Blender executable")
    worker = Path(__file__).with_name("blender_cli.py")
    with tempfile.TemporaryDirectory(prefix="inkbeat-") as folder:
        report = Path(folder) / "report.json"
        task = subprocess.run(
            [
                binary,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(worker),
                "--",
                *argv,
                "--report",
                str(report),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf8",
            errors="replace",
        )
        if not report.is_file() or not report.stat().st_size:
            raise RuntimeError(f"Blender failed ({task.returncode}): {task.stdout[-1600:]}")
        result = json.loads(report.read_text(encoding="utf8"))
        if "error" in result:
            raise ValueError(result["error"])
        if task.returncode:
            raise RuntimeError(f"Blender failed ({task.returncode}): {task.stdout[-1600:]}")
        return result
