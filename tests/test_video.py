import json
import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.basic import shot
from examples.sound import score
from inkbeat import Clock
from inkbeat.portable import SilhouetteRenderer, video


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class VideoTests(unittest.TestCase):
    def test_encode_with_short_audio(self):
        with TemporaryDirectory() as tmp:
            wav = Path(tmp) / "sound.wav"
            score(wav, 960)
            path = video(
                Path(tmp) / "test.mp4",
                SilhouetteRenderer(160, 90),
                shot,
                beats=2,
                clock=Clock(120, 24),
                samples=2,
                audio=wav,
            )
            info = json.loads(
                subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
                )
            )
            pic, sound = info["streams"]
            self.assertEqual((pic["codec_name"], pic["nb_frames"]), ("h264", "24"))
            self.assertEqual(sound["codec_name"], "aac")
            self.assertAlmostEqual(float(sound["duration"]), 1, delta=0.03)

    def test_does_not_overwrite_on_failure(self):
        def broken(beat):
            raise ValueError("shot unavailable")

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.mp4"
            path.write_bytes(b"previous")
            with self.assertRaisesRegex(ValueError, "shot unavailable"):
                video(path, SilhouetteRenderer(160, 90), broken, beats=1)
            self.assertEqual(path.read_bytes(), b"previous")
