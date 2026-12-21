"""Run in Blender. Export a mesh's evaluated world-space triangles to NPZ."""

import argparse
import sys
from pathlib import Path

import bpy
import numpy as np


def snapshot(obj, path):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        mesh.calc_loop_triangles()
        if not mesh.loop_triangles:
            raise ValueError("No triangles in evaluated object")
        points = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        faces = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.vertices.foreach_get("co", points.ravel())
        mesh.loop_triangles.foreach_get("vertices", faces.ravel())
        world = np.array(evaluated.matrix_world, dtype=np.float32)
        vertices = points @ world[:3, :3].T + world[:3, 3]
        if path.suffix != ".npz":
            raise ValueError("Snapshot path must end in .npz")
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, vertices=vertices, faces=faces)
        print(path.name, len(faces), "triangles")
    finally:
        evaluated.to_mesh_clear()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("object", help="Name of the mesh in the scene")
    parser.add_argument("output", type=Path, help="File.npz or directory for a sequence")
    parser.add_argument("--frames", type=int, nargs=2, metavar=("START", "END"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    scene = bpy.context.scene
    obj = scene.objects[args.object]
    if obj.type != "MESH":
        parser.error("Choose a mesh object")
    if not args.frames:
        snapshot(obj, args.output)
        return
    first, last = args.frames
    if first > last:
        parser.error("START must be <= END")
    original = scene.frame_current
    try:
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            snapshot(obj, args.output / f"{frame:06d}.npz")
    finally:
        scene.frame_set(original)


if __name__ == "__main__":
    main()
