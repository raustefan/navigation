"""All tuning values in one place."""
from pathlib import Path

TEXTURES = Path(__file__).resolve().parents[2] / "assets" / "textures"  # textures shared with the test/ demo
# The three routes: same border, start, landmarks and test points, a few inner walls differ.
ROUTES = {n: Path(__file__).resolve().parents[1] / "layouts" / f"route_{n}.txt" for n in (1, 2, 3)}
RESULTS = Path(__file__).resolve().parents[1] / "results"     # data files per participant go here

# Maze
CELL_SIZE = 3.0           # m, width of a corridor
WALL_THICKNESS = 0.3      # m
WALL_HEIGHT = 3.0         # m, above eye height -> you can't look over the walls
START_HEADING = 0         # degrees, facing direction at the start: 0 = north (top of the floor plan), 90 = west
# A few single wall pieces painted in a bright colour (sRGB) as extra orientation cues; all other walls stay plain.
# Chosen automatically among the walls all three routes share, spread over the maze, the same for every route and
# participant. Change the seed for other pieces.
ACCENT_WALL_COLORS = [
    (0.85, 0.22, 0.2, 1),   # red
    (0.22, 0.45, 0.9, 1),   # blue
    (1.0, 0.8, 0.15, 1),    # yellow
    (0.25, 0.7, 0.35, 1),   # green
    (0.65, 0.35, 0.85, 1),  # purple
]
ACCENT_WALL_SEED = 0

# Views. Within-subject design: every participant plays every route in both views.
FIRST_PERSON, BIRD = "first-person", "bird"
MODES = (FIRST_PERSON, BIRD)
BIRD_VIEW_RADIUS = 5.0    # m, how far you can see around you in the bird's-eye view (one corridor = 3.3 m)
BIRD_CAMERA_HEIGHT = 20.0  # m above the ground (orthographic top-down view, height doesn't change the visible area)

# Study flow: 6 trials (3 routes x 2 views) in random order. Each trial = free exploration + pointing test.
NO_ROUTE_TWICE_IN_A_ROW = True  # the same route never directly follows itself (less carry-over between trials)
TEST_POINTS = (1, 3, 5)   # numbered points from the floor plans used in the test (None = all of them)
TARGETS_PER_POINT = 3     # landmarks asked at every test point: per route always the same ones, for every participant
LEARNING_REQUIRED = 1.0   # share of corridor cells that must be explored before the test (1.0 = all)
EXTRA_LEARNING_TIME = 300.0  # s of free exploring left once the progress circle is full; then the test starts by
                             # itself (Enter starts it earlier). Pauses don't count.
EXPLORE_DISTANCE = 4.0    # m, a cell counts as explored once its centre is this close and not hidden by a wall
                          # (4 m = the cell you stand in plus the neighbouring cells you can see into)
SKIP_KEY = "f12"          # experimenter: skip the learning phase or the current question
TEST_MOVE_RADIUS = 3.0    # m, how far you may walk away from the teleport point in the test
TEST_RANDOM_ORDER = True  # shuffle test points and questions per trial (seed = participant ID)
LOG_INTERVAL = 0.1        # s between two rows in the path log

# Controls
MOUSE_SENSITIVITY = 0.2   # degrees per pixel

# Movement (values as in Minecraft)
WALK_SPEED = 4.3          # m/s
SPRINT_SPEED = 5.6        # m/s
GRAVITY = 32.0            # m/s²
JUMP_SPEED = 9.0          # m/s -> about 1.25 m jump height
JUMP_ENABLED = False      # off in the maze: nobody should look over the walls

# Player body: 0.6 x 0.6 x 1.8 m as in Minecraft
EYE_HEIGHT = 1.62         # m
PLAYER_RADIUS = 0.3       # m
PLAYER_HEIGHT = 1.8       # m

# Camera
FOV = 90                  # horizontal
SPRINT_FOV = 100          # Minecraft widens the field of view while sprinting
BOB_STRIDE = 1.6          # m per pair of steps
BOB_HEIGHT = 0.06         # m
BOB_SWAY = 0.04           # m sideways

# Light
SKY_ZENITH = (0.1, 0.36, 0.9)    # sky straight overhead (sRGB)
SKY_HORIZON = (0.68, 0.83, 0.98)  # light haze at the horizon, also the fog colour
HAZE = 0.004              # haze density: smaller = clearer view into the distance
# No sun and no shadows: nothing in the lighting may hint at a compass direction. Instead a light from straight
# above (lights every wall the same, whichever way it faces) and a light moving with the camera (gives depth).
TOP_LIGHT = 3.5           # PBR light: Lambert divides by π, hence > 1
HEAD_LIGHT = 2.5
LIGHT_COLOR = (1.0, 0.97, 0.92)
AMBIENT = (0.6, 0.65, 0.72)
VIEW_DISTANCE = 1500      # m
