"""Publish the native cuts together, preserving the shared action between adjacent pairs."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from inkbeat import catalog
from tools.catalog import encode

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ORDER = ("projection", "motion", "occlusion", "whip-pan")
OUTPUT = [
    "-an",
    "-c:v",
    "libx264",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "16",
    "-movflags",
    "+faststart",
]


def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args], check=True)


def montage(clips, out):
    # Each pair has two seconds of overlap with its neighbour. Switch sources
    # in the middle of the repeated take, outside either transition window.
    sources = []
    filters = []
    for n, name in enumerate(ORDER):
        sources += ["-i", clips / f"transition-{name}.mp4"]
        start = 0 if n == 0 else 24
        stop = 96 if n == 3 else 72
        filters.append(
            f"[{n}:v]trim=start_frame={start}:end_frame={stop},setpts=PTS-STARTPTS[m{n}]"
        )
    filters.append("[m0][m1][m2][m3]concat=n=4:v=1:a=0")
    ff(
        *sources,
        "-filter_complex",
        ";".join(filters),
        "-r",
        "24",
        *OUTPUT,
        out / "court-montage.mp4",
    )
    ff(
        "-i",
        out / "court-montage.mp4",
        "-vf",
        r"select=eq(n\,6)+eq(n\,86)+eq(n\,130)+eq(n\,234),tile=4x1,scale=1536:216",
        "-frames:v",
        "1",
        "-q:v",
        "2",
        out / "court-montage.jpg",
    )


def study(source, out):
    with TemporaryDirectory() as tmp:
        args = []
        for name in ("dolly-zoom", "zoom", "dolly-in"):
            dest = Path(tmp) / (name + ".mp4")
            encode(source / name, dest)
            args += ["-i", dest]
        strip = "[0:v][1:v][2:v]hstack=inputs=3,pad=1536:352:0:0:color=0x132a2b"
        for pos, title in enumerate(
            ("DOLLY ZOOM    28 - 54 mm", "ZOOM    28 - 54 mm", "DOLLY IN    28 mm")
        ):
            strip += f",drawtext=text='{title}':fontcolor=0xaff2de:fontsize=21:x={256 + pos * 512}-tw/2:y=310"
        ff(*args, "-filter_complex", strip, *OUTPUT, out / "lenses.mp4")
    ff(
        "-i",
        out / "lenses.mp4",
        "-vf",
        "fps=10,scale=768:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=bayer",
        "-loop",
        "0",
        out / "lenses.gif",
    )
    ff(
        "-framerate",
        "24",
        "-i",
        source / "reveal/frame_%04d.jpg",
        "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        *OUTPUT,
        out / "court-reveal.mp4",
    )


def reel(clips, out, font):
    # Put the labels outside the image so framing and screen anchors stay visible.
    items = sorted(
        catalog(),
        key=lambda it: (
            ["camera", "composition", "motion", "rhythm", "transition"].index(
                it.id.split("/")[0]
            )
            * 100
            + (ORDER.index(it.id.split("/")[1]) if it.id.startswith("transition/") else 0)
        ),
    )
    with TemporaryDirectory() as tmp:
        paths = []
        for i, item in enumerate(items, 1):
            dest = Path(tmp) / f"{i}.mp4"
            vf = (
                "pad=512:338:0:0:color=0x132a2b,"
                + f"drawtext=fontfile='{font}':text='{item.title}':fontsize=19:fontcolor=white:x=16:y=303,"
                + f"drawtext=text='{item.id}':fontcolor=0x99dfc7:fontsize=13:x=164:y=307,"
                + f"drawtext=text='{i:02} / {len(items)}':fontcolor=0xf7be8c:fontsize=14:x=w-tw-16:y=306"
            )
            ff("-i", clips / (item.id.replace("/", "-") + ".mp4"), "-vf", vf, *OUTPUT, dest)
            paths.append(f"file '{dest.name}'")
        manifest = Path(tmp) / "reel.txt"
        manifest.write_text("\n".join(paths) + "\n", encoding="utf8")
        ff(
            "-f",
            "concat",
            "-i",
            manifest,
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            out / "Inkbeat-Sun-Court.mp4",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clips", type=Path, default=DOCS / "clips")
    parser.add_argument("--out", type=Path, default=DOCS)
    parser.add_argument("--study", type=Path)
    parser.add_argument("--reel-font", type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.study:
        study(args.study, args.out)
    elif args.reel_font:
        reel(args.clips, args.out, args.reel_font)
    else:
        montage(args.clips, args.out)
