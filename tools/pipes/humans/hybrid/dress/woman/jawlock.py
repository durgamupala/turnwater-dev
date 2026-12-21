# lips/jaw ride the Head bone fully: verts above JL_LO_CM below the crown blend to Head=1 (talk idle split the mouth corner)
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data; M = so.matrix_world
G = {g.index: g for g in so.vertex_groups}; hg = so.vertex_groups['Head']; ng = so.vertex_groups.get('neck_01')
V = np.array([M @ v.co for v in me.vertices]); hw = np.array([sum(g.weight for g in v.groups if G[g.group].name in ('Head', 'neck_01')) for v in me.vertices])
top = V[hw > 0.5, 2].max(); lo, hi = top - float(E('JL_LO_CM', '25')) / 100, top - float(E('JL_HI_CM', '21')) / 100
n = 0; rep = []
for v in me.vertices:
  if hw[v.index] < 0.3: continue
  z = V[v.index, 2]; s = np.clip((z - lo) / (hi - lo), 0, 1); s = s * s * (3 - 2 * s)
  if s <= 0: continue
  ws = {G[g.group].name: g.weight for g in v.groups}; tot = sum(ws.values()) or 1
  h0 = ws.get('Head', 0) / tot
  if h0 >= 0.999: continue
  for g in list(v.groups):
    nm = G[g.group].name; w = g.weight / tot
    G[g.group].add([v.index], (1 - s) * w + (s if nm == 'Head' else 0), 'REPLACE')
  if 'Head' not in ws: hg.add([v.index], s, 'REPLACE')
  n += 1; rep.append(h0)
print('JAWLOCK verts', n, 'head weight before p5/p50', np.percentile(rep, [5, 50]).round(2) if rep else None, 'z band', round(lo, 3), round(hi, 3))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True); print('JAWLOCK_DONE')
