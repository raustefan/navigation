"""Wires world, player, interface and study flow together; handles pause and the game loop."""
from direct.showbase.ShowBase import ShowBase
from panda3d.core import ClockObject, OrthographicLens, WindowProperties, loadPrcFileData

from .config import BIRD, BIRD_CAMERA_HEIGHT, BIRD_VIEW_RADIUS, START_HEADING, VIEW_DISTANCE
from .graphics import setup_lighting
from .player import Player
from .study import Study
from .ui import VIEW_MASK_RADIUS, create_hud, create_pause_menu, create_view_mask
from .world import World

loadPrcFileData("", "window-title Maze")


class MazeApp(ShowBase):
    def __init__(self, mode, participant):
        super().__init__()
        self.disableMouse()
        self.mode = mode
        self.camLens.setNearFar(0.05, VIEW_DISTANCE)

        setup_lighting(self)
        self.world = World(self)
        self.player = Player(self, self.world.colliders, self.world.maze.start(), START_HEADING, mode,
                             marker=self.world.marker())
        if mode == BIRD:
            # Top-down view without perspective (like a map); haze off, otherwise everything looks grey from above.
            self.camLens = OrthographicLens()
            self.camLens.setNearFar(1, BIRD_CAMERA_HEIGHT + 5)
            self.cam.node().setLens(self.camLens)
            self.render.clearFog()
            create_view_mask(self)  # create before the help text so the text is drawn on top
        self.hud, help_text = create_hud(self, crosshair=mode != BIRD)
        self.pause_menu = create_pause_menu((
            ("Continue", self.toggle_pause),
            ("Quit", self.userExit),
        ))
        self.accept("escape", self.toggle_pause)

        self.paused = False
        self.study = Study(self, participant, help_text)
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

    def userExit(self):
        self.study.close()
        super().userExit()

    def update(self, task):
        if self.mode == BIRD:
            self.fit_bird_view()
        dt = min(ClockObject.getGlobalClock().getDt(), 0.05)
        if not self.paused and not self.study.blocking:
            self.player.update(dt)
        self.study.update(dt)
        return task.cont

    def fit_bird_view(self):
        """Choose the visible area so the mask's view circle measures exactly BIRD_VIEW_RADIUS metres, at any window size."""
        aspect = self.getAspectRatio()
        across = 2 * BIRD_VIEW_RADIUS / VIEW_MASK_RADIUS  # metres across the shorter screen side
        self.camLens.setFilmSize(across * max(aspect, 1), across / min(aspect, 1))
