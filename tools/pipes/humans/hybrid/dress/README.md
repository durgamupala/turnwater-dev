# Ama in era I hides over her real scan (scan_dress.py, 20 Dec)

1. Garments on Ama's D body (wear pipeline, branch 8lnc2o):
   `bpy_run.sh make.py -- D/ama_base_bl.glb hybrid/dress/wear_ama.json hide_coat_ama_long OUT` (+ hide_leggings, hide_shoes from wear.json)
2. Band mask (bright/saturated non-skin texels of the scan texture, 2k png) from the texture + class map.
3. `dress_chain.sh NAME` with env:
   DRESS_BANDMASK=bandmask.png DRESS_LONG=1 DRESS_SLEEVE_CM=5 DRESS_PLAIN=118,80,52 DRESS_GRAIN=0.7 DRESS_MOTTLE=0.12 DRESS_SHEEN=0.05
   GARMENTS="coat_long leggings shoes"

Gotchas: glTF export drops Mix/VertexColor graphs (garment rendered white) -> colour is baked into the image.
ShaderNodeMix RGBA sockets are inputs[6]/[7], outputs[2] ('A'/'B'/'Result' by name hit the float ones).
The scan is unwelded along UV seams: face neighbours by shared position. Outputs hold the real scan texture: never commit them.

v3 (20 Dec 15:10 UTC): scoop neck (local tilted neck cut on hide_coat_ama_long), hide_leggings_ama (ease 2 cm, waist gather),
belt_pouch, env DRESS_HIDE_RGB=64,42,28 DRESS_PLAIN=128,88,58 DRESS_KEEP_BACK=1 DRESS_DROP_BONES=Head.
Layer order: DRESS_UNDER (default hide_leggings:hide_coat) cuts every under-garment face the outer one covers.

v4 (20 Dec ~15:35 UTC): hybrid/hide_skirt.py lofts a one-tube tunic skirt (hull of hip/thigh slices + ease + flare, ragged hem,
side slits, pelvis->leg weights) from 5 cm under the tunic hem to mid-thigh:
`hide_skirt.py -- hide_coat_ama_long_bl.glb D/ama_base_bl.glb hide_coat_skirt_bl.glb`, then pass it after the tunic in GARMENTS.

v5 (20 Dec ~16:05 UTC): fur_collar_ama (brown_fur shells, layer 3, scoop top cut, bottom at spine_03 0.7, arms at upperarm 0.18),
added last in GARMENTS. Full v5 GARMENTS: hide_coat_ama_long, hide_coat_skirt, hide_leggings_ama, hide_shoes, belt_pouch, fur_collar_ama.

v7 (20 Dec ~19:00 UTC, owner-marked faults): tunic cut under the belt (spine_01), hide_skirt.py one tube from there (no slits,
ease 3 cm, weights smoothed round the ring/rows: the nearest-thigh flip made a centre hem step + seat ridges), sleeves to
lowerarm 1.0 with a loose gathered cuff, scan forearm under them removed (DRESS_LONG_ALL, DRESS_HAND_KEEP_W 0.05), D hands
dropped (DRESS_DROP_HANDS), leggings cut at thigh 0.3 (under the skirt) instead of the covered-face cut, stray Cube/Icosphere
helpers from make.py outputs removed, pouch + fur collar left out. Pose: POSE_FINGERS_REST=1 POSE_ARM_OUT_DEG=8.
Env + render set: v7run.sh. Fresh-reviewer subagent on 8 sides + 11 close-ups after every round.
