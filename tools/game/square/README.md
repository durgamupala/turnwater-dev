# The square's pictures
One fixed eye, path-traced in Blender (`pip install bpy OpenEXR`), once per building state in evening and morning light.
1. Unpack the town models (project files `turnwater/factory/objects/town/*.glb`) with `tools/game/unpack_glb.mjs` into a folder and name it in `MODELS`.
2. `W=1240 H=1880 SPP=40 O=/tmp/L bash all.sh` draws the empty square, then each state (`scene.py`, people from the game's crowd files in `folk.py`).
3. `python3 pack.py /tmp/L ../../../game/public/town 84` adds the haze and grade (`haze.py`), cuts each state out against the empty square and writes `pack.json` (where things stand on the picture).
Any change to the eye, the light or a site means drawing everything again: the layers only fit their own empty square.

# Bram's shelves and Old Tove's house
- Bram inside (`bakery.py state=shelf fov=26 ax=-.9 az=1.75`): `out=<dir>/sshelf`, `spots=<dir>/spots.json`, `film=<dir>/film`, then `bakery_pack.py <dir> game/public/town/bakery`. The film is 100 frames, about 10 minutes.
- The house on day 8 (`house8.py`, furniture unpacked into `HOME8`): `out=<dir>/house`, `state=gone out=<dir>/gone`, `spots=<dir>/spots.json`, `film=<name> to=<dir>/people` for each person, then `house8_pack.py <dir> game/public/town/house`. About 6 minutes at 1240x1880.
- `node --experimental-strip-types house_bots.mjs` plays its rules (`game/src/town/house_rules.ts`) with eight kinds of player.

# One church in every place
The church that closes the first street (`lab/gunfights/place/st.py`, `church()`) stands in the square, in Old Tove's street and on the clock's own picture, so the places are one town.
- `python3 st.py o=x p=street rub=1 nohands=1 church=/tmp/church.blend` writes it down (needs `/home/user/bk` from project files `turnwater/gun_fights/street_scene/scene.tar`); then set `CHURCH=/tmp/church.blend` for `scene.py`, `tove.py` and `way.py`.
- `town/clock.webp`: `st.py o=clk` with the street's light, `ey=15.5 ez=52 lx=-3.7 ly=15.5 lz=75 fov=24 asp=.75 h=1200 spp=48 nohands=1`, graded by `view.py`. Dial at 455,600, 294 across.
- The square draws its own hands (`hands()` in `square.ts`); `hands.py` paints them on a still. `at.clock` in `pack.json` is where the dial is. `lab/preview/town_shell.html` flies through that clock between places.
- Only `base_*.webp` had to be drawn again for the church; the buildings' layers still fit.
- The hit clock tower (beat 'tower hurt', day 7): `CHURCH=.. python3 scene.py state=hurt crop=.27,.62,.62,1 w=1170 h=1776 spp=40 lights=eve,dawn out=<dir>/hurt`, the same crop with `state=none out=<dir>/base`, then `pack.py <dir> <other dir>`; copy only `hurt_*.webp` and its line in `pack.json`.

# Clear the square (day 7 without shooting)
`game/clear.html`, rules `src/town/clear_rules.ts`, bots `clear_bots.mjs`, photos `clear_photos.cjs`. Still plain figures and not reachable from the square: it waits for its first players.

# The way up to the Wall
- `way.py` (the town at dusk with their city behind the hill): `MODELS=.. CHURCH=.. python3 way.py out=/tmp/way state=folk,bare eye=4,-20,12 at=2.5,40,19 fov=56 w=1360 h=1540 spp=24`, then `way_grade.py`.
- `church.blend` names its pictures by a path relative to `/tmp`: copy it to `/tmp/church.blend` first, or the church comes out without stone. `only=far` draws their city alone (40 s).
- `hill3.py` (the film from the hill path, past the wrecked gun, into the trench) runs inside the trench's own scene: `trench4.py mode=hill o=u q=.62 spp=12 walk=all eye=-7.4,3,4.3,3,-2.6,60` (sideways: `o=w wide=1 q=.72`), about 20 s a picture, 104 pictures; then `hill_pack.py <folder> game/public/battle/hill_u.bin u` (or `hill_w.bin w`). Scene files: project files `turnwater/look_cause/battle/source/men/` and `look_cause/blender/`. Player: `game/src/battle/hill.ts`; photos: `lab/wall/hill.cjs`.
