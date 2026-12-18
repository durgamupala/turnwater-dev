# Kin: the people + animal engine (part by part, open source, joined)

Owner ask (18 Dec): check everything online for people and animals, take the best
open-source source for EACH part, mix them with our own work, and make one engine
that beats any single tool.

The key find: **one shared skeleton (NVIDIA SOMA-X, Apache-2.0)**. MHR bodies,
Anny bodies, real scans and NVIDIA's motion models all speak it, so every part
below can be swapped without redoing the rest.

## Parts, sources, licences

| Part | Best source (licence) | Why it wins | Our glue | State |
|---|---|---|---|---|
| Skeleton + skinning | SOMA-X (Apache-2.0), 77 joints + 25-joint hands | Common rig for MHR, Anny, motion models | all scripts | **works on CPU** |
| Adult body shape | Meta MHR (Apache-2.0): 45 shape, 68 part scales, pose correctives, 7 LODs, 72 FACS face expressions | Best open body; correctives fix elbows/knees/shoulders | `fit_scan_soma.py` | **works** |
| All ages (baby to elder) | NAVER Anny (Apache-2.0, MakeHuman-based), ARKit-named face actions | Only free model with children | `lineup.py` | **works** (child/teen/elder on SOMA) |
| Real look (skin, clothes, hair mass) | HSRD-100 scans (CC-BY-4.0) | Real photos of real people | `wrap.py` binds the scan onto the SOMA body | **works**: scan walks |
| Image to body | Meta SAM 3D Body (SAM Licence: commercial use allowed) -> MHR params | New body shapes/poses from our own concept images | planned | not run |
| Face shape detail | Google GNM v3 head (Apache-2.0) | Real eyes/face topology | humans/hybrid/gnm_head.py | exists (gg932d) |
| Face animation, lip sync, emotion | NVIDIA Audio2Face-3D (SDK MIT, models NVIDIA Open Model Licence: commercial OK) | Speech -> face | drives MHR FACS / Anny ARKit shapes | planned (GPU) |
| Eyes | own eyes.py + refractive eye shader (zulubo/EyeShader MIT as reference) | Wet, refracting iris | humans/param/eyes.py | exists |
| Skin shading in game | screen-space subsurface scattering (three.js SubsurfaceScatteringShader MIT, Jimenez separable SSS) | Skin not waxy | runtime | planned |
| Hair + fur | own fibres core + frostbitten-hair-webgpu (MIT) | Real strands, cards baked from strands | tools/pipes/fibres | in progress (people + animals threads) |
| Motion library (offline) | NVIDIA Kimodo-SOMA (code Apache-2.0, weights NVIDIA Open Model: commercial OK), 700 h mocap, text + keyframes + paths | Any clip from a sentence, on our skeleton | `kimodo_gen.sh` (pod) | written, not run (needs GPU) |
| Motion live in game | NVIDIA ARDY-SOMA (real-time text + paths) and MotionBricks-SOMA (in-betweens, sit/vault on objects) - same licences | Characters react live, not canned clips | runtime (ONNX) | planned |
| Extra mocap | CMU (free incl. commercial), 100STYLE (CC-BY-4.0, 100 walking styles) | Styles, cheap | humans/motion/retarget.py | CMU exists |
| Contact, self-hit, 60 fps gates | ours | Catches hands-in-thighs, floating feet | humans/qa | exists |
| Animals: body | **no open commercial animal body model exists** (SMAL and everything on it is non-commercial) | - | image-to-3D + nature/quad_rig.py | exists (flb540) |
| Animals: motion | ours: Froude-scaled gaits + IK feet; check vs Vienna Horse mocap (CC-BY-SA-4.0); physics check with MuJoCo (Apache-2.0) planned | Real speeds by size | nature/quad_rig.py | exists |
| Behaviour (people + animals) | ours: life engine + World Clock | Nobody else has this | agole tools/turnwater/life | exists |

Ruled out (non-commercial or unclear): SMPL/SMPL-X/SMAL and models built on them,
AMASS, BONES-SEED raw data (own licence; we use only the NVIDIA models trained on it),
AI4Animation dog mocap (CC-BY-NC), Kirin animal motion (no licence stated),
Bandai Namco motion (NC), DiffLocks/NeuralHaircut (hair, NC).

## What is proven (18 Dec, CPU only)

1. One SOMA skeleton drives MHR adults and Anny child (0.96 m), teen and elder
   bodies with the same pose (`lineup.py`).
2. A real HSRD scan (Ama, HSR0102-Body-042) is fitted: SOMA pose + MHR shape by
   chamfer, then hand targets read off the scan fix arms that chamfer puts behind
   the back (`fit_scan_soma.py`, `refine_hands.py`, ~10 min CPU).
3. `wrap.py` binds every scan vertex to its nearest normal-agreeing body vertices
   in their local frames; the scan then walks with the body, picking up MHR's
   pose corrections for free (`walk_demo.py`).

Renders here are a quick CPU point-splat check, not Cycles: speckles are the
renderer, not the mesh.

## Open
- Fit gives a male-leaning MHR shape under her clothes: try Anny female 22 y as
  the carrier, or weight the scan-inside term.
- Swap the hand-made walk for Kimodo clips (pod), then ARDY live.
- Same old scan issues: logo on sneakers, tee print, face must be made original.
- Face: drive MHR FACS / Anny ARKit shapes; Audio2Face on a pod.
- Animals: no shared skeleton exists; keep quad_rig, add MuJoCo gait check.

## Run
```
bash setup.sh                       # /tmp/kin venv
/tmp/kin/bin/python lineup.py out.png
bash chain.sh LOD2.obj LOD1.obj LOD1_diffuse.png OUTDIR
```
