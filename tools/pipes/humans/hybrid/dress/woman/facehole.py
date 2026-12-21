# close small geometry holes in the scan face front (below eyes): weld 0.3 mm, then triangle-fill the boundary edges
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data; M = so.matrix_world
gi = {g.index for g in so.vertex_groups if g.name == 'Head'}
hw = np.array([sum(g.weight for g in v.groups if g.group in gi) for v in me.vertices]); V = np.array([M @ v.co for v in me.vertices])
hv = V[hw > 0.8]; top = hv[:, 2].max(); cy = np.median(hv[:, 1]); cx = np.median(hv[:, 0])
zlo, zhi = top - float(E('FH_ZLO_CM', '25')) / 100, top - float(E('FH_ZHI_CM', '11')) / 100
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
def inreg(v): p = M @ v.co; return hw[v.index] > float(E('FH_HW', '0.6')) and zlo < p.z < zhi and p.y < cy + float(E('FH_DY', '-0.03')) and abs(p.x - cx) < float(E('FH_DX', '0.07'))
reg = [v for v in bm.verts if inreg(v)]
n0 = len(bm.verts); bmesh.ops.remove_doubles(bm, verts=reg, dist=float(E('FH_WELD', '0.0003'))); print('FACEHOLE welded', n0 - len(bm.verts))
be = [e for e in bm.edges if e.is_boundary and all(inreg(v) for v in e.verts)]
# group into loops, fill only small ones (a big boundary = the scan's real edge)
seen = set(); nf = 0; LS = []
for e in be:
  if e in seen: continue
  st = [e]; comp = []
  while st:
    x = st.pop()
    if x in seen: continue
    seen.add(x); comp.append(x)
    for v in x.verts:
      for y in v.link_edges:
        if y.is_boundary and y not in seen and y in be: st.append(y)
  LS.append(len(comp))
  if len(comp) <= int(E('FH_MAXE', '40')):
    r = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=comp); nf += len([g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)])
print('FACEHOLE loops', sorted(LS)[-8:]); print('FACEHOLE boundary edges', len(be), 'new faces', nf)
bm.to_mesh(me); me.update()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True); print('FACEHOLE_DONE')
