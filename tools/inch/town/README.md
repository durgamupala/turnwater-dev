# Both towns, the gorge and the small moon (part D of "An Inch")
Everything is made from the one map (`game/src/inch/map.ts`), in metres. Work folder `/home/user/w` (scans from Poly Haven, CC0, by `kitchen/get.py`; Blender 5 as the `bpy` module; KTX-Software in `ktx/`).

1. `plan.py` says where every house, street, lamp and tree stands (and leaves out what would stand in something else).
2. `groundpic.py` mixes the ground from above; `town.py OUT.blend` builds it all (`GAME=1` = the lighter one for the flight).
3. Morning, S1: `view.py TOWN.blend v_window.npz window 3072 28`, the same with `door` and `tele`; then `viewpic.py`. The game lays these pictures on plain walls and ground (`places/kitchen_view.ts`), so they move rightly.
4. Evening, S4: `airbake.py GAME.blend air 2048 24` (sky and lamps apart), `moon.py moon`, `trees.py`, then `airpack.py air GAMEDIR light ground walls sky moon`. `SKY=` and `LAMPS=` weigh the two lights.
