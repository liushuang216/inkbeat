import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from examples import match_cut
from inkbeat import Camera, Clock, move, rotate, scale, track
from inkbeat.portable import Mesh, Scene, SilhouetteRenderer, box


class MotionTests(unittest.TestCase):
    def test_camera_anchor_and_round_trip(self):
        aim = [1, -2, 3]
        c = Camera(aim, az=23, el=89, roll=-17, anchor=(0.18, 0.82), aspect=1.25)
        np.testing.assert_allclose(c.project(aim), (0.18, 0.82, c.distance))
        p = [0.4, 1.7, 1.6]
        np.testing.assert_allclose(c.unproject(*c.project(p)), p, atol=1e-10)

    def test_match_cut_same_pixels(self):
        old, p, _ = match_cut.pendulum(4)
        a = Scene(old).add(match_cut.circle, match_cut.facing(old, p) @ scale(match_cut.radius))
        b = match_cut.shot(4)
        r = SilhouetteRenderer(320, 180)
        frame = r.render(a)
        self.assertGreater(np.sum(frame == 0), 3000)
        np.testing.assert_array_equal(frame, r.render(b))

    def test_clock_does_not_accumulate_rounding(self):
        c = Clock(138, 60)
        for beat in range(501):
            self.assertLessEqual(abs(c.beat(c.frame(beat)) - beat), 0.5 * c.beat(1) + 1e-10)

    def test_track(self):
        keys = [(0, 1, -1), (0.7, 3, 4), (2, 3, 5)]
        for b, expected in [(-1, [1, -1]), (0.7, [3, 4]), (3, [3, 5])]:
            np.testing.assert_allclose(track(b, keys), expected)
        with self.assertRaises(ValueError):
            track(0, [(0, 1), (0, 2)])

    def test_transform_order(self):
        m = move(1, 2, 0) @ rotate(z=90) @ scale(2)
        np.testing.assert_allclose(m @ [1, 0, 0, 1], [1, 4, 0, 1])


class RasterTests(unittest.TestCase):
    def setUp(self):
        self.cam = Camera(span=4, aspect=1, lens=36)
        self.r = SilhouetteRenderer(96, 96, ss=1, pen=2)
        self.mesh = box()

    def pair(self, lines=(), paper=(), reverse=False):
        s = Scene(self.cam, lines=lines, paper=paper)
        objects = [(scale(2.5), 1), (move(0, -1.6, 0) @ scale(0.5), 2)]
        for m, g in objects[::-1] if reverse else objects:
            s.add(self.mesh, m, g)
        return self.r.render(s)

    def test_only_mark_requested_depth_order(self):
        plain = self.pair()
        outlined = self.pair([(1, 2)])
        self.assertGreater(np.sum(outlined > plain), 50)
        self.assertEqual(outlined[48, 48], 0)
        np.testing.assert_array_equal(plain, self.pair([(2, 1)]))
        np.testing.assert_array_equal(outlined, self.pair([(1, 2)], reverse=True))

    def test_paper_writes_depth(self):
        a = self.pair(paper=[2])
        self.assertEqual(a[48, 48], 255)
        self.assertEqual(a[48, 70], 0)
        np.testing.assert_array_equal(a, self.pair(paper=[2], reverse=True))

    def test_inversion_and_sampling(self):
        s = Scene(self.cam).add(self.mesh, rotate(y=13))
        r = SilhouetteRenderer(96, 96, ss=3)
        a = r.render(s)
        self.assertTrue(np.any((a > 0) & (a < 255)))
        s.invert = True
        np.testing.assert_array_equal(255 - a, r.render(s))

    def test_near_plane(self):
        r = SilhouetteRenderer(96, 96, ss=1, near=0.5)
        for y in (-4.5, -3.5):
            tri = Mesh([[-0.2, -3, -0.2], [0.2, -3, -0.2], [0, y, 0.3]], [[0, 1, 2]])
            img = r.render(Scene(self.cam).add(tri))
            self.assertTrue(0 < np.sum(img == 0) < 96 * 96 // 2)
        self.assertTrue(np.all(r.render(Scene(self.cam).add(self.mesh, move(0, -6))) == 255))

    def test_input_validation(self):
        for f in ([[0, 0, -1]], [[0, 0, 1]], [[0, 0, 0.1]]):
            with self.assertRaises(ValueError):
                Mesh([[0, 1, 0]], f)
        with self.assertRaises(ValueError):
            Scene().add(self.mesh, group=256)
        with self.assertRaises(ValueError):
            self.r.render(Scene())

    def test_mesh_round_trip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "mesh.npz"
            np.savez(path, vertices=self.mesh.vertices, faces=self.mesh.faces)
            copy = Mesh.load(path)
            np.testing.assert_array_equal(copy.faces, self.mesh.faces)
            np.testing.assert_array_equal(copy.vertices, self.mesh.vertices)
