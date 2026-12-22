"""Exercise the extracted Blender kit, including a short GLB and a moving subject."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def fixture(folder):
    import bpy

    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, 48
    hero = scene.objects["Cube"]
    hero.name = "Hero"
    for frame, x in ((1, 0), (7, 1), (13, 0)):
        hero.location.x = x
        hero.keyframe_insert(data_path="location", frame=frame)
    scene.frame_set(1)
    bpy.ops.object.select_all(action="DESELECT")
    hero.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(folder / "actor.glb"),
        use_selection=True,
        export_animation_mode="ACTIONS",
        export_frame_range=False,
    )
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    hidden = bpy.context.object
    hidden.name = "Hidden"
    hidden.hide_render = True
    # Separate the moving bones from the mesh itself, as in imported walk actions.
    bpy.ops.object.armature_add(location=(5, 0, 0))
    rig = bpy.context.object
    bone = rig.pose.bones["Bone"]
    for frame, offset in ((1, 0), (13, 1)):
        bone.location = (offset, 0, 0)
        bone.keyframe_insert(data_path="location", frame=frame)
    scene.frame_set(1)
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "test.blend"))


def verify(folder):
    import bpy

    for name in ("still", "zoom", "whip-pan", "follow", "loop"):
        bpy.ops.wm.open_mainfile(
            filepath=str(folder / (name + ".blend")), load_ui=False, use_scripts=False
        )
        s = bpy.context.scene
        cam = s.camera
        assert json.loads(cam["inkbeat_shot"])["target"] == "Hero"
        s.frame_set(1)
        eye = cam.matrix_world.translation.copy()
        axes = cam.matrix_world.to_quaternion()
        lens = cam.data.lens
        s.frame_set(7)
        assert abs(s.objects["Hero"].location.x - 1) < 1e-5
        if name == "follow":
            assert abs((cam.matrix_world.translation - eye).x - 1) < 1e-5
        elif name == "loop":
            s.frame_set(19)
            assert abs(s.objects["Hero"].location.x - 1) < 1e-5
        else:
            assert (cam.matrix_world.translation - eye).length < 1e-5
            # The whip intentionally holds its orientation for the first 32%.
            s.frame_set(13)
            assert (cam.matrix_world.translation - eye).length < 1e-5
            angle = axes.rotation_difference(cam.matrix_world.to_quaternion()).angle
            assert (angle > 0.01) == (name == "whip-pan"), (name, angle)
            assert (abs(cam.data.lens - lens) > 0.01) == (name == "zoom")
    bpy.ops.wm.open_mainfile(
        filepath=str(folder / "stride.blend"), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    s.frame_set(19)
    pos = s.objects["Armature"].pose.bones["Bone"].location
    assert abs(pos.x - 1.5) < 1e-5, tuple(pos)


def driver(folder, mode):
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
        cwd=folder,
    )


def check(archive):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        with ZipFile(archive) as z:
            z.extractall(folder)
        kit = folder / "inkbeat"
        driver(folder, "fixture")

        def run(name, *args):
            report = folder / (name + ".json")
            proc = subprocess.run(
                ["sh", str(kit / "inkbeat.sh"), *map(str, args), "--report", str(report)],
                cwd=folder,
                text=True,
                capture_output=True,
            )
            assert not proc.returncode, (proc.stdout, proc.stderr)
            return json.loads(report.read_text(encoding="utf8"))

        def apply(name, cam, *args, src="test.blend"):
            return run(
                name,
                "apply",
                src,
                "--camera",
                cam,
                "--duration",
                "1s",
                *args,
                "-o",
                name + ".blend",
            )

        before = (folder / "test.blend").read_bytes()
        assert run("doctor", "doctor")["movie_encoding"]
        inventory = run("inventory", "inspect", "actor.glb")
        mesh = next(ob for ob in inventory["objects"] if ob["type"] == "MESH")
        assert mesh["animated"] and mesh["collections"][0] in inventory["collections"]
        root = apply("root", "orbit", "--collection", mesh["collections"][0], src="actor.glb")
        assert root["frames"] == [1, 24]
        for cam in ("still", "zoom", "whip-pan"):
            report = apply(cam, cam, "--target", "Hero")
            assert report["tracking"] == "fixed"
            assert any("animation spans" in w for w in report["warnings"])
        assert (
            apply("follow", "still", "--target", "Hero", "--tracking", "follow")["tracking"]
            == "follow"
        )
        assert apply("trim", "orbit", "--target", "Hero", "--animation", "trim")["frames"] == [
            1,
            13,
        ]
        apply("loop", "still", "--target", "Hero", "--animation", "loop")
        stride = apply(
            "stride",
            "orbit",
            "--target",
            "Armature",
            "--bone",
            "Bone",
            "--diameter",
            "1",
            "--animation",
            "loop",
            "--root-bone",
            "Bone",
        )
        assert stride["animation"]["root_bone"] == "Bone"
        disabled = apply("hidden", "still", "--target", "Hidden")
        assert disabled["visibility"]["events"] == [
            dict(start=1, end=24, issue="subject_render_disabled", allowed=False)
        ]
        helper = apply("anchor", "orbit", "--target", "Hidden", "--subject-mesh", "Hero")
        assert not helper["visibility"]["events"]
        reversed_move = apply("reverse", "dolly-in", "--target", "Hero", "--end-fill", "0.25")
        assert any("end-fill" in w for w in reversed_move["warnings"])
        assert (
            run("inspect-take", "inspect", "still.blend")["active_shot"]["tracking"] == "fixed"
        )
        shot = run(
            "retake",
            "apply",
            "test.blend",
            "--range",
            "13:48",
            "--name",
            "Second",
            "--target",
            "Hero",
            "--bpm",
            240,
            "--sequence",
            kit / "examples/sequence.json",
            "-o",
            "second.blend",
        )
        assert shot["shot"]["move_starts"] == [13, 25, 37]
        assert shot["scene_frames"] == [1, 48] and shot["frames"] == [13, 48]
        edit = run(
            "edit",
            "update",
            "second.blend",
            "--shot",
            "Second",
            "--segment",
            2,
            "--end-lens",
            82,
            "-o",
            "edit.blend",
        )
        assert edit["bindings"] == shot["bindings"]
        info = run("edited", "inspect", "edit.blend")
        assert info["shots"]["Second"]["sequence"][1]["end_lens"] == 82
        single = run(
            "single-update",
            "update",
            "zoom.blend",
            "--shot",
            "Inkbeat",
            "--end-lens",
            74,
            "-o",
            "single-74.blend",
        )
        assert single["shot"]["camera"]["end_lens"] == 74 and single["frames"] == [1, 24]
        driver(folder, "verify")
        clip = run(
            "movie",
            "preview",
            "trim.blend",
            "--engine",
            "cycles",
            "--width",
            "160",
            "-o",
            "take.mp4",
        )
        assert clip["frames"] == [1, 13] and (folder / "take.mp4").read_bytes()[4:8] == b"ftyp"
        assert before == (folder / "test.blend").read_bytes()
        print(
            "Isolated kit: GLB, scene root, tracking, timing, visibility, MP4 and protection OK"
        )


if __name__ == "__main__":
    if "--" in sys.argv:
        mode, path = sys.argv[sys.argv.index("--") + 1 :]
        (fixture if mode == "fixture" else verify)(Path(path))
    else:
        check(Path(sys.argv[1]))
