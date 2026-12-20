# Scan faces whose UVs span across atlas islands sample a streak of whatever lies between (dark diamonds on fingertips,
# blue/purple slivers). Find faces whose UV area per surface area is far above the median and give their loops the UV
# centre of a normal neighbour (a flat patch of the adjacent skin).
#   blender -b -P uv_shards.py -- IN.glb OUT.glb   env UVS_K 6 (x median texel density), UVS_EDGE .02 (max UV edge)
import bpy, bmesh, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
hair = {i for i, m in enumerate(so.data.materials) if m and 'hair' in m.name}
bm = bmesh.new(); bm.from_mesh(so.data); uv = bm.loops.layers.uv.active
def uva(f):
  p = [l[uv].uv for l in f.loops]; a = 0
  for i in range(1, len(p) - 1): a += abs((p[i] - p[0]).cross(p[i + 1] - p[0])) / 2
  return a
def uve(f): return max((f.loops[i][uv].uv - f.loops[i - 1][uv].uv).length for i in range(len(f.loops)))
fs = [f for f in bm.faces if f.material_index not in hair]
dens = np.array([uva(f) / max(f.calc_area(), 1e-12) for f in fs]); md = np.median(dens)
K = float(E('UVS_K', '6')); EM = float(E('UVS_EDGE', '.02'))
bad = {f for f, d in zip(fs, dens) if d > K * md or uve(f) > EM}
if E('UVS_TEX'):  # faces in the hands/fingers whose texels are atlas filler (blue/purple/near black) instead of skin
  from PIL import Image
  from mathutils.kdtree import KDTree
  Image.MAX_IMAGE_PIXELS = None; T = np.asarray(Image.open(E('UVS_TEX')).convert('RGB')).astype(int); TH, TW = T.shape[:2]
  dl = bm.verts.layers.deform.active
  gi = {g.index for g in so.vertex_groups if g.name.startswith(('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
  def skinlike(f):
    c = f.loops[0][uv].uv * 0
    for l in f.loops: c = c + l[uv].uv
    c = c / len(f.loops); ok = 0; pts = [c] + [(c + l[uv].uv) / 2 for l in f.loops]
    for q in pts:
      r, g_, b = T[min(TH - 1, max(0, int((1 - q[1]) * TH))), min(TW - 1, max(0, int(q[0] * TW)))]
      ok += (r > b + 8) and (r + g_ + b > DK)
    return ok * 2 > len(pts)
  DK = 90
  zone = [f for f in fs if np.mean([sum(x for k, x in v[dl].items() if k in gi) for v in f.verts]) > .3]
  def csum(f):
    c = sum((l[uv].uv for l in f.loops), f.loops[0][uv].uv * 0) / len(f.loops)
    return T[min(TH - 1, max(0, int((1 - c[1]) * TH))), min(TW - 1, max(0, int(c[0] * TW)))].sum()
  DK = max(90, float(E('UVS_DARK', '.5')) * np.median([csum(f) for f in zone]))
  ti = {g.index for g in so.vertex_groups if g.name.startswith(('thumb_03', 'index_03', 'middle_03', 'ring_03', 'pinky_03'))}
  DK_ALL = DK; badc = set()
  for f in zone:  # the darkness test only on fingertips (knuckle creases are dark for real); filler colours anywhere
    DK = DK_ALL if np.mean([sum(x for k, x in v[dl].items() if k in ti) for v in f.verts]) > .4 else 90
    if not skinlike(f): badc.add(f)
  # wrist (UVS_WRIST_DARK e.g. .8, default OFF: borrowed patches read as a faceted decal; a garment band covers it instead)
  # wrist = zone faces near the zone's open edge (the scan is cut at the wrist; fingers have no open edge)
  zs = set(zone); ev = [v for f in zone for e in f.edges if e.is_boundary or any(g not in zs and g.material_index not in hair for g in e.link_faces) for v in e.verts]
  kb = KDTree(len(ev))
  for i, v in enumerate(ev): kb.insert(v.co, i)
  kb.balance()
  WD = float(E('UVS_WRIST_DARK', '0')) * np.median([csum(f) for f in zone]); WR = float(E('UVS_WRIST_CM', '3.5')) / 100; nw = 0
  for f in zone:
    if ev and kb.find(f.calc_center_median())[2] < WR and csum(f) < WD: badc.add(f); nw += 1
  print('UV_SHARDS wrist_dark', nw)
  goodz = [f for f in zone if f not in badc and f not in bad]
  kd = KDTree(len(goodz))
  for i, f in enumerate(goodz): kd.insert(f.calc_center_median(), i)
  kd.balance(); nc = 0
  for f in badc:
    g = goodz[kd.find(f.calc_center_median())[1]]; c = sum((l[uv].uv for l in g.loops), g.loops[0][uv].uv * 0) / len(g.loops)
    # borrow the neighbour's texel patch (its loop UVs, shrunk 30% to its centre), not one flat texel: no flat patches
    gl = [l[uv].uv for l in g.loops]
    for k, l in enumerate(f.loops): l[uv].uv = c + (gl[k % len(gl)] - c) * .7
    nc += 1
  print('UV_SHARDS colour_fixed', nc, 'of zone', len(zone))
fixed = 0
for f in bad:
  nb = [g for e in f.edges for g in e.link_faces if g is not f and g not in bad]
  if not nb: continue
  g = nb[0]; c = sum((l[uv].uv for l in g.loops), g.loops[0][uv].uv * 0) / len(g.loops)
  for l in f.loops: l[uv].uv = c
  fixed += 1
bm.to_mesh(so.data); bm.free()
print('UV_SHARDS median_density', md, 'bad', len(bad), 'fixed', fixed)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True)
