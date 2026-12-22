---
name: inkbeat
description: "Use Inkbeat to plan, bake and review camera moves in existing Blender scenes, or build programmable 3D previews with Python. 适用于 Blender 运镜、构图、镜头衔接、节奏编排与遮挡复核。"
---

# Inkbeat

For a proposal or critique, stay at that stage. For implementation, identify the subject, desired screen change, timing and what must remain unchanged. See [shot choices](references/shots.md) for examples, including edits that require no SDK call.

## Blender kit

Locate the extracted kit or checkout containing `inkbeat.sh`. The standalone Skill only contains instructions. Work in the kit directory or invoke the shell script by its path. The kit uses Blender's bundled Python, NumPy, renderer and video encoder. Do not install a plug-in or host Python packages for this path. If needed set BLENDER to the full executable path. On Windows invoke `blender -b -q --factory-startup --disable-autoexec --python-exit-code 1 -P inkbeat/blender_cli.py --` followed by the same arguments.

~~~sh
sh inkbeat.sh doctor
sh inkbeat.sh inspect studio.blend --report out/objects.json
sh inkbeat.sh catalog camera/orbit --report out/options.json
sh inkbeat.sh apply studio.blend --target Hero --camera orbit --degrees 120 --composition thirds-left --duration 4s -o out/take.blend --report out/shot.json
sh inkbeat.sh preview out/take.blend --engine cycles --width 640 -o out/take.mp4 --report out/preview.json
~~~

Read the process status and the dedicated JSON reports. Blender may log on stdout. Use fresh paths for reports and outputs. Inspect the first, middle and last frames. For a reshoot, vary one parameter and always save to a new output path.

### Retake an existing timeline

Inspect `bindings`, `shots` and `frames` first. Choose a fresh name for a new camera. Select an existing Inkbeat camera by object name even if the current playhead is on another camera.

~~~sh
sh inkbeat.sh apply studio.blend --target Hero --range 12:83 --name Reveal --sequence examples/sequence.json -o out/edit.blend --report out/edit.json
sh inkbeat.sh update out/edit.blend --shot Reveal --segment 2 --end-lens 82 -o out/v2.blend --report out/v2.json
sh inkbeat.sh preview out/v2.blend --range 8:87 --engine cycles -o out/check.mp4
~~~

- Adapt the example to the file. At 24 fps and 120 BPM the sample covers 72 inclusive frames. A `--range` is exact. Omit `--start`, `--duration`, loop and trim. For a single move use `--camera` instead of `--sequence`.
- A sequence is a JSON array such as `[{"camera":"orbit","duration":"2b","degrees":45},{"camera":"dolly-zoom","duration":"1s","end_lens":72}]`. Use the same subject throughout. Later moves inherit the previous lens and pose. Only the first may specify lens, az or el. Check the join frames in `shot.move_starts`.
- For an existing camera, `update --shot NAME` reuses stored parameters and the fixed interval. Pass only changed options. Use 1-based `--segment` for move-specific edits. If cuts, hand-edited keys or shared animation prevent updating, use a new `apply --range` camera and keep the original.
- A range rebinds cuts **inside** it. Check `marker_edits` against the requested edit, as well as `bindings`, `scene_frames`, `warnings` and `visibility.events`. Preview both sides of each boundary before delivering.

- Inspect `animation_sources` and `animations` to compare the requested duration with the actual action and NLA ranges. Warn by default. Use `--animation trim` when a shorter take is desired. Use `--animation loop` only for a repeatable single action, and identify the translation bone with `--root-bone` for a traveling walk. Review each wrap, including foot contact. Preserve intentional holds with `--animation keep`.
- Still, zoom and whip-pan anchor to the first frame by default. Other moves follow. Choose `--tracking follow` or `--tracking fixed` to override. Omit `--end-fill` for direction-safe defaults. Check `active_shot` on reshoots.
- Treat `subject_render_disabled` as a problem with the visible meshes. When tracking a hidden control, specify each real subject with `--subject-mesh`.
- A GLB imports into an empty scene. Check which action is active after import. For a model without lights use Workbench studio lighting. Workbench and EEVEE need a graphics device. For lit scenes Cycles can run on CPU. The silent review MP4 skips compositing and sequencer tracks. Final production settings stay in the .blend file.
- The native catalog covers camera and composition. Multiple subjects, timed interactions and match cuts require authored choreography. Never promise a whole sequence from a single camera preset.
- Use a trusted input and the exact name returned by inspect. Identify the active scene, camera markers and frame rate first. Use `--range` for edits to a timeline. Only choose `--single-take` when an isolated take is explicitly desired. It resets playback and unbinds camera switches in the new file.
- Measure a mesh with `--target`, or a set of meshes with `--collection`. For an empty use `--target Focus --diameter 1.8`. For a pose bone use `--target Rig --bone Head --diameter 0.4`. Diameters are scene units. The initial reference size is held while the target moves. Use a stable control for a bouncy mesh.
- Bare IDs or full IDs are accepted. Use the catalog's parameters and convert underscores to hyphens for flags. Seconds use `4s`, musical beats use `8b --bpm 120`. Choose a fresh output name for each revision.
- Review `warnings`, `unbound_camera_frames` and `visibility.events`. Mesh center rays report the first obstacle. A bone or empty gets projection checks only unless you supply `--subject-mesh Body`. Repeat that option for additional character parts. Inspect actual silhouettes, transparency and clothing in Blender. Declare intentional obstruction with `--allow-occlusion 12:18` only after confirming the native frame numbers.
- Opening a file disables auto-execution. Check driver-dependent animation independently. The preview uses Blender’s built-in H.264 encoder.

## Optional full SDK for procedural scenes

Only use this route for scripted geometry tests, portable examples or explicit SDK requests. It requires the full checkout or wheel installed with NumPy. Python stage and renderer imports live in `inkbeat.portable`. CPU movie export also needs a C++17 compiler and external FFmpeg.

~~~sh
inkbeat doctor
inkbeat init out/study --use camera/dolly-zoom
inkbeat validate out/study
inkbeat render out/study --preset draft -o out/study/draft.mp4
inkbeat check out/study out/study/draft.mp4
~~~

Edit the generated shot.json and re-run validation. For paired shots put the transition on the incoming shot. A trusted Python file defining a module-level `project` may use `--python`. Validation executes that file. In the SDK, Director uses absolute beats, Move takes local beats, and the cut belongs to the incoming shot.

For a dedicated geometry group add `--visibility-group 1 --strict` to validate. Repeat for a union. Check the worst visible fraction and frame intervals. Here frame numbers are zero-based, inclusive. Use a planned allowance only for intentional full obstruction. An absent or offscreen group still needs investigation. The portable poster scene can reuse color groups across unrelated objects.

In a source checkout, `docs/gallery.html` compares 32 filmed examples. The catalog's court plan is for the Sun Court Blender scripts in `docs/sun-court.md`. The shots field is for portable CPU sets. Keep those inputs separate.

Deliver the editable file or recipe, preview when requested, tested environment and remaining caveats. Movie checks cover playback structure. Inspect the rendered frames around each cut before judging creative quality.
