"""All tuning values in one place."""
from pathlib import Path

TEXTURES = Path(__file__).resolve().parents[2] / "assets" / "textures"  # textures shared with the test/ demo
LAYOUT = Path(__file__).resolve().parents[1] / "layout.txt"  # floor plan of the maze
RESULTS = Path(__file__).resolve().parents[1] / "results"     # data files per participant go here

# Maze
CELL_SIZE = 3.0           # m, width of a corridor
WALL_THICKNESS = 0.3      # m
WALL_HEIGHT = 3.0         # m, above eye height -> you can't look over the walls
START_HEADING = 0         # degrees, facing direction at the start: 0 = north (top of the floor plan), 90 = west

# Study conditions, chosen at launch:  python maze/main.py --mode bird
FIRST_PERSON, BIRD = "first-person", "bird"
DEFAULT_MODE = FIRST_PERSON
BIRD_VIEW_RADIUS = 5.0    # m, how far you can see around you in the bird's-eye view (one corridor = 3.3 m)
BIRD_CAMERA_HEIGHT = 20.0  # m above the ground (orthographic top-down view, height doesn't change the visible area)

# Study flow
LEARNING_REQUIRED = 1.0   # share of corridor cells that must be explored before the test (1.0 = all)
EXPLORE_DISTANCE = 4.0    # m, a cell counts as explored once its centre is this close and not hidden by a wall
                          # (4 m = the cell you stand in plus the neighbouring cells you can see into)
SKIP_KEY = "f12"          # experimenter: skip the learning phase or the current question
TEST_MOVE_RADIUS = 3.0    # m, how far you may walk away from the teleport point in the test
TEST_RANDOM_ORDER = True  # shuffle test points and questions per participant (seed = participant ID)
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
SUN_STRENGTH = 5.0        # PBR light: Lambert divides by π, hence > 1
SUN_COLOR = (1.0, 0.95, 0.85)
AMBIENT = (0.55, 0.62, 0.72)
VIEW_DISTANCE = 1500      # m
