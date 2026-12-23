# The square's pictures
One fixed eye, path-traced in Blender (`pip install bpy OpenEXR`), once per building state in evening and morning light.
1. Unpack the town models (project files `turnwater/factory/objects/town/*.glb`) with `tools/game/unpack_glb.mjs` into a folder and name it in `MODELS`.
2. `W=1240 H=1880 SPP=40 O=/tmp/L bash all.sh` draws the empty square, then each state (`scene.py`, people from the game's crowd files in `folk.py`).
3. `python3 pack.py /tmp/L ../../../game/public/town 84` adds the haze and grade (`haze.py`), cuts each state out against the empty square and writes `pack.json` (where things stand on the picture).
Any change to the eye, the light or a site means drawing everything again: the layers only fit their own empty square.
