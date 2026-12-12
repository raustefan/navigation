# maze-study

First-person environments in [Panda3D](https://www.panda3d.org) for a navigation study.

| Folder | What it is |
|--------|------------|
| [`maze/`](maze) | **Current version.** A small closed maze (no entrance, no exit) with 7 landmarks in 3 slightly different versions (routes). Within-subject design: every participant plays every route in first-person and in bird's-eye view, 6 trials in random order. |
| [`test/`](test) | The first test run: an open meadow with four landmarks. Kept for reference. |

## Run it locally

### 1. Requirements

- **Python 3.9 – 3.13** (check with `python3 --version`)
- **git**
- macOS, Windows or Linux with a graphics card that supports OpenGL 2.1 or newer (any computer from the last ~10 years)

### 2. Get the code

```sh
git clone https://github.com/raustefan/navigation.git
cd navigation
```

### 3. Install the dependencies

The game needs `panda3d` (the 3D engine) and `panda3d-simplepbr` (lighting); `matplotlib` is only for plotting results.
Install them into a virtual environment so they don't mix with your other Python projects:

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

### 4. Start the game

**macOS / Linux**

```sh
.venv/bin/python maze/main.py --participant P07   # a full session: 6 trials
.venv/bin/python test/main.py                     # the old meadow demo
```

**Windows**

```powershell
.venv\Scripts\python maze\main.py --participant P07
.venv\Scripts\python test\main.py
```

> **Using Anaconda or another Python?** That works too. Install the packages into that Python
> (`python -m pip install -r requirements.txt`) and start the game with the same Python
> (`python maze/main.py`).

## Study design

**Within subjects: 3 routes × 2 views = 6 trials per participant.**

| | |
|---|---|
| Routes | Three versions of the maze ([`maze/layouts/route_1.txt`](maze/layouts) … `route_3.txt`). Border, start, landmarks and test points are identical; a few inner walls differ (route 2 shortens the west wall, opens a gap south of the flower tub and closes the passage south of test point 4; route 3 closes the start area to the south and opens passages east of it and below the fountain), so the ways between the landmarks change. |
| Views | **First person**: eye level, look around with the mouse. **Bird's-eye**: straight top-down, north always up; only a circle around the player is visible (radius `BIRD_VIEW_RADIUS`, 7 m), the rest is black. The circle also shows what is behind walls, like a map. W/A/S/D move north/west/south/east; the red marker's arrow shows the walking direction. Walking speed is the same in both. |
| Order | The 6 trials are shuffled per participant (seed = participant ID: same ID → same order). The same route never comes twice in a row (`NO_ROUTE_TWICE_IN_A_ROW`), to reduce carry-over from one trial to the next. The order is printed at the start and is in the data. |
| Trial | Free exploration (learning phase), then the pointing test in that same route and view. |

The corridors are 4.5 m wide (`CELL_SIZE`). Walls only guide the way: every wall is joined to the outer wall
(no free-standing walls in the open), and apart from the landmark spots there are no dead ends.

The inner walls are plain sandstone brick. The **outer walls are painted one colour per side**: north blue,
east yellow, south red, west green (`BORDER_COLORS`). They are the same on every route and for every
participant, and their top is painted too, so they also show in the bird's-eye view.

The floor is plain grass everywhere. There is **no sun and no shadows**, so nothing in the lighting hints at a
compass direction. Light comes from straight above (every wall equally bright, whichever way it faces) and
from a light moving with the camera (walls you look at are a bit brighter than walls alongside you).

## Running a session

```powershell
.venv\Scripts\python maze\main.py --participant P07
```

Each of the 6 trials:

1. **Instruction screen**: trial number, view, and pictures of all landmarks (as they look in that view).
2. **Learning phase (free exploration).** A circle in the top right corner fills up (green) as the participant
   explores. A corridor cell counts as explored once its centre is within 6 m (`EXPLORE_DISTANCE`) and no wall
   is in between, so looking into a dead end or around a landmark is enough. When the circle is full it turns
   gold and a 5-minute countdown starts (`EXTRA_LEARNING_TIME`, pauses don't count). Then the test starts by
   itself, or earlier if the participant presses Enter.
3. **Test phase.** Only the test points in `TEST_POINTS` (default 1, 3, 5) are used, in random order. At each,
   the participant is teleported there, facing a random direction, and can walk a few metres
   (`TEST_MOVE_RADIUS`, 4.5 m) to find out where they are. Then a **picture** of a landmark appears (bottom
   right, no name), and they turn towards it (first person: mouse look; bird's-eye: the mouse turns a pointer
   arrow) and click. Every point asks `TARGETS_PER_POINT` (3) landmarks chosen from those you **can't** see from
   there (by line of sight or inside the bird's-eye circle). Per route they are always the same ones, for both
   views and every participant; because the walls differ, they can differ a little between routes
   (see `export_map.py` below).

After the 6th trial an end screen appears; the experimenter quits with `Esc` → *Quit*.

The landmark pictures are rendered by the game itself at startup: each landmark alone on a lawn, without
walls, so the picture gives no hint where it stands. **First person** sees it from the front at eye level.
**Bird's-eye view** sees it straight from above, north up, exactly as it looks in that view.

**Experimenter keys:** `F12` skips the learning phase, or skips the current question (saved as empty).

### Data

Saved in `maze/results/` (not in git), one pair of files per session, written line by line so a crash or
early quit loses nothing:

| File | One row per | Columns |
|------|-------------|---------|
| `<id>_<time>_pointing.csv` | answer | trial (1–6, in the order played), mode, route, question, point, landmark, start heading, position, `pointed`, `correct`, `error` (−180…180, + = too far clockwise), `abs_error`, `rt` (s, pauses excluded), landmarks visible there |
| `<id>_<time>_path.csv` | 0.1 s | trial, mode, route, time, phase, test point, x, y, heading, explored share, events (start, learning complete, extra time over / skipped, teleport, answer, skip, end, quit…) |

Directions are compass degrees: 0 = north (top of the map), 90 = east. Positions are metres, maze centre = (0, 0), y = north.

To plot one session (learning route per trial, error per trial in the order played, error per view and route):
`python maze/plot_results.py [pointing csv]`. Without an argument it takes the newest complete run and saves
`…_summary.png` next to the data.

## Controls

| Key | Action |
|-----|--------|
| `W` `A` `S` `D` | walk |
| `Shift` + `W` | sprint |
| `Space` | jump (meadow demo only; off in the maze, see `JUMP_ENABLED`) |
| Mouse | look around (first person) / turn the pointer arrow (bird's-eye, test only) |
| `R` | back to the start (learning phase only) |
| `Enter` | start the test early, once everything is explored |
| `Esc` | pause menu (continue, quit) |
| Click | confirm a direction in the test / continue on instruction screens |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'direct'` or `'simplepbr'` | The packages are installed in a different Python than the one starting the game. Use the commands from steps 3 and 4 exactly, or install with the same Python you run the game with. |
| `pip` can't find `panda3d` | Your Python is too new or too old. Use Python 3.9 – 3.13. |
| The mouse escapes the window or the view jumps | Click into the game window once. Press `Esc` twice to re-capture the mouse. |

## Changing the maze

The three routes are text files in [`maze/layouts/`](maze/layouts). Top of the file = north.

```
#############
#T#..3....#O#     #  wall       F fountain   B bench     L lamp
#.#.#.###.#.#     .  corridor   M statue     O obelisk   P flower tub
#.#.#.#B#...#     S  start      T tree       1-9 test points
...
```

Odd rows/columns are corridors, even ones are walls. Move a landmark or test point by moving its
character; it sits in the middle of that spot. Landmarks are lower than the walls, so you only see them
from the same corridor. In a dead end the bench automatically faces the open side.
When the game starts it checks every plan and stops with a message if the border has a gap, there isn't
exactly one `S`, a corridor can't be reached, a landmark or test point appears twice, or a wall
stands on its own (every inner wall must be joined to the border). It also checks that the three routes have the start, landmarks and test points in the
same places, and that every landmark faces the same way on every route. So if you move one, move it in all three files.

To get maps of the routes from above as PNGs for the experimenter, run `python maze/export_map.py`.
It renders the real 3D scene and saves `maze/map_route_1.png` … `map_route_3.png` (2400 × 2400 px) with start,
landmarks, test points and the blue area participants can reach at each test point. It also prints, per route
and test point, which landmarks are visible there, whether the point is used and which 3 landmarks are asked
there. Run it again after changing a floor plan.

Corridor width, wall thickness and height, start direction, the bird's-eye view radius, how much must be
explored, the extra exploring time, the movement radius in the test, random order on/off, the route-order rule,
test points, landmarks per point, the colours of the outer walls, the lighting, and whether jumping is allowed are in
[`maze/game/config.py`](maze/game/config.py).

## Tests

Run from inside the folder (`maze` or `test`):

```sh
cd maze
../.venv/bin/python -m tests.test_collision   # walls, sliding, landing, head bump
../.venv/bin/python -m tests.test_maze        # routes are valid and match, trial order, no way out, test targets
```

They run without opening a window.

## Project layout

```
maze/              current version (same structure in test/)
  main.py          start a session
  layouts/         floor plans of the three routes
  export_map.py    saves a top-down map per route (map_route_N.png), lists questions per test point
  plot_results.py  plots one session: routes walked, error per trial, per view and route
  game/
    app.py         wires everything together, switches view and route per trial, pause, game loop
    config.py      all tuning values (maze size, speeds, FOV, bobbing, sky, light, study flow)
    maze.py        reads the floor plans, checks them; walls, landmarks, test points, line of sight
    world.py       floor and landmarks (built once), walls of the current route, player marker, collision boxes
    player.py      first-person / bird's-eye movement, collision, test movement limit, pointing
    study.py       trial order, learning + test per trial, instruction screens, data files
    pictures.py    renders the landmark pictures shown in the test (both views)
    graphics.py    sky, lighting, texture loading, model helpers
    ui.py          help text, crosshair, bird's-eye view circle, progress circle, pause menu
  tests/
test/              first test run (meadow with landmarks)
assets/textures/   CC0 textures from Poly Haven (shared by both, see LICENSE.md)
```

## Credits

Textures from [Poly Haven](https://polyhaven.com), CC0 – see [assets/textures/LICENSE.md](assets/textures/LICENSE.md).

Created in [T3 Code](https://t3.codes).

<!-- push test -->
