# Objects + buildings factory: defect checklist (owner 21 Dec: zero defects, owner never finds one)

Every item is checked on the audit sheet (8 sides at 12 deg, 2 high views at 55 deg, 4 close-ups at 3-3.5x: base front,
base back, top, mid) in the GAME renderer (`tools/factory/hall_audit.mjs`), plus `qa/glb_audit.py` on the shipped glb,
plus in-scene phone (390x844) and laptop (1920x1080, ?tier=ultra) captures where the game places it.
A FRESH reviewer (a new subagent that did not build or fix the item) goes through every line below for every image.
One BLOCK = the item does not ship as is. MINOR = fix before the next freeze. Zero BLOCK and zero MINOR = PASS.

| code | defect | how it shows |
|------|--------|--------------|
| D1 | not resting | gap/shadow gap under the base, sunk past the base edge, rests on one point, tilted where it should stand |
| D2 | interpenetration | a part passes through another part, contents through a container, item through ground or a neighbour |
| D3 | holes / inside-out | see-through gaps in a closed surface, missing faces, back faces showing, black or invisible patches |
| D4 | texture fault | stretched or smeared UVs, visible seams, a repeated tile pattern, mosaic/checker, blur at close-up |
| D5 | colour / finish | blown white or grey patches, black bake patches, wet/plastic sheen on a dry material, chalky flat colour, material reads as the wrong material (stone reads plaster/plastic) |
| D6 | shape | toy-like, boxy, lumpy melt (image-to-3D), wrong proportion or scale next to a 1.7 m person, thin parts broken or missing (spokes, rope, poles, wires) |
| D7 | stray geometry | detached bits, helper meshes, debris, duplicate overlapping copies, parts hanging in the air with no support |
| D8 | function | an obvious working part missing or unconnected (handle, hinge, wheel axle, lashing/binding at pole joints, door), or it could not work physically |
| D9 | era / brand | anachronism in era I (metal, plastic, machined edges, sawn planks, printed fabric); any logo, text or real brand anywhere |
| D10 | render artefacts | z-fighting stripes/flicker, shadow acne, black squares at joints, LOD pops, light leaks at wall junctions |
| D11 | buildings | wall gaps, floating roofs, door/window out of its opening, opaque or mirror glass, identical repeated facades, interior visible through walls, floors you would fall through |
| D12 | in scene | wrong scale beside people/animals/other props, pasted look (no contact shadow, sharper than its ground), clipping into terrain or other items, intersecting at camera paths |

Rules
- Judge only what the images show; name the image file and where in it (e.g. `c_base_f, lower left`).
- When unsure, call it MINOR with the reason; never call a doubt a PASS.
- Every fixed defect becomes a gate: a check in `qa/` (or a rule in glb_audit) that would have caught it, added to LESSONS.md.
