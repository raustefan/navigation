"""All tuning values in one place."""
from pathlib import Path

TEXTURES = Path(__file__).resolve().parents[2] / "assets" / "textures"  # textures shared with the maze/ version

# Controls
MOUSE_SENSITIVITY = 0.2   # degrees per pixel

# Movement (values as in Minecraft)
WALK_SPEED = 4.3          # m/s
SPRINT_SPEED = 5.6        # m/s
GRAVITY = 32.0            # m/s²
JUMP_SPEED = 9.0          # m/s -> about 1.25 m jump height

# Player body: 0.6 x 0.6 x 1.8 m as in Minecraft
EYE_HEIGHT = 1.62         # m
PLAYER_RADIUS = 0.3       # m
PLAYER_HEIGHT = 1.8       # m
WORLD_LIMIT = 99          # m, you can't walk further away than this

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
