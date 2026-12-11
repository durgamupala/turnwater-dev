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

Options: `--nohair`, `--noclothes`, `--blend` (saves the scene), `--shots none`.

## Files

- `characters.json`: the cast (body sliders, skin, eyes, hair, beard, outfit, hide colours). Adults only.
- `body.py`: MakeHuman base mesh plus age, gender, muscle, weight, race, height targets.
- `build.py`: body, rig and natural standing pose, eyes, then clothes and hair, Cycles CPU render.
- `clothes.py`: garments as shells grown from body regions (offset, bridging over hollows, front drape, folds, hem wear, thickness).
- `hair.py`: scalp roots, combed-back loose hair, three-strand braid, beard, brows.
- `shading.py`: materials.

## How close to real it gets on CPU

Good: body proportions, natural pose, skin with subsurface light, hair and braid
strands, clothes that hang off the body with folds and worn hems.

Still short of photo-real:
- Skin is procedural, so no scanned pores, freckles or face detail. A licensed
  face scan or texture set would close most of that.
- Clothes are shaped from the body, not simulated, so they do not swing or
  crumple under gravity the way leather does, and there are no seams or stitches yet.
  A cloth simulation pass (Blender cloth works on CPU, slowly) is the next step.
- Faces are MakeHuman sliders, so they read as generic.
- Hair is good at a distance; close up the parting is thin.
