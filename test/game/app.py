"""Wires world, player and interface together; handles pause and the game loop."""
from direct.showbase.ShowBase import ShowBase
from panda3d.core import ClockObject, WindowProperties, loadPrcFileData

from .config import VIEW_DISTANCE
from .graphics import setup_lighting
from .player import Player
from .ui import create_hud, create_pause_menu
from .world import World

loadPrcFileData("", "window-title Outdoor Demo")


class OutdoorDemo(ShowBase):
    def __init__(self):
        super().__init__()
        self.disableMouse()
        self.camLens.setNearFar(0.05, VIEW_DISTANCE)

        setup_lighting(self)
        self.world = World(self)
        self.player = Player(self, self.world.colliders)
        self.hud = create_hud(self)
        self.pause_menu = create_pause_menu((
            ("Continue", self.toggle_pause),
            ("Back to start", lambda: (self.player.reset(), self.toggle_pause())),
            ("Quit", self.userExit),
        ))

        self.accept("r", self.player.reset)
        self.accept("escape", self.toggle_pause)

        self.set_paused(False)
        self.taskMgr.add(self.update, "update")

    def toggle_pause(self):
        self.set_paused(not self.paused)

    def set_paused(self, paused):
        self.paused = paused
        self.pause_menu.show() if paused else self.pause_menu.hide()
        self.hud.hide() if paused else self.hud.show()
        # Paused: pointer free for the menu. Playing: pointer hidden and captured in the window.
        props = WindowProperties()
        props.setCursorHidden(not paused)
        props.setMouseMode(WindowProperties.M_absolute if paused else WindowProperties.M_relative)
        self.win.requestProperties(props)
        self.player.last_mouse = None  # no camera jump when continuing

    def update(self, task):
        if not self.paused:
            self.player.update(min(ClockObject.getGlobalClock().getDt(), 0.05))
        return task.cont
