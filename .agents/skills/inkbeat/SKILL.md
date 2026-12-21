---
name: inkbeat
description: "Use for creating, editing or reviewing Inkbeat 3D animation in this checkout. Covers beat-timed shots, camera moves, match cuts, silhouette seams, Blender Workbench color previews and FFmpeg export. 适用于 Inkbeat 三维动画、运镜、剪影留白和卡拍转场。"
---

# Inkbeat

Work from the checkout containing `pyproject.toml`, `inkbeat/` and `examples/`. For a request about planning or review only, stay within that scope. Use the project's Python environment or prefix the Python commands below with `uv run`.

## Choose a starting point

- For a new shot, start with [the minimal example](../../../examples/basic.py). For a musical loop, see [the orrery](../../../examples/orrery.py). Build geometry once and reuse it. Return a fresh `Scene` for each sample.
- For an edit around a handoff, inspect [the two-shot example](../../../examples/match_cut.py). `Director.at(beat)` identifies the shot owning that instant. Callbacks receive absolute beats. The new shot owns the exact boundary. Use a local offset only for motions relative to the cut.
- For a mesh snapshot or animated sequence from Blender, follow [the Blender guide](../../../docs/blender.md). For renderer changes, use [the architecture guide](../../../docs/architecture.md).

## Compose the motion

1. Establish aspect, FPS, BPM and cue times. Use `Clock.frame(beat)` on absolute beats. The soundtrack starts at zero. Choose salient beats or lyric endings for accents and preserve continuous movement between them. Beat detection is not built in.
2. Work in Z-up coordinates and degrees. Transform matrices act right to left. Keep `Camera.aspect` equal to width / height. `anchor` uses top-left screen coordinates. For a disc handoff, use `match_disc(old, new, center, radius)`, then inspect incoming and outgoing velocity separately.
3. Use `Renderer` for silhouettes. Start with merged black shapes. Add `lines=[(back, front)]` selectively to separate overlapping groups. `paper` still writes depth. For Workbench, pass group colors to the renderer and run [the background script](../../../examples/workbench.py) inside Blender. Use a new output path for variants.

## Check the result

For a smoke test, run `python -m examples.orrery --width 320 --out out/check.mp4`. For actual work render the requested shot, not just the smoke test. Inspect contact frames and the frames before and after cuts. Check the delivered file with:

```sh
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration -of compact out/check.mp4
```

Compare the video count to `clock.frame(beats)` and verify audio if requested. For engine edits run `python -m unittest discover -s tests -v`. Use the Blender checks in the guide when changing Workbench. Report which backend was actually tested and where the preview is saved.
