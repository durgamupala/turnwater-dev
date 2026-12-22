# People factory: defect checklist (what the fresh reviewer hunts)

Every person, every version. The reviewer has no stake in the build: it did not make it and does not fix it.
It reads this list, looks at EVERY image at full resolution, and writes one line per defect:
`MAJOR|MINOR  region  view  what it sees`. MAJOR = a player would notice at the judged distance
(6 m+ for band members, close-up for Ama when the game brings her near). Zero MAJOR = pass.
Each defect below was found by the owner or a reviewer on a real build. Add new ones at the end of a section.

## Head, face, neck
- Torn, stepped or ragged jaw edge; a ledge or slit under the chin; a flap of skin hanging under the jaw.
- Neck colour seam (neck lighter/darker/bluer than face or chest); blotchy or pale patches on the throat.
- Neck too short, crushed, or the head sunk into the collar; neck stretched or twisted.
- Collar or garment riding up over the chin, jaw or mouth.
- Face turned aside, tipped up or down, dazed stare; mask-like face (flat, no eyes/lips depth).
- Glassy, grey-blue or doll-like eyes; eye whites too bright; teeth or eye whites in the wrong place.
- Black or grey triangles on throat, hairline, temples (hair-shell shards).
## Hair
- Flat helmet hair, card edges visible, straight cut-paper strips, grey flakes or highlights reading as dust.
- Hair passing through the tunic or shoulders; a black sheet over the shoulders; hair clumps floating off the head.
- Headband/headwrap: hard edge, gap to the scalp, floating, or a ridge through the forehead.
- Nape bare or torn under the hair (visible from the back).
- Scan hair shell crown as a smooth lighter cap with a hard edge (skullcap/wig cap) or a white highlight reading as a bald spot (Jade j15). Review the glb as shipped: no review-only fibres.
## Hands and wrists
- Claw fingers, splayed stiff fingers, crumpled fingers, pointed or hooked fingertips, too-long fingers.
- Pale or wrongly-coloured hands vs the arm; dark grainy decals or white/blue blotches on the back of the hand (Jade j15).
- Nipple or body detail showing through the tunic (convex .35 coats, people thread).
- Doubled fingers or a second hand; knuckle holes; cracks or a ring line at the wrist.
- Torn wrist shreds, shards or spikes at the cuff; skin showing between cuff and hand; hand sinking into cloth.
## Garments (tunic, coat, skirt, leggings, belt)
- Foam/felt/rubber look instead of hide; garment reads as skin (nude) or as modern cloth (T-shirt, jeans, onesie, tights).
- Shoulder pads / mascot bulk (squared caps past the arm line, sleeves as thick as the torso, barrel back); skin-tight bodysuit; lumps of the body poking through.
- Headwrap as a smooth dome with a brim: reads as a beret or newsboy cap (Ama v11).
- Saw-tooth hems or rims, dark notches, slits or a stepped panel ("cut in the leg"); ragged cut edges.
- Seat ridges, crease under the bust, hem notch between the legs.
- Belt floating off the body or sunk into it; tails or knots floating.
- Slivers of another colour (lavender, navy, blue) between layers; under-layer poking through (heel V, legging wedges).
- Specks: orange dots (importer helpers), stray cubes/spheres.
## Legs and feet
- Leggings reading as tights or as bare skin; knee shards; faceting.
- Leggings too loose: thick barrel legs; regular horizontal bands (ties, rings, calf seams) reading as quilted snow trousers (Ama v12).
- Moccasins: puffy bootie/sock-bag look, saw-tooth sole, sole flange, heel crease, slivers, ties as sticks.
- Feet not planted (floating or sunk); feet splayed or crossed.
## Whole body (8 sides)
- Silhouette wrong for the age (elder too upright/young, child proportions adult).
- Posture: hunched, leaning, head forward, arms through the body.
- Any hole, see-through face, flipped normal (black patch), or texture stretch.
- Colour: red/orange cast, ashy grey skin under the game sky.
## Phone pack (LOD0/LOD1)
- Parts vanishing on LOD1 (neck, skirt, hair); speckled/spiky texture at 15 m; LOD1 a different colour from LOD0.
## Player camera (Season 0, 22 Dec): 3.6 m behind, eye 1.75 m, 0.55 m right, ~60 deg FOV (ots_run.sh)
- Back of the body is the centre of the screen for hours: cracks, steps, faceted shards, smeared/painted texture on back, shoulders, nape (t_man4).
- Hair from behind: flecks/dust in the mass, shaggy clumps at the nape, a lumpy cap, no hairline into the neck.
- Garments as clay/putty (thick rolled waistband, tube fringe), sticks or ties poking out.
- Legs reading as painted bare skin or tights; grime smears.
## Combat clips (Chop, Dodge_L/R, HitReact, Fall, GetUp, Throw, Stagger, Run, Sprint) at wind-up / contact / recovery
- Hands or arms through the body or head; axe leaving the hand or floating off the grip; axe through the body.
- Elbows/knees bending backwards; broken neck or shoulder (stretched, twisted skin); garments tearing open in extreme poses.
- Feet sliding or floating in in-place clips; root drifting; pops at the loop point of Run/Sprint.
- Fall/GetUp: body through the ground, limbs folding into the torso.
