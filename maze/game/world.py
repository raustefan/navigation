"""The maze: floor, walls and landmarks from layout.txt, with their collision boxes."""
import math

from panda3d.core import TextureStage, Vec3

from .config import LAYOUT, WALL_HEIGHT
from .graphics import add_tangents, box_uvs, cylinder, linear, load_texture
from .maze import Maze, load_layout

BOX, SPHERE, CYLINDER = "box", "sphere", "cylinder"

# Colours (sRGB)
LAWN = (0.7, 1.0, 0.45, 1)        # the grass photo is autumnal -> tint it greener
WALL = (0.95, 0.92, 0.86, 1)      # all walls alike: only the landmarks should stand out
STONE = (0.82, 0.8, 0.76, 1)
WATER = (0.25, 0.55, 0.95, 1)
BRONZE = (0.75, 0.5, 0.28, 1)
BARK = (1.0, 0.85, 0.7, 1)
LEAVES = (0.35, 0.8, 0.3, 1)
OUTSIDE = (0.12, 0.12, 0.13, 1)
METAL = (0.15, 0.17, 0.16, 1)
WOOD = (0.72, 0.45, 0.22, 1)
GRANITE = (0.38, 0.38, 0.44, 1)
GLOW = (1.0, 0.92, 0.55, 1)
CLAY = (0.8, 0.42, 0.25, 1)
SOIL = (0.25, 0.17, 0.1, 1)
RED, YELLOW, PURPLE = (0.95, 0.15, 0.2, 1), (1.0, 0.85, 0.1, 1), (0.6, 0.25, 0.85, 1)


class World:
    def __init__(self, base):
        self.render = base.render
        # CC0 textures from Poly Haven, see assets/textures/LICENSE.md. Value = tile size in metres.
        self.textures = {
            "grass": (load_texture(base.loader, "leafy_grass_diff_2k.jpg"), 2.0),
            "bark": (load_texture(base.loader, "bark_brown_02_diff_2k.jpg"), 1.0),
            "plaster": (load_texture(base.loader, "grey_plaster_diff_2k.jpg"), 1.0),
        }
        # models/misc/sphere has no normals (no lighting) -> use the smiley sphere without its face.
        self.models = {BOX: add_tangents(base.loader.loadModel("models/box")),
                       SPHERE: add_tangents(base.loader.loadModel("models/smiley"))}
        self.colliders = []  # (min, max) per object, including the floor
        self.maze = Maze(load_layout(LAYOUT))
        self.build()

    def build(self):
        # Floor: grass inside the maze. A dark area around it, so in the bird's-eye view the edge
        # doesn't look like the maze continues outside (in first person you never see it).
        self.make(BOX, (0, 0, -0.25), (self.maze.width / 2, self.maze.depth / 2, 0.25), LAWN, "grass")
        self.make(BOX, (0, 0, -0.3), (self.maze.width / 2 + 30, self.maze.depth / 2 + 30, 0.29), OUTSIDE, collide=False)

        for x0, y0, x1, y1 in self.maze.walls():
            self.make(BOX, ((x0 + x1) / 2, (y0 + y1) / 2, WALL_HEIGHT / 2),
                      ((x1 - x0) / 2, (y1 - y0) / 2, WALL_HEIGHT / 2), WALL, "plaster")

        for kind, (x, y), heading in self.maze.landmarks():
            node = self.render.attachNewNode(kind)  # landmark in its own coordinates: centre = (0, 0), front = +y
            node.setPos(x, y, 0)
            node.setH(heading)
            half_x, half_y, height = getattr(self, kind)(node)
            if heading % 180:
                half_x, half_y = half_y, half_x
            self.block(x, y, half_x, half_y, height)

    # ---------- Landmarks ----------
    # All lower than the walls: you only see them once you are in the same corridor.
    # Each one builds itself around (0, 0) and returns its collision box: (half width, half depth, height).

    def part(self, node, shape, position, size, color, material=None, **cylinder_args):
        return self.make(shape, position, size, color, material, collide=False, parent=node, **cylinder_args)

    def fountain(self, node):
        self.part(node, CYLINDER, (0, 0, 0.25), (1.3, 1.3, 0.25), STONE, "plaster")         # basin
        self.part(node, CYLINDER, (0, 0, 0.26), (1.15, 1.15, 0.26), WATER)                  # water just below the rim
        self.part(node, CYLINDER, (0, 0, 0.65), (0.15, 0.15, 0.65), STONE, "plaster")       # column
        self.part(node, CYLINDER, (0, 0, 1.25), (0.55, 0.55, 0.08), STONE, "plaster")       # upper bowl
        self.part(node, CYLINDER, (0, 0, 1.26), (0.47, 0.47, 0.08), WATER)
        self.part(node, SPHERE, (0, 0, 1.5), (0.12, 0.12, 0.2), STONE, "plaster")
        return 1.05, 1.05, 1.6

    def statue(self, node):
        self.part(node, BOX, (0, 0, 0.6), (0.5, 0.5, 0.6), STONE, "plaster")                # pedestal
        self.part(node, CYLINDER, (0, 0, 1.65), (0.2, 0.2, 0.45), BRONZE, "plaster")        # body
        self.part(node, BOX, (0, 0, 1.95), (0.45, 0.09, 0.07), BRONZE, "plaster")           # arms
        self.part(node, SPHERE, (0, 0, 2.3), (0.17, 0.17, 0.19), BRONZE, "plaster")         # head
        return 0.5, 0.5, 2.5

    def tree(self, node):
        self.part(node, CYLINDER, (0, 0, 0.9), (0.16, 0.16, 0.9), BARK, "bark")              # trunk
        for dx, dy, z, r in ((0, 0, 2.0, 0.8), (0.45, 0.2, 1.65, 0.55), (-0.35, -0.3, 1.7, 0.5)):
            self.part(node, SPHERE, (dx, dy, z), (r, r, r), LEAVES, "grass")
        return 0.6, 0.6, 2.8  # the crown hangs at head height -> don't walk into it

    def bench(self, node):
        """Park bench, the seat faces forward (+y, in dead ends towards the open side)."""
        for dx in (-0.7, 0.7):
            for dy in (-0.15, 0.15):
                self.part(node, BOX, (dx, dy, 0.21), (0.04, 0.04, 0.21), METAL)              # legs
            self.part(node, BOX, (dx, -0.24, 0.65), (0.04, 0.03, 0.25), METAL)               # backrest support
        self.part(node, BOX, (0, 0, 0.45), (0.85, 0.24, 0.035), WOOD, "plaster")             # seat
        self.part(node, BOX, (0, -0.26, 0.75), (0.85, 0.03, 0.15), WOOD, "plaster")          # backrest
        return 0.85, 0.3, 0.9

    def obelisk(self, node):
        self.part(node, BOX, (0, 0, 0.15), (0.45, 0.45, 0.15), GRANITE, "plaster")           # pedestal
        self.part(node, CYLINDER, (0, 0, 1.4), (0.32, 0.32, 1.1), GRANITE, "plaster",        # shaft, narrowing upwards
                  segments=4, start_angle=45, top_radius=0.22)
        self.part(node, CYLINDER, (0, 0, 2.65), (0.22, 0.22, 0.15), GRANITE, "plaster",      # tip
                  segments=4, start_angle=45, top_radius=0.0)
        return 0.45, 0.45, 2.8

    def lamp(self, node):
        self.part(node, CYLINDER, (0, 0, 0.15), (0.16, 0.16, 0.15), METAL)                    # base
        self.part(node, CYLINDER, (0, 0, 1.25), (0.05, 0.05, 1.15), METAL)                    # pole
        self.part(node, CYLINDER, (0, 0, 2.58), (0.2, 0.2, 0.18), GLOW, segments=6)           # glass
        self.part(node, CYLINDER, (0, 0, 2.84), (0.28, 0.28, 0.08), METAL, segments=6, top_radius=0.0)  # roof
        return 0.2, 0.2, 2.9

    def planter(self, node):
        self.part(node, CYLINDER, (0, 0, 0.3), (0.55, 0.55, 0.3), CLAY, "plaster", top_radius=0.62)  # tub
        self.part(node, CYLINDER, (0, 0, 0.31), (0.52, 0.52, 0.3), SOIL)
        self.part(node, SPHERE, (0, 0, 0.75), (0.42, 0.42, 0.32), LEAVES, "grass")            # bush
        for i, color in enumerate((RED, YELLOW, PURPLE, RED, YELLOW, PURPLE)):
            a = i * math.pi / 3
            self.part(node, SPHERE, (0.3 * math.cos(a), 0.3 * math.sin(a), 0.9 + 0.08 * (i % 2)),
                      (0.11, 0.11, 0.11), color)                                              # flowers
        return 0.55, 0.55, 1.1

    def marker(self):
        """Player figure for the bird's-eye view: red dot with a white arrow in the facing direction (north = 0°)."""
        node = self.render.attachNewNode("marker")
        self.make(CYLINDER, (0, 0, 1.85), (0.4, 0.4, 0.05), (0.9, 0.15, 0.1, 1), parent=node, collide=False)
        arrow = cylinder(0.3, 0.05, 1.0, segments=3, start_angle=90)
        arrow.reparentTo(node)
        arrow.setPos(0, 0, 1.9)
        arrow.setScale(0.75, 1.1, 1)  # narrower, longer -> a clear tip
        arrow.setColor(*linear((1, 1, 1, 1)))
        # Pointer line for the test: shows the direction you are pointing in. Only visible in the test.
        pointer = self.make(BOX, (0, 2.2, 1.88), (0.06, 1.8, 0.02), (1, 1, 1, 1), parent=node, collide=False)
        pointer.setName("pointer")
        pointer.setDepthTest(False)  # draw above the walls, otherwise the line disappears under the wall tops
        pointer.setBin("fixed", 10)
        pointer.hide()
        return node

    # ---------- Building blocks ----------

    def make(self, shape, position, size, color, material=None, collide=True, parent=None, **cylinder_args):
        """Centre `position`, half-axes `size`. Cylinder: size = (radius, radius, half height)."""
        texture, meters = self.textures[material] if material else (None, 1.0)
        parent = parent or self.render
        if shape == BOX:  # models/box spans 0..1
            node = self.models[BOX].copyTo(parent)
            box_uvs(node, size, meters)
            node.setScale(*(2 * s for s in size))
            node.setPos(*(p - s for p, s in zip(position, size)))
        elif shape == SPHERE:  # models/smiley is centred on 0 (r=1); u once around, v from pole to pole
            node = self.models[SPHERE].copyTo(parent)
            node.setScale(*size)
            node.setPos(*position)
            node.setTexScale(TextureStage.getDefault(), 2 * math.pi * size[0] / meters, math.pi * size[2] / meters)
        else:
            node = cylinder(size[0], 2 * size[2], meters, **cylinder_args)
            node.reparentTo(parent)
            node.setPos(position[0], position[1], position[2] - size[2])
        node.setColor(*linear(color))
        if texture:
            node.setTexture(texture, 1)  # replaces the built-in texture (noise / smiley)
        else:
            node.setTextureOff(1)
        if collide:
            # Axis-aligned box. Round shapes slightly smaller, so you don't get stuck on the corners.
            half = Vec3(*size) * (1.0 if shape == BOX else 0.8)
            half.z = size[2]
            self.colliders.append((Vec3(*position) - half, Vec3(*position) + half))
        return node

    def block(self, x, y, half_x, half_y, height):
        """Invisible collision box from the floor up to `height`."""
        self.colliders.append((Vec3(x - half_x, y - half_y, 0), Vec3(x + half_x, y + half_y, height)))
