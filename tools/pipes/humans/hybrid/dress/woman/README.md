# Adult woman "Jade" (HSR0028-Body-058) in Ama's hide set, 21 Dec

Order: scan_rig (fit_nohead.json, RIG_NECK_SMOOTH=60 RIG_CUT=3 RIG_HEAD_CONTACT=0) -> texhole.py (black face texels)
-> facehole.py (weld + fill small face holes) -> hairdark.py (darken cut hair shell behind the ears)
-> cls_bone.py with CB_HC_HEADFREE=1 CB_HAIR_COL=0.2 CB_SKIN_LUM=0.2 CB_SKINCOL=0.42 -> rast2.py (4K, skin/hair drawn last)
-> tone.py (band/) on the V-neck skin only -> wear make.py with wear_ama_v10c.json (neck scoop local .15) on the body
after nipsmooth.py -> jchain.sh (scan_dress DRESS_BAND_WSRC=dress_body, factory hide_look.py, pose_idle, fibres, 8 sides).

Lessons:
- The 2K class map lost tiny face triangles (mouth corner, nostril, ear) to nearby cloth islands, so they were cut. Rasterise at 4K and draw kept classes last.
- Cuffbands floated off the wrists when the scan had no arm vertices. Take band weights from dress_body.
- jawlock.py (lips fully on the Head bone) pulled the throat up into the head in the idle pose. Do not use it.
- The neck scoop `local` cut edge at r .17 left a hole at the shoulder on her body. Use .15.
- convex .35 shows the build body's nipple through the tunic. Soften the build body (nipsmooth.py).
