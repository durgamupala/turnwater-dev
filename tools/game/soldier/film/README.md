# The soldiers in the animated-film look
Three men (a: older, broad jaw; b: lean and young; c: round face), two hats, moustache and beard as extras. Everything comes from CC0 MakeHuman assets (made with the MPFB2 add-on in headless Blender 5.1) and code; no scans.
1. `sbuild.py out.blend a|b|c` makes the man (body and face targets, skin, brows, hair, plain clothes). `mpfbload.py` starts the add-on without a window; its paths point at the unpacked asset pack.
2. `sdress.py s1a.blend s2a.blend` makes tunic, trousers and wound leg cloths, lets the wool fall as cloth over his body (Blender's cloth, 34 steps), then sews on collar, pockets, straps, belt, bag, hats, rifle. `ref_face.npy` says where on a face a moustache grows (`sdress.py old.blend x ref` writes it).
3. `sbake.py s2a.blend out 2048` makes three details (8,900 / 2,800 / 1,000 triangles, both hats and both beards counted) and two pictures from the fine shape: colour with shade in the folds (and see-through hair), and the folds themselves as a normal picture. The coat is grey: each man's dye comes from the game.
4. `fitfilm.py army.bin out film_a.bin` puts him on the crowd's bones, so every clip fits. `film.sh a` runs 2 to 4 (4 minutes a man). `peek.py` draws a blend file from any side.
`face.py` (used by `sbake.py`, fourth word a, b or c): lays a drawn front portrait on his head by paired points (MARK) and paints lighter irises. Without a portrait he keeps his own skin.
Movements: `moves/` (README there). `moves/jerk.py` measures every clip for joints that go out and back.

## The sculpted bodies (now in the game)
`sculpt/graft.py dressed.blend sculpt.glb older|young|round out.blend` puts a sculpted, dressed man (project files turnwater/people/factory/inbox/soldiers_film/sculpts) on our skeleton: it pulls every limb to our bones, cuts off the sculpt's own head, neck and hands and keeps ours, closes the holes, ends the sleeve before the wrist with its middle on the wrist. `sculpt/all.sh` does the three and draws them (40 s). Then `B=s4 film3.sh a bake` bakes one man (about 4 minutes, all three at once is fine): `sbake.py` sees that there is no 'kit' and cuts the coat into about 30 big pieces, turns red leather brown and mustard trousers drab, and greys man a's hair. The scripts expect the work folder they were made in (/home/user/sol: k3 = this folder, k4 = sculpt); change the paths at the top.
After a change of the bodies: `moves/torso.py` (how thick they are), then `moves/moves.py`, which holds the rifle clear of the coat (`free`) and turns the right hand round the stock until the wrist is easy (`ease`). Check with `moves/wrist.py m.bin` (no wrist past about 90 degrees) and `moves/sink.py m.bin` (how deep anybody goes into the ground).

## v5 (25 Dec): what is new
After `sbake.py` run `touch.py out_x` (dull metal; second word `b` = grey-green stockings) once, then make the webp. `fitfilm.py` adds `crown()`, hair for a man who lost his hat: always look under the hat before you take it off.
Clips: Raise A to D (gun up from standing), Rise A to D (up from the knee), LowA/B (one-knee kneel), IdleA to C (9 s), Hat (one row, for a hat that lies about). In the game `crowd.bare(id, true)` hides the hat on his head and `Dress.only: 'hat'` with `lay()` draws it alone; `hatOf` in fight.ts throws it.
Falls: `moves/search.py seconds [best.json]` looks for better ones, `moves/see.py best.json out.png n` draws them, the picks go into BEST in `falls.py`. A push on the head (`fh`) above about half throws the head back past what a neck can do. LYING in `moves.py` raises each fall until `sink.py` is content. After any change of the falls the FALLS table in fight.ts must be made again from the last row of each clip.

## v6 (25 Dec): what came after v5

Order of the steps: `touch.py`, then `look.py out_x a|b|c` (larger eyes with a catchlight, matt skin, beard strands and stubble), then `fitfilm.py`, then webp.

- `moves/moves.py`: `held()` locks each boot to the ground while it bears the man, in every run. `runs()` carries the rifle across the chest. `supple()` limits the wrists in the falls. `LYING` is the height at which each fall ends.
- `moves/feet.py`: measures how fast a boot slides while it stands. Run it after every change of a run: it must say about 0 m/s in mid stance.
- `moves/limp.py`: `kick` is the blow that opens a fall, `coat()` gives thick shapes that only the rifle feels, so that it does not go through a leg.
- After any change of the falls, write the FALLS table in `src/foot/fight.ts` again (ends of the joints, hat and rifle), and the same joints into `T` in `lab/footwalk/down.cjs`, or that check measures the old falls.
- The head has four shapes of jaw and nose, by the man's tone: `crowdPose` in `src/next/crowd.ts`, under FOLD.
- Film the men with `canvas.toDataURL` in the same call as the step. Screenshots of a running page catch old frames, and then sound boots seem to skate.

## v7 (25 Dec)

- `open.py s1a.blend out_a/open.npz`: the same hands closed and slack. `fitfilm.py` stores the way from one to the other in spare bytes, `crowd.ts` opens them in every clip whose name begins with Down.
- `held()` now begins at the first touch of the heel. `feet.py` prints heel or ball for each frame.
- Six falls (`falls.py`), two of a kind. `search.py` keeps hands and elbows off the head. Look at candidates with `view.py` before you choose: a good score can still look wrong. After a change: FALLS in `fight.ts`, T in `lab/footwalk/down.cjs`.
- A test film must move a clip by metres / `crowd.stride` / `crowd.tall(id)` seconds, never times its length: v6 failed for that.

## v8 (25 Dec)

- No man wears a moustache by itself (`dressOf` in `fight.ts`): the short dark one under a peaked cap looked like a well-known dictator. `look.py` also makes it wide and drooping, which shows only as the upper part of a full beard. Do not give anybody `beard: 1`.
- `look.py` paints lids over the eyeball (UP, LO), gives the hands the colour of the face with redder joints and folds, and turns a beard that came out of the bake inside out (it shone like skin).
- `rules.ts` `walk()`: a man brakes into a corner and gathers speed out of it (`go` = what he does now, `pace` = what he means to do). `lab/footfight/slide.cjs` + `slide.py` measure the boots in a real fight, `turn.cjs` films a corner with a camera that stands still.

## Boots that hold the ground (25 Dec)

`Crowd.plant()` in `crowd.ts`, on when `planted` (metres from the eye) is set. Each frame it works out where heel and ball are in the pose, and holds the one that bears him where it was drawn last. The rest goes to the shader as one shift and turn for each leg (i4, i5): the foot takes all of it, the leg less and less up to the hip. More than 0.20 m or 0.75 rad behind, he takes a step of 0.2 s. `still` = time stands still. The fallen are left alone. `boots(id)` gives heels and balls as drawn, for `lab/footfight/slide.cjs` (SEED=n) and `slide.py`.

Second step (25 Dec, v10):
- A run begins at the place in the clip where the boots he stands on are the ones that bear him (`Crowd.begin()`), and he gathers speed more slowly (`rules.ts` `walk()`).
- A boot is let go only when the other one bears him, when it is far too far behind, or when his leg is too short (the heel comes up first). A step begins with the heel, then the boot goes. It counts as down as soon as it touches.
- `kneel()` in `moves.py`: the knee 4 cm lower. `moves/kn.py film_moves.bin` prints how high knee, toes and front sole are.
- `room()` in `fight.ts`: the body of a man behind cover is drawn up to 0.3 m further back than the rules have him, so that knee and hand are not inside the crates (`lab/footfight/inside.cjs` measures it). Moving the hiding places themselves made the long street much harder.
- `walk()`: a man who is held up for 0.13 s stops, he does not run on the spot.

Third step (25 Dec, v11):
- A man who falls stands on his boots until his hips are below 62% of their height (`plant()`), and when a boot has to move it is lifted. `lab/footfight/slide.cjs` now measures falling men too.
- `lows()`, `loads()` and `throws()` in `moves.py`: a man behind cover, and one who throws, holds his rifle upright. `moves/mz.py film_moves.bin LowB Throw` prints how far before him the muzzle comes.
- `lift()`: the back toe clears the stones by 7 cm when he rises from his knee.
- `lab/footfight/turn.cjs` takes a seventh value, 1 for the slow player, and `OUT` for the folder of its pictures.

Fourth step (25 Dec, v12), the rifle and the body:
- `moves/thru.py film_moves.bin Clip "Clip>Clip:seconds"` prints how many cm of the rifle's middle line lie inside him, picture by picture (hands and forearms left out). `IdleB` and `IdleC` show high numbers because he rests the rifle against himself; look at pictures of those.
- `moves/gun.py DownBackB 240` tries ways of letting go of the rifle for one fall (`kick`, `toss`, `rl`, `rr` in `falls.py`) and prints the best: clear of him, flat at the end, his legs not knocked up.
- After a change to a fall, the table `FALLS` in `fight.ts` (where he and his rifle come to lie) and the one in `lab/footwalk/down.cjs` must follow.
- `hatOf()` in `fight.ts`: a hat slides off the rifle if it comes down on it.

Fifth step (25 Dec, v14), falls that begin where he is:
- `DownRunL`, `DownRunR` (out of a run, the left or right boot in front), `DownKnee` (from his knee) and `LowHit` (hit on his knee, he stays on it). `moves/from.py R1|R2|K seconds` searches such falls and writes `out/from_*.json`; `lie()` in `fight.ts` picks by what he was doing.
- `lie()` also keeps the dropped rifle clear of men who stand or run near and of those who lie there. `lab/footfight/others.cjs [seed]` measures it.
