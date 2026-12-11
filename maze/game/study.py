"""Study flow (within-subject): 6 trials = 3 routes x 2 views (first person, bird's-eye) in random order.
Every trial: free exploration (learning), then the pointing test. Data logging for the whole session."""
import csv
import random
from datetime import datetime

from direct.gui.DirectFrame import DirectFrame
from direct.gui.OnscreenImage import OnscreenImage
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from .config import (
    BIRD,
    EXTRA_LEARNING_TIME,
    LEARNING_REQUIRED,
    LOG_INTERVAL,
    MODES,
    NO_ROUTE_TWICE_IN_A_ROW,
    RESULTS,
    SKIP_KEY,
    TARGETS_PER_POINT,
    TEST_MOVE_RADIUS,
    TEST_POINTS,
    TEST_RANDOM_ORDER,
)
from .maze import NAMES, bearing, compass
from .ui import ProgressRing

SCREEN_DELAY = 0.8  # s, clicks on a new screen are ignored this long (no accidental click-through)
SAVED_PAUSE = 0.6   # s pause after an answer before the next question appears
GREEN, GOLD = (0.35, 0.85, 0.45, 1), (1.0, 0.8, 0.2, 1)  # progress circle: filling / full
VIEW_NAMES = {BIRD: "Bird's-eye view"}  # anything else: first person


class CsvLog:
    """CSV file that writes every row immediately: after a crash everything up to then is kept."""

    def __init__(self, path, columns):
        self.path = path
        self.file = open(path, "w", newline="", encoding="utf-8", buffering=1)
        self.writer = csv.writer(self.file)
        self.writer.writerow(columns)

    def write(self, *values):
        self.writer.writerow([f"{v:.3f}" if isinstance(v, float) else v for v in values])

    def close(self):
        self.file.close()


def plan_trials(rng, routes, modes=MODES, no_repeat=NO_ROUTE_TWICE_IN_A_ROW):
    """[(mode, route), ...]: every route in every view once, in random order. With no_repeat the same route
    never comes twice in a row (shuffled again until that holds)."""
    trials = [(mode, route) for mode in modes for route in routes]
    for _ in range(1000):
        rng.shuffle(trials)
        if not no_repeat or all(a[1] != b[1] for a, b in zip(trials, trials[1:])):
            return list(trials)
    raise ValueError("No order without the same route twice in a row.")


def plan_test(maze, rng):
    """[(number, position, start heading, [(kind, position), ...], visible landmarks), ...] for one trial:
    per route always the same TARGETS_PER_POINT landmarks per test point (those you can't see there);
    order of points and questions and the start heading random."""
    positions = {kind: pos for kind, pos, _ in maze.landmarks()}
    plan = []
    for number, position in maze.test_points():
        if TEST_POINTS is not None and number not in TEST_POINTS:
            continue
        targets = [(kind, positions[kind]) for kind in maze.test_targets(number, position, TARGETS_PER_POINT)]
        if TEST_RANDOM_ORDER:
            rng.shuffle(targets)
        if targets:
            plan.append((number, position, rng.uniform(0, 360), targets, sorted(maze.near_landmarks(position))))
    if TEST_RANDOM_ORDER:
        rng.shuffle(plan)
    return plan


class Study:
    def __init__(self, app, participant, help_text, pictures):
        self.app, self.player, self.world = app, app.player, app.world
        self.participant = participant
        self.help = help_text
        self.pictures = pictures  # mode -> {kind: Texture}
        self.rng = random.Random(participant)  # same ID -> same order
        self.trials = plan_trials(self.rng, list(self.world.mazes))
        self.trial_index = -1
        self.points = []

        self.cells = []
        self.visited = set()
        self.time = 0.0       # study time in s, pauses excluded
        self.next_log = 0.0
        self.phase = "intro"  # intro -> (learning -> test) x 6 -> done
        self.point_index = -1
        self.question = None  # (kind, position) of the current question
        self.targets = []
        self.answer_time = 0.0
        self.extra_left = None  # s of exploring left after everything has been explored (None = not yet)
        self.question_count = 0
        self.cooldown = 0.0
        self.screen_action = None

        # Interface: progress circle top right (status text under it), question (picture + text) bottom centre,
        # a screen on top of everything.
        self.progress = ProgressRing(app.a2dTopRight, (-0.16, -0.16))
        self.status = OnscreenText(parent=app.a2dTopRight, pos=(-0.05, -0.32), scale=0.045, align=TextNode.ARight,
                                   fg=(1, 1, 1, 1), shadow=(0, 0, 0, 0.9), mayChange=True)
        self.progress.hide()
        self.prompt = OnscreenText(parent=app.a2dBottomCenter, pos=(0, 0.1), scale=0.06, fg=(1, 1, 0.6, 1),
                                   shadow=(0, 0, 0, 1), mayChange=True)
        # Picture of the landmark asked, bottom right: outside the view circle of the bird's-eye view.
        self.picture_frame = DirectFrame(parent=app.a2dBottomRight, pos=(-0.32, 0, 0.32), frameColor=(1, 1, 1, 0.9),
                                         frameSize=(-0.26, 0.26, -0.26, 0.26))
        first = next(iter(next(iter(pictures.values())).values()))
        self.picture = OnscreenImage(image=first, parent=self.picture_frame, scale=0.24)
        self.picture_frame.hide()
        self.screen = DirectFrame(frameColor=(0.05, 0.05, 0.07, 1), frameSize=(-9, 9, -9, 9))  # covers everything
        self.screen_text = OnscreenText(parent=self.screen, scale=0.06, fg=(1, 1, 1, 1), mayChange=True, wordwrap=28)
        self.screen_below = OnscreenText(parent=self.screen, pos=(0, -0.3), scale=0.06, fg=(1, 1, 1, 1),
                                         mayChange=True, wordwrap=28)  # text under the pictures
        # All landmark pictures in a row, on the screen before each learning phase: one row per view.
        self.galleries = {}
        for mode, textures in pictures.items():
            gallery = self.screen.attachNewNode(f"gallery {mode}")
            size = min(0.28, 2.6 / len(textures))
            for i, tex in enumerate(textures.values()):
                x = (i - (len(textures) - 1) / 2) * size * 1.08
                OnscreenImage(image=tex, parent=gallery, scale=size / 2, pos=(x, 0, -0.02))
            gallery.hide()
            self.galleries[mode] = gallery

        app.accept("mouse1", self.click)
        app.accept("enter", self.confirm)
        app.accept("space", self.confirm)
        app.accept("r", self.back_to_start)
        app.accept(SKIP_KEY, self.skip)

        self.open_logs()
        self.next_trial()

    # ---------- Current trial ----------

    @property
    def maze(self):
        return self.world.maze

    @property
    def bird(self):
        return self.app.mode == BIRD

    @property
    def trial(self):
        """(mode, route) of the current trial."""
        return self.trials[self.trial_index]

    # ---------- Screens ----------

    @property
    def blocking(self):
        """While a screen is shown, the player stands still."""
        return self.screen_action is not None or self.phase == "done"

    def show_screen(self, text, action, gallery=None, below=None):
        """`gallery`: mode whose landmark pictures are shown in a row, with `below` under them."""
        self.screen_text.setText(text)
        height = self.screen_text.textNode.getHeight() * 0.06
        if gallery is not None:
            self.screen_text.setPos(0, 0.25 + height - 0.06)  # ends just above the pictures
        else:
            self.screen_text.setPos(0, height / 2 - 0.05)  # vertically centred
        for mode, node in self.galleries.items():
            node.show() if mode == gallery else node.hide()
        self.screen_below.setText(below or "")
        self.screen.show()
        self.prompt.hide()
        self.picture_frame.hide()
        self.screen_action = action
        self.cooldown = SCREEN_DELAY

    def close_screen(self):
        action, self.screen_action = self.screen_action, None
        self.screen.hide()
        self.player.last_mouse = None  # no jump from mouse movements behind the screen
        action()

    def open_logs(self):
        RESULTS.mkdir(exist_ok=True)
        stem = f"{self.participant}_{datetime.now():%Y%m%d-%H%M%S}"
        self.answers = CsvLog(RESULTS / f"{stem}_pointing.csv", (
            "participant", "trial", "mode", "route", "question", "point", "landmark", "landmark_name",
            "start_heading", "x", "y", "pointed", "correct", "error", "abs_error", "rt", "visible_landmarks"))
        self.path = CsvLog(RESULTS / f"{stem}_path.csv", (
            "participant", "trial", "mode", "route", "time", "phase", "point", "x", "y", "heading", "explored",
            "event"))
        print(f"Saving data to: {RESULTS / stem}_*.csv")
        print("Trial order:", ", ".join(f"{mode} route {route}" for mode, route in self.trials))

    # ---------- Input ----------

    def click(self):
        if self.app.paused or self.cooldown > 0:
            return
        if self.screen_action:
            self.close_screen()
        elif self.phase == "test" and self.question:
            self.answer()

    def confirm(self):
        if self.app.paused or self.cooldown > 0:
            return
        if self.screen_action:
            self.close_screen()
        elif self.phase == "learning" and self.extra_left is not None:
            self.event("skip_extra_time")
            self.start_test_intro()

    def skip(self):
        """Experimenter: end the learning phase, or skip the current question without an answer."""
        if self.app.paused or self.screen_action:
            return
        if self.phase == "learning":
            self.event("skip_learning")
            self.start_test_intro()
        elif self.phase == "test" and self.question:
            self.answer(skipped=True)

    def back_to_start(self):
        if self.phase == "learning" and not self.app.paused and not self.screen_action:
            self.player.reset()
            self.event("back_to_start")

    # ---------- Learning phase ----------

    @property
    def explored(self):
        return len(self.visited) / len(self.cells) if self.cells else 0.0

    def next_trial(self):
        self.trial_index += 1
        if self.trial_index >= len(self.trials):
            return self.finish()
        mode, route = self.trial
        self.app.set_trial(mode, route)  # view and walls change behind the screen
        self.points = plan_test(self.maze, self.rng)
        self.point_index = -1
        bird = mode == BIRD
        view = VIEW_NAMES.get(mode, "First-person view")
        move = "with W A S D" if bird else "with W A S D and look around with the mouse"
        minutes = EXTRA_LEARNING_TIME / 60
        self.show_screen(
            f"Trial {self.trial_index + 1} of {len(self.trials)} – {view}\n\n"
            f"Learning phase: explore the maze. Move {move}.\n\n"
            "Remember well where these landmarks are:", self.start_learning, gallery=mode,
            below=("The circle in the top right corner fills up as you explore the maze. "
                   f"Once it is full, you have {minutes:g} more minute{'s' if minutes != 1 else ''} to keep "
                   "exploring, then the test starts by itself. You can also start it earlier with Enter."
                   "\n\nClick to start."))

    def start_learning(self):
        self.phase = "learning"
        self.cells = self.maze.cells()
        self.visited = set()
        self.extra_left = None
        self.player.set_leash(None)
        self.player.set_pointing(False)
        self.player.reset()
        self.progress.set(0.0)
        self.progress.show()
        self.status.setText("")
        self.status.show()
        self.help.setText("WASD: move | Shift: run\n"
                          + ("" if self.bird else "Mouse: look around | ") + "R: back to start | ESC: pause")
        self.event("start_learning")

    def update_learning(self, dt):
        self.visited.update(self.maze.seen_cells((self.player.pos.x, self.player.pos.y), self.cells))
        complete = self.explored >= LEARNING_REQUIRED
        self.progress.set(self.explored / LEARNING_REQUIRED, GOLD if complete else GREEN)
        if not complete:
            return
        if self.extra_left is None:  # just completed: the extra time starts
            self.event("learning_complete")
            self.extra_left = EXTRA_LEARNING_TIME
        self.extra_left -= dt
        if self.extra_left <= 0:
            self.event("extra_time_over")
            self.start_test_intro()
            return
        minutes, seconds = divmod(int(self.extra_left + 0.999), 60)
        self.status.setText(f"Everything explored!\nKeep exploring: {minutes}:{seconds:02d}\n"
                            "Enter: start the test now")

    # ---------- Test phase ----------

    def start_test_intro(self):
        self.phase = "test"
        self.extra_left = None
        self.progress.hide()
        self.status.hide()
        turn = "Turn the arrow with the mouse" if self.bird else "Turn with the mouse"
        self.show_screen(
            f"Trial {self.trial_index + 1} of {len(self.trials)} – Test phase\n\n"
            "You will now be taken to different places in this maze. "
            "There you can walk a few steps and look around to find out where you are.\n\n"
            "Then you will see a picture of a landmark. "
            f"{turn} to face exactly towards it (in a straight line, through the walls) and click."
            "\n\nClick to start.", self.next_point)

    def next_point(self):
        self.point_index += 1
        if self.point_index >= len(self.points):
            return self.next_trial()
        self.player.set_pointing(False)
        self.show_screen(f"Place {self.point_index + 1} of {len(self.points)}\n\nClick to go there.",
                         self.enter_point)

    def enter_point(self):
        number, position, heading, targets, _ = self.points[self.point_index]
        self.player.teleport(position, heading)
        self.player.set_leash(position, TEST_MOVE_RADIUS)
        self.player.set_pointing(True)
        self.help.setText("WASD: walk a few steps\n"
                          + ("Mouse: turn the arrow" if self.bird else "Mouse: look around") + " | Click: confirm direction")
        self.targets = list(targets)
        self.event(f"teleport_point_{number}")
        self.ask()

    def ask(self):
        if not self.targets:
            self.question = None
            return self.next_point()
        self.question = self.targets.pop(0)
        self.answer_time = 0.0
        turn = "Turn the arrow towards this landmark" if self.bird else "Turn towards this landmark"
        self.picture.setImage(self.pictures[self.app.mode][self.question[0]])
        self.picture_frame.show()
        self.prompt.setText(f"{turn} and click.")
        self.prompt.show()

    def answer(self, skipped=False):
        number, _, start_heading, _, near = self.points[self.point_index]
        kind, target = self.question
        mode, route = self.trial
        x, y = self.player.pos.x, self.player.pos.y
        correct = bearing((x, y), target)
        if skipped:
            pointed = error = abs_error = ""
        else:
            pointed = compass(self.player.heading)
            error = (pointed - correct + 180) % 360 - 180  # + = pointed too far clockwise (to the right)
            abs_error = abs(error)
        self.question_count += 1
        self.answers.write(self.participant, self.trial_index + 1, mode, route, self.question_count, number, kind,
                           NAMES[kind], compass(start_heading), x, y, pointed, correct, error, abs_error,
                           self.answer_time, "|".join(near))
        self.event(f"{'skip' if skipped else 'answer'}_{kind}")
        self.question = None
        self.picture_frame.hide()
        self.prompt.setText("Saved")
        self.cooldown = SAVED_PAUSE
        self.app.taskMgr.doMethodLater(SAVED_PAUSE, lambda task: self.ask(), "next-question")

    def finish(self):
        self.phase = "done"
        self.player.set_pointing(False)
        self.event("end")
        self.close()
        self.help.setText("")
        self.show_screen("Done – thank you very much!\n\nPlease let the experimenter know.", lambda: None)
        self.screen_action = None  # the screen stays; quit via ESC
        self.screen.show()

    def close(self):
        """Close the files (also when quitting in the middle: everything up to then is saved)."""
        if not self.answers.file.closed:
            if self.phase != "done":
                self.event("quit")
            self.answers.close()
            self.path.close()

    # ---------- Every frame ----------

    def update(self, dt):
        if self.app.paused:
            return
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.blocking or self.phase not in ("learning", "test"):
            return
        self.time += dt
        self.answer_time += dt
        if self.phase == "learning":
            self.update_learning(dt)
        if self.time >= self.next_log:
            self.next_log = self.time + LOG_INTERVAL
            self.log_position("")

    def event(self, name):
        self.log_position(name)

    def log_position(self, event):
        if self.path.file.closed or self.trial_index < 0:
            return
        index = min(self.trial_index, len(self.trials) - 1)  # "end" comes after the last trial
        mode, route = self.trials[index]
        point = self.points[self.point_index][0] if self.phase == "test" and self.point_index >= 0 else ""
        self.path.write(self.participant, index + 1, mode, route, self.time, self.phase, point,
                        self.player.pos.x, self.player.pos.y, compass(self.player.heading), self.explored, event)
