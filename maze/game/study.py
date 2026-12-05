"""Study flow: learning phase (free exploration) and test phase (pointing towards landmarks), with data logging."""
import csv
import random
from datetime import datetime

from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from .config import BIRD, LEARNING_REQUIRED, LOG_INTERVAL, RESULTS, SKIP_KEY, TEST_MOVE_RADIUS, TEST_RANDOM_ORDER
from .maze import NAMES, bearing, compass

SCREEN_DELAY = 0.8  # s, clicks on a new screen are ignored this long (no accidental click-through)
SAVED_PAUSE = 0.6   # s pause after an answer before the next question appears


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


class Study:
    def __init__(self, app, participant, help_text):
        self.app, self.player, self.maze = app, app.player, app.world.maze
        self.bird = app.mode == BIRD
        self.participant = participant
        self.help = help_text
        self.rng = random.Random(participant)  # same ID -> same order
        self.points = self.plan_test()

        self.cells = self.maze.cells()
        self.visited = set()
        self.time = 0.0       # study time in s, pauses excluded
        self.next_log = 0.0
        self.phase = "intro"  # intro -> learning -> test -> done
        self.point_index = -1
        self.question = None  # (kind, position) of the current question
        self.answer_time = 0.0
        self.trial = 0
        self.cooldown = 0.0
        self.screen_action = None

        RESULTS.mkdir(exist_ok=True)
        stem = f"{participant}_{app.mode}_{datetime.now():%Y%m%d-%H%M%S}"
        self.answers = CsvLog(RESULTS / f"{stem}_pointing.csv", (
            "participant", "mode", "trial", "point", "landmark", "landmark_name", "start_heading",
            "x", "y", "pointed", "correct", "error", "abs_error", "rt", "visible_landmarks"))
        self.path = CsvLog(RESULTS / f"{stem}_path.csv", (
            "participant", "mode", "time", "phase", "point", "x", "y", "heading", "explored", "event"))
        print(f"Saving data to: {RESULTS / stem}_*.csv")

        # Interface: progress top right, question bottom centre, a screen for instructions on top of everything.
        self.progress = OnscreenText(parent=app.a2dTopRight, pos=(-0.05, -0.1), scale=0.055, align=TextNode.ARight,
                                     fg=(1, 1, 1, 1), shadow=(0, 0, 0, 0.9), mayChange=True)
        self.prompt = OnscreenText(parent=app.a2dBottomCenter, pos=(0, 0.22), scale=0.075, fg=(1, 1, 0.6, 1),
                                   shadow=(0, 0, 0, 1), mayChange=True)
        self.screen = DirectFrame(frameColor=(0.05, 0.05, 0.07, 1), frameSize=(-9, 9, -9, 9))  # covers everything
        self.screen_text = OnscreenText(parent=self.screen, scale=0.06, fg=(1, 1, 1, 1), mayChange=True, wordwrap=28)

        app.accept("mouse1", self.click)
        app.accept("enter", self.confirm)
        app.accept("space", self.confirm)
        app.accept("r", self.back_to_start)
        app.accept(SKIP_KEY, self.skip)

        names = ", ".join(NAMES[kind] for kind, _, _ in self.maze.landmarks())
        move = "with W A S D" if self.bird else "with W A S D and look around with the mouse"
        self.show_screen(
            "Learning phase\n\n"
            f"Explore the maze. Move {move}.\n\n"
            f"Remember well where these things are:\n{names}\n\n"
            "The top right corner shows how much of the maze you have explored. "
            "Once you have seen everything, you can continue to the test.\n\n"
            "Click to start.", self.start_learning)

    # ---------- Planning ----------

    def plan_test(self):
        """Test points with their questions. Only landmarks you can't see from there are asked."""
        points = self.maze.test_points()
        if TEST_RANDOM_ORDER:
            self.rng.shuffle(points)
        plan = []
        for number, position in points:
            near = self.maze.near_landmarks(position)
            targets = [(kind, pos) for kind, pos, _ in self.maze.landmarks() if kind not in near]
            if TEST_RANDOM_ORDER:
                self.rng.shuffle(targets)
            if not targets:
                print(f"Note: all landmarks are visible from test point {number}, it is skipped.")
                continue
            plan.append((number, position, self.rng.uniform(0, 360), targets, sorted(near)))
        return plan

    # ---------- Screens ----------

    @property
    def blocking(self):
        """While a screen is shown, the player stands still."""
        return self.screen_action is not None or self.phase == "done"

    def show_screen(self, text, action):
        self.screen_text.setText(text)
        self.screen_text.setPos(0, self.screen_text.textNode.getHeight() * 0.06 / 2 - 0.05)  # vertically centred
        self.screen.show()
        self.prompt.hide()
        self.screen_action = action
        self.cooldown = SCREEN_DELAY

    def close_screen(self):
        action, self.screen_action = self.screen_action, None
        self.screen.hide()
        self.player.last_mouse = None  # no jump from mouse movements behind the screen
        action()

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
        elif self.phase == "learning" and self.explored >= LEARNING_REQUIRED:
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
        return len(self.visited) / len(self.cells)

    def start_learning(self):
        self.phase = "learning"
        self.player.reset()
        self.help.setText("WASD: move | Shift: run\n"
                          + ("" if self.bird else "Mouse: look around | ") + "R: back to start | ESC: pause")
        self.event("start_learning")

    def update_learning(self):
        was_complete = self.explored >= LEARNING_REQUIRED
        self.visited.update(self.maze.seen_cells((self.player.pos.x, self.player.pos.y), self.cells))
        if not was_complete and self.explored >= LEARNING_REQUIRED:
            self.event("learning_complete")
        text = f"Explored: {self.explored:.0%}"
        if self.explored >= LEARNING_REQUIRED:
            text += "\nEverything explored!\nEnter: continue to the test"
        self.progress.setText(text)

    # ---------- Test phase ----------

    def start_test_intro(self):
        self.phase = "test"
        self.progress.hide()
        turn = "Turn the arrow with the mouse" if self.bird else "Turn with the mouse"
        self.show_screen(
            "Test phase\n\n"
            "You will now be taken to different places in the maze. "
            "There you can walk a few steps and look around to find out where you are.\n\n"
            "Then you will be asked where a certain landmark is. "
            f"{turn} to face exactly towards it (in a straight line, through the walls) and click.\n\n"
            "Click to start.", self.next_point)

    def next_point(self):
        self.point_index += 1
        if self.point_index >= len(self.points):
            return self.finish()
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
        turn = "Turn the arrow towards it" if self.bird else "Turn towards it"
        self.prompt.setText(f"Where is the {NAMES[self.question[0]]}?\n{turn} and click.")
        self.prompt.show()

    def answer(self, skipped=False):
        number, _, start_heading, _, near = self.points[self.point_index]
        kind, target = self.question
        x, y = self.player.pos.x, self.player.pos.y
        correct = bearing((x, y), target)
        if skipped:
            pointed = error = abs_error = ""
        else:
            pointed = compass(self.player.heading)
            error = (pointed - correct + 180) % 360 - 180  # + = pointed too far clockwise (to the right)
            abs_error = abs(error)
        self.trial += 1
        self.answers.write(self.participant, self.app.mode, self.trial, number, kind, NAMES[kind],
                           compass(start_heading), x, y, pointed, correct, error, abs_error, self.answer_time,
                           "|".join(near))
        self.event(f"{'skip' if skipped else 'answer'}_{kind}")
        self.question = None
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
            self.update_learning()
        if self.time >= self.next_log:
            self.next_log = self.time + LOG_INTERVAL
            self.log_position("")

    def event(self, name):
        self.log_position(name)

    def log_position(self, event):
        if self.phase == "done" and event != "end":
            return
        point = self.points[self.point_index][0] if self.phase == "test" and self.point_index >= 0 else ""
        self.path.write(self.participant, self.app.mode, self.time, self.phase, point,
                        self.player.pos.x, self.player.pos.y, compass(self.player.heading), self.explored, event)
