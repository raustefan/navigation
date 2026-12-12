"""Checks the floor plan and walls without opening a window. From the maze/ folder: python -m tests.test_maze"""
import math
from types import SimpleNamespace

from panda3d.core import Vec3

from game.config import CELL_SIZE, MODES, PLAYER_RADIUS, ROUTES, TARGETS_PER_POINT, TEST_POINTS, WALL_HEIGHT, WALL_THICKNESS
from game.maze import Maze, bearing, check_layout, check_routes, compass, load_layout, segment_hits_rect
from game.player import Player

# The three routes are valid floor plans (closed border, one start, everything reachable) and differ only in
# inner walls: start, landmarks (facing the same way) and test points stay where they are.
grids = [load_layout(path) for path in ROUTES.values()]
check_routes(grids)
assert len({tuple(g) for g in grids}) == 3, "the routes must differ"
mazes = [Maze(g) for g in grids]
maze = mazes[0]
for other in mazes[1:]:
    assert other.landmarks() == maze.landmarks() and other.test_points() == maze.test_points()
    assert other.start() == maze.start()
moved = [list(row) for row in grids[1]]
moved[1][1], moved[3][1] = ".", "T"  # tree moved one cell down -> must be refused
try:
    check_routes([grids[0], ["".join(row) for row in moved]])
except ValueError:
    pass
else:
    raise AssertionError("a moved landmark was not detected")

# Every used test point on every route: something to orient by, and enough hidden landmarks to ask.
for m in mazes:
    for number, point in m.test_points():
        if TEST_POINTS is None or number in TEST_POINTS:
            assert m.near_landmarks(point), number
            assert len(m.test_targets(number, point, TARGETS_PER_POINT)) == TARGETS_PER_POINT, number

# Trial order: every route in both views once, random per participant, the same for the same ID,
# never the same route twice in a row.
import random  # noqa: E402

from game.study import plan_trials  # noqa: E402

orders = set()
for pid in ("P01", "P02", "P03", "P04", "pilot"):
    order = plan_trials(random.Random(pid), [1, 2, 3])
    assert sorted(order) == sorted((m, r) for m in MODES for r in (1, 2, 3))
    assert order == plan_trials(random.Random(pid), [1, 2, 3])
    assert all(a[1] != b[1] for a, b in zip(order, order[1:])), order
    orders.add(tuple(order))
assert len(orders) > 1, "the order should differ between participants"

# Broken floor plans are detected.
for bad in (["###", "#S.", "###"],                 # gap in the border
            ["#####", "#S#.#", "#####"],           # unreachable corridor
            ["###", "#.#", "###"],                 # no start
            ["#####", "#...#", "#.#.#", "#S..#", "#####"],  # free-standing single block
            ["#####", "#S.X#", "#####"],           # unknown character
            ["#####", "#SFF#", "#####"]):          # landmark twice
    try:
        check_layout(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(bad)

# Landmarks and test points are found.
assert len(maze.landmarks()) == 7, maze.landmarks()
assert maze.test_points(), "no test points in the floor plan"

# Test points: at least one landmark is visible there (to orient by) and at least one is asked.
for number, point in maze.test_points():
    near = maze.near_landmarks(point)
    assert near and len(near) < len(maze.landmarks()), (number, near)

# Line of sight: walls block it, open corridors do not.
wall = (0.0, -1.0, 0.3, 1.0)
assert segment_hits_rect((-1, 0), (1, 0), wall) and not segment_hits_rect((-1, 2), (1, 2), wall)

# Directions: compass 0 = north, 90 = east; Panda heading 90 = west.
assert bearing((0, 0), (0, 5)) == 0 and abs(bearing((0, 0), (5, 0)) - 90) < 1e-9
assert compass(90) == 270 and compass(-90) == 90

# Exploration: looking into a neighbouring cell is enough, walls hide cells behind them.
cells = maze.cells()
tree_cell = cells.index(maze.center(1, 1))  # dead end with the tree, top left
assert tree_cell in maze.seen_cells(maze.center(3, 1), cells)        # seen from the cell below it
assert tree_cell not in maze.seen_cells(maze.center(1, 3), cells)    # a wall is in between
start_seen = maze.seen_cells(maze.start(), cells)
assert cells.index(maze.start()) in start_seen and len(start_seen) < len(cells)

# Size: 13 characters = 6 corridors + 7 walls.
assert abs(Maze(["#" * 13] * 13).width - (6 * CELL_SIZE + 7 * WALL_THICKNESS)) < 1e-9

# Wall rectangles cover exactly the wall characters: no gap, no overlap.
area = sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in maze.walls())
expected = sum((maze.edge(c + 1) - maze.edge(c)) * (maze.edge(r + 1) - maze.edge(r))
               for r, row in enumerate(maze.grid) for c, ch in enumerate(row) if ch == "#")
assert abs(area - expected) < 1e-6, (area, expected)

# No way out: walking far in every direction from the start stays inside the maze.
colliders = [(Vec3(x0, y0, 0), Vec3(x1, y1, WALL_HEIGHT)) for x0, y0, x1, y1 in maze.walls()]
for axis in (0, 1):
    for sign in (1, -1):
        p = SimpleNamespace(pos=Vec3(*maze.start(), 0), colliders=colliders)
        for _ in range(200):
            Player.move_axis(p, axis, sign * 0.1)
        assert abs(p.pos[axis]) < maze.width / 2 - WALL_THICKNESS - PLAYER_RADIUS + 1e-3, p.pos


# Test targets: always the same, and never a landmark you can see from the test point.
for number, point in maze.test_points():
    targets = maze.test_targets(number, point, 3)
    assert targets == maze.test_targets(number, point, 3)
    assert not set(targets) & maze.near_landmarks(point)

# Outer walls: one coloured piece per side covering the whole border, nothing of it inside the maze.
sides = maze.border()
assert set(sides) == {"north", "east", "south", "west"}
assert abs(sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in sides.values())
           - (maze.width * maze.depth - (maze.width - 2 * WALL_THICKNESS) * (maze.depth - 2 * WALL_THICKNESS))) < 1e-6
assert sides["north"][3] == maze.depth / 2 and sides["south"][1] == -maze.depth / 2
assert sides["east"][2] == maze.width / 2 and sides["west"][0] == -maze.width / 2

# Free-standing walls (not joined to the border) are refused.
try:
    check_layout(["#######", "#.....#", "#.#.#.#", "#.###.#", "#S....#", "#######"])
except ValueError:
    pass
else:
    raise AssertionError("free-standing wall not detected")

print("ok")

