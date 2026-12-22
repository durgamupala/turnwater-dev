# Objects + buildings factory: one recipe per class (21 Dec)

Model: perfect ONE item of a class, freeze its recipe here, then run every item of that class through the same recipe
and the same audit. A defect found on any item is fixed in the RECIPE (pipeline code), never by hand on one glb, and
gets a gate so it cannot come back. Then every item of the class is rebuilt and re-audited.

All classes end with the same audit (supervisor runs it, a fresh reviewer judges it against DEFECTS.md):

    python3 tools/pipes/qa/glb_audit.py ITEM.glb                       # material/scene rules, every shipped glb
    cd game && npx vite --port 5173 &                                    # game renderer
    node tools/factory/hall_audit.mjs OUT id1,id2 768                    # 8 sides + 2 high + 4 close-ups per item
    python3 tools/factory/sheet.py OUT                                   # one review sheet per item
    # in-scene: node tools/game/shot.mjs "view=world&ch=1&q=0.5" ...  (phone 390x844, laptop 1920x1080 &tier=ultra)

| class | launch items (in game 21 Dec) | branch / code | recipe (CPU first) | known weak spots to audit hardest |
|-------|------------------------------|---------------|--------------------|-----------------------------------|
| A. era I hand props (image-to-3D + scans) | quern, hand_axe, reed_basket, water_skin, carved_ladle, bone_flute, offering_stone, knapping_kit | hukg42 tools/pipes/props | `ONLY=id bash props/run.sh OUT` (pod for generate; `--shots-only` on CPU), then `qa/precheck.sh` | melt shapes, stone that reads plaster, UV smear at close-up, floating contents |
| B. era I camp structures (parts + scans) | hide_tent, windbreak_brush, windbreak_hide, drying_rack, drying_rack_fish, stone_fire_pit, wood_store, fish_trap, clay_pit, clay_bowl_fired | u3aduz tools/pipes/buildings (camp.py, tent.py), cpu19 ch3/ch4 props | `BLENDER=... python camp.py ID OUT` + `qa/usable.py` + `qa/world_rules.py` + pack.py | unlashed pole joints, poles in mid-air, hide normal maps, stones not bedded |
| C. era I tools/craft (devices) | era1_pump_drill | 0pmsp1 tools/pipes/devices | `BL=... bash devices/fullcheck.sh id OUT` (FULL PASS before any pod) | cord through shaft, flywheel floating |
| D. vehicles (craft.py forms) | era1_dugout_oak, era2_cart, era4_locomotive, era5_bicycle, era5_glider, era6_biplane, era7_lightjet, paper_glider | hukg42 tools/pipes/vehicles | `bash vehicles/run.sh OUT id` (+ motion_check.py 60 fps, wheel_fit, panel_check) | wheels off the ground, spokes/wires missing, dark bakes (dugout), toy proportions |
| E. household + devices (Unmaking) | stove, kettle, coffee_machine, desk_telephone, smartphone, dining_chair, dining_table | j3sr4e household/run.sh, 0pmsp1 devices/fullcheck.sh | `bash household/run.sh OUT id` / `devices/fullcheck.sh` + `qa/use_gate.py` | glossy reads in game, plastic sheen on oiled wood, blown labels/gauges, brand text |
| F. Highward city (structures + craft) | hw_district_island, hw_glass_bridge, e8_highward_tower, hw_lift_hull, hw_mooring_mast, hw_skytram_cabin | 4pjhwi tools/pipes/highward | `bash highward/run.sh OUT id` + `highward/physics.py` + `qa/usable.py` walk | repeated facades, mirror/opaque glass, dull lacquer (spec 0.5), deck seams, floating parts |

Order of work on launch day: items the player sees closest and longest first (camp structures and props in every era I
chapter, then Highward island/bridge/tower/hull, then the Unmaking objects shown one by one).
