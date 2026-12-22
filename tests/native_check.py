"""Installed CLI integration. Run with Python outside Blender, BLENDER points to its binary."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def blender(mode, scene):
    args = [
        os.environ.get("BLENDER", "blender"),
        "-b",
        "--factory-startup",
        "--disable-autoexec",
    ]
    if mode == "verify":
        args.append(str(scene))
    args += [
        "--python-exit-code",
        "1",
        "-P",
        str(Path(__file__).resolve()),
        "--",
        mode,
        str(scene),
    ]
    subprocess.run(args, check=True)


def fixture(path):
    import bpy

    scene = bpy.context.scene
    cube = scene.objects["Cube"]
    cube.name = "移动主体"
    for frame, x in [(10, 0), (40, 0.5)]:
        cube.location.x = x
        cube.keyframe_insert(data_path="location", frame=frame)
    cut = scene.timeline_markers.new("cut", frame=12)
    cut.camera = scene.camera
    scene.frame_start = 10
    scene.render.fps = 30
    scene.render.fps_base = 1.001
    bpy.ops.object.empty_add()
    bpy.context.object.name = "Anchor"
    bpy.ops.object.armature_add()
    bpy.ops.mesh.primitive_cube_add(location=(0, -3, 0), scale=(3, 0.1, 3))
    bpy.context.object.name = "Wall"
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))


def verify():
    import bpy
    from bpy_extras.object_utils import world_to_camera_view

    s = bpy.context.scene
    assert s.camera.name == "Inkbeat" and "Camera" in s.objects
    assert (s.frame_start, s.frame_end) == (10, 39)
    assert s.timeline_markers["cut"].camera is None
    for i in (10, 20, 39):
        s.frame_set(i)
        pos = s.objects["移动主体"].matrix_world.translation
        u, v, _ = world_to_camera_view(s, s.camera, pos)
        assert abs(u - 1 / 3) < 1e-5 and abs(v - 0.5) < 1e-5
    assert s.camera.data.lens > 70


def cli(*args, fail=False):
    p = subprocess.run(
        [sys.executable, "-m", "inkbeat", "blender", *map(str, args)],
        capture_output=True,
        text=True,
    )
    if fail:
        assert p.returncode == 2, (p.returncode, p.stderr, p.stdout)
        return p.stderr
    assert not p.returncode, p.stderr
    return json.loads(p.stdout)


def check():
    with TemporaryDirectory() as folder:
        scene = Path(folder) / "试拍 stage.blend"
        result = Path(folder) / "nested" / "after.blend"
        blender("fixture", scene)
        before = scene.read_bytes()
        data = cli("inspect", scene)
        assert data["camera_cuts"] == [12]
        assert any("Bone" in o.get("bones", []) for o in data["objects"])
        base = [
            "apply",
            scene,
            "--single-take",
            "--duration",
            "1s",
            "--composition",
            "thirds-left",
            "--camera",
            "dolly-zoom",
        ]
        args = base + ["--target", "移动主体", "-o", result]
        report = cli(*args)
        assert report["visibility"]["events"] == [
            dict(start=10, end=39, issue="center_blocked", blocker="Wall", allowed=False)
        ], report
        blender("verify", result)
        before_preview = result.read_bytes()
        movie = result.with_suffix(".mp4")
        render = ["preview", result, "-o", movie, "--engine", "cycles", "--width", "160"]
        preview = cli(*render)
        assert preview["size"] == [160, 90] and preview["frames"] == [10, 39]
        assert abs(preview["fps"] - 30 / 1.001) < 1e-4
        assert movie.read_bytes()[4:8] == b"ftyp"
        assert "protected" in cli(*render, fail=True)
        assert result.read_bytes() == before_preview
        assert "protected" in cli(*args, fail=True)
        assert "protected" in cli(*base, "--target", "移动主体", "-o", scene, fail=True)
        for name, extra in [
            ("collection", ["--collection", "Collection"]),
            ("anchor", ["--target", "Anchor", "--diameter", 2]),
            ("bone", ["--target", "Armature", "--bone", "Bone", "--diameter", 2]),
            ("accepted", ["--target", "移动主体", "--allow-occlusion", "10:39"]),
        ]:
            out = Path(folder) / (name + ".blend")
            data = cli(*base, *extra, "-o", out)
            assert data["frames"] == [10, 39] and out.is_file()
            if name == "accepted":
                assert data["visibility"]["events"][0]["allowed"]
            if name in ("anchor", "bone"):
                assert data["visibility"]["method"] == "center_projection"
        bad = Path(folder) / "bad.blend"
        assert "Unknown target" in cli(*base, "--target", "Missing", "-o", bad, fail=True)
        assert not bad.exists()
        assert before == scene.read_bytes()
        print("Native inventory, camera, silent MP4, fractional FPS, visibility, protection OK")


if __name__ == "__main__":
    if "--" in sys.argv:
        mode, path = sys.argv[sys.argv.index("--") + 1 :]
        if mode == "fixture":
            fixture(path)
        else:
            verify()
    else:
        check()
