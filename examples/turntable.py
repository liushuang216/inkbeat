"""Render one exported mesh on a turntable, auto-framed from its bounds."""

import argparse

import numpy as np

from inkbeat import Camera, move, scale
from inkbeat.portable import Mesh, Scene, SilhouetteRenderer, video


def turntable(mesh):
    lo = mesh.vertices.min(axis=0)
    hi = mesh.vertices.max(axis=0)
    size = np.linalg.norm(hi - lo)
    if not size:
        raise ValueError("Empty bounding box")
    model = scale(2 / float(size)) @ move(*(-(lo + hi) / 2))

    def shot(beat):
        cam = Camera(span=4.1, az=-90 + beat * 45, el=20)
        return Scene(cam).add(mesh, model)

    return shot


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh")
    args = parser.parse_args()
    print(
        video(
            "out/turntable.mp4", SilhouetteRenderer(), turntable(Mesh.load(args.mesh)), beats=8
        )
    )
