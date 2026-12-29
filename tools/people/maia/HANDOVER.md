# Maia for the game (29 Dec)

## PAUSED 29 Dec 17:55 Dubai (Raju: story and plan of every place first). State and what is still wrong
Newest code: turnwater-dev `claude/project-thread-7bqdz4`, game/src/foot/{skirt,tail,maia}.ts and game/public/foot/maia.glb (= `game/maia_light.glb` here). NOT yet joined into claude/project-thread-fc0af4: everything after a79f7c8c. Take code and file together. No machine is rented, no money used since the photos.

Rebuild: tools/people/maia (head.sh, then go.sh, then the phone version with node/build.mjs LIGHT=1). Working inputs: `work/`.

Mended since maia_film_5 (the one Raju circled): mouth and teeth, flecks and patches at the ears, step below the jaw, rings on the nose, lids, jumper edge under the collar, streak at the wrist, rows of dots on cloth (`edges()`), skirt torn when sitting (the phone file's hidden `maia_lap` was too coarse for her hands: keep it at 6,000 triangles or more, it is never drawn), skirt behind her legs in S1 (it rests while she is not drawn and is laid anew), breeches through the hem at the knee. Her file holds only the skin that is shown (`onlyused.py`; `node/cleanpacked.mjs` for packed files; pia.glb and pia1.glb cleaned the same way).

Checked on the pushed version: no cloth across an arm in walk, sit, crouch, skip, wave, carry; no plait through wool in walk, sit, skip.

Still wrong, most visible first:
1. She lifts a box, bent deep: the skirt cuts through the waistband in a saw-toothed line. A mend is in tools/people/maia/open/belly_limb.patch (a round belly the cloth meets). It cures this, but with it cloth is caught behind her right arm at 4.5 s of `sit`. Cause found: with the phone file her right arm swings 18 cm out at 4.3 to 4.6 s, with the full file it does not. So the arm fitting (take.ts) reacts to the coarser skin; mend that first, then apply the patch.
2. Kitchen bench (S4): the back of the skirt stands out stiffly over the edge.
3. Under the thigh when she sits in the yard (S3): narrow dark slits.
4. Close up only: shut lids do not meet cleanly at the inner corner; a brown wedge beside the eye white from the side; hair before the ear is a grey smear; plaits begin as blunt ends; pale colour seam on the nape; dark stripe down the calf; black specks round the top boot eyelets; ink spot too violet.
5. Realism: eyes too dark and dry, painted light in the skin, skin too orange in the street and kitchen light.
6. Speed measured by the movement thread before these last changes: S1 14.6 ms, S4 24.6 ms a step (limit 16). Not looked at what leads in S4.
Next film only when 1 to 3 are gone. The last film shown to Raju is maia_film_5; maia_film_6 was not shown.

Tools: lab/woman/inplace.cjs (her in any scene of the game from any side), skirtin.cjs (skirt right way round in a scene), checks/through.js, askew.js, plait.js, seat.js.

Files here in `game/`:
- `maia.glb`: near version, 261,000 triangles, 24 MB, 87 joints
- `maia_light.glb`: phone version, 58,000 triangles, 13 MB, 87 joints (looks nearly the same side by side)

Code: turnwater-dev, branch `claude/project-thread-7bqdz4`.

## To put her in "An Inch"
1. Take from that branch: `game/src/foot/{maia,skirt,tail,take,face,eyes}.ts`, `maia_net.json`, and the two small changes in `woman.ts` (a mesh with `_linen` is not one of the skins; a mesh whose name ends in `_lap` is hidden and is what her hands stop at).
2. `people/maia.ts`, like Adam's: load with `human(kit, 'maia', at, 'foot/maia.glb', 'inch/maia_fits.bin')`, then `const W = new Worn(h.body)` and `h.dress = (dt) => W.step(dt, h.floor)`. When she sits, `W.sits([{ box, at }])` with the seat in its own space; when she gets up, `W.sits([])`. A thing she lifts or carries: `W.holds(box, at)` in every picture, `W.holds(null)` when it is gone; the skirt lies against it. After she is put somewhere else at once: `W.skirt.reset()` and each plait's `reset()`.
3. Her movements must be fitted to her own legs (`bake.cjs maia.glb`). `new Worn(...)` first: it sets `body.skirt`, and crouching, sitting and kneeling are then fitted with her knees together and her arms past them.

## New on 29 Dec, about 14:30 Dubai: own teeth (`teeth.py`), a laugh fitted to her photo (`laughfit.py`), folds in the sleeves, `words` in face.ts, skirt.ts from fc0af4, hands less orange

## New on 29 Dec, about 13:20 Dubai (take both files AND the code again)
- `woman.ts`: fingers rest unevenly (`fan`). `face.ts`: resting lids carry tension that does not show (`ease0`). `skirt.ts`: a quick hand no longer slips through the cloth. `tail.ts`: plaits bend evenly, swing at most 1.7 m/s at the tip, lie on straps and bib too.
- `maia.ts`: `gleam()` puts a small bright window in the eyes, `dim()` weakens the room's mirror in eyes, teeth and plaits. `new Worn(...)` sets both and the resting lids, so nothing more is needed in `Human`.

## Things to know
- Skeleton: the hero's bones and `plait_l_1..6`, `plait_r_1..6`.
- She is ten. Every picture of her, also a test, shows her fully dressed. No movement that turns her upside down.
- `hem.ts` is not for her: her skirt is cloth.

## Open
- Never run inside `Human` yet, only in my own test page.
- Time on our processor per picture: skirt 4.5 ms, plaits 1.9 ms. That is much for a phone; not measured on one. Far away or in a crowd do not step them.
- The crate stands clear of her only when `take.ts` fits the movement (`body.skirt`). Check: `lab/woman/checks/crate.js`.
