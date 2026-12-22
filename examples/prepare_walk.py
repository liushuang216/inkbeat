"""Bind one KinemIQ skeleton-only clip to its matching skinned CC0 mannequin."""

import hashlib
import json
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA256 = "64ca5ab4a92c9da079c5e88ca509391b0a58a24ccf2a1307b16e2f0fc6b23ffc"


def split(b):
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20 : 20 + n]), b[28 + n :]


def combine(model, motion, dest):
    base, body = split(model)
    clip, buf = split(motion)
    nodes = {n["name"]: i for i, n in enumerate(base["nodes"])}
    anim = clip["animations"][0]
    for c in anim["channels"]:
        t = c["target"]
        t["node"] = nodes[clip["nodes"][t["node"]]["name"]]
    for sampler in anim["samplers"]:
        for key in ["input", "output"]:
            sampler[key] += len(base["accessors"])
    for acc in clip["accessors"]:
        acc["bufferView"] += len(base["bufferViews"])
    for view in clip["bufferViews"]:
        view["byteOffset"] = view.get("byteOffset", 0) + len(body)
    base["accessors"] += clip["accessors"]
    base["bufferViews"] += clip["bufferViews"]
    base["animations"] = [anim]
    merged = body + buf
    base["buffers"] = [{"byteLength": len(merged)}]
    head = json.dumps(base, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    out = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(head) + len(merged), len(head), b"JSON")
    Path(dest).write_bytes(out + head + struct.pack("<I4s", len(merged), b"BIN\0") + merged)


def prepare(archive, dest):
    """This adapter relies on these two GLBs using identical, unique bone names."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unexpected KinemIQ pack. Check the version in docs/sun-court.md.")
    if dest.exists():
        raise FileExistsError(dest)
    with ZipFile(archive) as pack:
        combine(pack.read("KinemIQ_Mannequin.glb"), pack.read("GLB/Walk_forwards.glb"), dest)


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
