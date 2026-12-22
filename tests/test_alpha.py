import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from examples.occlusion_check import project
from inkbeat import catalog, move, native
from inkbeat.cli import main, parser
from inkbeat.portable import Project, Scene, box


class VisibilityTests(unittest.TestCase):
    def test_real_hidden_interval_and_exact_exemption(self):
        self.assertFalse(project.validate()["warnings"])
        report = project.validate(visibility_groups=[1], allow_occlusion=[(44, 52)])
        self.assertEqual(len(report["warnings"]), 2)
        view = report["visibility"]
        self.assertEqual(view["worst"]["visible"], 0)
        self.assertGreater(view["worst"]["projected"], 0)
        self.assertEqual(
            [(e["start"], e["end"], e["allowed"]) for e in view["events"]],
            [(43, 43, False), (44, 52, True), (53, 53, False)],
        )

    def test_no_group_is_different_from_offscreen(self):
        def build(t):
            scene = Scene().add(box(), move(100, 0, 0), 1)
            return scene.add(box(), group=2)

        clip = Project(build, beats=1, size=(64, 36))
        for group, reason in [(1, "outside_or_too_small"), (3, "group_missing")]:
            report = clip.validate(visibility_groups=[group], allow_occlusion=[(0, 11)])
            self.assertEqual(report["visibility"]["events"][0]["issue"], reason)
            self.assertTrue(report["warnings"])
        self.assertFalse(clip.validate(visibility_groups=[1, 2])["warnings"])
        for kw in [
            dict(visibility_groups=[0]),
            dict(allow_occlusion=[(0, 11)]),
            dict(visibility_groups=[2], allow_occlusion=[(-1, 5)]),
        ]:
            with self.assertRaises(ValueError):
                clip.validate(**kw)

    def test_cli_strict_status_and_accepted_range(self):
        args = [
            "validate",
            "--python",
            "examples/occlusion_check.py",
            "--visibility-group",
            "1",
            "--strict",
        ]
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(main(args), 1)
            self.assertEqual(main([*args, "--allow-occlusion", "43:53"]), 0)
            self.assertEqual(main([*args, "--allow-occlusion", "17:4"]), 2)


class FirstRunTests(unittest.TestCase):
    def test_kit_loads_without_portable_scene_or_renderer(self):
        from tools.package_alpha import ROOT, blender_kit

        with tempfile.TemporaryDirectory() as folder:
            kit = Path(folder) / "inkbeat"
            blender_kit(ROOT, kit)
            for path in ("renderers", "rendering", "mesh.py", "core.py", "portable.py"):
                self.assertFalse((kit / "inkbeat" / path).exists())
            # Isolated interpreter, with only the unpacked kit added to the search path.
            probe = """
import sys
sys.path.insert(0, sys.argv[1])
import inkbeat
from inkbeat import blender, blender_cli, native, _blender_scene
assert inkbeat.__file__.startswith(sys.argv[1])
assert inkbeat.catalog("希区柯克")[0].id == "camera/dolly-zoom"
assert blender_cli.parser().parse_args(["catalog"]).operation == "catalog"
"""
            subprocess.run(
                [sys.executable, "-I", "-c", probe, str(kit)], cwd=folder, check=True
            )

    def test_preview_accepts_only_new_movies_from_blend(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "take.blend"
            src.touch()
            model = src.with_suffix(".glb")
            model.touch()
            dst = src.with_suffix(".mp4")

            def request(scene, output, width):
                return native.request(
                    parser().parse_args(
                        [
                            "blender",
                            "preview",
                            str(scene),
                            "-o",
                            str(output),
                            "--width",
                            str(width),
                        ]
                    )
                )

            self.assertEqual(request(src, dst, 640)["engine"], "workbench")
            for bad in (63, 101, 4098):
                with self.assertRaises(ValueError):
                    request(src, dst, bad)
            with self.assertRaisesRegex(ValueError, "apply"):
                request(model, dst, 640)
            with self.assertRaisesRegex(ValueError, "mp4"):
                request(src, src.with_suffix(".avi"), 640)
            dst.touch()
            with self.assertRaisesRegex(ValueError, "protected"):
                request(src, dst, 640)

    def test_matching_presets_resolve_to_the_documented_factories(self):
        from inkbeat import lookup, matching

        for factory in (matching.projection, matching.motion):
            with self.subTest(factory=factory.__name__):
                item = lookup(f"transition/{factory.__name__}")
                self.assertIs(item.build, factory)
                self.assertEqual(item.build().name, factory.__name__)

    def test_camera_and_composition_defaults_and_native_options(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            scene = Path(folder) / "stage.blend"
            scene.touch()
            base = [
                "blender",
                "apply",
                str(scene),
                "--target",
                "演示人物",
                "--output",
                str(scene.with_name("preview.blend")),
            ]
            for technique in catalog():
                path = Path(folder) / technique.id
                self.assertEqual(main(["init", str(path), "--use", technique.id]), 0)
                if technique.id.startswith("camera/"):
                    keys = json.loads((path / "shot.json").read_text())["shots"][0]["camera"]
                    static = {k for k, v in technique.parameters().items() if "default" in v}
                    self.assertEqual(static, set(keys) - {"use"})
                    argv = base + [
                        "--camera",
                        technique.id,
                        "--composition",
                        "thirds-left",
                        "--duration",
                        "4s",
                        "--bpm",
                        "90",
                    ]
                    req = native.request(parser().parse_args(argv))
                    self.assertEqual(req["beats"], 6)
                    self.assertAlmostEqual(req["composition"]["x"], 1 / 3)
            for extra in [
                ["--degrees", "4"],
                ["--duration", "0s"],
                ["--duration", "4"],
                ["--output", str(scene)],
                ["--lens", "nan"],
                ["--composition", "camera/orbit"],
            ]:
                with self.subTest(extra=extra), self.assertRaises(ValueError):
                    native.request(parser().parse_args(base + ["--camera", "still", *extra]))

    def test_native_route_is_independent_of_cpu_tools(self):
        with (
            patch("inkbeat.cli.blender", return_value="/example/blender"),
            patch("inkbeat.cli.shutil.which", return_value=None),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(main(["doctor", "--for", "blender"]), 0)
            self.assertEqual(main(["doctor"]), 1)
