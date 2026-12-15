# offline: apply works/wear_math to a dumped bake onto a no-wear raw glb's atlas, write a new glb
#   blender -b -P works/wear_tune.py -- BEFORE_RAW.glb DUMP.npz OUT.glb [strength]
import bpy, sys, os, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; G, D, OUT = a[:3]; S = float(a[3]) if len(a) > 3 else 1.0
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import importlib, wear_math as WM; importlib.reload(WM)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
z = np.load(D); ctx = json.load(open(D[:-4] + '.json')); ctx['strength'] = S; RES = int(z['res']); ix = z['ix']
m = next(o for o in bpy.data.objects if o.type == 'MESH').data.materials[0]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
def src(sock):
  l = sock.links[0].from_node
  while l.type != 'TEX_IMAGE': l = l.inputs[0].links[0].from_node
  return l.image
alb = src(b.inputs['Base Color']); rim = src(b.inputs['Roughness'])
pa = np.empty(len(alb.pixels), np.float32); alb.pixels.foreach_get(pa); pa = pa.reshape(-1, 4)
pr = np.empty(len(rim.pixels), np.float32); rim.pixels.foreach_get(pr); pr = pr.reshape(-1, 4)
packed = rim != alb and any(l.from_node.type == 'SEPRGB' or 'Separate' in l.from_node.bl_idname for l in b.inputs['Roughness'].links)
ch = 1 if packed else 0
assert alb.size[0] == RES, (alb.size[0], RES)
C, Rg, Mm, Ma, GL, st = WM.apply(z['P'], z['NN'], z['PT'], z['CLS'], z['AO'], WM.to_lin(z['C']), z['R'].copy(), ctx)
pa[ix, :3] = WM.to_srgb(C); alb.pixels.foreach_set(pa.ravel()); alb.update()
fl = 0.65 * (1 - GL) + np.minimum(0.65, 0.32) * GL
pr[ix, ch] = np.maximum(Rg, fl)
if not packed: pr[ix, 1] = pr[ix, 2] = pr[ix, 0]
else: pr[ix, 2] = np.clip(pr[ix, 2] * Mm + Ma, 0, 1)
rim.pixels.foreach_set(pr.ravel()); rim.update()
for im in (alb, rim): im.pack()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
print('TUNE', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items()})
