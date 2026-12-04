"""Der Spieler: Umsehen, Laufen, Rennen, Springen, Kollision und Kopfwippen."""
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
        # Start in der Mitte, Blickrichtung zum blauen Turm.
        self.pos = Vec3(0, 0, 0)  # Füße
        self.vz = 0.0
        self.on_ground = True
        self.bob_phase = 0.0
        self.bob_amount = 0.0
        self.fov = FOV
        self.camera.setHpr(0, 0, 0)
        self.last_mouse = None  # nächstes Frame nur Position merken, kein Sprung
        self.place_camera()

    # ---------- Umsehen ----------

    def look(self):
        # Mausbewegung in Pixeln seit dem letzten Frame.
        # macOS (M_relative): Zeigerposition läuft frei weiter -> nur Differenz nehmen, nicht zurücksetzen
        # (Zurücksetzen per Warp sperrt dort Mausereignisse kurz -> Ruckeln).
        # Andere Systeme (absolut): Zeiger jedes Frame zurück in die Mitte.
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

    # ---------- Bewegung ----------

    def update(self, dt):
        self.look()

        # Tasten werden abgefragt statt per Event, sonst wird aus "w" mit Shift ein "shift-w".
        down = self.base.mouseWatcherNode.isButtonDown
        key = lambda c: down(KeyboardButton.asciiKey(c))

        # Laufen relativ zur Blickrichtung, aber horizontal auf dem Boden.
        quat = self.camera.getQuat(self.base.render)
        forward, right = quat.getForward(), quat.getRight()
        forward.z = right.z = 0
        forward.normalize()
        right.normalize()
        direction = forward * (key("w") - key("s")) + right * (key("d") - key("a"))

        # Rennen wie in Minecraft: nur vorwärts.
        sprinting = key("w") and not key("s") and (down(KeyboardButton.lshift()) or down(KeyboardButton.rshift()))
        speed = SPRINT_SPEED if sprinting else WALK_SPEED
        moving = direction.lengthSquared() > 0
        step = direction.normalized() * speed * dt if moving else Vec3(0, 0, 0)

        # Springen wie in Minecraft: Leertaste gedrückt halten = bei jeder Landung erneut springen.
        if self.on_ground and down(KeyboardButton.space()):
            self.vz = JUMP_SPEED
        self.vz -= GRAVITY * dt

        # Achse für Achse bewegen (wie Minecraft): an Wänden entlanggleiten, auf Objekten landen.
        self.move_axis(0, step.x)
        self.move_axis(1, step.y)
        falling = self.vz < 0
        self.on_ground = False
        if self.move_axis(2, self.vz * dt):
            self.on_ground = falling  # unten angestoßen = gelandet, oben = Kopf gestoßen
            self.vz = 0.0
        self.pos.x = max(-WORLD_LIMIT, min(WORLD_LIMIT, self.pos.x))
        self.pos.y = max(-WORLD_LIMIT, min(WORLD_LIMIT, self.pos.y))

        # Kopfwippen: Phase folgt der gelaufenen Strecke, blendet in der Luft und im Stand aus.
        walking = moving and self.on_ground
        if walking:
            self.bob_phase += speed * dt * math.pi / BOB_STRIDE
        self.bob_amount += ((1.0 if walking else 0.0) - self.bob_amount) * min(1.0, dt * 10)

        # Beim Rennen weitet sich das Sichtfeld sanft.
        target_fov = SPRINT_FOV if sprinting and moving else FOV
        self.fov += (target_fov - self.fov) * min(1.0, dt * 8)

        self.place_camera()

    def move_axis(self, axis, delta):
        """Bewegt den Spieler entlang einer Achse und schiebt ihn aus allem heraus, was er dann schneidet.
        Gibt True zurück, wenn er irgendwo angestoßen ist."""
        if delta == 0:
            return False
        self.pos[axis] += delta
        size = Vec3(PLAYER_RADIUS, PLAYER_RADIUS, 0)
        top = Vec3(PLAYER_RADIUS, PLAYER_RADIUS, PLAYER_HEIGHT)
        hit = False
        for lo, hi in self.colliders:
            pmin, pmax = self.pos - size, self.pos + top
            if all(pmin[i] < hi[i] and pmax[i] > lo[i] for i in range(3)):
                # Zurück auf die Seite, von der er kam (+ Abstand gegen Rundungsfehler).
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
