"""Build Sun Court's Blender takes from the same parameters the gallery downloads."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))


def plans():
    from inkbeat import catalog

    return {item.id: item.describe()["court"] for item in catalog()}


def check_plan(key, plan):
    """A download changes parameters, not the actors, setup or pair binding."""
    from inkbeat.library import resolve

    reference = plans().get(key)
    if not reference or not isinstance(plan, dict) or set(plan) != set(reference):
        raise ValueError(f"Expected the Sun Court plan for {key}")
    for field in ("setup", "stages"):
        if plan.get(field) != reference.get(field):
            raise ValueError(f"Changing {field} requires a different scene")
    for field in ("camera", "composition", "motion", "rhythm", "transition"):
        if field not in reference:
            continue
        if (
            not isinstance(plan[field], dict)
            or plan[field].get("use") != reference[field]["use"]
        ):
            raise ValueError(f"Expected {reference[field]['use']} for {key}")
        if field in ("motion", "rhythm"):
            resolve(field, plan[field], duration=8)
    if "transition" in plan:
        from examples.court_edits import director
        from inkbeat.portable import Project

        Project(director(plan, 1.3557), beats=8)
    else:
        moves(plan)


def moves(config):
    from inkbeat import Target
    from inkbeat.library import resolve

    framing = resolve("composition", config["composition"])
    setup = config["setup"]
    target = Target((0, -0.078, 0.93), diameter=1.84)
    if setup == "plinth":
        target = Target((0, 0, 1.20), diameter=0.37)
    if setup == "departure":
        target = Target((0, 1.9555, 0.93), diameter=1.84)
    if setup == "helmet":
        target = Target((0, 0, 1.575), diameter=0.96)
    return resolve("camera", config["camera"], framing=framing, target=target, duration=8)


def photograph(scene, config, index):
    import bpy

    from inkbeat.blender import bake_camera

    setup = config["setup"]
    rail = scene.objects["Tracking reference"]
    focus = rail
    if setup == "plinth":
        from examples.court_props import display

        focus = display(scene, config)
    if setup == "helmet":
        focus = rail.copy()
        scene.collection.objects.link(focus)
        focus.delta_location = (0, -0.09, 0.645)
    follow = focus if setup in ("walk", "helmet") else None
    cam = bake_camera(moves(config), follow=follow, bpm=120, start=0, name=index)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = focus
    cam.data.dof.aperture_fstop = 4
    if "rhythm" in config:
        from examples.court_props import retime

        retime(scene, config, cam)
    scene.camera = cam
    bpy.context.view_layer.objects.active = cam
    scene.frame_set(0)
    return cam


def configure(scene, args):
    import bpy

    scene.render.resolution_x = 512
    scene.render.resolution_y = 288
    scene.render.resolution_percentage = 100
    scene.cycles.samples = args.samples
    if args.metal:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        devices = prefs.get_devices_for_type("METAL")
        if not any(d.type == "METAL" for d in devices):
            raise RuntimeError("No Metal device available. Omit --metal to render on CPU.")
        for device in devices:
            device.use = device.type == "METAL"
        scene.cycles.device = "GPU"


def capture(scene, folder, args):
    import bpy

    folder.mkdir(parents=True, exist_ok=True)
    if args.save:
        scene.cycles.device = "CPU"
        scene.render.filepath = "//frames/"
        scene.frame_set(0)
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = scene.camera
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    view = area.spaces.active
                    view.region_3d.view_perspective = "CAMERA"
                    view.overlay.show_overlays = False
                    view.shading.color_type = "MATERIAL"
        bpy.ops.wm.save_as_mainfile(
            filepath=str(folder / "camera.blend"), compress=True, copy=True
        )
        configure(scene, args)
    if args.test:
        for f in [0, 30, 46, 47, 48, 49, 60, 78, 95] if scene.timeline_markers else [0, 48, 95]:
            scene.frame_set(f)
            scene.render.filepath = str(folder / f"check_{f:04}.jpg")
            bpy.ops.render.render(write_still=True)
    if args.render:
        scene.render.filepath = str(folder / "frame_")
        bpy.ops.render.render(animation=True)


def main():
    from examples import sun_court
    from inkbeat.library import lookup

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("walk", type=Path)
    parser.add_argument("output", type=Path)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--use", nargs="+")
    choice.add_argument("--recipe", type=Path)
    parser.add_argument("--samples", type=int, default=4)
    for flag in ("metal", "test", "render", "save"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    book = plans()
    if args.recipe:
        data = json.loads(args.recipe.read_text(encoding="utf8"))
        if data.get("format") != "inkbeat.sun-court/1":
            parser.error("Expected a Sun Court recipe downloaded from the gallery")
        ids = [data["id"]]
        book[ids[0]] = data["plan"]
    else:
        ids = args.use or list(book)
    for key in ids:
        lookup(key)
        if key not in book:
            parser.error(f"No plan for {key}")
        check_plan(key, book[key])
    if not (args.test or args.render or args.save):
        args.save = True
    shared = None
    for key in ids:
        cfg = book[key]
        name = key.replace("/", "-")
        folder = args.output.resolve() / name
        if args.save and (folder / "camera.blend").exists():
            parser.error(f"Choose a new destination for {name}")
        fresh = cfg["setup"] in ("plinth", "pair") or "rhythm" in cfg or args.save
        if shared is None or fresh:
            shared, _ = sun_court.build_stage(args.walk.resolve())
            configure(shared, args)
        scene = shared
        if fresh:
            shared = None
        if cfg["setup"] == "pair":
            from examples.court_edits import pair

            pair(scene, cfg)
        else:
            photograph(scene, cfg, name)
        if args.save:
            import bpy

            text = bpy.data.texts.new("Inkbeat.court.json")
            text.write(
                json.dumps(
                    {"format": "inkbeat.sun-court/1", "id": key, "plan": cfg},
                    ensure_ascii=False,
                    indent=2,
                )
            )
        print("TAKE", name, flush=True)
        capture(scene, folder, args)


if __name__ == "__main__":
    main()
