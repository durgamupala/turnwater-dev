# Tribe tone pass (20 Dec)
tone_glb.py (bpy) runs tone_img.py on a <id>_face_bl.glb's Material_0 / Material_0_face images:
- dark-skinned bodies with mauve/pink hides (mauve > 0.5 and skin L < 35): skin evened to one tone matched to the projected face, hide recoloured to a leather tone apart from skin.
- everyone else: only the red/magenta cast is taken out (Lab chroma cap 22, hue 48-68), hide kept.
- portrait texels get the same chroma cap.
Colour alone can't split hide from skin when they are close in tone (woman1/woman4 read nude either way).
Close-up QA: closeup.py (5 rows hands/neck/torso/legs x 8 sides). Fresh-reviewer pass 20 Dec 19:55 UTC: 17/18 FAIL
(shard/crack geometry in hides and hair, mask faces, garments reading as skin) -> image-to-3D bodies do not meet the close-up bar.
