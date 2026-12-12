# Humans: several people pipelines side by side (thread "Build realistic people pipeline", 11 Dec)

Same test characters (people/people.json: ama, walker, elder) through every approach, judged by the same gates
(people/rig.py motion gates, qa/photo_ref.py photo bar with a REAL scanned person as control, colour/patch gates).
The winner becomes the main path; good parts of the others are folded in. Bodies come out as a BASE LAYER
(fitted underclothes, bare feet, nothing baked on) so tools/pipes/wear (clothing thread) dresses them per era.

| id | approach | licence | status |
|----|----------|---------|--------|
| A  | Z-Image concept -> TRELLIS.2 -> people/rig.py (people/run.sh, owned by the build thread) | Apache-2.0 / MIT | rig PASS (ama, walker); photo bar contrast fails |
| B  | MakeHuman base mesh + macro targets, T-posed with MakeHuman's own weights (param/mh_body.py, param/to_glb.py) -> param/mh_rig.py (MakeHuman joints + artist weights on the game skeleton) | CC0 assets (MPFB2 data) | mh_rig PASS walker/elder (stretch 1.39-1.78, ref 2.16; people/rig.py gave 1.67-1.95 and a hand 20 cm off the wrist); no skin texture yet |
| C  | Real scans HSRD-100 (digitalrealitylab/HSRD-100 on Hugging Face) | CC-BY-4.0 (credit Digital Reality Lab) | control for the photo bar; texture + face source |
| D  | B's clean topology posed onto a C scan, scan colour baked to MakeHuman UVs, head shape shrinkwrapped | CC0 + CC-BY | building |

Motion: Quaternius CC0 clips (people/assets/motion.glb) now; CMU mocap (free for any use) next. MPFB2 ships a CMU rig map.
Not used (licence): SMPL/SMPL-X and everything built on them (LHM, PSHuman...), AMASS, THuman, Bandai Namco motion (NC), Hunyuan3D.
GNM Head (google/gnm-v3, Apache-2.0) is a candidate for the full-realism face track.

Data: MPFB2 data = `git clone --depth 1 https://github.com/makehumancommunity/mpfb2` -> src/mpfb/data. HSRD files are LFS on
us.aws.cdn.hf.co, which this container cannot reach: fetch on the pod.

## Rig note (11 Dec)
people/rig.py is made for image-to-3D meshes. On MakeHuman bodies it assumed the Quaternius shoulder height (0.844 H vs
MakeHuman's 0.795 H) and baked the arms 9 cm up, could not undo the A-pose forearm that hangs forward (hand mesh 20 cm
in front of the wrist bone, arms 6-9 cm short), and heat weights put whole hands on thumb_03. B and D now use
param/mh_rig.py: MakeHuman's own joints and artist weights (its "game_engine" rig has the game's joint names), game
rest directions/rolls kept so the shared clips stay valid, same stretch/squash gates as rig.py.

## Review of the owner's Duet-chat pipeline (branch people-cpu, tools/pipes/people_cpu, 12 Dec)
Owner asked (via coordinator, 12 Dec 01:25 UTC) to take what helps. Taken:
- **Ground contact** (their retarget holds feet/rolls on the floor): our shared clips left bodies hovering up to 7 cm
  (walker crouch). `qa/ground.py` measures every body's lowest skin point per clip at 60 fps and writes
  `motion/ground_offsets.json` ({body: {clip: dz}}), a root height offset the game adds per body and clip. Airborne
  clips get none. One shared clip cannot sit right on all bodies (crouch: walker 72 mm vs elder 9 mm).
- **Grip socket** (their props.py hand_frame) -> `motion/grip.py` on the game's joint names, for held props/bags.
Not taken: their retarget onto the MakeHuman default rig (our bodies already carry the game skeleton via mh_rig, so
the game clips play unchanged); glbanim.py meshopt reader (we read the unoptimised motion.glb; useful if a pipeline
must read the game's packed files); procedural hair/eyes/clothes (owner review: cap-like hair, see-through clothes).
For the clothing thread: drape.py (Blender cloth settle, pinned at shoulders/waist, LEATHER/SOFT_HIDE settings) and
animate.py hide_covered (delete skin fully inside a garment, keep 6 cm near hems) answer see-through/poke-through.

## Hair step: groomed cards for Ama and the Walker (Duet, CPU only, 12 Dec, branch duet/hair-step)
- `hair/groom.py` grooms to the people.json spec: Ama `--style braid` (dark hair pulled back to a cord tie, real-geometry
  three-strand plait down the back, tassel, temple strands, baby hairs); the Walker `--style loose --beard 0.012`
  (swept back, shoulder-length clumped hanks that hang behind the shoulders, short beard and moustache that stop at the
  chin edge). Atlas with 4 strand variants, vertex-colour depth, bent normals so cards don't shine as shingles.
  Same gates as cards.py (cover, loft, hairline, budget) plus `clear` (no hair inside the body at rest).
  `cards.py` is unchanged and still does crop, coils and long; run.sh picks groom.py for braid and loose.
- `hair/solids.py` (new): every frame of every clip in motion/game_motion_fit.glb, hair rebound to the body rig; a
  hair vertex more than 5 mm behind the nearest body face counts as inside. Gate: at most 0.2% of hair vertices and
  p99.9 depth within 5 mm in every frame. penetrate.py and self_hit.py skip hair, so nothing checked this before.
- Results on CPU: both PASS gates; solids PASS on all 43 clips, 1658 frames each (Ama and the Walker). cards.py on the
  same bodies: Ama failed all 43 clips (12 to 14 mm into the collarbones), the Walker failed 6 (head).
- Not run here: qa/defects.py (VLM on CUDA). Run it on the pod before merging.
- Limits: no hair physics; the plait and hanks ride the head, neck and upper spine (never the arms).

Note (12 Dec, asset register): the game still preloads the old placeholders people_man, people_woman, people_elder
(never placed). Retire them when pipeline people replace them; game code is parked until step 1 is done.
