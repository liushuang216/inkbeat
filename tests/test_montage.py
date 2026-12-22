"""Shot-pair invariants including the physical instant on either side of an edit."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from inkbeat import Camera, Director, Shot, Target, matching, transitions
from inkbeat.cli import main
from inkbeat.editing.matching import screen_mark
from inkbeat.portable import Project, Scene, box, compile_project, template
from inkbeat.rendering import renderer


class CutTests(unittest.TestCase):
    def test_shutter_stays_in_current_shot(self):
        from inkbeat.rendering.video import _exposure

        project = compile_project(template("montage"))
        self.assertEqual(project.cut_beats, (6, 12, 18, 24))
        offsets = (-0.2, 0, 0.2)
        samples = _exposure(project.clock, 270, offsets, project.cut_beats)
        self.assertEqual(len(samples), 2)
        self.assertEqual(samples[0], 18)
        self.assertTrue(all(project.build.at(t).name == "propeller" for t in samples))
        self.assertEqual(len(_exposure(project.clock, 271, offsets, project.cut_beats)), 3)
        # Cut falls within the shutter of the final outgoing frame.
        self.assertEqual(len(_exposure(project.clock, 270, offsets, (18.01,))), 2)
        self.assertEqual(_exposure(project.clock, 270, (-0.2, 0.2), (17.99, 18.01)), [18])

    def test_projected_match_at_offset_and_release(self):
        for aspect in [16 / 9, 9 / 16]:

            def out(t, aspect=aspect):
                return Scene(
                    Camera(span=5, aspect=aspect, anchor=(0.62, 0.37)),
                    subject=Target((0.4 * t, 0.1 * t, 0), 0.69),
                ).add(box())

            def incoming(t, aspect=aspect):
                return Scene(
                    Camera(span=10, aspect=aspect, lens=70, roll=21, az=-50),
                    subject=Target((1, -1, 0.4 * t), 1.8),
                ).add(box())

            for method in (matching.projection, matching.motion):
                d = Director(
                    Shot("first", 0, out), Shot("second", 2, incoming, method(window=1))
                )
                self.assertIs(d.at(2), d.shots[1])
                np.testing.assert_allclose(screen_mark(out(2)), screen_mark(d(2)), atol=1e-10)
                if method == matching.motion:
                    h = 1e-5
                    v_left = (screen_mark(d(2)) - screen_mark(d(2 - h))) / h
                    v_right = (screen_mark(d(2 + h)) - screen_mark(d(2))) / h
                    np.testing.assert_allclose(v_left, v_right, atol=5e-5)
                np.testing.assert_array_equal(d(3).camera.view, incoming(3).camera.view)
                np.testing.assert_allclose(d(3 - 1e-5).camera.view, d(3).camera.view, atol=1e-8)
                view = d(2.4).camera.view
                d(1.4)
                np.testing.assert_array_equal(view, d(2.4).camera.view)

    def test_cover_is_full_without_mutating_source(self):
        for width, height in [(320, 180), (180, 320)]:
            a = Scene(Camera(roll=27, lens=36, aspect=width / height)).add(box())
            b = Scene(Camera(roll=-16, lens=80, aspect=width / height)).add(box(), group=4)
            d = Director(
                Shot("a", 0, lambda t, a=a: a),
                Shot("b", 2, lambda t, b=b: b, transitions.occlusion()),
            )
            r = renderer(width, height, preset="draft")
            np.testing.assert_array_equal(r.render(d.sample(0, 2)), r.render(d(2)))
            self.assertEqual(set(np.unique(r.visibility(d(2))[1])), {7, 9})
            self.assertEqual(len(list(a.instances)), 1)
            self.assertIs(d(1), a)
            self.assertIs(d(3), b)

    def test_pan_keeps_eyes_and_signed_speed(self):
        for sign in [-1, 1]:

            def wide(t):
                return Scene(Camera(lens=36)).add(box())

            def long(t):
                return Scene(Camera(lens=85)).add(box())

            d = Director(
                Shot("a", 0, wide),
                Shot("b", 2, long, transitions.whip_pan(window=2, travel=0.8 * sign)),
            )
            for beat, source in [(1.9, wide), (2.01, long)]:
                np.testing.assert_array_equal(d(beat).camera.eye, source(beat).camera.eye)

            def x(i, t, d=d):
                return d.sample(i, t).camera.project((0, 0, 0))[0]

            self.assertAlmostEqual(x(0, 2), 0.5 - 0.8 * sign)
            self.assertAlmostEqual(x(1, 2), 0.5 + 0.8 * sign)
            slope = x(0, 2) - x(0, 1.999)
            self.assertLess(slope * sign, 0)
            self.assertAlmostEqual(slope, x(1, 2.001) - x(1, 2))

    def test_invalid_edits(self):
        def build(t):
            return Scene().add(box())

        a = Shot("a", 0, build)
        with self.assertRaisesRegex(ValueError, "incoming"):
            Director(Shot("bad", 0, build, transitions.occlusion()))
        with self.assertRaisesRegex(ValueError, "subject"):
            Director(a, Shot("b", 1, build, matching.projection()))
        with self.assertRaisesRegex(ValueError, "overlap"):
            Director(
                a,
                Shot("b", 1, build, transitions.whip_pan()),
                Shot("c", 2, build, transitions.occlusion()),
            )
        with self.assertRaisesRegex(ValueError, "exceeds"):
            Project(Director(a, Shot("b", 1, build, transitions.occlusion())), 1.5)
        for method in (
            matching.projection,
            matching.motion,
            transitions.occlusion,
            transitions.whip_pan,
        ):
            with self.assertRaises(ValueError):
                method(window=0)
        with self.assertRaises(ValueError):
            transitions.whip_pan(travel=0)
        with self.assertRaises(ValueError):
            transitions.occlusion(direction=0)
        with self.assertRaises(ValueError):
            transitions.occlusion(group=256)

    def test_catalog_init_and_schema_validation(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            self.assertEqual(main(["init", d, "--use", "transition/motion"]), 0)
            data = json.loads((Path(d) / "shot.json").read_text())
            self.assertEqual(len(data["shots"]), 2)
            self.assertNotIn("transition", data["shots"][0])
            self.assertEqual(compile_project(data).frames, 96)
        data = template("montage")
        for key, value in [
            ("stage", "unknown"),
            ("camera", {"use": "camera/zoom"}),
            ("transition", {"use": "camera/still"}),
        ]:
            with self.assertRaisesRegex(ValueError, r"shots\[0\]"):
                compile_project({**data, "shots": [{**data["shots"][0], key: value}]})

    def test_fractional_cut_reports_first_incoming_frame(self):
        def build(t):
            return Scene(subject=Target()).add(box())

        project = Project(
            Director(Shot("a", 0, build), Shot("b", 2.01, build, matching.projection())), 4
        )
        frame = project.validate()["edits"][0]["frame"]
        self.assertEqual(frame, 25)
        self.assertEqual(project.build.at(project.clock.beat(frame - 1)).name, "a")
        self.assertEqual(project.build.at(project.clock.beat(frame)).name, "b")

    def test_whole_wheel_matches_propeller_at_cut(self):
        # A matching pin velocity alone can hide a cut across the entire frame.
        for w, h in [(320, 180), (180, 320), (420, 180)]:
            data = template("montage")
            data["size"] = [w, h]
            director = compile_project(data).build
            cut = director.shots[3].start
            for style in ("poster", "silhouette"):
                with self.subTest(size=(w, h), style=style):
                    r = renderer(w, h, style=style)
                    left = r.render(director.sample(2, cut))
                    right = r.render(director(cut))
                    self.assertGreater(np.ptp(left), 150)
                    # Tolerate subpixel rasterization along the silhouette.
                    self.assertLess(np.abs(left.astype(float) - right).mean(), 0.05)

    def test_both_painted_blade_tips_rotate_through_cut(self):
        data = template("montage")
        data["size"] = [480, 270]
        project = compile_project(data)
        r = renderer(*project.size, preset="draft")
        y, x = np.indices((270, 480))
        z = (134.5 - y) + 1j * (x - 239.5)
        angles = []
        for frame in range(267, 274):
            scene = project(project.clock.beat(frame))
            labels = r.visibility(scene)[1]
            # Gold stripes on the two tips, excluding the stationary hub.
            tips = z[(labels == 50) & (np.abs(z) > 75)]
            self.assertGreater(tips.size, 350)
            self.assertLess(abs(tips.mean()), 1)
            # Squaring merges diametrically opposite directions.
            angles.append(np.angle(np.mean(tips**2)))
        # One revolution per second at 30 fps, without a phase jump or reversal.
        increments = np.diff(np.unwrap(angles)) / 2
        np.testing.assert_allclose(increments, 2 * np.pi / 30, atol=0.02)

    def test_cue_sheet(self):
        p = compile_project(template("montage"))
        report = p.validate()
        self.assertEqual(report["frames"], 450)
        self.assertEqual([e["frame"] for e in report["edits"]], [90, 180, 270, 360])
        self.assertLess(report["edits"][0]["center_error_px"], 0.01)
        self.assertLess(report["edits"][2]["velocity_error_px_per_beat"], 0.01)
        self.assertGreater(np.linalg.norm(report["edits"][2]["velocity_px_per_beat"]), 400)
