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

## What this method can't do yet
- Short hair, beard and stubble, tight curls, plaits: she has combed hair with a ponytail. Fair hair and lashes are untried.
- Coats, aprons, skirts and shawls that swing. Only close clothes are solved. The player and the General both need a coat.
- Children: all scanned bends and looks are of adults.
- Old skin, very dark and very pale skin with freckles: the skin tone step was tuned to her.
- Glasses, missing or uneven teeth, bitten nails.
- Several such people at once on a phone: one phone version is 17 MB and 57 separate parts.

Each of these should be tried once, by one thread, and then written here for everybody.
