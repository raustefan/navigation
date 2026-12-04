<img src="assets/icon.svg" width="64" height="64" alt="">

# navigation

First-person outdoor demo in Panda3D: walk, sprint, jump and look around between four landmarks.

## Run

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

Test: `.venv/bin/python -m tests.test_collision`

## Layout

```
main.py            start the game
game/
  app.py           wires everything together, pause, game loop
  config.py        all tuning values (speeds, jump, FOV, bobbing, light)
  world.py         ground, landmarks, collision boxes
  player.py        mouse look, movement, jumping, collision, head bobbing
  graphics.py      lighting, texture loading, model helpers for simplepbr
  ui.py            help text, crosshair, pause menu
assets/textures/   CC0 textures from Poly Haven (see LICENSE.md)
tests/             collision check, runs without a window
```

Created in [T3 Code](https://t3.codes).
