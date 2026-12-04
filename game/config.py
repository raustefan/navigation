"""Alle Stellschrauben an einem Ort."""
from pathlib import Path

TEXTURES = Path(__file__).parent.parent / "assets" / "textures"

# Steuerung
MOUSE_SENSITIVITY = 0.2   # Grad pro Pixel

# Bewegung (Werte wie in Minecraft)
WALK_SPEED = 4.3          # m/s
SPRINT_SPEED = 5.6        # m/s
GRAVITY = 32.0            # m/s²
JUMP_SPEED = 9.0          # m/s -> ca. 1,25 m Sprunghöhe

# Spielerkörper: 0,6 x 0,6 x 1,8 m wie in Minecraft
EYE_HEIGHT = 1.62         # m
PLAYER_RADIUS = 0.3       # m
PLAYER_HEIGHT = 1.8       # m
WORLD_LIMIT = 99          # m, weiter weg darf man nicht laufen

# Kamera
FOV = 90                  # horizontal
SPRINT_FOV = 100          # Minecraft weitet das Sichtfeld beim Rennen
BOB_STRIDE = 1.6          # m pro Schrittpaar
BOB_HEIGHT = 0.06         # m
BOB_SWAY = 0.04           # m seitlich

# Licht
SKY_ZENITH = (0.1, 0.36, 0.9)    # Himmel direkt über dem Kopf (sRGB)
SKY_HORIZON = (0.68, 0.83, 0.98)  # heller Dunst am Horizont, auch Farbe des Nebels
HAZE = 0.004              # Dunstdichte: kleiner = klarere Fernsicht
SUN_STRENGTH = 5.0        # PBR-Licht: Lambert teilt durch π, daher > 1
SUN_COLOR = (1.0, 0.95, 0.85)
AMBIENT = (0.55, 0.62, 0.72)
VIEW_DISTANCE = 1500      # m
