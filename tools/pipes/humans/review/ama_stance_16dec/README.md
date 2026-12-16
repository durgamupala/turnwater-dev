# Ama, stance build (16 Dec), for review

Build: claude/project-thread-gg932d @4036a838. Chain: fit_scan KP= -> skin_fill -> mh_rig (DISP) -> gnm_head ->
gnm_attach (+ scan hair) -> gnm_skin_mix (3 female donors) -> scan_wear (WEAR_HEM=1 WEAR_SHOULDER=1, --relief) ->
pose_idle POSE_SCAN=fit.json HEAD_PITCH_DEG=32 (the real woman's own stance). No Duet b3 flags yet.

Photo check (checked refs ama_w = 'oi:Woman', median of 3 views): this build -5.66 (views -5.79/-5.66/-5.41);
real scan control -1.24.

- field_v1..v3.jpg: the 3 photo-check views (v1 eye height, v2 closer, v3 higher camera), late_afternoon
- closeup_face.jpg, closeup_hands_front.jpg, closeup_hands_back.jpg: 85 mm, Cycles 48 spp
- eight_sides.jpg, vs_real_scan_side_back.jpg: turntable and side/back beside the real scan

What reads computer-made (people thread's own read):
- face: blocky square tone patches in the mixed skin, flat lighting response, hair shell edge over the forehead
- hair: one solid shell (scan hair), no strands
- shorts: waistband texture is blocky with spikes (push-pull fill of unseen texels at coarse levels)
- top: faint horizontal bands (scan shading left in the colour)
- body: seat and bust 2-3 cm slimmer than the scan; fingers splay at the hips
