# Ama clothes, CLOTH_FABRIC (16 Dec, clothes worker)

hybrid/cloth_fabric.py runs on G/<id>_W_bl.glb after cloth_real (run.sh, on for ama). Ran on the people thread's
stage files (project files turnwater/people/ama_build, 08:30 UTC) at 4096, then pose_idle POSE_SCAN HEAD_PITCH_DEG=32.
~3 min CPU. Renders only here (no scan textures committed).

Fixed: patchy scan bake -> clean cotton (top) and light-wash denim (shorts) in the scan's own colours; nipple points
(bust spanned, 3.5 cm mean, 2.5 mm off body); cloth_threads flake triangles removed; crumpled skin at the shorts' cut
smoothed; neckline/hem flaps laid down; 1.2 mm thickness with rims.
Still open: denim reads too plain (no pockets, seams, fading at the right places); a faint stitch line follows an inner
cut loop across the lower top and in a V on the back; tiny points left on the bust; normal map off (tangent streaks).
