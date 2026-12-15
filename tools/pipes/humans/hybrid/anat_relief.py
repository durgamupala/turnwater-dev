# Sculpted anatomical relief on a rigged base body (Duet, 15 Dec, CPU). Wavecairn found that real people carry fine
# 3D relief our bodies lack (a real scan smoothed 10x lost 2.5 points on the photo bar), and Ama's bare legs and arms
# in the W render read as a mannequin: no kneecap, no ankle bones, no elbow point, flat collarbones. The scan's own
# relief can't be used on bare skin (SHAPE_SMOOTH less smoothing lumped the collar and calves: scan noise), so this
# sculpts the landmarks a figure artist puts in, from the body's own joints, at the size they have on a slim young
# adult: kneecap with the hollows beside it, patellar tendon and tibial bump, vastus medialis, shin edge, both ankle
# bones and the Achilles hollows, elbow point and crease, ulnar head at the wrist, knuckles, collarbones with the
# hollow above them and the notch between them.
# Each landmark is a smooth anisotropic bump/hollow along the vertex normal, centred on the skin where a ray from the
# joint in the landmark's facing direction meets it, gated to skin that faces that way. The mesh is refined (one
# edge cut, grid fill) only around the landmarks so 7-12 mm features resolve; weights, UVs and shape keys (GNM face
# morphs) are interpolated by the cut and every shape key gets the same relief.
#   blender -b -P anat_relief.py -- BODY_BL.glb OUT.glb [--gain 1.0] [--subdiv 1]
# Run on the figure before dressing (G body -> anat_relief -> scan_wear), behind ANAT_RELIEF=1 in run.sh.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, kdtree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
GAIN = float(opt('--gain', os.environ.get('ANAT_GAIN', '1.0'))); SUB = int(opt('--subdiv', os.environ.get('ANAT_SUBDIV', '1')))
BODY, OUT = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BODY)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices), default=None) or max(ms, key=lambda o: len(o.data.vertices))
arm = body.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
skin_mi = {i for i, m in enumerate(body.data.materials) if m and m.name.lower().startswith('skin')}
B = arm.data.bones; Mw = arm.matrix_world; Bw = body.matrix_world; Bi = Bw.inverted(); SCL = sum(Bw.to_scale()) / 3
J = lambda n: Mw @ B[n].head_local
def nz(v): v = Vector(v); return v.normalized() if v.length > 1e-9 else v
FWD = Vector((0, -1, 0)); UP = Vector((0, 0, 1))   # MakeHuman rest: faces -Y, T pose, palms down
def orth(v, u): v = Vector(v); return nz(v - u * v.dot(u))
F = []   # (name, bone point, facing, axis u, sigma_along, sigma_perp, amp_mm, gate)
for sd, s in (('l', 1), ('r', -1)):
  if 'calf_' + sd in B:
    K, Aj = J('calf_' + sd), J('foot_' + sd); u = nz(Aj - K); fw = orth(FWD, u); lat = orth(Vector((s, 0, 0)), u)
    F += [('patella_' + sd, K - u * 0.012, fw, u, 0.022, 0.020, 2.2, 0.25),
          ('patella_med_hollow_' + sd, K + u * 0.004, nz(fw - lat * 0.9), u, 0.013, 0.011, -1.4, 0.2),
          ('patella_lat_hollow_' + sd, K + u * 0.004, nz(fw + lat * 0.9), u, 0.013, 0.011, -1.2, 0.2),
          ('patellar_tendon_' + sd, K + u * 0.036, fw, u, 0.020, 0.007, 0.7, 0.3),
          ('tibial_tuberosity_' + sd, K + u * 0.066, fw, u, 0.012, 0.012, 1.0, 0.3),
          ('vastus_medialis_' + sd, K - u * 0.07, nz(fw - lat * 0.8), u, 0.030, 0.022, 1.6, 0.2),
          ('popliteal_' + sd, K, -fw, u, 0.020, 0.025, -0.9, 0.3),
          ('shin_edge_' + sd, K + u * 0.20, nz(fw - lat * 0.35), u, 0.090, 0.008, 0.6, 0.3),
          ('malleolus_med_' + sd, Aj - u * 0.004, -lat, u, 0.011, 0.011, 2.4, 0.2),
          ('malleolus_lat_' + sd, Aj + u * 0.008, lat, u, 0.011, 0.011, 2.2, 0.2),
          ('achilles_med_hollow_' + sd, Aj - u * 0.045, nz(-fw - lat * 0.9), u, 0.030, 0.009, -1.5, 0.2),
          ('achilles_lat_hollow_' + sd, Aj - u * 0.045, nz(-fw + lat * 0.9), u, 0.030, 0.009, -1.5, 0.2),
          ('achilles_' + sd, Aj - u * 0.05, -fw, u, 0.035, 0.007, 0.6, 0.3)]
  if 'lowerarm_' + sd in B:
    E, Hn = J('lowerarm_' + sd), J('hand_' + sd); u = nz(Hn - E); back = orth(Vector((0, 1, 0)), u); up = orth(UP, u)
    F += [('olecranon_' + sd, E - u * 0.005, back, u, 0.012, 0.012, 2.2, 0.25),
          ('elbow_crease_' + sd, E, -back, u, 0.012, 0.020, -1.0, 0.3),
          ('ulnar_head_' + sd, Hn - u * 0.022, nz(up * 0.6 + back), u, 0.009, 0.009, 1.8, 0.2)]
    for f in ('index', 'middle', 'ring', 'pinky'):
      bn = '%s_01_%s' % (f, sd)
      if bn in B: F.append(('knuckle_%s_%s' % (f, sd), J(bn), up, u, 0.006, 0.006, 1.0, 0.3))
  if 'clavicle_' + sd in B:
    C0, C1 = J('clavicle_' + sd), J('upperarm_' + sd); u = nz(C1 - C0); fu = nz(orth(FWD, u) + orth(UP, u) * 0.6); mid = (C0 + C1) / 2
    F += [('clavicle_' + sd, mid, fu, u, 0.040, 0.007, 1.6, 0.2),
          ('clavicle_head_' + sd, C0 + u * 0.022, fu, u, 0.012, 0.008, 1.2, 0.2),
          ('supraclavicular_' + sd, mid + Vector((0, 0, 0.022)), nz(orth(UP, u) + orth(FWD, u) * 0.5), u, 0.030, 0.010, -1.6, 0.2)]
if 'clavicle_l' in B:
  c = (J('clavicle_l') + J('clavicle_r')) / 2 + Vector((0, 0, 0.012)); F.append(('sternal_notch', c, FWD, Vector((1, 0, 0)), 0.012, 0.012, -2.0, 0.3))
names = [g.name for g in body.vertex_groups]
bm = bmesh.new(); bm.from_mesh(body.data)
# glTF import keeps UV-seam vertices as separate copies at one position; cut and displace them as one vertex (UVs are
# per loop, so nothing is lost; the exporter splits them again), else the refined seam opens into slits (seen 15 Dec)
nv_ = len(bm.verts); bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if any(f.material_index in skin_mi for f in v.link_faces)], dist=1e-6)
WELD = nv_ - len(bm.verts); bm.verts.ensure_lookup_table(); bm.normal_update()
dl = bm.verts.layers.deform.active
def is_head(v):
  if dl is None: return False
  ws = v[dl];
  if not ws: return False
  g = max(ws.items(), key=lambda x: x[1])[0]; return names[g].lower() in ('head',) or names[g].lower().startswith(('eye', 'jaw', 'tongue'))
def anchors():
  P = np.array([(Bw @ v.co)[:] for v in bm.verts]); N = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in bm.verts])
  sk = np.array([any(f.material_index in skin_mi for f in v.link_faces) and not is_head(v) for v in bm.verts])
  out = []
  for (nm, p0, fc, u, sa, sp, amp, gate) in F:
    d = P - np.array(p0[:]); t = d @ np.array(fc[:]); perp = np.linalg.norm(d - np.outer(t, fc[:]), axis=1)
    cand = sk & (t > 0) & (t < 0.15) & ((N @ np.array(fc[:])) > 0.2)
    if not cand.any(): out.append(None); continue
    i = int(np.argmin(np.where(cand, perp, 1e9))); out.append(P[i])
  return out, P, N, sk
AN, P, N, sk = anchors()
rep = {'landmarks': sum(a is not None for a in AN), 'of': len(F), 'gain': GAIN, 'seam_verts_joined': WELD}
if SUB:
  # refine around every landmark (2.5 sigma) so millimetre features resolve; skin faces only
  R = []
  for a, f in zip(AN, F):
    if a is not None: R.append((a, 2.5 * max(f[4], f[5])))
  sel = set()
  for fc_ in bm.faces:
    if fc_.material_index not in skin_mi: continue
    c = np.array((Bw @ fc_.calc_center_median())[:])
    if min(e.calc_length() for e in fc_.edges) * SCL < 0.004: continue   # already fine (fingers, face): cutting it only makes slivers
    if any(np.linalg.norm(c - a) < r for a, r in R): sel.add(fc_)
  edges = list({e for f in sel for e in f.edges})
  nv0 = len(bm.verts)
  bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True, smooth=0.0)   # flat cut: a smoothed cut moves the two copies of a UV-seam vertex apart (crack)
  # a face beside the cut region gets a new vertex in the middle of one edge (a straight 180 degree corner); the exporter's
  # triangulation then makes a zero-area sliver there that renders as a dark slit (seen 15 Dec, neck/chest/elbow).
  # Fan every such face from its centre instead: no straight corners left, no slivers.
  def straight(f):
    return any(l.calc_angle() > 3.05 for l in f.loops)
  bmesh.ops.poke(bm, faces=[f for f in bm.faces if len(f.verts) > 4 or straight(f)])
  bm.verts.ensure_lookup_table(); bm.normal_update(); rep['verts_added'] = len(bm.verts) - nv0
  P = np.array([(Bw @ v.co)[:] for v in bm.verts]); N = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in bm.verts])
  sk = np.array([any(f.material_index in skin_mi for f in v.link_faces) and not is_head(v) for v in bm.verts])
D = np.zeros(len(P)); per = {}
for a, (nm, p0, fc, u, sa, sp, amp, gate) in zip(AN, F):
  if a is None: per[nm] = 'no anchor'; continue
  d = P - a; al = d @ np.array(u[:]); pp = np.linalg.norm(d - np.outer(al, u[:]), axis=1)
  g = np.exp(-0.5 * ((al / sa) ** 2 + (pp / sp) ** 2))
  fdot = N @ np.array(fc[:]); gt = np.clip((fdot - gate) / 0.3, 0, 1); gt = gt * gt * (3 - 2 * gt)
  dd = GAIN * amp / 1000 * g * gt * sk; D += dd; per[nm] = round(float(np.abs(dd).max()) * 1000, 2)
# never move a vertex by more than a third of its shortest edge: on fine geometry (knuckles, wrist) a 1-2 mm push along
# a noisy normal folds the small triangles over (seen on a dressed W body, 15 Dec: 5 -> 42 flipped faces)
bm.verts.ensure_lookup_table()
emin = np.array([min((e.calc_length() for e in v.link_edges), default=1.0) * SCL for v in bm.verts])
cl = np.abs(D) > emin / 3; rep['clamped_verts'] = int(cl.sum()); D = np.clip(D, -emin / 3, emin / 3)
# glTF import keeps UV-seam vertices as separate copies at one position: weld them for the displacement (same normal,
# same offset), or the seam opens into a dark crack along the inner leg and the neck (seen 15 Dec)
key = np.round(P / 1e-5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
Ns = np.zeros((inv.max() + 1, 3)); np.add.at(Ns, inv, N); N = Ns[inv]; N /= np.maximum(1e-12, np.linalg.norm(N, axis=1, keepdims=True))
Ds = np.zeros(inv.max() + 1); Dc = np.zeros(inv.max() + 1); np.add.at(Ds, inv, D); np.add.at(Dc, inv, 1); D = (Ds / Dc)[inv]
rep['seam_welded_verts'] = int(len(P) - (inv.max() + 1))
# push along a smoothed normal (8 neighbour passes, about a centimetre): on a scan-fitted body the raw vertex normals
# carry the scan's millimetre noise, and pushing neighbours apart along them folds small faces over (forearm, 15 Dec)
bm.verts.ensure_lookup_table()
ea = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
for _ in range(8):
  Na = N.copy(); np.add.at(Na, ea[:, 0], N[ea[:, 1]]); np.add.at(Na, ea[:, 1], N[ea[:, 0]])
  Ns = np.zeros((inv.max() + 1, 3)); np.add.at(Ns, inv, Na); Na = Ns[inv]   # keep UV-seam copies in step
  N = Na / np.maximum(1e-12, np.linalg.norm(Na, axis=1, keepdims=True))
sl = bm.verts.layers.shape
Nl = [Bi.to_3x3() @ Vector(n) for n in N]
for i, v in enumerate(bm.verts):
  if D[i] == 0: continue
  off = Nl[i].normalized() * D[i]; v.co += off
  for k in sl.keys(): v[sl[k]] = v[sl[k]] + off
bm.to_mesh(body.data); bm.free(); body.data.update()
rep['max_mm'] = round(float(np.abs(D).max()) * 1000, 2); rep['moved_verts'] = int((np.abs(D) > 1e-4).sum()); rep['per_mm'] = per
rep['verts'] = len(body.data.vertices)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_image_format='JPEG', export_jpeg_quality=92, export_animations=False, export_morph=True)
print('ANAT_RELIEF', OUT, json.dumps(rep))
