"""The maze: floor, landmarks (the same on every route) and the walls of the current route, with collision boxes."""
import math

from panda3d.core import CardMaker, PNMImage, Texture, TextureStage, TransparencyAttrib, Vec3

from .config import ACCENT_WALL_COLORS, ACCENT_WALL_SEED, ROUTES, WALL_HEIGHT
from .graphics import add_tangents, box_uvs, cylinder, linear, load_texture, unlit
from .maze import Maze, check_routes, load_layout

BOX, SPHERE, CYLINDER = "box", "sphere", "cylinder"

# Colours (sRGB)
LAWN = (0.7, 1.0, 0.45, 1)        # the grass photo is autumnal -> tint it greener
WALL = (1.0, 0.97, 0.92, 1)       # plain walls: light sandstone bricks
PLINTH = (0.8, 0.78, 0.74, 1)     # stone base of the walls
CAP = (0.95, 0.93, 0.9, 1)        # stone top of the walls (what you see of a wall from above)
MARBLE = (0.95, 0.94, 0.92, 1)
GOLD = (1.0, 0.78, 0.3, 1)
LEAVES_DARK = (0.22, 0.6, 0.2, 1)
STONE = (0.82, 0.8, 0.76, 1)
WATER = (0.25, 0.55, 0.95, 1)
BRONZE = (0.75, 0.5, 0.28, 1)
BARK = (1.0, 0.85, 0.7, 1)
LEAVES = (0.35, 0.8, 0.3, 1)
OUTSIDE = (0.12, 0.12, 0.13, 1)
METAL = (0.15, 0.17, 0.16, 1)
WOOD = (0.72, 0.45, 0.22, 1)
GRANITE = (0.5, 0.5, 0.56, 1)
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
            "bricks": (load_texture(base.loader, "white_sandstone_bricks_diff_1k.jpg"), 2.0),
            "smooth": (load_texture(base.loader, "white_plaster_02_diff_1k.jpg"), 2.0),
            "stone": (load_texture(base.loader, "stone_wall_diff_1k.jpg"), 1.0),
            "granite": (load_texture(base.loader, "granite_tile_diff_1k.jpg"), 1.0),
            "marble": (load_texture(base.loader, "marble_01_diff_1k.jpg"), 1.0),
            "wood": (load_texture(base.loader, "wood_table_001_diff_1k.jpg"), 1.0),
        }
        # models/misc/sphere has no normals (no lighting) -> use the smiley sphere without its face.
        self.models = {BOX: add_tangents(base.loader.loadModel("models/box")),
                       SPHERE: add_tangents(base.loader.loadModel("models/smiley"))}
        self.colliders = []  # (min, max) per object: floor, landmarks and the walls of the current route
        self.landmark_nodes = {}  # kind -> (node, height): for the pictures in the test
        grids = {n: load_layout(path) for n, path in ROUTES.items()}
        check_routes(list(grids.values()))
        self.mazes = {n: Maze(grid) for n, grid in grids.items()}
        first = next(iter(self.mazes.values()))
        # The coloured wall pieces: only walls all routes share, so they are the same on every route.
        self.accents = first.accent_walls(len(ACCENT_WALL_COLORS), ACCENT_WALL_SEED,
                                          [m.grid for m in self.mazes.values()])
        self.build(first)
        self.fixed_colliders = list(self.colliders)
        self.walls_node = None
        self.route = None
        self.set_route(next(iter(self.mazes)))

    def build(self, maze):
        """What is the same on every route: floor and landmarks."""
        # Floor: grass inside the maze. A dark area around it, so in the bird's-eye view the edge
        # doesn't look like the maze continues outside (in first person you never see it).
        self.floor = self.make(BOX, (0, 0, -0.25), (maze.width / 2, maze.depth / 2, 0.25), LAWN, "grass")
        self.outside = self.make(BOX, (0, 0, -0.3), (maze.width / 2 + 30, maze.depth / 2 + 30, 0.29),
                                 OUTSIDE, collide=False)

        for kind, (x, y), heading in maze.landmarks():
            node = self.render.attachNewNode(kind)  # landmark in its own coordinates: centre = (0, 0), front = +y
            node.setPos(x, y, 0)
            node.setH(heading)
            half_x, half_y, height = getattr(self, kind)(node)
            if heading % 180:
                half_x, half_y = half_y, half_x
            self.block(x, y, half_x, half_y, height)
            self.landmark_nodes[kind] = (node, height)

    def set_route(self, number):
        """Replaces the walls with those of route `number` (also their collision boxes)."""
        self.route = number
        self.maze = self.mazes[number]
        if self.walls_node is not None:
            self.walls_node.removeNode()
        self.walls_node = self.render.attachNewNode(f"walls route {number}")
        self.colliders[:] = self.fixed_colliders  # in place: the player keeps a reference to this list

        # Plain brick walls on a stone base, with a stone cap on top. Caps and bases of walls running north-south
        # sit 4 mm higher than those running east-west, so where they overlap at a corner they don't flicker.
        for x0, y0, x1, y1 in self.maze.walls():
            self.make(BOX, ((x0 + x1) / 2, (y0 + y1) / 2, WALL_HEIGHT / 2),
                      ((x1 - x0) / 2, (y1 - y0) / 2, WALL_HEIGHT / 2), WALL, "bricks", parent=self.walls_node)
            lift = 0.004 if y1 - y0 > x1 - x0 else 0.0
            self.slab((x0, y0, x1, y1), 0.03, 0.0, 0.3 + lift, PLINTH, "stone")
            self.slab((x0, y0, x1, y1), 0.06, WALL_HEIGHT, WALL_HEIGHT + 0.1 + lift, CAP, "smooth")
        # A few wall pieces in a bright, smooth paint, cap included (so they show in the bird's-eye view too).
        for (x0, y0, x1, y1), color in zip(self.accents, ACCENT_WALL_COLORS):
            self.slab((x0, y0, x1, y1), 0.005, 0.0, WALL_HEIGHT, color, "smooth")
            self.slab((x0, y0, x1, y1), 0.065, WALL_HEIGHT, WALL_HEIGHT + 0.11, color, "smooth")
        self.walls_node.flattenStrong()  # many small boxes -> few draw calls

    # ---------- Landmarks ----------
    # All lower than the walls: you only see them once you are in the same corridor.
    # Each one builds itself around (0, 0) and returns its collision box: (half width, half depth, height).

    def part(self, node, shape, position, size, color, material=None, **cylinder_args):
        return self.make(shape, position, size, color, material, collide=False, parent=node, **cylinder_args)

    def fountain(self, node):
        self.part(node, CYLINDER, (0, 0, 0.25), (1.3, 1.3, 0.25), MARBLE, "marble", segments=8, start_angle=22.5)  # basin
        self.part(node, CYLINDER, (0, 0, 0.26), (1.17, 1.17, 0.26), WATER, segments=8, start_angle=22.5)  # water
        self.part(node, CYLINDER, (0, 0, 0.65), (0.15, 0.15, 0.65), MARBLE, "marble")          # column
        self.part(node, CYLINDER, (0, 0, 1.25), (0.6, 0.6, 0.08), MARBLE, "marble", top_radius=0.65)  # upper bowl
        self.part(node, CYLINDER, (0, 0, 1.26), (0.53, 0.53, 0.08), WATER)
        self.part(node, CYLINDER, (0, 0, 1.38), (0.08, 0.08, 0.1), MARBLE, "marble")           # spout
        self.part(node, SPHERE, (0, 0, 1.55), (0.13, 0.13, 0.13), (0.85, 0.93, 1.0, 1))        # water bubbling up
        for i in range(8):  # small jets around the basin, splashing inwards
            a = math.radians(i * 45)
            self.part(node, SPHERE, (0.95 * math.cos(a), 0.95 * math.sin(a), 0.6), (0.07, 0.07, 0.12),
                      (0.85, 0.93, 1.0, 1))
        return 1.05, 1.05, 1.6

    def statue(self, node):
        """A figure holding up a torch on a two-step marble pedestal."""
        self.part(node, BOX, (0, 0, 0.15), (0.65, 0.65, 0.15), MARBLE, "marble")               # lower step
        self.part(node, BOX, (0, 0, 0.75), (0.48, 0.48, 0.45), MARBLE, "marble")               # pedestal
        for dx in (-0.1, 0.1):
            self.part(node, CYLINDER, (dx, 0, 1.5), (0.08, 0.08, 0.3), BRONZE, "plaster")      # legs
        self.part(node, CYLINDER, (0, 0, 2.0), (0.19, 0.19, 0.25), BRONZE, "plaster", top_radius=0.22)  # body
        self.part(node, BOX, (0, 0, 2.2), (0.3, 0.12, 0.06), BRONZE, "plaster")                # shoulders
        self.part(node, CYLINDER, (-0.26, 0, 1.98), (0.055, 0.055, 0.22), BRONZE, "plaster")   # arm down
        self.part(node, CYLINDER, (0.26, 0, 2.45), (0.055, 0.055, 0.25), BRONZE, "plaster")    # arm up
        self.part(node, CYLINDER, (0.26, 0, 2.76), (0.09, 0.09, 0.07), GOLD, "plaster", top_radius=0.12)  # torch
        self.part(node, SPHERE, (0, 0, 2.42), (0.14, 0.14, 0.16), BRONZE, "plaster")           # head
        return 0.65, 0.65, 2.8

    def tree(self, node):
        self.part(node, CYLINDER, (0, 0, 0.9), (0.16, 0.16, 0.9), BARK, "bark", top_radius=0.12)  # trunk
        for dx, dy, z, r, color in ((0, 0, 2.05, 0.85, LEAVES), (0.55, 0.25, 1.75, 0.55, LEAVES_DARK),
                                    (-0.45, -0.35, 1.8, 0.55, LEAVES), (-0.35, 0.5, 1.85, 0.5, LEAVES_DARK),
                                    (0.35, -0.5, 1.8, 0.5, LEAVES_DARK), (0.1, 0.1, 2.6, 0.5, LEAVES)):
            self.part(node, SPHERE, (dx, dy, z), (r, r, r * 0.9), color, "grass")
        return 0.6, 0.6, 2.8  # the crown hangs at head height -> don't walk into it

    def bench(self, node):
        """Park bench with wooden slats, the seat faces forward (+y, in dead ends towards the open side)."""
        for dx in (-0.75, 0.75):
            for dy in (-0.17, 0.17):
                self.part(node, BOX, (dx, dy, 0.21), (0.04, 0.04, 0.21), METAL)                # legs
            self.part(node, BOX, (dx, -0.26, 0.65), (0.04, 0.03, 0.25), METAL)                 # backrest support
            self.part(node, BOX, (dx, 0.0, 0.6), (0.035, 0.24, 0.03), METAL)                   # armrest
        for dy in (-0.18, -0.06, 0.06, 0.18):
            self.part(node, BOX, (0, dy, 0.45), (0.85, 0.05, 0.03), WOOD, "wood")              # seat slats
        for z in (0.68, 0.84):
            self.part(node, BOX, (0, -0.28, z), (0.85, 0.025, 0.06), WOOD, "wood")             # backrest slats
        return 0.85, 0.32, 0.9

    def obelisk(self, node):
        self.part(node, BOX, (0, 0, 0.1), (0.55, 0.55, 0.1), GRANITE, "granite")              # lower step
        self.part(node, BOX, (0, 0, 0.3), (0.42, 0.42, 0.1), GRANITE, "granite")              # pedestal
        self.part(node, CYLINDER, (0, 0, 1.45), (0.32, 0.32, 1.05), GRANITE, "granite",       # shaft, narrowing upwards
                  segments=4, start_angle=45, top_radius=0.22)
        self.part(node, CYLINDER, (0, 0, 2.65), (0.22, 0.22, 0.15), GOLD, "plaster",          # golden tip
                  segments=4, start_angle=45, top_radius=0.0)
        return 0.55, 0.55, 2.8

    def lamp(self, node):
        # Warm glow around its foot: makes the lamp easy to spot from above, where you only see its roof.
        cards = CardMaker("light pool")
        cards.setFrame(-1.3, 1.3, -1.3, 1.3)
        pool = unlit(node.attachNewNode(cards.generate()))
        pool.setP(-90)
        pool.setZ(0.03)
        pool.setTexture(glow_texture(), 1)
        pool.setColor(*linear((1.0, 0.86, 0.45, 1)))
        pool.setTransparency(TransparencyAttrib.M_alpha)
        pool.setDepthWrite(False)
        self.part(node, CYLINDER, (0, 0, 0.15), (0.16, 0.16, 0.15), METAL)                    # base
        self.part(node, CYLINDER, (0, 0, 1.25), (0.05, 0.05, 1.15), METAL)                    # pole
        self.part(node, CYLINDER, (0, 0, 2.43), (0.12, 0.12, 0.03), METAL, segments=6)        # holder
        unlit(self.part(node, CYLINDER, (0, 0, 2.6), (0.2, 0.2, 0.15), GLOW, segments=6, top_radius=0.24))  # glass
        self.part(node, CYLINDER, (0, 0, 2.83), (0.3, 0.3, 0.08), METAL, segments=6, top_radius=0.0)  # roof
        self.part(node, SPHERE, (0, 0, 2.94), (0.05, 0.05, 0.05), METAL)                      # knob
        return 0.2, 0.2, 2.9

    def planter(self, node):
        self.part(node, CYLINDER, (0, 0, 0.3), (0.55, 0.55, 0.3), CLAY, "plaster", top_radius=0.62)  # tub
        self.part(node, CYLINDER, (0, 0, 0.31), (0.52, 0.52, 0.3), SOIL)
        self.part(node, SPHERE, (0, 0, 0.75), (0.45, 0.45, 0.32), LEAVES, "grass")            # bush
        colors = (RED, YELLOW, PURPLE)
        for i in range(9):  # ring of flowers around the bush, one in the middle on top
            a = i * 2 * math.pi / 9
            self.part(node, SPHERE, (0.36 * math.cos(a), 0.36 * math.sin(a), 0.88 + 0.06 * (i % 2)),
                      (0.12, 0.12, 0.1), colors[i % 3])                                        # flowers
        self.part(node, SPHERE, (0, 0, 1.08), (0.14, 0.14, 0.1), RED)
        return 0.55, 0.55, 1.15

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

    def slab(self, rect, grow, z0, z1, color, material, along=0.0):
        """Box over the wall rectangle `rect` from height z0 to z1, `grow` metres wider on the long sides
        (and `along` metres longer at the ends), without collision: wall bases, caps and coloured pieces."""
        x0, y0, x1, y1 = rect
        gx, gy = (along, grow) if x1 - x0 > y1 - y0 else (grow, along)
        if abs(x1 - x0 - (y1 - y0)) < 1e-6:  # square post: grow on all sides
            gx = gy = grow
        return self.make(BOX, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                         ((x1 - x0) / 2 + gx, (y1 - y0) / 2 + gy, (z1 - z0) / 2), color, material, collide=False,
                         parent=self.walls_node)

    def block(self, x, y, half_x, half_y, height):
        """Invisible collision box from the floor up to `height`."""
        self.colliders.append((Vec3(x - half_x, y - half_y, 0), Vec3(x + half_x, y + half_y, height)))



def glow_texture(size=128):
    """White, fading out from the middle to the edge: a soft round glow."""
    image = PNMImage(size, size, 4)
    for i in range(size):
        for j in range(size):
            d = math.hypot(i - size / 2 + 0.5, j - size / 2 + 0.5) / (size / 2)
            image.setXelA(i, j, 1, 1, 1, 0.55 * max(0.0, 1 - d) ** 1.5)
    texture = Texture("glow")
    texture.load(image)
    return texture
