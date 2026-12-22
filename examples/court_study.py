"""Same optical start for all three lenses, followed by a continuous product reveal."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def studies():
    from inkbeat import Target, camera, composition, rhythm

    target = Target((0, 0, 1.22), diameter=0.37)

    def make(method, fill=0.37, lens=28, beats=8, **kwargs):
        return method(
            target,
            framing=composition.center(fill),
            lens=lens,
            az=-90,
            el=0,
            duration=beats,
            **kwargs,
        )

    framing = composition.center(0.37)
    # All three axes are horizontal. Match the final framing of zoom and push.
    zoom = camera.zoom(target, framing=framing, lens=28, end_lens=54, duration=8)
    return {
        "dolly-zoom": make(camera.dolly_zoom, end_lens=54),
        "zoom": zoom,
        "dolly-in": make(camera.dolly_in, end_fill=0.37 * 54 / 28),
        "reveal": Continuous(
            [
                camera.arc_in(
                    target,
                    framing=framing,
                    lens=28,
                    az=-17,
                    degrees=-73,
                    el=0,
                    duration=6,
                    end_fill=0.59,
                ),
                make(camera.dolly_zoom, 0.59, end_lens=62, beats=6),
                make(camera.dolly_out, 0.59, lens=62, beats=4, end_fill=0.25),
            ],
            rhythm.impact_hold(duration=4, at=0.025, hold=0.13),
        ),
    }


class Continuous:
    """Keep a single camera and allow subframe sampling across moves."""

    def __init__(self, paths, release):
        self.paths = paths
        self.duration = sum(p.duration for p in paths)
        self.release = release

    def __call__(self, beat, *, aspect=16 / 9, target=None):
        for p in self.paths[:-1]:
            if beat < p.duration:
                return p(beat, aspect=aspect, target=target)
            beat -= p.duration
        return self.paths[-1](self.release(beat), aspect=aspect, target=target)


def main():
    import argparse

    import bpy

    from examples.court_gallery import configure
    from examples.court_props import display
    from examples.sun_court import build_stage
    from inkbeat.blender import bake_camera

    parser = argparse.ArgumentParser()
    parser.add_argument("walk", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--samples", type=int, default=4)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    scene, _ = build_stage(args.walk.resolve())
    focus = display(scene, {"motion": {"use": "motion/turntable", "turns": 0}})
    rig = scene.objects["Display mount"]
    rig.delta_rotation_euler.z = 0.56
    configure(scene, args)
    for name, path in studies().items():
        cam = bake_camera(path, bpm=120, start=0, name=name)
        scene.camera = cam
        scene.frame_end = round(12 * path.duration) - 1
        cam.data.dof.use_dof = True
        cam.data.dof.focus_object = focus
        cam.data.dof.aperture_fstop = 10
        scene.frame_set(0)
        scene.render.filepath = str(args.output.resolve() / name / "frame_")
        bpy.ops.render.render(animation=True)
    scene.frame_set(0)
    scene.cycles.device = "CPU"
    scene.render.filepath = "//frames/"
    dst = args.output.resolve() / "study.blend"
    if not dst.exists():
        bpy.ops.wm.save_as_mainfile(filepath=str(dst), compress=True, copy=True)


if __name__ == "__main__":
    main()
