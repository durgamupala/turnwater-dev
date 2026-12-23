# The kitchen

One room, path-traced from one fixed eye, used for the opening and for the evening (`game/kitchen.html`, `game/src/kitchen/`).

- `scene2.py` the room. `pose(q)`: q = 1 the stopped second, q = 0 the shell in the window, q < 0 the shell outside and the room whole.
- `rfilm.py` renders any list of q; `mask=1` renders what lies beyond the window. `night.py` is the same room in the evening. `batch.sh` runs all of it.
- `grade.py` colours, `pack.py <game/public/kitchen>` packs the page's files.
- `look.cjs` photographs the running page (`npx vite --port 5202` in `game/`).

Objects come from Poly Haven (CC0). The shell, notebook, window, curtains, radio and gun are our own.
