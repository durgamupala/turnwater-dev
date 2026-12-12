# UV part map for a rigged MakeHuman body (B), the same uvparts.npz fit_scan.py writes for D, so skin_fill.py and
# b_albedo.py can paint B (skin tone, underclothes) on the MakeHuman UVs.
#   blender -b -P b_parts.py -- BODY_bl.glb OUT.npz
import bpy, sys
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
body = max([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
names = [g.name for g in body.vertex_groups]; W = np.zeros((len(body.data.vertices), len(names)))
for v in body.data.vertices:
  for g in v.groups: W[v.index, g.group] = g.weight
dom = np.array(names)[W.argmax(1)]
eye = {i for i, s in enumerate(body.material_slots) if s.material and s.material.name.lower().startswith('eye')}
uv = body.data.uv_layers.active.data; tri = []; lab = []
for poly in body.data.polygons:
  if poly.material_index in eye: continue
  li = list(poly.loop_indices)
  for k in range(1, len(li) - 1):
    tri.append([uv[li[0]].uv[:], uv[li[k]].uv[:], uv[li[k + 1]].uv[:]])
    lab.append([dom[body.data.loops[j].vertex_index] for j in (li[0], li[k], li[k + 1])])
np.savez_compressed(A[1], tri=np.array(tri, dtype=np.float32), lab=np.array(lab))
print('B_PARTS', A[1], len(tri))
