# Real-photo test for vehicles, buildings and objects

An asset passes when a reviewer who has never seen it cannot pick our pictures out of a set of real photographs.

1. `photo_scene.py` photographs the **game glb** in a fully 3D outdoor scene (scanned ground and plants, sky photo, real
   camera). No pasted backplates. Unpack meshopt files first: `node tools/pipes/qa/unpack.mjs IN.glb OUT.glb`.
   **Use a place for blind tests**: `'{"place":"orchard","az":35,"dist":5}'`. The sky photo's own ground becomes the ground
   (`photo_ground.py`): the camera stands at the panorama's centre, the item's sun shadow, contact shadow and bounced light
   come from the render, and 3D blades, litter and soil stand only at the contact, coloured from the photo's pixels there.
   `python photo_scene.py list` prints the places with their good `view` ranges (panorama column behind the item) and light.
   Keep `eye` at 1.6, the height the panoramas were taken from. A building that brings its own patch of ground can leave it
   out with `"hide":["ground_bank","foot_grass"]`.
2. `blind_pack.py` shuffles our pictures among real photos of the same kind of thing: same size, same JPEG, neutral names.
3. A fresh reviewer agent labels each picture photo or render, with the reason. It gets only the folder, never the key,
   the item's history or the builder's opinion.
4. Pass: ours is called a photo as often as the real photos are, first at game distance, then close up. Every reason it
   gives for calling ours a render is a defect to fix in the recipe, not in the camera.

The camera finish is fixed for all items (places add a phone's mild sharpening and grain, `phone=1`); never blur, darken or crop to hide a defect. A pass here says the model and
materials are right. The game's own renderer is checked separately with `tools/factory/hall_audit.mjs`.
