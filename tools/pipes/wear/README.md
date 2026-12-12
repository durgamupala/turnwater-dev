# Wearables pipeline (clothes, footwear, jewellery, bags; every era)

Thread "Build clothing and wearables pipeline" (from 11 Dec). Everything original: no brands, no copied designs.
Era I items follow what real finds show people wore (stitched hide coats and leggings, hide shoes lined with grass,
fur caps, belt pouches holding a scraper, awl, fire drill and tinder, bone bead necklaces).

| file | what |
|------|------|
| `wear.json` | catalogue: materials (Poly Haven scans regraded to the real material's colour) and items (recipe, slot, layer, warmth, uses, contents, photo query) |
| `make.py` | one item on one rigged body: build, skin, clip gate, pose sheet, `<id>_bl.glb` (garment + skeleton), `<id>_worn_bl.glb`, `<id>_idle_posed.glb`, `<id>_wear.json` |
| `run.sh` | items x bodies, sheen, optional `--photo` field shot + photo bar + colour/paste gates, verdicts, `qa/use_gate.py` |
| `bpy_run.sh` | CPU runner (Blender as a Python module) for `BLENDER=` |

## Item kinds
- `shell`: cut from the body's skinned collision proxy (watertight voxel envelope): `shell.bones` keeps the region by
  skin-weight share, `shell.cuts` are half-space planes placed on the skeleton (`at` bone point, `dir` vector or bone
  axis, `offset` grows the kept side), `shell.hull` builds footwear on a convex-hull last of each foot. Then ease,
  folds, natural hem, game-budget decimation (`tris`), real-scale UVs, scan material + vertex-colour mottle,
  thickness (solidify), optional `sole`.
- designed footwear (`shell.last: "designed"`, `footwear.py`, duet/shoes 12 Dec): the last is built from each foot's own
  skin in a foot frame (heel to toe along the foot bones), slice by slice, and given a designed section: flat tread,
  rounded heel, a toe box drawn from a plan shape (`toe.shape` round / almond / square / foot, curved toward the big
  toe by `toe.pull`), toe spring and toe height. It never goes inside the skin (the design is hulled with the eased
  skin). The opening is a curve by angle round the ankle (`shoe.collar`, [[deg from front, height above ankle]...]),
  relaxed so the top edge is clean. Then, all in the item's `shoe` block:
  - `seams`: grooves with an optional stitch row (cap, vamp, heel counter, throat/tongue, heel seam, side line);
    `panel.tint` tints the side of a seam that lies over it (vertex colour, soft 1 mm edge) for a second leather.
  - trims, one `<id>_trims` mesh weighted from the shoe: `laces` (eyelets, criss-cross lace, bow), `strap` (ankle
    strap with buckle, tail and keeper), `pull_loop`, `collar_roll` (padded collar).
  - `sole` with `shoe` set: outline from the upper's widest band, rounded ends, overhang, sidewall, optional groove
    line, heel lift, toe spring, bevel; plain material so it reads as rubber or leather, not the upper's scan.
  The cuts still mark the cover region, so the clip, cover and stretch gates read the shoe exactly as before.
- `set`: several parts, e.g. a belt (`shell`) + a drawstring `pouch` (rides the pelvis, lower part follows the thigh,
  `tw.dangle`) or a `necklace` (beads round the neck base, pendant on the breastbone, rides spine_03).

## Build pose and the underarm
- `build_pose` (wear.json, or env BUILD_POSE): the pose a shell is shaped in, `Clip@frac`, `rest`, or
  `Clip@frac*amount` = that pose eased toward rest (0.8 = 80%). Sleeved tops use `Idle_Loop@0.5*0.8` (tee 0.6):
  in the full Idle the body's own armpit skin folds into the chest, and cloth shaped there knotted into a closed tube
  in the armpit that went 3 cm into the arm and chest in every move.
- Underarm ease (make.py `pit_gap_ease`, PIT_GAP=1): cloth between a hanging arm and the torso takes at most half the
  free gap there less its thickness, over the arms-down poses PIT_POSE, floor PIT_MIN 2 mm, softened over the
  surface (PIT_SOFT 6). A sweatshirt's 19 mm ease is wider than the gap, so sleeve and side passed into each other.

## Gates (make.py; thresholds in env)
- poke <= 0.5% of points inside the posed body proxy by > 3 mm in any of 12 clips (squeezed, skin-fold and hidden
  points counted apart: `squeezed`, `body_fold`, `hidden` per clip)
- cover >= 98%: body skin in the garment's region has garment over it, at rest and in every clip
- stretch: garment p99 <= 1.1 x the skin's own p99 under it + 0.05 (cap 2.6)
- sleeve_pit (`qa/sleeve_pit.py`, run by `run.sh` on every sleeved upper garment): under the arm, <= 0.5% of the
  cloth may be visibly inside the body by > 3 mm and none deeper than 10 mm, at rest and in Idle, OverhandThrow,
  Jump_Start/Loop/Land and Roll. make.py's clip gate excuses cloth "pinched" into another part up to 24 mm, so it
  missed sleeves going into the armpit. Cloth between two touching skins (arm pressed to the side) is reported as
  `touch` and only its depth is held to 10 mm. Reported in verdict.json; not yet one of use_gate's gates.
- then the shared gates through `run.sh --photo` and `qa/use_gate.py`

## Uses (ITEM_CHECKLIST.md)
Root `tw` extras: kind `wearable`, type, slot, layer (1 skin ... 5 jewellery), `warmth_clo`, uses (wear, tie, open,
store, take_out, walk...), features, contents (pocket capacities, pouch tools, shoe grass lining). Types are in
`qa/item_requirements.json`.
