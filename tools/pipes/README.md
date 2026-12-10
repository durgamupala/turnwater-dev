# Tidewright asset pipelines

One pipeline per kind of asset, free tools only, every licence allowing commercial use. Each ends in web-ready
files (glb with LODs, webp textures, small HDR probes) and an automatic quality check.

| Asset type | Pipeline | Tools and licences | Output |
|---|---|---|---|
| Props, tools, buildings | `props/run.sh` on a GPU pod | Z-Image-Turbo concept photos (Apache-2.0) → CLIP concept gate → Pixal3D (MIT, default) or TRELLIS.2 (MIT) via ComfyUI's native nodes (GPL-3 tool, no non-commercial deps; BiRefNet MIT, MoGe-2 MIT) → Blender 4.5 LODs + renders (GPL tool, output is ours) → gltf-transform webp + meshopt (MIT) | `<id>.glb` with nodes `<id>_LOD0/1/2`, metres, base at y=0 |
| Ground, rock, wood, thatch, leather | `materials/fetch.py` (anywhere) | Poly Haven photo scans (CC0) | `public/tex/pbr/<id>_d/_n/_arm.webp` (albedo, OpenGL normal, AO/rough/metal) |
| Sky and light | `sky/sky.py` (anywhere) | Poly Haven captured HDR skies (CC0) | `public/sky/sky_<time>.webp` backdrop, `env_<time>.hdr` light probe, `sky.json` measured sun direction/colour, ambient, fog |
| People clothing detail | `people/detail.py` then `tools/art/people_q.py` | Quaternius outfits (CC0) + Poly Haven fabric/leather scans (CC0) | outfit textures with real weave/grain in albedo + normal |
| Quality check (all) | `qa/score.py` | CLIP ViT-L/14 (MIT) | `qa_<id>.jpg` side-by-side sheet: reference, front, side, back, far LOD + fidelity, realism, budget, verdict |

Avoided on purpose: Hunyuan3D (Tencent licence excludes the EU, UK and South Korea), nvdiffrast/nvdiffrec (NVIDIA
non-commercial licence; the ComfyUI port does not use them), RMBG-2.0 (non-commercial), Stability community models.

## Running on RunPod

`python3 pod/launch.py NAME` rents one GPU. The pod runs `pod/boot.sh` from this branch, which follows
`pod/queue.txt` (lines `name: command`, polled every minute, each run once; a line `stop` ends the pod) and pushes
logs and results every 5 minutes to the private agole branch under `pipes/<NAME>/`. Add work by pushing a new
queue line: models stay loaded. Setup (`pod/setup.sh`) takes about 2 minutes on RunPod's network.

Timing on an RTX 6000 Ada: concept photo ~6 s, image-to-3D ~3.3 min per candidate, LODs + renders ~1 min.

## Adding a prop

Add an entry to `props/props.json`: `id`, `name`, `size` (longest side in metres), `tris` (LOD0 budget), `prompt`
(what it is, materials, wear), optional `avoid` (wrong readings to reject at the concept gate). Then queue
`bash /workspace/src/tools/pipes/props/run.sh /workspace/results/<batch> --only <id> --cands 2`.
