import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from inkbeat import Target, catalog, composition, native
from inkbeat.blender_cli import parser
from inkbeat.cinematography.sequence import Sequence, segments


class SequenceTests(unittest.TestCase):
    def test_mixed_timing_follow_and_joins(self):
        target = Target((4, 2, 1), 1.8)
        moves = [
            dict(camera="arc-in", duration="3b", lens=28, az=-135, degrees=45, end_fill=0.75),
            dict(camera="dolly-zoom", duration="1s", end_lens=85),
            dict(camera="dolly-out", duration="1b", end_fill=0.48),
        ]
        for aspect in (16 / 9, 9 / 16):
            path = Sequence(
                moves, target=target, framing=composition.thirds(), aspect=aspect, bpm=90
            )
            self.assertEqual(path.starts, [0, 3, 4.5])
            self.assertEqual(path.duration, 5.5)
            for beat in (3, 4.5):
                before = path(beat - 1e-7, aspect=aspect)
                after = path(beat, aspect=aspect)
                np.testing.assert_allclose(before.view, after.view, atol=1e-10)
                self.assertAlmostEqual(before.lens, after.lens)
            for beat, fill in ((0, 0.48), (3, 0.75), (3.5, 0.75), (4.5, 0.75), (5.5, 0.48)):
                center = (0, beat, -2)
                cam = path(beat, aspect=aspect, target=center)
                x, y, depth = cam.project(center)
                np.testing.assert_allclose((x, y), (1 / 3, 1 / 3))
                self.assertAlmostEqual(
                    target.diameter * max(1, aspect) * cam.lens / 36 / depth, fill
                )
            self.assertEqual(path(5.5, aspect=aspect).lens, 85)

    def test_presets_pick_up_rotated_camera(self):
        for technique in catalog("camera/"):
            with self.subTest(preset=technique.id):
                seq = Sequence(
                    [
                        dict(camera="orbit", duration="1b", degrees=160, el=-15, lens=46),
                        dict(camera=technique.id, duration="1b"),
                    ],
                    target=Target(),
                    framing=composition.full(),
                    aspect=1.25,
                )
                before, after = (seq(t, aspect=1.25) for t in (1 - 1e-7, 1))
                np.testing.assert_allclose(before.view, after.view, atol=1e-10)
                self.assertAlmostEqual(before.lens, after.lens)
                if technique.id == "camera/dutch-angle":
                    self.assertFalse(np.allclose(after.axes, seq(2, aspect=1.25).axes))

    def test_invalid_sequence(self):
        first = dict(camera="orbit", duration="2b")
        for bad in (
            [],
            {},
            [None],
            [dict(camera="orbit")],
            [dict(camera="composition/center", duration="2s")],
            [first, dict(first, lens=100)],
            [dict(first, bogus=1)],
            [dict(first, duration="-1s")],
            [dict(first, duration="2")],
            [dict(first, degrees=float("nan"))],
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                segments(bad, 120)

    def test_only_explicit_overrides_and_safe_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scene = root / "scene.blend"
            scene.touch()
            recipe = root / "moves.json"
            recipe.write_text(json.dumps([dict(camera="orbit", duration="2s")]))

            def args(command, *options):
                return native.request(
                    parser().parse_args(
                        [command, str(scene), "-o", str(root / "new.blend"), *options]
                    )
                )

            base = [
                "--camera",
                "orbit",
                "--target",
                "Actor",
                "--lens",
                "28",
                "--degrees",
                "100",
                "--composition",
                "thirds-left",
            ]
            saved = args("apply", *base, "--range", "0:47")
            original = deepcopy(saved)
            changed = native.update_take(
                saved, args("update", "--shot", "Hero", "--degrees", "90", "--fill", "0.6")
            )
            self.assertEqual(changed["camera"], dict(use="camera/orbit", lens=28, degrees=90))
            self.assertEqual(changed["composition"]["x"], 1 / 3)
            self.assertEqual(changed["composition"]["fill"], 0.6)
            self.assertEqual(saved, original)
            for extra in (
                ["--range", "0:20", "--start", "1"],
                ["--range", "0:20", "--animation", "loop"],
                ["--range", "3:1"],
                ["--range", "0:19", "--duration", "1s"],
            ):
                with self.assertRaises(ValueError):
                    args("apply", *base, *extra)
            seq = args("apply", "--target", "Actor", "--sequence", str(recipe))
            with self.assertRaisesRegex(ValueError, "--segment"):
                native.update_take(seq, args("update", "--shot", "Hero", "--lens", "35"))
            with self.assertRaisesRegex(ValueError, "--sequence"):
                args(
                    "apply", "--target", "Actor", "--sequence", str(recipe), "--duration", "3s"
                )
