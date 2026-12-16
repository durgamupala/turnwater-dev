# Per-body repaired clips (16 Dec)
game_motion_fit.glb was repaired on the OLD (pre-16 Dec) bodies. The refit bodies in ../../bodies/ (0d2dacee) fold
into themselves in some of its clips, so each body gets its own copy, repaired on that body alone
(qa/self_hit.py STEP=1 SUBF=2 SWIVEL=1 FIX=..., from game_motion_fit.glb). A shared chained repair was worse (Ama 39/43).
Clean at 60 fps: ama 42/43 (left: Jump_Start), walker 41/43 (Interact, NinjaJump_Start), elder 40/43 (Death01,
NinjaJump_Start, Roll). Use <id>_motion_fit.glb with <id>_base_bl.glb.
