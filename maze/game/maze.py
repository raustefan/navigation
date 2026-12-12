"""Reads the floor plan (layout.txt) and turns it into walls, cells, landmarks and test points.
No Panda3D in here, so it can be tested on its own."""
import math
import random

from .config import BIRD_VIEW_RADIUS, CELL_SIZE, EXPLORE_DISTANCE, PLAYER_RADIUS, TEST_MOVE_RADIUS, WALL_THICKNESS

WALL, FLOOR, START = "#", ".", "S"
TEST_POINTS = "123456789"  # digits in the floor plan = places you are teleported to in the test
# letter in the floor plan -> landmark
LANDMARKS = {"F": "fountain", "M": "statue", "T": "tree", "B": "bench", "O": "obelisk", "L": "lamp", "P": "planter"}
NAMES = {"fountain": "fountain", "statue": "statue", "tree": "tree", "bench": "bench", "obelisk": "obelisk",
         "lamp": "street lamp", "planter": "flower tub"}  # what they are called in questions and on the map


def load_layout(path):
    rows = [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()]
    grid = [row for row in rows if row and not row.startswith(";")]
    check_layout(grid)
    return grid


def check_layout(grid):
    """Report mistakes in the floor plan right at the start instead of hunting for them in the game."""
    if len({len(row) for row in grid}) != 1:
        raise ValueError("All rows of the floor plan must have the same length.")
    allowed = WALL + FLOOR + START + "".join(LANDMARKS) + TEST_POINTS
    if any(ch not in allowed for row in grid for ch in row):
        raise ValueError(f"Only these characters are allowed: {' '.join(allowed)}")
    border = grid[0] + grid[-1] + "".join(row[0] + row[-1] for row in grid)
    if set(border) != {WALL}:
        raise ValueError("The border must be all wall (no entrance or exit).")
    lone = [(r, c) for r in range(1, len(grid) - 1) for c in range(1, len(grid[0]) - 1)
            if grid[r][c] == WALL and WALL not in grid[r - 1][c] + grid[r + 1][c] + grid[r][c - 1] + grid[r][c + 1]]
    if lone:
        raise ValueError(f"Free-standing single wall blocks (row, column), please remove: {lone}")
    # Every inner wall must be joined to the border: walls only guide the way, no free-standing walls in the open.
    todo = [(r, c) for r in range(len(grid)) for c in range(len(grid[0]))
            if grid[r][c] == WALL and (r in (0, len(grid) - 1) or c in (0, len(grid[0]) - 1))]
    attached = set(todo)
    while todo:
        r, c = todo.pop()
        for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= n[0] < len(grid) and 0 <= n[1] < len(grid[0]) and grid[n[0]][n[1]] == WALL and n not in attached:
                attached.add(n)
                todo.append(n)
    loose = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == WALL and (r, c) not in attached]
    if loose:
        raise ValueError(f"Free-standing walls not joined to the border (row, column), please join or remove: {loose}")
    starts = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch == START]
    if len(starts) != 1:
        raise ValueError(f"There must be exactly one start {START}.")
    for marks, what in ((LANDMARKS, "landmark"), (TEST_POINTS, "test point")):
        doubled = [ch for ch in marks if sum(row.count(ch) for row in grid) > 1]
        if doubled:
            raise ValueError(f"Each {what} may only appear once: {doubled}")
    # Every corridor must be reachable from the start.
    todo, seen = [starts[0]], {starts[0]}
    while todo:
        r, c = todo.pop()
        for n in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if grid[n[0]][n[1]] != WALL and n not in seen:
                seen.add(n)
                todo.append(n)
    unreachable = [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch != WALL and (r, c) not in seen]
    if unreachable:
        raise ValueError(f"Unreachable corridors (row, column): {unreachable}")


def check_routes(grids):
    """The routes may only differ in inner walls: same size, border, start, landmarks and test points,
    and every landmark keeps the same open sides (so it faces the same way on every route)."""
    first = grids[0]
    marks = START + "".join(LANDMARKS) + TEST_POINTS
    for n, grid in enumerate(grids[1:], start=2):
        if len(grid) != len(first) or len(grid[0]) != len(first[0]):
            raise ValueError(f"Route {n} has a different size than route 1.")
        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                if (ch in marks or first[r][c] in marks) and ch != first[r][c]:
                    raise ValueError(f"Route {n}: start, landmarks and test points must be where they are on "
                                     f"route 1 (row {r}, column {c}).")
        a, b = Maze(first).landmarks(), Maze(grid).landmarks()
        if sorted(a) != sorted(b):
            raise ValueError(f"Route {n}: a landmark faces another way than on route 1 (its dead end changed).")


def segment_hits_rect(p, q, rect, pad=0.0):
    """Does the segment p-q cross the rectangle (x0, y0, x1, y1), grown by `pad`?"""
    t0, t1 = 0.0, 1.0
    for d, lo, hi, s in ((q[0] - p[0], rect[0] - pad, rect[2] + pad, p[0]),
                         (q[1] - p[1], rect[1] - pad, rect[3] + pad, p[1])):
        if abs(d) < 1e-12:
            if s < lo or s > hi:
                return False
        else:
            a, b = sorted(((lo - s) / d, (hi - s) / d))
            t0, t1 = max(t0, a), min(t1, b)
            if t0 > t1:
                return False
    return True


def compass(heading):
    """Panda heading (0 = north, 90 = west) -> compass (0 = north, 90 = east), 0..360."""
    return -heading % 360


def bearing(frm, to):
    """Compass direction from frm to to in degrees (0 = north, 90 = east)."""
    return math.degrees(math.atan2(to[0] - frm[0], to[1] - frm[1])) % 360


class Maze:
    """Even rows/columns are walls (thin), odd ones are corridors (wide). Centre of the maze = (0, 0).
    x grows to the right (east), y towards the top of the text (north)."""

    def __init__(self, grid):
        self.grid = grid
        self.width = self.edge(len(grid[0]))
        self.depth = self.edge(len(grid))
        self.wall_rects = self.walls()

    @staticmethod
    def edge(i):
        """Distance from the border to the start of row/column i."""
        return i // 2 * (CELL_SIZE + WALL_THICKNESS) + i % 2 * WALL_THICKNESS

    def rect(self, r0, c0, r1, c1):
        """Area of the characters r0..r1, c0..c1 (inclusive) in metres: (x_min, y_min, x_max, y_max)."""
        x0, x1 = self.edge(c0) - self.width / 2, self.edge(c1 + 1) - self.width / 2
        y0, y1 = self.depth / 2 - self.edge(r1 + 1), self.depth / 2 - self.edge(r0)
        return x0, y0, x1, y1

    def center(self, r, c):
        x0, y0, x1, y1 = self.rect(r, c, r, c)
        return (x0 + x1) / 2, (y0 + y1) / 2

    def find(self, chars):
        return [(ch, r, c) for r, row in enumerate(self.grid) for c, ch in enumerate(row) if ch in chars]

    def start(self):
        _, r, c = self.find(START)[0]
        return self.center(r, c)

    def landmarks(self):
        """[(kind, (x, y), heading), ...]. In dead ends the heading points to the open side (for the bench)."""
        result = []
        for ch, r, c in self.find(LANDMARKS):
            open_sides = [h for h, (dr, dc) in ((0, (-1, 0)), (90, (0, -1)), (180, (1, 0)), (270, (0, 1)))
                          if self.grid[r + dr][c + dc] != WALL]
            result.append((LANDMARKS[ch], self.center(r, c), open_sides[0] if len(open_sides) == 1 else 0))
        return result

    def test_points(self):
        """[(number, (x, y)), ...] sorted by number."""
        return sorted((int(ch), self.center(r, c)) for ch, r, c in self.find(TEST_POINTS))

    # ---------- Exploration ----------

    def cells(self):
        """Centres of all corridor cells (odd row and column). Exploration is measured on these."""
        return [self.center(r, c) for r in range(1, len(self.grid), 2) for c in range(1, len(self.grid[0]), 2)
                if self.grid[r][c] != WALL]

    def seen_cells(self, position, cells=None):
        """Indices of the cells that count as explored from `position`: centre within EXPLORE_DISTANCE and
        no wall in between. You don't have to step into a dead end or walk around a landmark, looking in is enough."""
        cells = cells if cells is not None else self.cells()
        return [i for i, cell in enumerate(cells)
                if math.dist(position, cell) <= EXPLORE_DISTANCE and self.visible(position, cell)]

    # ---------- Sight in the test ----------

    def visible(self, p, q):
        """Clear line of sight from p to q? Walls are higher than eyes and landmarks, so they hide everything."""
        return not any(segment_hits_rect(p, q, w) for w in self.wall_rects)

    def free(self, p):
        return not any(segment_hits_rect(p, p, w, PLAYER_RADIUS) for w in self.wall_rects)

    def reachable(self, center, radius=TEST_MOVE_RADIUS, step=0.25):
        """Points (grid `step`) you can reach from `center` without moving further away than `radius`."""
        cx, cy = center
        todo, seen = [(0, 0)], {(0, 0)}
        while todo:
            i, j = todo.pop()
            for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                p = (cx + n[0] * step, cy + n[1] * step)
                if n not in seen and math.hypot(n[0] * step, n[1] * step) <= radius and self.free(p) \
                        and self.visible((cx + i * step, cy + j * step), p):
                    seen.add(n)
                    todo.append(n)
        return [(cx + i * step, cy + j * step) for i, j in seen]

    def test_targets(self, number, point, count):
        """The landmarks asked at test point `number`: `count` of those you can't see from there.
        Drawn with the point number as seed -> the same for every round and every participant."""
        asked = sorted(kind for kind, _, _ in self.landmarks() if kind not in self.near_landmarks(point))
        return random.Random(number).sample(asked, min(count, len(asked)))

    def near_landmarks(self, point):
        """Landmarks you can see from the teleport point in the test, in either study condition:
        clear line of sight (first person) or inside the view circle (bird's-eye) from anywhere in the reachable area.
        These are never asked at this point."""
        spots = self.reachable(point)[::3]  # every third point is enough for sight
        near = set()
        for kind, (x, y), _ in self.landmarks():
            # Some extent: you already see the landmark when an edge peeks out.
            parts = [(x, y)] + [(x + dx, y + dy) for dx, dy in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))]
            if any(math.dist(s, part) <= BIRD_VIEW_RADIUS or self.visible(s, part) for s in spots for part in parts):
                near.add(kind)
        return near

    # ---------- Walls ----------

    def border(self):
        """The four outer walls as rectangles: {"north": (x0, y0, x1, y1), ...}. North and south run the full
        width (corners included), east and west fit in between."""
        h, w = len(self.grid), len(self.grid[0])
        return {"north": self.rect(0, 0, 0, w - 1), "south": self.rect(h - 1, 0, h - 1, w - 1),
                "west": self.rect(1, 0, h - 2, 0), "east": self.rect(1, w - 1, h - 2, w - 1)}

    def walls(self):
        """Walls as few rectangles as possible: horizontal runs in one piece, single blocks merged vertically."""
        rects, single = [], set()
        for r, row in enumerate(self.grid):
            c = 0
            while c < len(row):
                if row[c] != WALL:
                    c += 1
                    continue
                end = c
                while end + 1 < len(row) and row[end + 1] == WALL:
                    end += 1
                if end > c:
                    rects.append(self.rect(r, c, r, end))
                else:
                    single.add((r, c))
                c = end + 1
        for r, c in sorted(single, key=lambda rc: (rc[1], rc[0])):
            if (r, c) not in single:
                continue  # already part of a vertical run
            end = r
            while (end + 1, c) in single:
                end += 1
            single -= {(i, c) for i in range(r, end + 1)}
            rects.append(self.rect(r, c, end, c))
        return rects
