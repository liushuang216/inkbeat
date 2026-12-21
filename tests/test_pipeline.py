"""Public boundaries between shot selection, the scene and video encoding."""

import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import inkbeat
from examples import match_cut
from inkbeat import (
    Camera,
    Clock,
    Director,
    Renderer,
    Scene,
    Shot,
    box,
    motion,
    move,
    render,
    video,
)
from inkbeat.renderers import SilhouetteRenderer, WorkbenchRenderer


class DirectorTests(unittest.TestCase):
    def test_lookup_is_random_access_and_preserves_absolute_time(self):
        seen = []

        def build(beat):
            seen.append(beat)
            return Scene()

        reel = Director(Shot("hold", 0, build), Shot("release", 2.25, build))
        self.assertEqual(reel.at(2.25).name, "release")
        self.assertEqual(reel.at(2.2499).name, "hold")
        self.assertEqual(reel.at(17).name, "release")
        self.assertEqual(seen, [])
        for b in (2.25, 0, 2.5):
            self.assertIsInstance(reel(b), Scene)
        self.assertEqual(seen, [2.25, 0, 2.5])
        for b in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                reel.at(b)

    def test_invalid_edits(self):
        first = Shot("a", 0, match_cut.swing)
        second = Shot("b", 1, match_cut.sunrise)
        for shots in [
            (),
            (second,),
            (first, Shot("a", 1, Scene)),
            (first, first),
            (first, second, Shot("c", 0.5, Scene)),
        ]:
            with self.assertRaises(ValueError):
                Director(*shots)

    def test_handoff_uses_the_actual_outgoing_shot(self):
        r = Renderer(320, 180)
        self.assertEqual(match_cut.shot.at(4).name, "sunrise")
        np.testing.assert_array_equal(r.render(match_cut.swing(4)), r.render(match_cut.shot(4)))


class InterfaceTests(unittest.TestCase):
    def test_old_imports_are_the_same_objects(self):
        self.assertIs(inkbeat.Renderer, SilhouetteRenderer)
        self.assertIs(render.Renderer, Renderer)
        self.assertIs(render.Scene, Scene)
        for name in ("Camera", "Clock", "move", "rotate", "scale", "track"):
            self.assertIs(getattr(inkbeat, name), getattr(motion, name))

    def test_public_instances_share_geometry_and_snapshot_transform(self):
        mesh = box()
        transform = move(1, 2, 3)
        s = Scene().add(mesh, transform, 3).add(mesh)
        transform[0, 3] = 99
        a, b = s.instances
        self.assertIs(a.mesh, b.mesh)
        self.assertEqual(a.group, 3)
        self.assertEqual(a.transform[0, 3], 1)
        self.assertFalse(a.transform.flags.writeable)
        self.assertEqual(len(list(s.instances)), 2)

    def test_workbench_is_optional_and_configurable_without_bpy(self):
        self.assertEqual(WorkbenchRenderer().pixel_format, "rgb24")
        for kwargs in ({"light": "other"}, {"palette": {1: (1, 0, 2)}}, {"near": 0}):
            with self.assertRaises(ValueError):
                WorkbenchRenderer(**kwargs)
        with self.assertRaisesRegex(ValueError, "aspect"):
            WorkbenchRenderer().render(Scene(Camera(aspect=1)))


class SolidRed:
    """An RGB backend that needs neither Blender nor the native library."""

    width = 32
    height = 18
    pixel_format = "rgb24"

    def render(self, scene):
        return np.full((self.height, self.width, 3), [230, 16, 16], np.uint8)


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
class EncodingTests(unittest.TestCase):
    def test_rgb_sampling_and_frame_size(self):
        with TemporaryDirectory() as tmp:
            file = video(
                Path(tmp) / "rgb.mp4",
                SolidRed(),
                lambda b: Scene(),
                beats=1,
                clock=Clock(120, 8),
                samples=3,
            )
            raw = subprocess.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-i",
                    str(file),
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "pipe:1",
                ]
            )
            rgb = np.frombuffer(raw, np.uint8).reshape(4, 18, 32, 3)
            self.assertTrue((rgb[..., 0] > 200).all())
            self.assertTrue((rgb[..., 1:] < 40).all())

    def test_invalid_backend_does_not_replace_previous_file(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "prev.mp4"
            path.write_bytes(b"previous")
            for image in (np.zeros((18, 32), np.uint8), np.zeros((18, 32, 3), np.float32)):
                backend = SolidRed()
                backend.render = lambda s, img=image: img
                with self.assertRaisesRegex(ValueError, "uint8 renderer frame"):
                    video(path, backend, lambda b: Scene(), beats=1)
                self.assertEqual(path.read_bytes(), b"previous")
