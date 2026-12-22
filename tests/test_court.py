"""Optical and timeline invariants of the native gallery. No Blender required."""

import unittest

import numpy as np

from examples.court_edits import director
from examples.court_gallery import check_plan, moves, plans
from examples.court_study import studies
from inkbeat import catalog, lookup
from inkbeat.portable import Project


class CourtGalleryTests(unittest.TestCase):
    def test_each_clip_has_its_own_callable_plan(self):
        book = plans()
        self.assertEqual(len(book), 32)
        for item in catalog():
            with self.subTest(key=item.id):
                plan = book[item.id]
                self.assertEqual(plan[item.id.split("/")[0]]["use"], item.id)
                check_plan(item.id, plan)
                if "camera" in plan:
                    path = moves(plan)
                    self.assertEqual(path.duration, 8)
                    for t in (0, 2, 4, 6, 8):
                        self.assertTrue(np.isfinite(path(t).view).all())
                        self.assertGreater(path(t).eye[2], 0)

    def test_plan_copies_and_validation(self):
        plan = plans()["camera/orbit"]
        plan["camera"]["degrees"] = 90
        check_plan("camera/orbit", plan)
        self.assertEqual(lookup("camera/orbit").describe()["court"]["camera"]["degrees"], 162)
        plan["camera"]["use"] = "camera/zoom"
        with self.assertRaises(ValueError):
            check_plan("camera/orbit", plan)

    def test_dolly_moves_and_static_zoom_does_not(self):
        book = plans()
        push = moves(book["camera/dolly-in"])
        zoom = moves(book["camera/zoom"])
        self.assertGreater(push(8).eye[1], push(0).eye[1])
        np.testing.assert_allclose(zoom(8).eye, zoom(0).eye)
        self.assertGreater(zoom(8).lens, zoom(0).lens)

    def test_matching_cuts_and_shared_action(self):
        order = ["projection", "motion", "occlusion", "whip-pan"]
        book = plans()
        edits = [director(book["transition/" + k], 1.3557) for k in order]
        for i, edit in enumerate(edits):
            info = Project(edit, beats=8).edits()[0]
            self.assertEqual(info["frame"], 48)
            if i < 2:
                self.assertLess(info["center_error_px"], 0.001)
                self.assertLess(info["diameter_error_px"], 0.001)
            if i == 1:
                self.assertLess(info["velocity_error_px_per_beat"], 0.001)
                self.assertGreater(np.linalg.norm(info["velocity_px_per_beat"]), 10)
            if i:
                a, b = edits[i - 1](6).camera, edit(2).camera
                np.testing.assert_allclose(a.view, b.view, atol=1e-8)
                self.assertAlmostEqual(a.lens, b.lens)

    def test_lens_study_uses_a_shared_start_and_continuous_reveal(self):
        study = studies()
        start = study["zoom"](0)
        for name in ["dolly-zoom", "zoom", "dolly-in"]:
            self.assertEqual(study[name](0).lens, 28)
            np.testing.assert_allclose(study[name](0).view, start.view)

        def width(cam):
            return cam.distance * 36 / cam.lens

        self.assertAlmostEqual(width(study["dolly-zoom"](8)), width(start))
        self.assertAlmostEqual(width(study["zoom"](8)), width(study["dolly-in"](8)))
        for cut in (6, 12):
            a = study["reveal"](cut - 1e-6)
            b = study["reveal"](cut)
            np.testing.assert_allclose(a.view, b.view, atol=1e-8)
            self.assertAlmostEqual(a.lens, b.lens)
