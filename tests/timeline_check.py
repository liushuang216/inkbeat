"""Round-trip native multicamera edits through the installed CLI and Blender."""

import json
import os
import subprocess
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory


def fixture(root):
    import bpy

    s = bpy.context.scene
    s.render.fps = 24
    s.frame_start, s.frame_end = 1, 90
    s.use_preview_range = True
    s.frame_preview_start, s.frame_preview_end = 4, 69
    s.frame_step = 2
    s.render.filepath = "//renders/main"
    original = s.camera
    for index, (name, frame) in enumerate((("A", 8), ("B", 27), ("C", 62))):
        obj = original
        if index:
            obj = original.copy()
            obj.data = original.data.copy()
            obj.animation_data_clear()
            s.collection.objects.link(obj)
        obj.name = name
        for f in (1, 90):
            obj.location.x = index + f / 10
            obj.keyframe_insert(data_path="location", frame=f)
        s.timeline_markers.new(f"cut {name}", frame=frame).camera = obj
    s.timeline_markers.new("beat", frame=13)
    hero = s.objects["Cube"]
    for f, x in ((1, 0), (90, 2)):
        hero.location.x = x
        hero.keyframe_insert(data_path="location", frame=f)
    mat = bpy.data.materials.new("External")
    bpy.data.libraries.write(str(root / "library.blend"), {mat})
    bpy.data.materials.remove(mat)
    with bpy.data.libraries.load(str(root / "library.blend"), link=True) as (_, items):
        items.materials = ["External"]
    hero.data.materials.append(items.materials[0])
    with wave.open(str(root / "song.wav"), "wb") as stream:
        stream.setparams((1, 2, 8000, 0, "NONE", ""))
        stream.writeframes(bytes(4 * 16000))
    s.sequence_editor_create().strips.new_sound("song", str(root / "song.wav"), 1, 1)
    s.frame_set(68, subframe=0.25)
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(root / "source.blend"), relative_remap=True)


def verify(root):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view

    bpy.ops.wm.open_mainfile(filepath=str(root / "source.blend"), load_ui=False)
    original_scene = bpy.context.scene
    baseline = {}
    for frame in range(1, 91):
        original_scene.frame_set(frame)
        baseline[frame] = {
            name: original_scene.objects[name].matrix_world.copy()
            for name in ("A", "B", "C", "Cube")
        }
    for file, start, end, lens in (
        ("first", 13, 48, 65),
        ("update", 13, 48, 88),
        ("early", 4, 7, 42),
        ("exact", 27, 61, 42),
        ("tail", 90, 90, 42),
        ("head", 1, 12, 42),
    ):
        bpy.ops.wm.open_mainfile(filepath=str(root / "nested" / f"{file}.blend"), load_ui=False)
        s = bpy.context.scene
        assert (s.frame_start, s.frame_end, s.frame_step) == (1, 90, 2)
        assert (s.frame_current, s.frame_subframe) == (68, 0.25)
        assert s.use_preview_range and (s.frame_preview_start, s.frame_preview_end) == (4, 69)
        assert s.timeline_markers["beat"].frame == 13 and not s.timeline_markers["beat"].camera
        assert all(f"cut {name}" in s.timeline_markers for name in "ABC")
        assert sum(o.type == "CAMERA" for o in s.objects) == 4
        assert len(s.sequence_editor.strips) == 1
        audio = s.sequence_editor.strips["song"]
        assert Path(bpy.path.abspath(audio.sound.filepath)).resolve() == root / "song.wav"
        lib = s.objects["Cube"].data.materials[-1].library
        assert Path(bpy.path.abspath(lib.filepath)).resolve() == root / "library.blend"
        assert "Light" in s.objects and s.render.filepath.endswith("renders/main")
        for f in range(1, 91):
            s.frame_set(f)
            original = "A" if f < 27 else ("B" if f < 62 else "C")
            expected = "HeroCam" if start <= f <= end else original
            assert s.camera.name == expected, (file, f, s.camera.name, expected)
            if s.camera.name == "HeroCam":
                u, v, _ = world_to_camera_view(
                    s, s.camera, s.objects["Cube"].matrix_world.translation
                )
                assert abs(u - 0.5) < 1e-5 and abs(v - 0.5) < 1e-5, (file, f, u, v)
                if f == end:
                    assert abs(s.camera.data.lens - lens) < 1e-4, (file, s.camera.data.lens)
            for name, matrix in baseline[f].items():
                assert s.objects[name].matrix_world == matrix, (file, f, name)

    bpy.ops.wm.open_mainfile(filepath=str(root / "nested" / "first.blend"), load_ui=False)
    scene = bpy.context.scene
    camera = scene.objects["HeroCam"]
    camera.location.x += 1.5
    camera.keyframe_insert(data_path="location", frame=24)
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(root / "manual.blend"))


def driver(mode, folder):
    subprocess.run(
        [
            os.environ.get("BLENDER", "blender"),
            "-b",
            "-q",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__).resolve()),
            "--",
            mode,
            str(folder),
        ],
        check=True,
    )


def check(root):
    from native_check import cli

    driver("fixture", root)
    src = root / "source.blend"
    before = src.read_bytes()
    dest = root / "nested"
    base = ("apply", src, "--name", "HeroCam", "--target", "Cube")
    recipe = root / "moves.json"
    recipe.write_text(
        json.dumps(
            [
                dict(camera="arc-in", duration="1b", lens=35),
                dict(camera="dolly-zoom", duration="0.5s", end_lens=65),
                dict(camera="dolly-out", duration="1b"),
            ]
        )
    )
    first = dest / "first.blend"
    take = cli(*base, "--range", "13:48", "--sequence", recipe, "-o", first)
    assert take["marker_edits"] == {
        "added": [13, 49],
        "rebound": [{"frame": 27, "marker": "cut B", "previous": "B"}],
    }
    assert take["scene_frames"] == [1, 90] and take["frames"] == [13, 48]
    assert take["visibility"]["frames"] == 36
    assert take["shot"]["move_starts"] == [13, 25, 37]
    assert take["unbound_camera_frames"] == []
    first_bytes = first.read_bytes()
    saved = cli("inspect", first)
    assert saved["camera"] == "C" and saved["active_shot"] is None
    assert saved["shots"]["HeroCam"] == take["shot"]
    assert saved["camera_cuts"] == [8, 13, 27, 49, 62]
    recipe.unlink()  # The .blend contains all parameters.
    updated = dest / "update.blend"
    delta = cli(
        "update", first, "--shot", "HeroCam", "--segment", 2, "--end-lens", 88, "-o", updated
    )
    assert delta["bindings"] == take["bindings"]
    assert delta["shot"]["sequence"][1]["end_lens"] == 88
    assert delta["marker_edits"] == {"added": [], "rebound": []}
    assert first.read_bytes() == first_bytes
    for file, interval in (
        ("head", "1:12"),
        ("early", "4:7"),
        ("exact", "27:61"),
        ("tail", "90:90"),
    ):
        cli(
            *base,
            "--range",
            interval,
            "--camera",
            "orbit",
            "--lens",
            42,
            "-o",
            dest / f"{file}.blend",
        )
    driver("verify", root)
    clip = cli(
        "preview",
        updated,
        "--range",
        "46:50",
        "--width",
        128,
        "--engine",
        "cycles",
        "-o",
        root / "review.mp4",
    )
    assert clip["frames"] == [46, 50] and (root / "review.mp4").read_bytes()[4:8] == b"ftyp"
    bad = root / "bad.blend"
    for args, msg in [
        ((*base, "--camera", "orbit"), "--range"),
        ((*base, "--camera", "orbit", "--range", "0:20"), "outside"),
        (("update", first, "--shot", "A"), "Inkbeat camera"),
        (("update", root / "manual.blend", "--shot", "HeroCam"), "manually changed"),
        (("update", first, "--shot", "HeroCam", "--segment", 4), "--segment"),
    ]:
        assert msg in cli(*args, "-o", bad, fail=True)
        assert not bad.exists()
    assert src.read_bytes() == before
    print(
        "All 90 frames verified per copy, with cuts, camera keys, external material, sound and preview range intact"
    )


if __name__ == "__main__":
    if "--" in sys.argv:
        mode, folder = sys.argv[sys.argv.index("--") + 1 :]
        (fixture if mode == "fixture" else verify)(Path(folder))
    else:
        with TemporaryDirectory() as folder:
            check(Path(folder).resolve())
