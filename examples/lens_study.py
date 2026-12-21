"""Three camera moves on one original set. Pure SDK, no project file required."""

from inkbeat import (
    Project,
    Scene,
    Target,
    box,
    camera,
    composition,
    move,
    ring,
    rotate,
    scale,
    sphere,
)

subject = Target(center=(0, 0, 0), diameter=2)
framing = composition.center(fill=0.48)
hoop, ball, block = ring(wire=0.06), sphere(), box()


def study(path):
    def build(beat):
        frame = Scene(path(beat), subject=subject)
        frame.add(hoop, rotate(x=90))
        frame.add(ball, scale(0.24), group=2)
        for y in [3, 7, 11]:
            for side in [-1, 1]:
                frame.add(block, move(2.6 * side, y, 0) @ scale(0.21, 0.2, 11), group=4)
        frame.add(ball, move(2, 7, 2) @ scale(0.85), group=3)
        return frame

    return Project(build, beats=8)


# The CLI loads this project only when explicitly passed --python.
project = study(camera.dolly_zoom(subject, framing=framing))

if __name__ == "__main__":
    for fn in [camera.dolly_zoom, camera.zoom, camera.dolly_in]:
        path = fn(target=subject, duration=8, framing=framing, lens=35)
        print(study(path).render(f"out/{fn.__name__}.mp4"))
