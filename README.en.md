# Inkbeat · 0.3 Alpha 3

A programmable camera toolkit for Blender. Give it a subject, framing, movement and duration. It writes an editable camera with position, orientation and lens keys into a new scene. Blender handles animation, materials, lighting, rendering and encoding.

[Chinese guide](README.md) · [4-second dolly zoom](docs/blender-dolly-zoom.mp4) · [Orbit comparison](docs/alpha-orbit.mp4) · [32 clips](docs/catalog.md)

**[Download the Blender kit](https://github.com/liushuang216/inkbeat/releases/download/v0.3.0a3/inkbeat-0.3.0a3-blender.zip)** · [Release files and checksums](https://github.com/liushuang216/inkbeat/releases/tag/v0.3.0a3)

Start with the kit for the bundled `examples/sun-court.blend`, CLI and Agent Skill. GitHub's automatic source archives omit the example scene.

## Reshoot Sun Court

Extract the Blender kit and run these commands in the directory containing `inkbeat.sh`. Tested on macOS with Blender 5.3.1. No add-on, separate Python environment or external encoder needed. Set BLENDER to the executable if necessary. The source checkout can use your own scene or [rebuild the sample](docs/sun-court.md).

```sh
sh inkbeat.sh doctor
sh inkbeat.sh catalog dolly-zoom
sh inkbeat.sh inspect examples/sun-court.blend --report out/objects.json
sh inkbeat.sh apply examples/sun-court.blend \
  --target "Tracking reference" --subject-mesh SuperHero_Male --diameter 1.84 \
  --camera dolly-zoom --lens 17 --end-lens 88 --az -90 --fill 0.755 \
  --duration 4s -o out/zoom.blend --report out/shot.json
sh inkbeat.sh preview out/zoom.blend --engine cycles --width 640 -o out/zoom.mp4
```

Play frames 0–95 of the new shot in camera view. Try a shorter end lens while keeping the actor at the same framing. Use fresh names for outputs and reports. The single-take copy has its own camera and playback range. The source is unchanged.

## Reshoot frames 12–83 in place on a copy

[Watch the comparison](docs/blender-retake.mp4) · [Move list](examples/sequence.json)

```sh
sh inkbeat.sh apply examples/sun-court.blend --range 12:83 --name Reveal \
  --target "Tracking reference" --diameter 1.84 --subject-mesh SuperHero_Male \
  --sequence examples/sequence.json -o out/retake.blend
sh inkbeat.sh update out/retake.blend --shot Reveal --segment 2 --end-lens 82 \
  -o out/retake-82.blend --report out/retake-82.json
sh inkbeat.sh preview out/retake-82.blend --engine cycles --width 480 -o out/review.mp4
```

Inspect `bindings` for camera cuts and `shots` for recorded camera names. An inclusive `--range` retains the playback range, sets the requested camera across all cuts inside the interval and resumes the prior schedule on the next frame. The report lists changed bindings. Inputs with camera cuts require a range or explicit `--single-take` to detach them in a separate take. Use `preview --range 8:87` to review just the change with handles.

The sequence JSON sets seconds or beats per move. Its total must fit the range at the scene FPS. The first move sets the lens and initial angles. Later moves inherit the previous pose and lens. A single camera tracks the subject throughout by default. Use `--segment` (1-based) to edit a move and recalculate the rest of the path, or omit it for a single preset. Updates keep the original duration and use the embedded parameters, even without the JSON file. For shared cameras, changed cuts or manually edited keys, use a fresh `apply --range`.

For direct invocation, replace `sh inkbeat.sh` with `blender -b -q --factory-startup --disable-autoexec --python-exit-code 1 -P inkbeat/blender_cli.py --`.

## Use your own scene or model

```sh
sh inkbeat.sh inspect actor.glb
sh inkbeat.sh catalog orbit
sh inkbeat.sh apply actor.glb --target Hero --camera orbit --degrees 100 --composition thirds-left --duration 8b --bpm 120 -o out/orbit.blend
sh inkbeat.sh preview out/orbit.blend --engine workbench -o out/orbit.mp4
```

Choose an actual mesh name from the inventory. Use a trusted .blend to keep an existing setup, or import a .glb into an empty scene. Workbench provides studio lighting. Workbench and EEVEE need a graphics device. Cycles uses six CPU samples per pixel and scene lighting. Review movies use Blender's H.264 encoder, skip the compositor and sequencer and contain no audio. Auto-execution is disabled, which can affect drivers.

The still, zoom and whip-pan presets now use a fixed camera position by default. Set `--tracking follow` to follow a moving subject, or `--tracking fixed` to use only its initial position. Pushes and pullbacks derive the ending size from the starting composition unless you set `--end-fill`.

Inspect the animation owners, active actions and NLA ranges before shooting. Shots exceeding known animation bounds warn by default. Use `--animation keep` for an intentional hold, `--animation trim` to fit the shot to the available animation, or `--animation loop` to repeat a single loopable action. For a traveling walk, add `--root-bone pelvis` using the bone that holds displacement. Mixed tracks and complex curves need manual preparation. `inspect` also reports the new camera's `active_shot`. Use `--subject-mesh` to identify the actual visible character when tracking a hidden reference.

The kit exposes 15 camera moves and 10 compositions. Seven additional gallery examples depend on authored motion, timing and paired shots. Inspect the center ray warnings and review the actual frames for partial occlusion and clipping.

## Optional Python tools in the full checkout

Install the full package with `python -m pip install .` in a virtual environment with Python 3.10+ and NumPy. The procedural stages and geometry renderers are in `inkbeat.portable`. CPU previews require a C++17 compiler and FFmpeg with libx264. Movie checks use ffprobe.

~~~sh
inkbeat init out/demo --use camera/dolly-zoom
inkbeat validate out/demo
inkbeat render out/demo -o out/demo/preview.mp4
inkbeat check out/demo out/demo/preview.mp4
~~~

The [Agent Skill](.agents/skills/inkbeat/SKILL.md) is also distributed separately. Extract its inkbeat directory into your agent's skill directory and point it to the extracted Blender kit. For trusted custom clips, `inkbeat validate --python examples/occlusion_check.py --visibility-group 1` reports full obstruction at frames 43–53 inclusive.

[MITNC-1.0 license](LICENSE). The Sun Court scene uses the KinemIQ mannequin and Quaternius walk animation credited in [the scene notes](docs/sun-court.md).
