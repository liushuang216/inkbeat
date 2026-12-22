"""Run inkbeat validate --python examples/occlusion_check.py --visibility-group 1."""

from inkbeat import Target, camera, move, scale
from inkbeat.portable import Project, Scene, box, sphere

hero = Target((0, 0, 0), 2)
path = camera.orbit(hero, duration=8, lens=35, az=-150, el=0, degrees=120)
model, wall = sphere(), box()


def shot(beat):
    scene = Scene(path(beat), subject=hero)
    scene.add(model, group=1)
    scene.add(wall, move(0, -2, 0) @ scale(2.1, 0.3, 3), group=2)
    return scene


project = Project(shot, beats=8)
