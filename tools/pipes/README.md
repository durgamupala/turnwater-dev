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

## Photo bar (owner rule, 10 Dec 2026)

The bar is real photographs, not our own renders. `qa/photo_ref.py` fetches ~30 real photos of the same subject
(Wikimedia Commons; used only to measure, never shipped) and passes an output only when it sits inside the cloud of
real photos: CLIP typicality rank >= 0.15 against the photos' own spread, and brightness, contrast, saturation and
colourfulness within 2 standard deviations of them. A real Earth render is scored alongside Veyra as a control.
The game only uses output that passed every gate of its pipeline.

## Gates per pipeline

| Pipeline | Gates |
|---|---|
| Props | concept CLIP gate; fidelity to concept >= 0.80; rests on its own base (footprint ratio >= 0.15); albedo vs photo 0.75-1.3; check render clipped < 1%, luma 0.12-0.62; triangle/texture budget; photo bar |
| Ground cover + terrain layers | footprint cover 0.38-0.88; trampled camp centre; no asset > 55% of cover; triangles drawn at the camp <= 600k; nothing inside props; camera-visible cover >= 0.15 (render pass); tiling peak <= 0.20 (top-down render autocorrelation) |
| Sky | era night gate (horizon glow <= 3x zenith, no sodium cast); sun bearings across the day spread >= 150 degrees |
| Planet | tile seam ratio <= 1.12; land brightness/saturation/fine contrast within 15% of Earth; CLIP realism vs Earth render; photo bar for full disk and crescent |

## Pipeline list by era (what each era needs, in build order)

Order follows the owner's sequence: planet, then the world (ground, plants, shelters, props), then people, then
missions. Every row ends in the same gates + photo bar.

| Era | New pipelines | How |
|---|---|---|
| Planet (all eras) | planet surface, clouds, night lights grown by era, atmosphere | `planet/` (NASA BMNG patches by climate on Veyra's own heightmap); lights map driven by the World Clock settlement state |
| I First Spark | terrain (hills, rivers, cliffs, shores), trees and plants, rocks, ground cover, shelters (hide tents, longhouses), tools, fire/smoke/water effects, people in hides, animals | terrain: real DEM patches (Copernicus GLO-30, free) matched to Veyra's heightmap like the planet; trees: CC0 scans + image-to-3D for era species; people: CC0 rig + scanned fabric/leather/skin detail; animals: image-to-3D + CC0 rig retarget |
| II Long Road | carts, rafts, pottery, woven goods, timber halls, roads | props pipeline + invention pipeline (below) |
| III Bronze Tide | boats and first ships, bronze/copper tools, kilns, stone buildings | props + invention pipeline; metal materials from the metallurgy engine |
| IV Gearwork | mills, gears, rail, balloons, workshops | invention pipeline with part assembly (gears, frames) |
| V Bright Wire | electricity, early cars and planes, household items, lamps, appliances | invention pipeline; household kit (usable items: kettle, stove, TV) |
| VI Jetfall | jets, helicopters, cruise ships, trucks, cranes, modern homes, electronics | invention pipeline at vehicle scale; interiors pipeline (enterable rooms) |
| VII Signal / VIII Highward | suborbital craft, sky-city parts | invention pipeline + modular architecture kit |

### Invention pipeline (people's own inventions from the 68 engines)

The engines (private agole branch veyra-engines-1128) decide what is invented. Each invention leaves the World Clock
as a spec (function, parts, dimensions, materials and their measured properties from the physics, chemistry and
metallurgy engines). The pipeline turns that spec into a game asset with no hand work:
1. spec -> concept photo prompt (era material palette, wear, scale reference) -> CLIP concept gate
2. image-to-3D per part (Pixal3D/TRELLIS.2), assembled at the spec's dimensions
3. materials assigned per part from the engine's material (metal/wood/ceramic/fabric scans with matching roughness,
   metalness, colour); physical properties written into glb extras (mass, centre of mass, colliders, max speed or
   load from the physics engine) so the game simulates it the way the engine says it works
4. LODs, compression, every gate above, photo bar against photos of the closest real-world thing
Only engine outputs leave agole; the engines stay private.
