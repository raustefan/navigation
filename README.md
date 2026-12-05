<img src="assets/icon.svg" width="64" height="64" alt="">

# navigation

First-person environments in [Panda3D](https://www.panda3d.org) for a navigation study.

| Folder | What it is |
|--------|------------|
| [`maze/`](maze) | **Current version.** A small closed maze (no entrance, no exit) with a fountain, a statue and a tree. Two conditions: first-person or bird's-eye view. |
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

The game needs two packages: `panda3d` (the 3D engine) and `panda3d-simplepbr` (lighting).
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
.venv/bin/python maze/main.py               # the maze, first-person view
.venv/bin/python maze/main.py --mode bird   # the maze, bird's-eye view
.venv/bin/python test/main.py               # the old meadow demo
```

**Windows**

```powershell
.venv\Scripts\python maze\main.py
.venv\Scripts\python maze\main.py --mode bird
.venv\Scripts\python test\main.py
```

## Study conditions

The experimenter picks the condition when starting the game. Participants can't switch it in the game.

| `--mode` | What the participant sees |
|----------|---------------------------|
| `first-person` (default) | Eye-level view, look around with the mouse. |
| `bird` | Straight top-down view, north always up. Only a circle around the player is visible (radius `BIRD_VIEW_RADIUS`, 5 m), the rest is black. W/A/S/D move north/west/south/east; the red marker's arrow shows the walking direction. |

Walking speed is the same in both conditions.

## Running a session

```powershell
.venv\Scripts\python maze\main.py --participant P07 --mode bird
```

`--participant` goes into the file names and fixes the random order of the test (same ID → same order).

1. **Learning phase.** The participant explores freely. Top right shows how much of the maze they have
   explored ("Explored: 73 %"). A corridor cell counts as explored once its centre is within 4 m
   (`EXPLORE_DISTANCE`) and no wall is in between, so looking into a dead end or around a landmark is
   enough; you don't have to step into every cell. At 100 % they can press Enter to go on.
2. **Test phase.** For each test point (in random order) the participant is teleported there, facing a
   random direction. They can walk a few metres (`TEST_MOVE_RADIUS`, 3 m) to find out where they are.
   Then they are asked "Where is the statue?" for every landmark they **can't** see from there, turn
   towards it (first person: mouse look; bird view: the mouse turns a pointer arrow) and click.
   Landmarks visible from the reachable area, by line of sight or inside the bird's-eye circle, are
   never asked, so both groups get the same questions.
3. An end screen; the experimenter quits with `Esc` → *Quit*.

**Experimenter keys:** `F12` skips the learning phase, or skips the current question (saved as empty).

### Data

Saved in `maze/results/` (not in git), written line by line so a crash or early quit loses nothing:

| File | One row per | Columns |
|------|-------------|---------|
| `<id>_<mode>_<time>_pointing.csv` | answer | point, landmark, start heading, position, `pointed`, `correct`, `error` (−180…180, + = too far clockwise), `abs_error`, `rt` (s, pauses excluded), landmarks visible there |
| `<id>_<mode>_<time>_path.csv` | 0.1 s | time, phase, test point, x, y, heading, explored share, events (start, learning complete, teleport, answer, skip, quit…) |

Directions are compass degrees: 0 = north (top of the map), 90 = east. Positions are metres, maze centre = (0, 0), y = north.
> **Using Anaconda or another Python?** That works too. Install the packages into that Python
> (`python -m pip install -r requirements.txt`) and start the game with the same Python
> (`python maze/main.py`).

## Controls

| Key | Action |
|-----|--------|
| `W` `A` `S` `D` | walk |
| `Shift` + `W` | sprint |
| `Space` | jump (meadow demo only; off in the maze, see `JUMP_ENABLED`) |
| Mouse | look around (first-person only) |
| `R` | back to the start (learning phase only) |
| `Esc` | pause menu (continue, quit) |
| Click | confirm a direction in the test / continue on instruction screens |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'direct'` or `'simplepbr'` | The packages are installed in a different Python than the one starting the game. Use the commands from steps 3 and 4 exactly, or install with the same Python you run the game with. |
| `pip` can't find `panda3d` | Your Python is too new or too old. Use Python 3.9 – 3.13. |
| The mouse escapes the window or the view jumps | Click into the game window once. Press `Esc` twice to re-capture the mouse. |

## Changing the maze

The floor plan is the text file [`maze/layout.txt`](maze/layout.txt). Top of the file = north.

```
#############
#.#.......#.#
#T#..3....#O#     #  wall       F fountain   B bench     L lamp
#.#.#.###.#.#     .  corridor   M statue     O obelisk   P flower tub
#.#.#.#B#...#     S  start      T tree       1-9 test points
...
```

Odd rows/columns are corridors, even ones are walls. Move a landmark or test point by moving its
character; it sits in the middle of that spot. Landmarks are lower than the walls, so you only see them
from the same corridor. In a dead end the bench automatically faces the open side.
When the game starts it checks the plan and stops with a message if the border has a gap, there isn't
exactly one `S`, a corridor can't be reached, a landmark or test point appears twice, or a single wall
block stands on its own.

To get a full map of the maze from above as a PNG for the experimenter, run `python maze/export_map.py`.
It renders the real 3D scene and saves `maze/map.png` (2400 × 2400 px) with start, landmarks, test
points and the blue area participants can reach at each test point. It also prints, per test point,
which landmarks are visible there and which will be asked. Run it again after changing the floor plan.

Corridor width, wall thickness and height, start direction, the bird's-eye view radius, how much must be
explored, the movement radius in the test, random order on/off and whether jumping is allowed are in
[`maze/game/config.py`](maze/game/config.py).

## Tests

Run from inside the folder (`maze` or `test`):

```sh
cd maze
../.venv/bin/python -m tests.test_collision   # walls, sliding, landing, head bump
../.venv/bin/python -m tests.test_maze        # floor plan is valid, landmarks found, no way out
```

They run without opening a window.

## Project layout

```
maze/              current version (same structure in test/)
  main.py          start the game
  layout.txt       floor plan of the maze
  export_map.py    saves a full top-down map as map.png, lists questions per test point
  game/
    app.py         wires everything together, pause, game loop
    config.py      all tuning values (maze size, speeds, FOV, bobbing, sky, light)
    maze.py        reads layout.txt, checks it; walls, landmarks, test points, line of sight
    world.py       floor, walls, landmarks, player marker, collision boxes
    player.py      first-person / bird's-eye movement, collision, test movement limit, pointing
    study.py       learning phase, test phase, instruction screens, data files
    graphics.py    sky, lighting, texture loading, model helpers
    ui.py          help text, crosshair, bird's-eye view circle, pause menu
  tests/
test/              first test run (meadow with landmarks)
assets/textures/   CC0 textures from Poly Haven (shared by both, see LICENSE.md)
```

## Credits

Textures from [Poly Haven](https://polyhaven.com), CC0 – see [assets/textures/LICENSE.md](assets/textures/LICENSE.md).

Created in [T3 Code](https://t3.codes).

<!-- push test -->
