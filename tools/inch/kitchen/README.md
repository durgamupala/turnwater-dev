# The kitchen of "An Inch" (part D)
Shapes, pictures and light of the room in `game/src/inch/places/kitchen.ts`. Work folder `/home/user/w` (`WORK`); scans are Poly Haven, CC0 (`get.py`).

- `relist.sh` writes the shared list (`things/kitchen.ts`) as json; `build.py` makes every thing in the size of the list; `unwrap.py` gives each a place in the light picture and drops faces nobody sees; `export.py` + `pack.mjs` make `room.glb`. All of it: `shapes.sh`, 25 s.
- `light.py` holds the two hours. `bakeall.sh` works both out (about 8 minutes on four cores), `light1.sh DIR hour skyweight lampweight` puts one into the game: light picture and how bright it is where each loose thing lies (`amb`).
- `paint.py` makes paint, iron, brass, glaze and enamel; `pack.py` turns pictures into KTX2.
- `glass_cut.py` cuts the pane round the hole, `glass_fall.mjs` lets it fly and fall (Rapier) with everything in the room in its way; the game plays that back.
- Look at it: vite on port 5199, `lab/inch_kitchen/look.cjs OUT S1|S4 'x,y,z,tx,ty,tz,fov|js' ...`
- In the game the sun of S1 and the lamp of S4 are real lights with shadows, everything else is in the light picture. All still shadows are one drawing, drawers and cupboards are drawn together while shut.
