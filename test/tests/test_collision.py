"""Checks collision without opening a window. From this folder: python -m tests.test_collision"""
from types import SimpleNamespace

from panda3d.core import Vec3

from game.config import PLAYER_RADIUS
from game.player import Player

move = Player.move_axis
ground = (Vec3(-400, -400, -0.5), Vec3(400, 400, 0))
wall = (Vec3(1, -5, 0), Vec3(2, 5, 3))
p = SimpleNamespace(pos=Vec3(0, 0, 0), colliders=[ground, wall])

# Walking into the wall: stops in front of it.
assert move(p, 0, 1.0)
assert abs(p.pos.x - (1 - PLAYER_RADIUS)) < 1e-3, p.pos

# Sliding along the wall: no bump, no push away.
assert not move(p, 1, 2.0)
assert abs(p.pos.y - 2.0) < 1e-6 and abs(p.pos.x - (1 - PLAYER_RADIUS)) < 1e-3, p.pos

# Falling: lands on the ground.
p.pos.z = 0.5
assert move(p, 2, -1.0)
assert abs(p.pos.z) < 1e-3, p.pos

# Landing on top of the wall.
p.pos = Vec3(1.5, 0, 3.5)
assert move(p, 2, -1.0)
assert abs(p.pos.z - 3) < 1e-3, p.pos

# Bumping the head from below.
p.colliders = [(Vec3(-1, -1, 2), Vec3(1, 1, 3))]
p.pos = Vec3(0, 0, 0)
assert move(p, 2, 0.5)
assert p.pos.z + 1.8 <= 2, p.pos

print("ok")
