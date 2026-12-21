# Hair stage (people factory)

Blender 5.x Python (`pip install bpy`), CPU only. `B=python -m` style: every script runs as
`python SCRIPT.py -- ARGS` with the bpy module (or `blender -b -P SCRIPT.py -- ARGS`).
Inputs and outputs that carry real scan textures (HSRD-100) are PRIVATE: keep them in project files, never in this repo.

## Curly / long hair (Ama route)
1. Shell + ringlet roots on the rigged figure (shell weld 0.5 mm, welded normals, lock weights -> Head, throat/jaw stay skin):
   `python coil_fibres.py -- FIG_rig.glb OUT.blend --lm r7_3d.json --band hide --cut-w 0.11 --shell-flat 0.018,0.015,0.013 --thr-w 0.11 --thr-z 0.045 --thr-y 0.08 --shell-smooth 25 --speck-r 0.03 --jaw-z 0.02 --jaw-y 0.015 --collide coat65.npz --shell-floor 0 --band-skin 0.01 --island-all 1 --band-fill 0.008 --head-skin 1`
   (writes OUT_rings.npy; `--lm` = MediaPipe 3D landmarks of the face; `--collide` = posecoat.py npz of the dressed arms-down pose)
2. Phone cards from the ringlets (LOD0 / LOD1):
   `python coil_cards.py -- OUT_rings.npy DIR --sub 1 --coil-frac 0.27 --spread-frac 0.12 --per 450 --rim 2.5 --tone 0.8 --wmul 1.6 --vary 0.35 --no-forward 0.012 --collide coat65.npz --keep 1800 --side-floor 1.36,0.07 --seg 4 --rig FIG_rig.glb --glb ama_coils_lod0.glb --face-out 1 --under-lift 0.5`
   LOD1: same with `--keep 500 --wmul 2.4 --cross 0 --glb ama_coils_lod1.glb`; `--atlas-from ATLAS.png` skips the Cycles atlas bake.
3. Headwrap + shell clean-up (modelled cloth wrap over the scan band, shell under it pulled in, floor/jaw/islands cut):
   `JAWBOX=1 CROWN=1 CK=0.42 CB=0.15 FULL=1 THICK=0.002 HEM=0.0025 HEMOUT=-0.2 FOLD=0.0018 DROP=0.013 ZMIN=1.52 ZFLOOR=1.45 ISL=150 TAIL=0 KNOT=0 python ama_wrap.py -- FIG_shell.glb OUT_fig.glb`
4. Cut cards under the wrap + orphan pieces: `M=0.01 python wrap_cardcut.py -- cards.glb OUT_fig_wrapline.npz OUT_cards.glb`

## Short / grey hair kept as the scan's own (elder route)
1. Weld 0.5 mm, fill holes, hair-only smoothing (kills geometry self-shadow flecks):
   `TH=0.5 NSM=12 python elder_scanhair.py -- FIG.glb OUT.glb 150 1.36` then `python elder_nape_tone.py -- OUT.glb OUT2.glb`
2. Nape: smooth cut + skin cap: `python elder_nape_strip.py -- IN.glb A.glb && CUT=0.15 python elder_nape_cap.py -- A.glb B.glb`
3. One short-crop hair material on the low back of the head + cap + nape patch:
   `NAPESKIN=1 SPAN=70 FALL=0.015 TONE=1.0 CUTB=0.15 GRADK=0.85 GRAD=0.04 python elder_nape_hair.py -- DRESSED.glb OUT.glb`

## Tribe batch (cards on image-to-3D bodies)
`bash tribe_hair.sh FIG.glb ID OUTDIR` (presets in hair_styles.json).

## Checks
- Phone preview: `preview/` page + shot.mjs (swiftshader), serve with `python3 -m http.server 8765`.
- Hair casts NO shadows in game and renders (card shadows read as black flakes).

## Ama r30: bare curly hair, no headwrap (21 Dec, 6 m review: wrap read as a beret)
    DENS=4 python ama_crownrings.py -- FIG_shell.glb RINGS.npy r30_rings.npy   # coils grown on the old band area + short fringe over the hairline
    JAWBOX=1 ZFLOOR=1.45 ISL=150 python ama_nowrap.py -- FIG_shell.glb ama_r30_fig_shell.glb
    coil_cards.py (v14 recipe) ... --side-squeeze 0.12,0.5 --tail-jitter 0.3 --keep 1850   # LOD0 20.8k tris; LOD1 --keep 560 --wmul 2.4 --cross 0
