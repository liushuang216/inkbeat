"""Physical invariants, timing, recipe validation and output boundaries."""

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import numpy as np

import inkbeat as ib
from inkbeat import Target, camera, composition, portable
from inkbeat.cli import main
from inkbeat.projects.schema import project_schema
from inkbeat.rendering import renderer
from inkbeat.rendering.review import check_movie


class CameraTests(unittest.TestCase):
    def test_all_camera_composition_pairs_and_approach_direction(self):
        cameras = [m for m in ib.catalog() if m.id.startswith("camera/")]
        frames = [m for m in ib.catalog() if m.id.startswith("composition/")]
        self.assertEqual((len(cameras), len(frames)), (15, 10))
        for move in cameras:
            for frame in frames:
                with self.subTest(camera=move.id, composition=frame.id):
                    path = move.build(framing=frame.build())
                    for aspect in (16 / 9, 9 / 16):
                        samples = [path(t, aspect=aspect) for t in range(9)]
                        self.assertTrue(all(np.isfinite(c.view).all() for c in samples))
                        delta = np.diff([c.distance for c in samples])
                        if move.id in {"camera/dolly-in", "camera/arc-in"}:
                            self.assertTrue(np.all(delta < 0))
                        if move.id == "camera/dolly-out":
                            self.assertTrue(np.all(delta > 0))
        path = camera.dolly_in(framing=composition.medium(), end_fill=0.25)
        self.assertGreater(path(8).distance, path(0).distance)

    def test_dolly_zoom_locks_anchor_and_size_while_depth_changes(self):
        subject = Target((1.2, -0.2, 0.3), 2)
        for aspect in [16 / 9, 1, 9 / 16]:
            framing = composition.thirds()
            path = camera.dolly_zoom(subject, duration=4, framing=framing, lens=35, end_lens=70)
            widths = []
            for t in np.linspace(0, 4, 61):
                c = path(t, aspect=aspect)
                p = np.asarray(subject.center)
                np.testing.assert_allclose(c.project(p)[:2], framing.anchor, atol=1e-12)
                w = c.project(p + [1, 0, 0])[0] - c.project(p - [1, 0, 0])[0]
                self.assertAlmostEqual(w * max(1, aspect), framing.fill)
                widths.append(c.project(p + [1, 7, 0])[0] - c.project(p + [-1, 7, 0])[0])
            self.assertTrue(np.all(np.diff(widths) > 0))
            self.assertAlmostEqual(path(4).distance, 2 * path(0).distance)

    def test_nodal_zoom_and_pan_vs_dolly(self):
        for factory in (camera.zoom, camera.whip_pan):
            path = factory(framing=composition.thirds())
            for t in (1.0, 4.0, 8.0):
                np.testing.assert_allclose(path(0).eye, path(t).eye, atol=1e-12)
        path = camera.dolly_in()
        self.assertEqual(path(0).lens, path(8).lens)
        self.assertGreater(path(0).distance, path(8).distance)
        track = camera.still()
        np.testing.assert_allclose(
            track(1, target=(1, 4, 5)).project((1, 4, 5))[:2], [0.5, 0.5]
        )

    def test_all_presets_are_seekable_and_executable(self):
        ids = [e.id for e in ib.catalog()]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(ib.catalog("希区柯克")[0].id, "camera/dolly-zoom")
        for entry in ib.catalog():
            with self.subTest(entry.id):
                meta = entry.describe()
                self.assertTrue(meta["avoid"] and meta["intent"] and meta["check"])
                data = {"version": 1, "size": [180, 320], "shots": meta["shots"]}
                project = portable.compile_project(data)
                self.assertEqual(project.validate()["frames"], 96)
                a = project(3.2)
                project(7.4)
                b = project(3.2)
                np.testing.assert_array_equal(a.camera.view, b.camera.view)
                self.assertTrue(np.isfinite(a.camera.view).all())
                self.assertAlmostEqual(a.camera.aspect, 9 / 16)
                self.assertTrue(Path(meta["preview"]).is_file())

    def test_reveal_matches_camera_and_geometry_on_both_cuts(self):
        p = portable.compile_project(portable.template("reveal"))
        self.assertEqual(p.frames, 192)
        for a, b in zip(p.build.shots[:-1], p.build.shots[1:], strict=True):
            outgoing, incoming = a.build(b.start), p(b.start)
            np.testing.assert_allclose(outgoing.camera.view, incoming.camera.view, atol=1e-10)
            self.assertAlmostEqual(outgoing.camera.lens, incoming.camera.lens)
            for m, n in zip(outgoing.instances, incoming.instances, strict=True):
                np.testing.assert_allclose(m.transform, n.transform, atol=1e-10)

    def test_timing_and_nonfinite_inputs(self):
        retime = ib.rhythm.impact_hold(duration=8, at=0.5, hold=0.25)
        self.assertEqual(retime(4), retime(6))
        self.assertEqual(retime(8), 8)
        with self.assertRaises(ValueError):
            ib.rhythm.impact_hold(duration=8, at=0.9, hold=0.2)
        for invalid in [float("nan"), float("inf"), False, -5, 0]:
            with self.assertRaises(ValueError):
                camera.dolly_zoom(duration=invalid)
            with self.assertRaises(ValueError):
                camera.dolly_zoom(end_lens=invalid)

    def test_rejects_invalid_shots_with_paths(self):
        for field, value in [
            ("foo", 1),
            ("beats", True),
            ("beats", 0),
            ("camera", None),
            ("motion", {"use": "camera/still"}),
            ("camera", {"use": "camera/zoom", "len": 5}),
            ("camera", {"use": "camera/still", "target": "__import__"}),
            ("camera", {"use": "camera/dolly-zoom", "lens": float("nan")}),
            ("camera", {"use": "camera/still", "az": True}),
            ("composition", {"use": "composition/thirds", "x": 1.2}),
        ]:
            data = portable.template()
            data["shots"][0][field] = value
            with (
                self.subTest(field=field, value=value),
                self.assertRaisesRegex(ValueError, r"shots\[0\]"),
            ):
                portable.compile_project(data)
        for update in [
            dict(version=2),
            dict(shots=[]),
            dict(size=[3, 4]),
            dict(fps=True),
            dict(mesh="../bad.npz"),
        ]:
            with self.assertRaises(ValueError):
                portable.compile_project({**portable.template(), **update})

    def test_schema_and_catalog_agree(self):
        entries = project_schema()["properties"]["shots"]["items"]["properties"]
        for item in ib.catalog():
            kind = item.id.split("/")[0]
            schema = next(
                x for x in entries[kind]["oneOf"] if x["properties"]["use"]["const"] == item.id
            )
            self.assertFalse(schema["additionalProperties"])
            self.assertEqual(
                set(schema["properties"]) - {"use"}, set(item.describe()["parameters"])
            )

    def test_external_mesh_relative_to_project(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            v = portable.box()
            np.savez(root / "hero.npz", vertices=v.vertices + 20, faces=v.faces)
            src = root / "shot.json"
            src.write_text(json.dumps({**portable.template(), "mesh": "hero.npz"}))
            hero = list(portable.load_project(src)(0).instances)[-1]
            np.testing.assert_allclose(hero.mesh.vertices, v.vertices * 2)
            src.write_text('{"version":1,"version":2}')
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                portable.load_project(src)

    def test_python_entry_is_explicit(self):
        with (
            tempfile.TemporaryDirectory() as d,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            entry = Path(d) / "entry.py"
            entry.write_text("raise AssertionError('unexpected execution')")
            self.assertEqual(main(["validate", str(entry)]), 2)
            entry.write_text("project=None")
            self.assertEqual(main(["validate", "--python", str(entry)]), 2)
            self.assertEqual(main(["validate", "--python", "examples/lens_study.py"]), 0)

    def test_preflight_without_blender_and_safe_init(self):
        with (
            tempfile.TemporaryDirectory() as d,
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(main(["init", d, "--use", "motion/hover"]), 0)
            path = Path(d) / "shot.json"
            initial = path.read_bytes()
            self.assertEqual(main(["init", d]), 2)
            self.assertEqual(initial, path.read_bytes())
            self.assertEqual(main(["validate", d]), 0)
            path.write_text('{"version":0}')
            with patch("inkbeat.cli.subprocess.call") as call:
                self.assertEqual(
                    main(["render", d, "--backend", "workbench", "-o", "x.mp4"]), 2
                )
                call.assert_not_called()


class OutputTests(unittest.TestCase):
    def test_color_depth_post_and_backend_limits(self):
        s = portable.Scene().add(portable.box(), group=2)
        for preset in ["draft", "preview"]:
            r = renderer(128, 72, preset=preset)
            image = r.render(s)
            self.assertEqual(image.shape, (72, 128, 3))
            self.assertEqual(image[36, 64].tolist(), [255, 112, 84])
            depth, labels = r.visibility(s)
            self.assertGreater(depth[36 * r.ss, 64 * r.ss], 0)
            self.assertEqual(labels[36 * r.ss, 64 * r.ss], 2)
            self.assertEqual(renderer(128, 72, falloff=1).render(s)[0, 0].sum(), 0)
        for config in [
            dict(backend="workbench", style="silhouette"),
            dict(light="studio"),
            dict(preset="bogus"),
            dict(falloff=1.2),
        ]:
            with self.assertRaises(ValueError):
                renderer(128, 72, **config)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
    def test_smooth_samples_decode_and_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            data = portable.template()
            data.update(size=[160, 90], fps=8)
            data["shots"][0]["beats"] = 1
            project = portable.compile_project(data)
            movie = project.render(Path(folder) / "smooth.mp4", preset="smooth")
            self.assertFalse(check_movie(project, movie)["errors"])
            self.assertTrue(
                check_movie(portable.compile_project(portable.template()), movie)["errors"]
            )
