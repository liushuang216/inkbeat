---
name: inkbeat
description: "Plan, create, revise and review programmable cinematography with Inkbeat. Use for selecting camera techniques by intent, composing 3D framing and beat-timed animation, matching transitions, adding editable Blender camera keys or rendering and checking films. 适用于 Inkbeat 镜头编排、希区柯克变焦、构图、动作、卡拍和审片。"
---

# Inkbeat

Work in the checkout containing `pyproject.toml`, `inkbeat/` and `examples/`. Use its Python environment. If the request is for a proposal or critique, stay at that stage.

## Pick the smallest useful shot

Identify the subject, what the viewer should notice, the change in screen space and the musical cue. Choose a still camera if movement would hide the action. Run `inkbeat catalog 关键词` or `inkbeat catalog camera/`, then `inkbeat catalog camera/dolly-zoom --json` for one relevant technique. Read its intent, units, avoidance notes, checks, example and preview path. Use the [catalog](../../../docs/catalog.md) for browsing. Check actual availability before promising a technique.

- For pressure or surprise, hold a subject's reference plane with `camera/dolly-zoom`. Include a recognizable background object at a different depth. Compare center, fill and background scale at start, midpoint and end. In an empty set a push or performance beat may read better.
- To reveal a new side, try `camera/arc-in` or `camera/orbit`. Avoid an unmotivated reversal. Check that the foreground clears the subject. Pair `composition/thirds` with space in the gaze direction.
- For an edit, select a shape, contact point or direction before picking the cut. Run `inkbeat catalog transition/`. Choose `match-shape` for center and scale, `match-motion` for a moving point, `occlusion` for a foreground wipe or `whip-pan` for a directional sweep. Use the full `shots` pair from catalog JSON. Put `transition` on the incoming shot. Mark both subjects and compare `validate` edit errors against rendered frames. Matching one point can still look like a hard cut. For a rotating subject, follow the axle, both tips and the dominant silhouette through the cut. Stage the reveal behind that motion. See the [wheel and propeller](../../../inkbeat/projects/journey.py).
- Start with `inkbeat init out/pair --use transition/match-motion` for one pair, or `--template montage` for [five shots with four edits](../../../inkbeat/projects/montage.json). A `stage` owns its camera and performance. Switch to the SDK to customize the set. Inspect the frames before, at and after each edit for stray silhouettes and ghosting.
- Accent a phrase ending or contact, then preserve momentum. `rhythm/impact-hold` redistributes time within one shot. Review the speed of the remaining action. BPM and cue choices are supplied by the author.

## Choose a production route

- For a quick experiment, use `inkbeat init out/study --use camera/dolly-zoom`. Edit the v1 JSON or use `--template reveal` for three continuous moves. Run `inkbeat schema` for structural constraints. The built-in set accepts one replacement mesh. See [the guide](../../../docs/guide.md).
- For a custom stage, write Python. Start with [lens_study](../../../examples/lens_study.py) or [reveal](../../../examples/reveal.py). Reuse geometry. `Director` passes absolute beats, `Move` receives local beats. A cut belongs to the new shot. Keep camera aspect equal to output width divided by height. In a silhouette start with merged forms, then add only useful directed seams.
- For a native Blender asset, follow [the Blender guide](../../../docs/blender.md). Measure the subject, bake a new camera and save a separate file when requested. For quick RGB previews choose CPU poster or Workbench. Use a compatible backend, style and quality from the guide.

## Review before delivery

```sh
inkbeat validate out/study
inkbeat render out/study --preset draft -o out/study/draft.mp4
inkbeat check out/study out/study/draft.mp4
```

Use the actual project and a fresh output path. For a trusted script declaring a module-level `project`, use `--python film.py` in place of the JSON path. This executes code even during validation. For custom SDK projects call `project.validate()`, `project.render(...)` and `inkbeat.rendering.review.check_movie(project, path)`. Review the exported movie at playback speed and sample both sides of each cut. Projection checks cover a reference plane. Inspect real silhouettes, occlusion, performance, audio and transitions separately. Keep the accepted timing and visual choices when revising a section. Deliver the playable result with its editable recipe or source, tested backend and outstanding limitations.
