"""Saves a map of each route from above as a PNG (for the experimenter, not for participants).
Also lists, for each route and test point, whether it is used (TEST_POINTS), which landmarks are visible there
and which TARGETS_PER_POINT landmarks are asked there (the same for every participant).
From the project folder:  python maze/export_map.py  [output folder]   (default: maze/ -> map_route_1.png ...)"""
import sys
from pathlib import Path

from panda3d.core import CardMaker, Filename, OrthographicLens, TextNode, TransparencyAttrib, loadPrcFileData

loadPrcFileData("", "window-type offscreen\nwin-size 2400 2400")

from direct.showbase.ShowBase import ShowBase  # noqa: E402  (load only after the window settings)

from game.config import START_HEADING, TARGETS_PER_POINT, TEST_POINTS, WALL_HEIGHT  # noqa: E402
from game.graphics import setup_lighting  # noqa: E402
from game.maze import NAMES  # noqa: E402
from game.world import World  # noqa: E402

MARGIN = 2.5  # m margin around the maze, room for labels


def label(base, text, x, y, scale=0.9, color=(1, 1, 1, 1)):
    """Flat label above the walls, readable from above (north up)."""
    node = TextNode(text)
    node.setText(text)
    node.setAlign(TextNode.ACenter)
    node.setTextColor(*color)
    node.setShadow(0.06, 0.06)
    node.setShadowColor(0, 0, 0, 1)
    np = base.overlay.attachNewNode(node)
    np.setPos(x, y, WALL_HEIGHT + 1)
    np.setP(-90)  # text lies flat, its top points north
    np.setScale(scale)
    np.setShaderOff(10)
    np.setLightOff(10)
    np.setFogOff(10)
    np.setDepthTest(False)
    np.setBin("fixed", 0)
    return np


def flat(base, x0, y0, x1, y1, color, parent=None):
    """Unlit flat area above the walls (for markings on the map)."""
    card = CardMaker("flat")
    card.setFrame(x0, x1, y0, y1)
    np = (parent or base.render).attachNewNode(card.generate())
    np.setP(-90)  # CardMaker builds in the x-z plane -> lay it flat
    np.setZ(WALL_HEIGHT + 0.3)
    np.setY(0)
    np.setColor(*color)
    return np


def area(base, points, step, color):
    """Area made of grid points as a semi-transparent surface."""
    group = base.overlay.attachNewNode("area")
    h = step / 2
    for x, y in points:
        flat(base, x - h, y - h, x + h, y + h, color, group)
    group.flattenStrong()
    group.setTransparency(TransparencyAttrib.M_alpha)
    group.setShaderOff(10)
    group.setLightOff(10)
    group.setDepthTest(False)
    group.setBin("fixed", -1)  # below the labels
    return group


def main(folder):
    base = ShowBase()
    setup_lighting(base)
    base.render.clearFog()
    world = World(base)
    marker = world.marker()

    for route, maze in world.mazes.items():
        world.set_route(route)
        base.overlay = base.render.attachNewNode(f"labels route {route}")  # labels of this route only

        # Start with the player figure in the start direction.
        sx, sy = maze.start()
        marker.setPos(sx, sy, WALL_HEIGHT - 1.8)  # lift above the walls so nothing hides it
        marker.setH(START_HEADING)
        label(base, "Start", sx, sy - 1.1, 0.7)

        points = maze.test_points()
        for kind, (x, y), _ in maze.landmarks():
            # Name below the landmark, or above it if a test point number is there.
            below = y - 1.55
            clash = any(abs(px - x) < 1.8 and abs(py - below) < 0.8 for _, (px, py) in points)
            label(base, NAMES[kind].capitalize(), x, y + 1.3 if clash else below, 0.6, (1, 0.95, 0.4, 1))

        # Test points: number, and around it the area you may move in there (walls limit it as well).
        print(f"\nRoute {route}")
        print("test point | used | visible (never asked)                    | asked (every participant)")
        for number, (x, y) in points:
            area(base, maze.reachable((x, y)), 0.25, (0.35, 0.65, 1, 0.3))
            label(base, str(number), x, y - 0.35, 0.9, (0.6, 0.85, 1, 1))
            near = maze.near_landmarks((x, y))
            asked = [NAMES[k] for k in maze.test_targets(number, (x, y), TARGETS_PER_POINT)]
            used = "yes" if TEST_POINTS is None or number in TEST_POINTS else "no"
            print(f"{number:>10} | {used:<4} | {', '.join(NAMES[k] for k in sorted(near)):<40} | {', '.join(asked)}")

        half = max(maze.width, maze.depth) / 2
        label(base, f"N        Route {route}", 0, half + MARGIN * 0.35, 1.2)  # north is up

        lens = OrthographicLens()
        lens.setFilmSize(2 * (half + MARGIN), 2 * (half + MARGIN))
        lens.setNearFar(1, 100)
        base.cam.node().setLens(lens)
        base.camera.setPos(0, 0, 50)
        base.camera.setHpr(0, -90, 0)

        for _ in range(3):  # render a few frames until everything is loaded
            base.taskMgr.step()  # run the tasks: simplepbr sets its shader inputs there
        out = folder / f"map_route_{route}.png"
        if not base.win.saveScreenshot(Filename.fromOsSpecific(str(out))):
            sys.exit(f"Could not save {out}.")
        print(f"Map saved: {out}")
        base.overlay.removeNode()
    base.destroy()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).parent)
