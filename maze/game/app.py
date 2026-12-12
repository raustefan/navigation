"""Wires world, player, interface and study flow together; switches view and route per trial; pause and game loop."""
from direct.showbase.ShowBase import ShowBase
from panda3d.core import ClockObject, OrthographicLens, WindowProperties, loadPrcFileData

from .config import BIRD, BIRD_CAMERA_HEIGHT, BIRD_VIEW_RADIUS, FIRST_PERSON, MODES, START_HEADING, VIEW_DISTANCE
from .graphics import setup_lighting
from .pictures import capture_landmarks
from .player import Player
from .study import Study
from .ui import VIEW_MASK_RADIUS, create_hud, create_pause_menu, create_view_mask
from .world import World

loadPrcFileData("", "window-title Maze")


class MazeApp(ShowBase):
    def __init__(self, participant):
        super().__init__()
        self.disableMouse()
        self.mode = FIRST_PERSON
        self.camLens.setNearFar(0.05, VIEW_DISTANCE)
        self.lenses = {FIRST_PERSON: self.camLens, BIRD: OrthographicLens()}
        # Bird's-eye view: top-down without perspective (like a map).
        self.lenses[BIRD].setNearFar(1, BIRD_CAMERA_HEIGHT + 5)

        setup_lighting(self)
        self.world = World(self)
        self.player = Player(self, self.world.colliders, self.world.maze.start(), START_HEADING, FIRST_PERSON,
                             marker=self.world.marker())
        self.view_mask = create_view_mask(self)  # create before the help text so the text is drawn on top
        # Pictures of the landmarks for both views (the landmarks are the same on every route).
        pictures = {mode: capture_landmarks(self, self.world, top_down=mode == BIRD) for mode in MODES}
        self.hud, help_text = create_hud(self)
        self.crosshair = self.hud.find("crosshair")
        self.pause_menu = create_pause_menu((
            ("Continue", self.toggle_pause),
            ("Quit", self.userExit),
        ))
        self.accept("escape", self.toggle_pause)

        self.paused = False
        self.set_mode(FIRST_PERSON)
        self.study = Study(self, participant, help_text, pictures)
        self.set_paused(False)
        self.taskMgr.add(self.update, "update")

    def set_trial(self, mode, route):
        """Switches to the view and route of a trial; the player stands at the start."""
        self.world.set_route(route)
        self.player.start = self.world.maze.start()
        self.set_mode(mode)

    def set_mode(self, mode):
        self.mode = mode
        bird = mode == BIRD
        self.camLens = self.lenses[mode]
        self.cam.node().setLens(self.camLens)
        if bird:
            self.render.clearFog()  # haze would make everything look grey from above
            self.view_mask.show()
            self.crosshair.hide()
            self.fit_bird_view()
        else:
            self.render.setFog(self.fog)
            self.view_mask.hide()
            self.crosshair.show()
        self.player.set_mode(mode)

    def toggle_pause(self):
        self.set_paused(not self.paused)

    def set_paused(self, paused):
        self.paused = paused
        self.pause_menu.show() if paused else self.pause_menu.hide()
        self.hud.hide() if paused else self.hud.show()
        self.update_cursor()

    def update_cursor(self):
        """Pointer free for the pause menu; otherwise hidden and captured."""
        props = WindowProperties()
        props.setCursorHidden(not self.paused)
        props.setMouseMode(WindowProperties.M_absolute if self.paused else WindowProperties.M_relative)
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
        self.lenses[BIRD].setFilmSize(across * max(aspect, 1), across / min(aspect, 1))
