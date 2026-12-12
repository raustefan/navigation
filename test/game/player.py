"""The player: looking around, walking, sprinting, jumping, collision and head bobbing."""
import math

from panda3d.core import KeyboardButton, Vec3, WindowProperties

from .config import (
    BOB_HEIGHT,
    BOB_STRIDE,
    BOB_SWAY,
    EYE_HEIGHT,
    FOV,
    GRAVITY,
    JUMP_SPEED,
    MOUSE_SENSITIVITY,
    PLAYER_HEIGHT,
    PLAYER_RADIUS,
    SPRINT_FOV,
    SPRINT_SPEED,
    WALK_SPEED,
    WORLD_LIMIT,
)


class Player:
    def __init__(self, base, colliders):
        self.base = base
        self.camera = base.camera
        self.colliders = colliders
        self.reset()

    def reset(self):
        # Start in the middle, facing the blue tower.
        self.pos = Vec3(0, 0, 0)  # feet
        self.vz = 0.0
        self.on_ground = True
        self.bob_phase = 0.0
        self.bob_amount = 0.0
        self.fov = FOV
        self.camera.setHpr(0, 0, 0)
        self.last_mouse = None  # next frame only remembers the position, no jump
        self.place_camera()

    # ---------- Looking around ----------

    def look(self):
        # Mouse movement in pixels since the last frame.
        # macOS (M_relative): the pointer position keeps running -> only take the difference, don't reset
        # (resetting by warping briefly blocks mouse events there -> stutter).
        # Other systems (absolute): pointer back to the centre every frame.
        win = self.base.win
        pointer = win.getPointer(0)
        x, y = pointer.getX(), pointer.getY()
        if self.last_mouse is not None:
            dx, dy = x - self.last_mouse[0], y - self.last_mouse[1]
            self.camera.setH(self.camera.getH() - dx * MOUSE_SENSITIVITY)
            self.camera.setP(max(-89, min(89, self.camera.getP() - dy * MOUSE_SENSITIVITY)))
        self.last_mouse = (x, y)
        if win.getProperties().getMouseMode() != WindowProperties.M_relative:
            cx, cy = win.getXSize() // 2, win.getYSize() // 2
            win.movePointer(0, cx, cy)
            self.last_mouse = (cx, cy)

    # ---------- Movement ----------

    def update(self, dt):
        self.look()

        # Keys are polled instead of using events, otherwise "w" with Shift becomes "shift-w".
        down = self.base.mouseWatcherNode.isButtonDown
        key = lambda c: down(KeyboardButton.asciiKey(c))

        # Walk relative to the view direction, but level on the ground.
        quat = self.camera.getQuat(self.base.render)
        forward, right = quat.getForward(), quat.getRight()
        forward.z = right.z = 0
        forward.normalize()
        right.normalize()
        direction = forward * (key("w") - key("s")) + right * (key("d") - key("a"))

        # Sprinting as in Minecraft: forward only.
        sprinting = key("w") and not key("s") and (down(KeyboardButton.lshift()) or down(KeyboardButton.rshift()))
        speed = SPRINT_SPEED if sprinting else WALK_SPEED
        moving = direction.lengthSquared() > 0
        step = direction.normalized() * speed * dt if moving else Vec3(0, 0, 0)

        # Jumping as in Minecraft: holding Space jumps again on every landing.
        if self.on_ground and down(KeyboardButton.space()):
            self.vz = JUMP_SPEED
        self.vz -= GRAVITY * dt

        # Move axis by axis (like Minecraft): slide along walls, land on objects.
        self.move_axis(0, step.x)
        self.move_axis(1, step.y)
        falling = self.vz < 0
        self.on_ground = False
        if self.move_axis(2, self.vz * dt):
            self.on_ground = falling  # bumped below = landed, above = hit the head
            self.vz = 0.0
        self.pos.x = max(-WORLD_LIMIT, min(WORLD_LIMIT, self.pos.x))
        self.pos.y = max(-WORLD_LIMIT, min(WORLD_LIMIT, self.pos.y))

        # Head bobbing: phase follows the distance walked, fades out in the air and when standing.
        walking = moving and self.on_ground
        if walking:
            self.bob_phase += speed * dt * math.pi / BOB_STRIDE
        self.bob_amount += ((1.0 if walking else 0.0) - self.bob_amount) * min(1.0, dt * 10)

        # The field of view widens smoothly while sprinting.
        target_fov = SPRINT_FOV if sprinting and moving else FOV
        self.fov += (target_fov - self.fov) * min(1.0, dt * 8)

        self.place_camera()

    def move_axis(self, axis, delta):
        """Moves the player along one axis and pushes them out of anything they then overlap.
        Returns True if they bumped into something."""
        if delta == 0:
            return False
        self.pos[axis] += delta
        size = Vec3(PLAYER_RADIUS, PLAYER_RADIUS, 0)
        top = Vec3(PLAYER_RADIUS, PLAYER_RADIUS, PLAYER_HEIGHT)
        hit = False
        for lo, hi in self.colliders:
            pmin, pmax = self.pos - size, self.pos + top
            if all(pmin[i] < hi[i] and pmax[i] > lo[i] for i in range(3)):
                # Back to the side they came from (+ a small gap against rounding errors).
                self.pos[axis] = lo[axis] - top[axis] - 1e-4 if delta > 0 else hi[axis] + size[axis] + 1e-4
                hit = True
        return hit

    def place_camera(self):
        right = self.camera.getQuat(self.base.render).getRight()
        right.z = 0
        bob_up = abs(math.sin(self.bob_phase)) * BOB_HEIGHT * self.bob_amount
        bob_side = math.sin(self.bob_phase) * BOB_SWAY * self.bob_amount
        self.camera.setPos(self.pos + Vec3(0, 0, EYE_HEIGHT + bob_up) + right.normalized() * bob_side)
        self.base.camLens.setFov(self.fov)
