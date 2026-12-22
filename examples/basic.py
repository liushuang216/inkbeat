"""A minimal silent shot. Reverse the orbit or change its tempo here."""

from inkbeat import Camera, Clock, move, rotate, scale
from inkbeat.portable import Scene, SilhouetteRenderer, sphere, video

ball = sphere()


def shot(beat):
    scene = Scene(Camera(az=-90 + 9 * beat, el=12), lines=[(1, 2)])
    scene.add(ball)
    orbit = rotate(z=90 * beat) @ move(1.48, 0, 0)
    scene.add(ball, orbit @ scale(0.35), group=2)
    return scene


if __name__ == "__main__":
    print(
        video("out/basic.mp4", SilhouetteRenderer(pen=3), shot, beats=8, clock=Clock(bpm=120))
    )
