"""Build and verify the local technique gallery from the live registry."""

import argparse
import json
from pathlib import Path

from inkbeat import catalog, compile_project
from inkbeat.rendering.review import check_movie

ROOT = Path(__file__).resolve().parents[1]


def generate(render=False, verify=False, prefix=""):
    rows = []
    md = [
        "# Inkbeat 手法目录",
        "",
        "[操作说明](guide.md) · [可离线打开的播放器](gallery.html) · [贡献手法](../CONTRIBUTING.md)",
        "",
        "每段 4 秒，120 BPM、24 fps，点击手法名播放。复制任一 ID，运行 `inkbeat init out/study --use ID` 可得到同一编排。",
        "",
        "| 手法 | ID | 用途 | 审片时看什么 |",
        "| --- | --- | --- | --- |",
    ]
    for item in catalog():
        info = item.describe()
        rows.append(info)
        out = ROOT / info["preview"]
        md.append(
            f"| [{item.title}]({out.relative_to(ROOT / 'docs')}) | `{item.id}` | {info['intent']} | {item.check} |"
        )
        if (render or verify) and item.id.startswith(prefix):
            project = compile_project(dict(version=1, size=[480, 270], shots=info["shots"]))
            if render:
                project.render(out)
            report = check_movie(project, out)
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
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--prefix", default="", help="Only render or verify matching IDs")
    args = parser.parse_args()
    generate(args.render, args.verify, args.prefix)
