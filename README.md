<img src="assets/icon.svg" width="64" height="64" alt="">

# navigation

First-person outdoor demo in [Panda3D](https://www.panda3d.org): walk, sprint, jump and look around
between four landmarks on a summer meadow.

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
.venv/bin/python main.py
```

**Windows**

```powershell
.venv\Scripts\python main.py
```

> **Using Anaconda or another Python?** That works too. Install the packages into that Python
> (`python -m pip install -r requirements.txt`) and start the game with the same Python
> (`python main.py`).

## Controls

| Key | Action |
|-----|--------|
| `W` `A` `S` `D` | walk |
| `Shift` + `W` | sprint |
| `Space` | jump (hold to keep jumping) |
| Mouse | look around |
| `R` | back to the start |
| `Esc` | pause menu (continue, back to start, quit) |

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'direct'` or `'simplepbr'` | The packages are installed in a different Python than the one starting the game. Use the commands from steps 3 and 4 exactly, or install with the same Python you run the game with. |
| `pip` can't find `panda3d` | Your Python is too new or too old. Use Python 3.9 – 3.13. |
| The mouse escapes the window or the view jumps | Click into the game window once. Press `Esc` twice to re-capture the mouse. |

## Tests

```sh
.venv/bin/python -m tests.test_collision
```

Checks walking into walls, sliding along them, landing and bumping your head. Runs without opening a window.

## Project layout

```
main.py            start the game
game/
  app.py           wires everything together, pause, game loop
  config.py        all tuning values (speeds, jump, FOV, bobbing, sky, light)
  world.py         ground, landmarks, collision boxes
  player.py        mouse look, movement, jumping, collision, head bobbing
  graphics.py      sky, lighting, texture loading, model helpers
  ui.py            help text, crosshair, pause menu
assets/textures/   CC0 textures from Poly Haven (see LICENSE.md)
tests/             collision check
```

To change how the game feels (walking speed, jump height, field of view, sky colour…), edit
[`game/config.py`](game/config.py).

## Credits

Textures from [Poly Haven](https://polyhaven.com), CC0 – see [assets/textures/LICENSE.md](assets/textures/LICENSE.md).

Created in [T3 Code](https://t3.codes).

<!-- push test -->
