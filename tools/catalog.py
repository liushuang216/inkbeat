"""Build the native Sun Court previews and verify the offline technique gallery."""

import argparse
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from inkbeat import Clock, catalog
from inkbeat.portable import Project
from inkbeat.rendering.review import check_movie

ROOT = Path(__file__).resolve().parents[1]
SIZE = (512, 288)
# Only the encoded timebase and dimensions are needed by check_movie.
FORMAT = Project(lambda beat: None, beats=8, clock=Clock(bpm=120, fps=24), size=SIZE)


def encode(frames, target):
    """Only replace a published clip after checking the complete new movie."""
    if not all((frames / f"frame_{f:04d}.jpg").is_file() for f in range(FORMAT.frames)):
        raise ValueError(f"Incomplete frame sequence: {frames}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as staging:
        temp = Path(staging) / target.name
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-nostdin",
                "-framerate",
                "24",
                "-i",
                str(frames / "frame_%04d.jpg"),
                "-frames:v",
                "96",
                "-vf",
                "scale=512:288:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "17",
                "-movflags",
                "+faststart",
                str(temp),
            ],
            check=True,
        )
        report = check_movie(FORMAT, temp)
        if report["errors"]:
            raise ValueError(report)
        temp.replace(target)
    return report


def generate(render=False, verify=False, prefix="", *, frames=None, walk=None, metal=False):
    rows = []
    md = [
        "# 光庭 · Inkbeat 手法目录",
        "",
        "[互动播放器](gallery.html) · [从公开模型复现](sun-court.md) · [轻量预演](guide.md) · [贡献手法](../CONTRIBUTING.md)",
        "",
        "每段 4 秒，120 BPM、24 fps。点击名称观看。每条原生场景的参数都可在播放器中下载。用 `inkbeat init --use` 生成的轻量项目保留独立布景。",
        "",
        "| 手法 | ID | 在《光庭》里看什么 | 审片要点 |",
        "| --- | --- | --- | --- |",
    ]
    selected = [item.id for item in catalog() if item.id.startswith(prefix)]
    if not selected:
        raise ValueError(f"Unknown prefix {prefix!r}")
    if render:
        if frames is None or not walk or not walk.is_file():
            raise ValueError("--render needs --walk prepared by examples/prepare_walk.py")
        subprocess.run(
            [
                os.environ.get("BLENDER", "blender"),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(ROOT / "examples/court_gallery.py"),
                "--",
                str(walk.resolve()),
                str(frames.resolve()),
                "--render",
                *(["--metal"] if metal else []),
                "--use",
                *selected,
            ],
            check=True,
        )
    for item in catalog():
        info = item.describe()
        if not info["court"]:
            raise ValueError(f"Add {item.id} to inkbeat/projects/court.json")
        rows.append(info)
        out = ROOT / info["preview"]
        md.append(
            f"| [{item.title}]({out.relative_to(ROOT / 'docs')}) | `{item.id}` | {info['court']['note']} | {item.check} |"
        )
        if (frames or verify) and item.id in selected:
            report = encode(frames / out.stem, out) if frames else check_movie(FORMAT, out)
            print(item.id, report["frames"], report["warnings"], flush=True)
            if report["errors"]:
                raise ValueError(report)
    page = Path(__file__).with_name("gallery.html").read_text(encoding="utf8")
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (ROOT / "docs/gallery.html").write_text(
        page.replace("/*CATALOG*/[]", data), encoding="utf8"
    )
    (ROOT / "docs/catalog.md").write_text("\n".join(md) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--render", action="store_true", help="Render native Blender frames before encoding"
    )
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--walk", type=Path, help="Prepared walk.glb")
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--frames", type=Path, help="Encode existing per-ID frame folders")
    parser.add_argument("--prefix", default="", help="Only render or verify matching IDs")
    args = parser.parse_args()
    if args.render and not args.frames:
        with TemporaryDirectory() as tmp:
            generate(
                True,
                args.verify,
                args.prefix,
                frames=Path(tmp),
                walk=args.walk,
                metal=args.metal,
            )
    else:
        generate(
            args.render,
            args.verify,
            args.prefix,
            frames=args.frames,
            walk=args.walk,
            metal=args.metal,
        )
