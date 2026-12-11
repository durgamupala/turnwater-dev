# people_cpu: Turnwater chapter-one cast in real clothes, CPU only

Builds Ama, the Walker and the Elder (cast and clothing from `docs/story.md`
and `people/people.json` on the humans branch) and renders preview pictures,
with no GPU and no rented pods. One character takes about 1 to 2 minutes to
build and render a test picture on 4 CPU cores.

## What is used

| Part | Source | Licence |
|---|---|---|
| Body mesh, shape targets, rig, weights, skin masks | MakeHuman data (mpfb2 repo, `src/mpfb/data`) | CC0 |
| Eye positions | MakeHuman high-poly eyes (positions only) | CC0 |
| Eyeballs, iris, cornea | made here, procedural | this repo |
| Clothes (hide top, shirt, fur-trimmed jacket, leggings, wrapped shoes, belts, sash, pouch, bone-bead necklace) | modelled here from the body surface | this repo |
| Hair, braid, beard, brows | grown here as curves | this repo |
| Skin, hide, fibre, bone materials | procedural, made here | this repo |
| Movement for every game action (walk, run, crouch, chop, throw, sit, ...) | the game's own `play/models/people/motion.glb`: Quaternius Universal Animation Library 1 + 2, motion capture | CC0 |
| Extra recorded motion (optional, `bvh.py`) | CMU Graphics Lab Motion Capture Database, BVH conversion by Bruce Hahne | free for research and commercial use |
| Outdoor ground, dry grass, stones, hills, sky | made here, procedural | this repo |

No add-on code from the downloads is run: `body.py` reads the MakeHuman data
files directly. No scanned or third-party clothing or textures are used.

## Run

```
pip install --user bpy scipy          # Blender as a Python module (5.x)
git clone --depth 1 https://github.com/makehumancommunity/mpfb2 dl/mpfb2
# eyes: makehuman repo, data/eyes (high-poly.mhclo, high-poly.obj)
python3 build.py --char ama --mh dl/mpfb2/src/mpfb/data --eyes <makehuman>/data/eyes \
    --out out --samples 64 --res 1000 --shots face,full,back
```

Options: `--nohair`, `--noclothes`, `--blend` (saves the scene), `--shots none`,
`--plain` (flat ground, no grass), `--raw` (no camera finish).

Film actions, one shot per action, each saved as PNG frames and an MP4 (needs ffmpeg):

```
python3 build.py --char walker ... --out out --samples 24 --res 960 --anim walk,run,crouch,pick,chop,throw
```

Action names are the game's own (`idle walk jog run brace crouch cheer yes talk carry work fix sit power
cast arms no lantern hit fall getup push chop pick throw roll jump slide`). `--every 4 --max-frames 40`
render a quick preview.

## Files

- `characters.json`: the cast (body sliders, skin, eyes, hair, beard, outfit, hide colours). Adults only.
- `body.py`: MakeHuman base mesh plus age, gender, muscle, weight, race, height targets.
- `build.py`: body, rig and natural standing pose, eyes, then clothes and hair, Cycles CPU render.
- `clothes.py`: garments as shells grown from body regions (offset, bridging over hollows, front drape, folds, hem wear, thickness).
- `hair.py`: scalp roots, combed-back loose hair, three-strand braid, beard, brows.
- `shading.py`: materials.
- `drape.py`: Blender cloth simulation that settles each garment on the body (pinned at shoulders or waist).
- `scene.py`: outdoor ground, grass, stones, hills, and the camera finish (lens blur, fringing, vignette, grain).
- `glbanim.py`: reads the game's compressed motion file (EXT_meshopt_compression) without extra tools.
- `retarget.py`: moves the MakeHuman rig with recorded motion by matching limb directions, so skeletons with
  different proportions share one motion.
- `animate.py`: binds clothes, hair and eyes to the rig, plays a clip, camera follow, MP4 encode.
- `bvh.py`: reads BVH motion files (CMU) as joint positions.

## Films: CPU previews and the one GPU run

CPU preview of one person doing all 28 actions (about 2 seconds a frame on 4 cores, 80 minutes a person):

```
python3 build.py --char walker --mh ... --eyes ... --out out --samples 8 --res 480 --shots none \
    --anim idle,walk,jog,run,brace,crouch,cheer,yes,talk,carry,work,fix,sit,power,cast,arms,no,lantern,hit,fall,getup,push,chop,pick,throw,roll,jump,slide
sh reel.sh out walker        # joins the actions into walker_reel.mp4
```

The final film is the same scene and the same motion with more pixels, samples, light bounces and
hair and grass strands: `sh gpu_film.sh <mpfb data> <eyes> out_gpu` on one NVIDIA card
(`--gpu` uses OptiX, else CUDA; `--detail 2.5` multiplies hair and grass strands).
What it improves: sharp 1080p frames without noise smear, fuller hair and grass, softer shadows and
light inside skin. What it does not change: faces, cloth shapes and motion, which are fixed by the
pipeline itself, so judge those on the CPU previews before paying for a GPU.

Short clips are looped or held so every shot lasts about 2.5 seconds; walking clips cross a
22 m path through the grass.

Held things (props.py): chop swings a stone axe (the game's `hand_axe.glb` head lashed to a wooden
haft), carry holds the game's `reed_basket.glb` at the belly, throw lets a stone go at the fastest
point of the arm and it flies on its own arc to the ground, lantern hangs a wood and horn lantern
with a small flame from the fist. Each is keyed into the grip frame by frame from the posed finger
bones. The game models are read from `public/models/gen`, or from the folder in `PROPS_DIR`; without
them a plain stand-in is made. `--noprops` films empty hands.

Known limits of the films (Dec 11 previews): the axe chops at air (no tree or log); motion is the
game's own capture library, a little stylised in idle and cheer; faces and hair still read as made
by computer at close range.

## How close to real it gets on CPU

Good: body proportions, natural pose, skin with subsurface light, hair and braid
strands, clothes that hang off the body with folds and worn hems.

Still short of photo-real:
- Skin is procedural, so no scanned pores, freckles or face detail. A licensed
  face scan or texture set would close most of that.
- Clothes are settled once with cloth simulation, then follow the skin when the person moves; they do
  not swing on their own yet, and there are no seams or stitches.
- Faces get their own shape and asymmetry from MakeHuman face targets, but still read as rendered.
- Hair is good at a distance; close up the parting is thin.

## Credits

The game motion clips are Quaternius' Universal Animation Library (CC0). Where CMU clips are used:
"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with
funding from NSF EIA-0196217."
