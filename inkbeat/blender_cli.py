"""Load only Inkbeat from a wheel or checkout, keeping Blender's own Python dependencies."""

import argparse
import json
import sys
from contextlib import nullcontext
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


def bootstrap():
    # The host venv may contain a NumPy extension for another Python ABI.
    # Never add its site-packages directory to Blender's sys.path.
    spec = spec_from_file_location("inkbeat", Path(__file__).resolve().with_name("__init__.py"))
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)


def parser():
    from inkbeat import __version__, native

    cli = argparse.ArgumentParser(
        prog="Inkbeat", description="Shoot a Blender scene or GLB model."
    )
    cli.add_argument("--version", action="version", version=f"Inkbeat {__version__}")
    commands = native.register(cli)
    commands.add_parser("doctor", help="Show the active Blender runtime")
    catalog = commands.add_parser("catalog", help="Find native cameras and compositions")
    catalog.add_argument("query", nargs="?", default="")
    for command in commands.choices.values():
        command.add_argument(
            "--report", type=Path, help="Write a new .json report for automation"
        )
    return cli


def dispatch(args):
    import bpy
    import numpy as np

    from inkbeat import __version__, catalog, native
    from inkbeat._blender_scene import execute

    if args.operation == "doctor":
        return dict(
            inkbeat=__version__,
            blender=bpy.app.version_string,
            python=sys.version.split()[0],
            numpy=np.__version__,
            binary=bpy.app.binary_path,
            movie_encoding=bpy.app.build_options.codec_ffmpeg,
        )
    if args.operation == "catalog":
        entries = [
            t for t in catalog(args.query) if t.id.startswith(("camera/", "composition/"))
        ]
        if not entries:
            raise ValueError(f"No camera or composition matches {args.query!r}")
        return [
            dict(
                id=t.id,
                title=t.title,
                intent=t.build.__doc__,
                parameters=t.parameters(),
                avoid=t.avoid,
                check=t.check,
            )
            for t in entries
        ]
    return execute(native.request(args))


def main(argv):
    # Blender can log on stdout during import. Agents should read the separate report.
    cli = parser()
    args = cli.parse_args(argv)
    if args.report:
        if args.report.suffix.lower() != ".json":
            cli.error("--report must be a new .json path")
        if args.report.exists() or args.report.is_symlink():
            cli.error("Choose a new --report path. Existing files are protected")
        args.report.parent.mkdir(parents=True, exist_ok=True)

    with (
        args.report.open("x", encoding="utf8")
        if args.report
        else nullcontext(sys.stdout) as out
    ):
        try:
            result = dispatch(args)
        except (OSError, ValueError, RuntimeError, OverflowError, AttributeError) as error:
            print(json.dumps({"error": str(error)}, ensure_ascii=False), file=out)
            if args.report:
                print(error, file=sys.stderr)
            raise SystemExit(2) from None
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False), file=out)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    bootstrap()
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if args and args[0] == "render" and Path(__file__).with_name("cli.py").is_file():
        from inkbeat.cli import main as render_cli

        if render_cli(args, inside_blender=True):
            raise RuntimeError("Inkbeat Workbench export failed")
    else:
        main(args or ["--help"])
