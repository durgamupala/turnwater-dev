# How to make a person, step by step (29 Dec)

For threads that make the cast of "An Inch" (`turnwater/whole_game/final/cast.md`). It is the way the woman was made (`woman_28dec/her_jeans_v3.glb`, film `woman_28dec/films/woman_face_alive.mp4`). Details and causes: `tools/people/woman/README.md`, `.../bare/README.md` and `.../bends/HOW_TO.md` in turnwater-dev, branch `claude/project-thread-9q39di`.

Raju said on 29 Dec, 06:07 Dubai, that she looks real enough to start the others. Paid steps need Raju's own yes.

## What is measured and what is a guess
| | Value | Basis |
|---|---|---|
| Building the body from finished parts | 45 to 80 s | measured |
| One sculpted part on a rented machine | about 5 min, $0.06 | measured on the hero |
| One invented photo | $0.008 | measured |
| Full HD film of 26 s | about 60 min, no money | measured |
| Money for the woman, all rounds | $0.81 | measured |
| Money for the next person | about $0.50 to $0.70: 18 photos, 6 to 9 parts; $1 with repeats | calculated |
| First five people | about $5 | calculated |
| Working time for the woman | about 20 hours, most of it finding causes | measured |
| Working time for the next person | not known. Make two first and measure | |

## Start: two people, not five
Make **Adam** and **Maia** first, in two threads. Together they meet nearly everything that is new: a man's build, short hair, beard, glasses, apron, a child's body, plaits, a skirt-like garment. Theo is then Adam's brother from the same parts, and Jonas and the player follow with what was learned.

## The kit
`kit.tar.gz` holds the scripts and every file they read (393 MB unpacked). Tested: it rebuilds her body bit for bit. Unpack into a new empty folder, look at it, then copy its `home/` and `tmp/` parts into place.
- Needs Python 3.13 with bpy 5.3.1, numpy, scipy, opencv-python-headless, trimesh; Node with the packages in `node/package.json`; MPFB for new head and body shapes.
- `LONG=1 bash bare.sh` in her folder builds; any folder will do. Tested 29 Dec: a copy in another folder and under another name is byte for byte the same.
- **One settings file per person**: `people/woman.py` holds the numbers that fit only her (height, head, eyes, lids, hair, ears, skin tone, build). Copy it, rename it, build with `PERSON=thatname`. It also names two files each person needs of their own: `BODY` (`sculpt.inc.py`, the form of the body) and `OUTFIT` (`bare.inc.py`, the clothes). Those two still hold many places in metres on her body and must be written anew, not just copied.
- A few places on her throat, lips, teeth and forearms are still written in `barebind.py`. They were not moved: look at those places first on a new person.
- Paths outside the folder: `/home/user/mpfb_home`, `/home/user/dl`, `/tmp/mhr` (the same for everybody). Pictures for looking at go to `/tmp`: two people built at once on one machine overwrite those.

## Rule for every child
Every picture of a child, also a close one and also a test, shows a fully dressed child in everyday clothes, closed up to the neck. Never bare shoulders, underwear, sleepwear or a scan suit. Garments are photographed with nobody in them. The base body is never shown. The old orders `pia_j1.json` and `pia_j2.json` break this rule: never run them.

## Money and photos
The woman's thread alone rents the machine and counts the money. Every other thread writes its photo texts into `people_kit/orders/NAME.md` and checks the photos before anything is sculpted. Sources for the bend shapes: `people_kit/bends_src/`.

## Steps
1. **Write the person down** in ten lines from cast.md: age, height, build, skin, hair, what is uneven in the face. Invented face, never a real person.
2. **Photos** (about 18): head from front, both sides, back; hands both sides; each garment alone. Even, soft light, no lamp shine, hair away from the jaw.
3. **Sculpt** the head and garments, one part per photo. Close the rented machine at once afterwards.
4. **Head**: clean MakeHuman head laid onto the sculpt, ears first (`wrap.py`); photos onto it (`headtex.py`, `headmix.py`). Whole head 22.5 cm for an adult.
5. **Body**: ordinary anatomy for age and build under the clothes, never shown bare. Bend shapes from the scan-learned body (`bends/HOW_TO.md`; Apache licence, name it in the credits).
6. **Clothes**: laid on the person's own body, 2 to 4 mm off, tight outside the elbow, slack in the crook; folds taken from garments that settled by cloth physics. Never a sleeve with a shape of its own: that is the hose arm.
7. **Face**: scanned movements (`facemoves.py`) with cheeks of their own; folds (`creases.py`); living looks (`game/src/foot/face.ts`). Older people get the folds partly at rest: raise the small resting values in `creases()` in flesh.ts.
8. **Movement**: `woman.bin` with `take.ts` and `bend.ts` fits recorded movements to other leg lengths. A man, a child and a limp need recordings of their own; the movement thread has the tools.
9. **Street**: `lab/woman/street.cjs`, then `checks/street_prep.js`, then `checks/clear.js`. Sun from the side of the face.
10. **Phone version**: `LIGHT=1`, see the README. Speed on a real phone has not been measured yet.

## Checks before Raju sees anything
| Check (`lab/woman/checks`) | Passes when |
|---|---|
| `sole.js` | feet not more than 0.4 cm into the ground |
| `turn.js`, `wrist.js`, `shoulder.js`, `flip.js`, `far.js` | no arm at fault, both sides |
| `deep.js` | hands not more than 0.9 cm into the clothed body (hers; aim for 0) |
| `arm.js` | elbow has a corner, outline is no hose |
| `clear.js` | nothing solid nearer than the path needs |
| `shapes.js` | each look, and looks mixed with a blink, from front, three-quarter and side |
| `lip.js` | teeth behind the lips |

Then look at stills, full size: both ears from the side and from behind, eyes at 2 m, hairline, neck, both hands, armpit with arms up, deepest crouch from four sides, first and last picture of every film shot. Numbers never found these; looking did.

## Learned with Maia: a child, plaits, a skirt (29 Dec)
Scripts: `tools/people/maia/` and `game/src/foot/{skirt,maia}.ts` in turnwater-dev, branch `claude/project-thread-7bqdz4`.
- **Child's body**: the free MakeHuman body at age .17, then each part set to a ten-year-old's own size (`people/maia.py`). Never a scaled-down adult: a child's head is nearly as big as a grown-up's, limbs are thinner, waist and hips are nearly one line. The sizes come from general knowledge and are not checked against a table.
- **Bends**: the scan-learned body makes adult sizes only. Make the bend shapes at 1.70 m and scale them back to her. They are a start, not the truth for a child.
- **Skirt** (`skirt.ts`): real cloth, a net of 32 by 11 points that hangs, swings and lies on her legs, a chair and the ground; the drawn skirt with its folds is laid on that net on the graphics chip. A cone round the legs (`hem.ts`) stood out like cardboard when she crouched. Four causes to know: a hoop that is too tight slides up spread thighs, so it must open wider towards the hem; between her legs there is a surface the lap lies on; an arm lies on top of the lap and gives way itself; what is under the skirt is drawn 28 mm further away, or a thigh shows through the folds.
- **Cut away what is tucked in**: the jumper ends just under the waistband, or it comes through the skirt when she bends.
- **Hands on a lap**: an unseen copy of the breeches, 14.5 mm thicker (`_lap` in the name), is what the hands stop at, so there is room for the skirt.
- **Plaits** (`plait.py`): three strands wound round each other out of hair cards, three bones each, swinging with `tail.ts`. Parting and combed cap are painted along the hair.
- **Face marks** (`marks.py`): mediapipe needs its own Python folder and `libegl1 libgles2`. A true side view gives no marks: lay that photo on as a plain side view instead.
- **Checks added**: `skirt.js` (hem, stretch, cloth inside a leg), `through.js` (cloth crossing an arm).
- **A skirt needs its own way to crouch** (`modest()` in `take.ts`, switched on by `body.skirt`): the recorded woman wore trousers and squatted with her knees wide. No setting of the cloth could mend that. Now the knee swings inward between hip and foot, which stay where they are, and the arms open and go past the knees. They open ten pictures before the knees come up, or a sleeve sweeps across the lap (check: `cross.js`).
- **Cloth on a chair**: pushed down by her and up by the seat it creeps out sideways and pulls the lap with it. What lies between her and the seat is held there, and let go little by little as she rises. Back of the skirt stays behind the leg, front before it (`sides`), or it slips through her. A scene that begins with her sitting: dress her standing, then bend the legs, then add the chair, then the arms.
- **Test cloth at several picture rates** (`lap.js`: 24 to 60 a second). It looked right at one rate and slid off at another.
- **Plaits** lie on 1 cm spaced points of the real jumper (`Tail.cloth`); round solids let them sink 1.5 cm into the shoulder. Check: `plait.js`.
- **Parting**: a thin strip of scalp in the tone of her skin. Along the forehead about 1,100 single hairs that grow back and then turn into the combed hair; a cap with an edge looks like a helmet.
- **Head from the sculpt**: ears as one stiff piece at 1.18; the free eyeball was 15 mm too big (radius .0126, set 3.4 mm behind the lids); lay the side photo on with a straight fit of its own; skin nobody photographed goes on in the tone of its neighbours; make lashes yourself, so they follow the lid; move whole teeth, never stretch them. Left and right photo meet at the nape: take the step out.
- **Sculpted boots** need weights of their own (ball, foot, shin), or the heel sinks in; the shaft must be widened round leg and sock.
- **Things named `hair` get the hair shader**: the string round the plait turned white.
- **A crate she lifts** stands and hangs as far from her as knees and cloth need (`take.ts`), and the skirt feels it as a box (`Worn.holds`). Check: `crate.js`. The plaits feel the sleeves too, or they dip into them when she bends deep.
- **Phone version** (`light.mjs`): 60,000 triangles. Things with a drawn pattern (boots, laces) need their picture places weighed eight times as much, or bright splinters appear; a cloth skirt needs at least 8,600, or knees show through. Joints nobody uses (finger ends, the hero's coat and scarf) are taken out: 81 instead of 102.
- **Still open**: skirt and plaits cost 6.4 ms a picture on our processor, not measured on a phone.


## Clothes that stand off the body, hanging hides, and men (learned on Adam, 29 Dec)
Code: turnwater-dev branch `claude/project-thread-h8z953`, `tools/people/adam/` (scripts) and `game/src/inch/people/apron.ts` (live apron). Order of steps:

1. `solve.py` + `knobs.json`: finds the body-shape settings that give wanted tailor's measures in cm (`meas.py`). Leave thigh and hip girth out of it: they turn to dough. `bends/scanform.py` then takes the form of the scan-learned body, which gives a man natural thighs, and evens left and right.
2. `bends/run.sh`: all bends in about 65 s. For men the woman's chest smoothing and armpit pull in `suit.py` are left out. Points on the body's middle line must stay exactly at x = 0, or a slit opens there.
3. `man/cut.py` (15 s): shirt, trousers and apron cut to the body as even nets. All heights come from the joints, none is typed in, so it fits another person after changing the list of offsets.
4. `man/fall.py` (about 13 min on 4 cores, `ONLY=hip_l_fwd_80` tries one bend in 1 min): the clothes settle on the body in every bend, one layer over the other. The settled net IS the garment. No folds are carried over from another garment.
5. `man/bind.py` (25 s): everything put together. Straps, bands, buttons and rolled cuffs are laid on the settled cloth and take its bends.

- **What hangs from two legs and a bent back cannot be made of bend shapes**: they do not add up. The hide below the waist is reckoned live (`apron.ts`, 1.5 to 3 ms a picture on our processor together with posing him; not measured on a phone). A skirt or coat tail can go the same way: the class takes a grid, a sewn-on first row and the trousers' measured outline.
- The outline of hips and thighs must be measured by direction. Round solids made the hide stand out like a bell.
- A packed glb no longer knows metres: keep the made places of the bones in a file beside it.
- What cloth feels of a boot must be a smooth outside. The sculpted boot has an inside, and the trouser leg was caught in it. Cut the hem on a slant, higher over the instep.
- One sculpt is enough for a dressed man: the head. Shirt, trousers and apron need none.
6. `man/calm.py`: each settled net is calmed as he stands bent, not in the T pose, and its light is taken there too.

- **A man's head** (`tools/people/adam/head/`): the wrap needs guide points at the back and crown (rays from the middle) and a filter for strays, or the crown folds. Marks for side, back and top photos are set by hand; mediapipe is no help there. Mask the ear, so the photo's ear lies on the ear alone. Then `headjoin.inc.py` sets the head on the neck.
- **Short hair**: the photographed hair is the hair. Only 13,000 fine single hairs go over it; painted tufts looked coarse and grey.
- **Glasses**: the wire runs in a groove found all round the ear root (`specs.py`), and the skin under rims and bridge is held back in every face shape (`facegl.inc.py`). A man's frown, sneer and brows needed 55 to 85 percent of her strength.
- **Wrist**: a hand bent far back showed a ledge. The cause was the form (a step above the heel of the hand) as much as the bones' share: both are evened, outward and inward only, or the veins zigzag.
- **Never shift the light at rest so that a bend fits the file.** It left pale bands behind the knees and dark smudges at the armpits. Shorten the turned light instead (`part()` in `bind.py`). Look at the back of the knee, which nobody does.
- **Layers**: press the shirt in 9 mm under the hide, or a twist of the waist pushes a sliver through. A bent hip bulges 2 to 3 cm: the hide has to know it.
- **A film without the street**: `film/show.cjs`, 26 s in full light, four windows, some minutes on our processor.
- **The stricter look (29 Dec, second round)**: put each part beside its real photo, then look in the game's street, not only in the studio. The sun shows what the grey room hides.
  - Collar: the neckline falls about 8 cm from nape to breastbone (`NKY` in `bind.py`). A level ring stands off the neck.
  - Folds in cloth: worn folds at elbow, armpit and waist of 3 to 5 mm (`folds.inc.py`), and deeper ones that come with the bend.
  - Hair: measure its brightness against the photo (ours 8, photo 22). Each hair needs its own shade, or it is one black cap.
  - Leather: grain far finer than you think, relief shallow, roughness about .5.
  - Colours: studio colours are too light for the game's sun. `node/tone.mjs` sets them once in the file, so every page has them right.
- **An apron and swinging arms** (`apron.ts`): cut the hide in at the sides below the waist. Forearms, hands, thumbs and fingertips are solid for it. An arm MOVES the hide and gives it no speed (else it flies up), at most 4 mm a step, and the legs always win. Check: `film/arm.js` (hide in arm, mm) and `film/k7.js` (trousers through hide).
- **Under layers** (`under()` in `apron.ts`): wool and linen under the hide are drawn as if 12 to 18 mm further from the eye. It hides bunched cloth in a deep bend. It does not mend a wrong outline.
- **Filming in a street**: `film/street.cjs`, three windows at once at most, and no picture packing beside them (memory). A recorded "talk" may turn him round: look at small stills of the whole plan first.
- **Phone version**: `PHONE=1 bind.py`, then `WHO=adam LIGHT=1 build.mjs`, `tone.mjs`, `phoneapron.mjs`; `far.mjs` makes one coarse shape for shadow and distance. 1,700 thicker hairs over the photographed hair look better than tufts. Boots are thinned in Blender, because their picture is cut in too many islands.
- Still open: a hidden crease at the groin touches the hide by up to 1 cm while he kneels, and a fingertip shows through the hide for a moment as he rises from a chair. Ten-day beard is not made.

## Why a person looks painted, and the mends (learned on Adam, 29 Dec)
Put the figure in the street's sun beside the photos it was made from, both at the size of the film, and measure the skin (film/skinm.py). Mend one cause at a time. Found on Adam, strongest first:
- Skin glow (foot/flesh.ts) too deep: red light in every shadow. Depth 0.4 instead of 1.
- Wet shine also on rough skin and on hair painted into the skin: bright worms. Now only where the skin is smooth.
- Skin too light and too yellow in the sun (L 73 to 76, photo 58 to 67): node/tone.mjs darkens skin, shirt, leather and wood for the street.
- Enlarged photos carry brush strokes: face/skinfine.py removes them and puts pores back, also in relief and shine.
- Removing the studio light also lifts a shaved beard: grey dust over the lip. face/stubble.py gives it its darkness back. Sharpening makes one blot of six hairs: face/stubblefine.py draws single short hairs.
- No single hairs at the temples: the hair map had a gap there (hair_map.npy).
- Glasses: a milky white lens. Now nearly invisible, with a sharp gleam, and no shadow.
- Smile: mouth, cheeks and lids had a wandering of their own each. foot/face.ts now has ONE number for the smile (Maia's thread). Scanned lids barely rise: his are made 1.6 times stronger in headjoin.inc.py.
- Teeth thinned for phones turn into fangs. Leave out the back teeth and give the front ones 2,300 faces (node/light.mjs). Always look at an open mouth on the phone version.
- Fewer draws on phones: node/join.mjs brings small parts onto one sheet and joins them, 31 shapes became 13.

## What this method can't do yet
- A longer beard and tight curls. Fair hair and lashes are untried. (Short hair and stubble: Adam. Plaits: Maia.)
- Coats and shawls that swing. (Apron: Adam. Skirt: Maia.) The player and the General both need a coat.
- Children: all scanned bends and looks are of adults.
- Old skin, very dark and very pale skin with freckles: the skin tone step was tuned to her.
- Missing or uneven teeth, bitten nails. (Glasses: Adam.)
- Several such people at once on a phone: one phone version is 17 MB and 57 separate parts.

Each of these should be tried once, by one thread, and then written here for everybody.

## Learned on Adam's street film (29 Dec, afternoon)
- Film at 30 pictures a second, never 24: the game steps 60 times a second, and 24 makes uneven steps that look like shaking.
- Before showing, measure trembling in numbers (lab/inch_moves/shake.cjs), look at every hand at full size (thumb.js) and at the leather in many walks with sharp turns (adam/film/front.js, both numbers 0). The studio walk straight ahead hid all of these.
- Heavy cloth goes along with the man (apron.ts, WITH = 0.8 of his way and turn); left in the world it flies out in turns. A leg that swings forward always carries the hide before it.
- Speaking: h.talk() opens the lips by loudness (face.ts `words`). Behind the lips there must be something: mouthroom() and lowerteeth() in adam/headjoin.inc.py; look at the mouth at .15, .35, .6 open from the front and from 35 degrees. Fully open (1.0, never reached in speech) the lighter figure shows small light slits at the lower lip.
- Do not let arms wave without words: use `stand` with a real spoken line.

## Why a person looks like a hologram (Raju, 29 Dec: "they look like holograms", "transparent")

Skin and cloth were solid. Three other things made people look projected before the picture:

1. Nobody took the sky from the ground. Under a shoe, beside a wall, between arm and trunk it must be darker, also in the shade where the sun throws no shadow. `game/src/foot/sky.ts` does it for everybody in every built-in material (some twenty balls along the bones). See it with `lab/inch_moves/sky.cjs URL SCENE OUT.jpg who seconds`: above without, below with.
2. Too much even light. White cards beside the baked stones (`lab/inch_moves/cards.cjs`): what looks up should get what the stones get, what looks down about a quarter. With the sun switched off the person must go dark together with the street.
3. One-sided shapes: past an open lip, a collar or a pocket one saw the street. `lab/inch_moves/through.cjs WHO OUT.jpg face|mouth|body` paints such places red; it must say 0 "not drawn". Yellow in body views is the real gap between arm and trunk. Always look at an open mouth from the side (60 and 90 degrees), not only from the front. Behind the eyelids nothing may be drawn, or dark red teeth stand along the lids.

A cloth colour that is too bright and pure beside real stone gives the same feeling.

From close by (coordinator's look, 29 Dec): brows painted nearly black become a black wedge in sun, so keep the darkest hair at L 15 or more and let skin show between hairs, most of all at the lower rim. Hands photographed apart from the face need their own `tone`: compare blue to red in linear light with the neck (his arms had .36, the neck .28). A shaved lip is brown-grey, never lilac. A pencil lies on the ear. Order: bind.py, head7.py, look7.mjs, build.mjs, tone.mjs.
