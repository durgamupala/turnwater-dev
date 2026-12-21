# Scan-route band people (21 Dec) — elder HSR0023-Body-042

Scan data (HSRD-100, CC BY 4.0, Digital Reality Lab) is PRIVATE: never commit glbs/pngs here. Working files live in
/mnt/project-files/turnwater/tribe/scan_band/ (inputs from the people thread, hair from the hair thread).

Chain (chain5.sh NAME WD): wear make.py garments on the people thread's D body (wear_elder12.json, bpy 4.2) ->
dress.sh (gg932d hybrid/scan_dress.py + v7env.sh; scan_dress_patched.py = DRESS_BAND_WSRC=body cuff weights and
DRESS_BELT_HMAX_MM) -> coatsmooth.py (weld + weighted Smooth at the shoulders; never vertex_group_smooth on glTF split
verts: it cracks the mesh) -> merge_hair.py (hair thread's elder_fig_scanhair: every elder_* object) -> capcol.py
(nape cap colour) -> curl.py (relaxed finger curl baked into the REST pose + HAND_TONE; the game drops clip finger
tracks with manifest restFingers:true) -> ../far.py (6 m phone check), ../closeup.py, ../eight.py (NOFINGERS=1).

Gotchas: never `| grep -q` on a blender pipe (SIGPIPE kills it before export). Coat collar height is set by the
neck_01 cut with a tilted dir (back higher); adding Head to the shell bones makes a hood.
