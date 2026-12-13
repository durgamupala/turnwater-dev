# The scan person's OWN hair (and headband) on the hybrid body, on spring chains (13 Dec: card curls next to the real
# scan read as black wire or paper sheets; the owner liked the scan's look). HSRD-100 scans are CC-BY 4.0 (credit
# Digital Reality Lab); hair is not what identifies a person, faces stay ours.
#   blender -b -P scan_hair.py -- BODY_bl.glb SCAN.glb OUT_DIR ID [--tris 16000] [--chains 10]
# 1. rigid-align the scan's head onto the body's head: trimmed ICP on the FACE only (front of the head, no hair there)
# 2. hair = scan surface standing off the fitted body (> 3 mm) above the eyes (hair + headband), or dark and above the
#    shoulders (hanging curls; the pale shirt and skin are left out); small islands dropped; decimated to the budget
# 3. clearance: nothing within 2 mm of the body at rest
# 4. spring chains (as groom.py): K azimuth bins of the hanging hair -> hair_cK_J bones off the Head, weights by
#    nearest chain, tw_springs extras (colliders shrunk so rest joints sit outside); springs.py bakes and gates them
# Out: OUT/ID_hair_bl.glb (armature + ID_hair skinned, scan texture), OUT/hair.json
# Gates: cover (scalp under hair, as groom), tris <= budget, clear (no vertex > 2 mm inside at rest), align (face ICP
# RMS <= 4 mm), hang (some hair below the ears, else no chains needed).
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, SCAN, OUT, ID = A[:4]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
TRIS = int(opt('--tris', '28000')); K = int(opt('--chains', '10')); NJ = 4
os.makedirs(OUT, exist_ok=True); rep = {'id': ID, 'source': 'scan', 'scan': os.path.basename(SCAN), 'credit': 'HSRD-100, Digital Reality Lab, CC-BY 4.0'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(f):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.data.objects if o not in b0]
new = imp(BODY); arm = [o for o in new if o.type == 'ARMATURE'][0]; ms = [o for o in new if o.type == 'MESH']
body = max(ms, key=lambda o: len(o.data.vertices))
for o in ms:
  if o != body: bpy.data.objects.remove(o, do_unlink=True)
Mw = np.array(body.matrix_world); P = (Mw @ np.c_[np.array([v.co[:] for v in body.data.vertices]), np.ones(len(body.data.vertices))].T).T[:, :3]
polys = [list(p.vertices) for p in body.data.polygons]; bvh = BVHTree.FromPolygons([Vector(p) for p in P], polys)
gi = {g.index: g.name for g in body.vertex_groups}; VW = [{gi[g.group]: g.weight for g in v.groups if g.weight > 0.01} for v in body.data.vertices]
wH = np.array([w.get('Head', 0.0) for w in VW]); hv = P[wH > 0.5]; top = hv[:, 2].max(); cap = hv[hv[:, 2] > top - 0.13]
C = np.array([0.0, cap[:, 1].mean(), top - 0.1])
eyemat = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
EYE = P[np.unique([v for p in body.data.polygons if p.material_index in eyemat for v in p.vertices])] if eyemat else None
eye_z = EYE[:, 2].mean() if EYE is not None else top - 0.11
def sd(q):
  loc, nrm, _, d = bvh.find_nearest(Vector(q))
  if loc is None: return 1.0, np.asarray(q), np.array([0, 0, 1.0])
  return (Vector(q) - loc).dot(nrm), np.array(loc), np.array(nrm)
def unit(v): return v / max(np.linalg.norm(v), 1e-9)
sh_z = (np.array(arm.matrix_world) @ np.r_[np.array(arm.pose.bones['clavicle_l'].head), 1])[2] if 'clavicle_l' in arm.pose.bones else top - 0.3
# ---- scan
so = [o for o in imp(SCAN) if o.type == 'MESH']; scan = max(so, key=lambda o: len(o.data.vertices))
for o in so:
  if o != scan: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects: o.select_set(o == scan)
bpy.context.view_layer.objects.active = scan; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bm0 = bmesh.new(); bm0.from_mesh(scan.data); bmesh.ops.remove_doubles(bm0, verts=bm0.verts, dist=1e-5); bm0.to_mesh(scan.data); bm0.free()   # glTF splits vertices at UV seams: weld so charts connect
S = np.array([v.co[:] for v in scan.data.vertices])
capS = S[S[:, 2] > S[:, 2].max() - 0.13]; S = S + (C - np.array([capS[:, 0].mean(), capS[:, 1].mean(), S[:, 2].max() - 0.1]))   # coarse: head centre on head centre (the scan stands elsewhere)
# ---- 1. face ICP (scan -> body): face points = body head verts in front of the head centre, between brow and chin
face = hv[(hv[:, 1] < C[1] - 0.04) & (hv[:, 2] < eye_z + 0.03) & (hv[:, 2] > eye_z - 0.12)]
fk = KDTree(len(face))
for i, p in enumerate(face): fk.insert(Vector(p), i)
fk.balance()
near = np.linalg.norm(S - C, axis=1) < 0.16; src = S[near & (S[:, 1] < C[1] - 0.045) & (np.abs(S[:, 0]) < float(os.environ.get('FACE_X', '0.065'))) & (S[:, 2] < eye_z + float(os.environ.get('FACE_UP', '0.05'))) & (S[:, 2] > eye_z - 0.12)]   # brow to chin: the forehead pins the pitch   # central face: no ears, no hair
print('ICP_PTS', len(face), len(src), C.round(3), round(eye_z, 3), S[near].mean(0).round(3) if near.any() else None)
R = np.eye(3); t = face.mean(0) - src.mean(0); rms = 1.0
for it in range(40):
  X = src @ R.T + t; pr = [bvh.find_nearest(Vector(x)) for x in X]; Y = np.array([p[0] for p in pr]); d = np.array([p[3] for p in pr])   # point-to-surface
  keep = d <= np.percentile(d, 70); Xs, Ys = X[keep], Y[keep]
  mx, my = Xs.mean(0), Ys.mean(0); U, _, Vt = np.linalg.svd((Xs - mx).T @ (Ys - my)); dR = Vt.T @ U.T
  if np.linalg.det(dR) < 0: Vt[-1] *= -1; dR = Vt.T @ U.T
  R = dR @ R; t = dR @ (t - mx) + my; rms = float(np.sqrt((d[keep] ** 2).mean()))
S2 = S @ R.T + t; rep['align_rms_mm'] = round(rms * 1000, 2); rep['align_deg'] = round(math.degrees(math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1))), 1)
for v, p in zip(scan.data.vertices, S2): v.co = Vector(p)
# ---- 2. hair selection
img = None
for m in scan.data.materials:
  for n in (m.node_tree.nodes if m and m.node_tree else []):
    if n.type == 'TEX_IMAGE' and n.image: img = n.image
im2 = img.copy(); im2.scale(1024, 1024); px = np.array(im2.pixels[:]).reshape(1024, 1024, 4)[..., :3]
uvl = scan.data.uv_layers.active.data; vuv = np.zeros((len(S), 2))
for lp in scan.data.loops: vuv[lp.vertex_index] = uvl[lp.index].uv[:]
col = px[np.clip((vuv[:, 1] * 1023).astype(int), 0, 1023), np.clip((vuv[:, 0] * 1023).astype(int), 0, 1023)]
lum = col @ np.array([0.2126, 0.7152, 0.0722]); sat = col.max(1) - col.min(1)
off = np.array([sd(p)[0] if np.linalg.norm(p - C) < 0.4 else 0.0 for p in S2])
# by colour (the fitted body's skull partly follows the scan's hair, so standing-off alone misses the top): hair is grey-dark
# (low chroma), the band bright, skin warm; then a majority vote over mesh neighbours removes speckle
chrom = sat / np.maximum(col.max(1), 1e-4)
reg = (np.linalg.norm(S2 - C, axis=1) < 0.36) & (S2[:, 2] > sh_z - 0.06)
hair_v = reg & (((chrom < float(os.environ.get('HAIR_CHROMA', '0.25'))) & (lum < 0.3)) | ((lum > 0.26) & (S2[:, 2] > eye_z + 0.03)))
nb = [[] for _ in range(len(S2))]
for e in scan.data.edges: a_, b_ = e.vertices; nb[a_].append(b_); nb[b_].append(a_)
for _ in range(4):
  hv_ = hair_v.astype(float); m_ = np.array([hv_[n].mean() if n else hv_[i] for i, n in enumerate(nb)]); hair_v = reg & (m_ > 0.5)
hair_v &= ~((S2[:, 1] < C[1] - 0.05) & (np.abs(S2[:, 0]) < 0.05) & (S2[:, 2] < eye_z + 0.015))   # never the face itself
hair_v &= ~((S2[:, 1] < C[1] + float(os.environ.get("FRONT_CUT_Y", "0.0"))) & (np.abs(S2[:, 0]) < 0.085) & (S2[:, 2] < eye_z + float(os.environ.get("FRONT_CUT_Z", "0.0"))) & (off < float(os.environ.get("FRONT_CUT_OFF", "0.03"))) & (lum < 0.26))   # front hair under the band: the body bake carries it (shell edge = teeth)   # hair lying flat on the forehead: the body's own bake shows it, no shell edge
rep['hair_verts'] = int(hair_v.sum())

bm = bmesh.new(); bm.from_mesh(scan.data); bm.verts.ensure_lookup_table()
drop = [f for f in bm.faces if sum(hair_v[v.index] for v in f.verts) < 2]
bmesh.ops.delete(bm, geom=drop, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# small islands out (ear rims, shirt specks)
bm.faces.index_update(); bm.faces.ensure_lookup_table(); seen = set(); isl = []
for f in bm.faces:
  if f.index in seen: continue
  st = [f]; comp = []; seen.add(f.index)
  while st:
    g = st.pop(); comp.append(g)
    for e in g.edges:
      for h in e.link_faces:
        if h.index not in seen: seen.add(h.index); st.append(h)
  isl.append(comp)
isl.sort(key=len, reverse=True); print('ISL', len(bm.faces), len(isl), [len(c) for c in isl[:8]]); small = [f for c in isl if len(c) < max(60, 0.01 * len(isl[0])) for f in c]
bmesh.ops.delete(bm, geom=small, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
# straighten the open edge (the face-level cut is a sawtooth: read as a jagged fringe on the forehead, 13 Dec)
bnd_e = [e for e in bm.edges if len(e.link_faces) == 1]; bv = {}
for e in bnd_e:
  for v in e.verts: bv.setdefault(v, []).append(e.other_vert(v))
for _ in range(int(os.environ.get('EDGE_SMOOTH', '8'))):
  nw = {v: (v.co * 0.5 + (ns[0].co + ns[1].co) * 0.25) for v, ns in bv.items() if len(ns) == 2}
  for v, c in nw.items(): v.co = c
rep['edge_smoothed'] = len(bv)
bm.to_mesh(scan.data); bm.free(); rep['islands_kept'] = sum(1 for c in isl if len(c) >= max(60, 0.01 * len(isl[0])))
ntri = sum(len(p.vertices) - 2 for p in scan.data.polygons)
if ntri > TRIS:
  md = scan.modifiers.new('dec', 'DECIMATE'); md.ratio = TRIS / ntri; bpy.context.view_layer.objects.active = scan; bpy.ops.object.modifier_apply(modifier='dec')
scan.name = ID + '_hair'; scan.data.name = ID + '_hair'
# ---- 3. clearance
V = np.array([v.co[:] for v in scan.data.vertices]); moved = 0
for i, p in enumerate(V):
  s, loc, nrm = sd(p)
  if s < 0.002:
    q = p
    for _ in range(6):
      s, loc, nrm = sd(q)
      if s >= 0.002 - 1e-4: break
      q = loc + nrm * 0.002
    if sd(q)[0] < 0.0015:
      du = unit(q - C)
      for _ in range(30):
        q = q + du * 0.001
        if sd(q)[0] >= 0.002: break
    V[i] = q; moved += 1
# front edge of the hair shell lies down onto the skin (open edge -> 0.8 mm, its neighbours half way), so the hairline
# is carried by the body's baked hair colour instead of a jagged shell edge hovering over the forehead
me_ = scan.data; ecount = {}
for p in me_.polygons:
  for ek in p.edge_keys: ecount[ek] = ecount.get(ek, 0) + 1
bnd = {v for ek, n in ecount.items() if n == 1 for v in ek}; nbr = {}
for e in me_.edges: a_, b_ = e.vertices; nbr.setdefault(a_, set()).add(b_); nbr.setdefault(b_, set()).add(a_)
front = lambda p: p[1] < C[1] - 0.02 and p[2] > eye_z - 0.03
ring = {n for v in bnd if front(V[v]) for n in nbr.get(v, ()) if n not in bnd}; laid = 0
for v in list(bnd) + list(ring):
  if not front(V[v]): continue
  s_, loc, nrm = sd(V[v]); tgt = loc + nrm * 0.0008
  if os.environ.get('EDGE_LAY', '1') == '1': V[v] = tgt if v in bnd else 0.5 * (V[v] + tgt) + nrm * 0.001; laid += 1   # on a straightened edge only (on the sawtooth it made spikes)
rep['edge_laid'] = laid
for v, p in zip(scan.data.vertices, V): v.co = Vector(p)
rep['pushed'] = moved
# ---- 4. chains from the hanging hair
z_h = eye_z - 0.03; hang = V[(V[:, 2] < z_h) & (V[:, 1] > C[1] - 0.06)]; CH = []
rep['hang_verts'] = int(len(hang))
if len(hang) > 200:
  az = np.arctan2(hang[:, 0], hang[:, 1] - C[1]); order = np.argsort(az)
  for grp in np.array_split(order, K):
    G_ = hang[grp]; zt, zb = z_h, np.percentile(G_[:, 2], 3)
    if zt - zb < 0.04: continue
    zs = np.linspace(zt, zb, NJ + 1); path = []
    for z in zs:
      sl = G_[np.abs(G_[:, 2] - z) < 0.02]; path.append(sl.mean(0) if len(sl) else (path[-1] if path else G_.mean(0)))
    path = np.array(path); rad = [float(np.median(np.linalg.norm(G_[np.abs(G_[:, 2] - z) < 0.02] - p, axis=1))) if (np.abs(G_[:, 2] - z) < 0.02).any() else 0.01 for z, p in zip(zs, path)]
    CH.append({'path': path, 'rad': rad})
rep['chains'] = len(CH)
def chain_weights(V):
  best = []
  for c, ch in enumerate(CH):
    P_ = ch['path']; dbest = np.full(len(V), 9.0); jb = np.zeros(len(V), int); tb = np.zeros(len(V)); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    for j in range(NJ):
      a, b = P_[j], P_[j + 1]; ab = b - a; tt = np.clip(((V - a) @ ab) / (ab @ ab), -0.5 if j == 0 else 0, 1.0); dd = np.linalg.norm(V - (a + tt[:, None] * ab), axis=1)
      m = dd < dbest; dbest[m] = dd[m]; jb[m] = j; tb[m] = tt[m]
    best.append((dbest, jb, tb, sl[jb] + np.clip(tb, 0, 1) * (sl[jb + 1] - sl[jb]) + np.minimum(tb, 0) * (sl[1] - sl[0])))
  D_ = np.array([b_[0] for b_ in best]); out = []
  for i in range(len(V)):
    o2 = np.argsort(D_[:, i])[:2]; c0 = o2[0]; wc = float(np.clip(best[c0][3][i] / 0.05, 0, 1))
    if V[i][2] > z_h + 0.01 or D_[c0, i] > 0.1 or wc <= 0: out.append({'Head': 1.0}); continue
    cw = {c0: 1.0}
    if len(o2) > 1 and D_[o2[1], i] < 1.6 * D_[c0, i] + 0.01:
      w0, w1 = 1 / (D_[c0, i] + 0.005) ** 2, 1 / (D_[o2[1], i] + 0.005) ** 2; cw = {c0: w0 / (w0 + w1), o2[1]: w1 / (w0 + w1)}
    w = {'Head': 1 - wc}
    for c, f in cw.items():
      j, tt = int(best[c][1][i]), float(np.clip(best[c][2][i], 0, 1))
      parts = {j: 0.5 + tt, j - 1: 0.5 - tt} if (tt < 0.5 and j > 0) else ({j: 1.5 - tt, j + 1: tt - 0.5} if (tt >= 0.5 and j < NJ - 1) else {j: 1.0})
      for jj, f2 in parts.items(): nm = 'hair_c%d_%d' % (c, jj); w[nm] = w.get(nm, 0) + wc * f * f2
    out.append(w)
  return out
if CH:
  bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); Ai = np.array(arm.matrix_world.inverted()); eb_ = arm.data.edit_bones
  def lc(p): return Vector((Ai @ np.r_[p, 1])[:3])
  for c, ch in enumerate(CH):
    par = eb_['Head']
    for j in range(NJ):
      e = eb_.new('hair_c%d_%d' % (c, j)); e.head = lc(ch['path'][j]); e.tail = lc(ch['path'][j + 1]); e.parent = par; e.use_connect = j > 0
      e.align_roll(Vector((Ai[:3, :3] @ unit(ch['path'][j] - C)))); par = e
  bpy.ops.object.mode_set(mode='OBJECT')
W = chain_weights(V) if CH else [{'Head': 1.0}] * len(V); groups = {}
for vg in list(scan.vertex_groups): scan.vertex_groups.remove(vg)
for i, w in enumerate(W):
  s_ = sum(w.values())
  for g, x in w.items():
    if x / s_ < 0.02: continue
    if g not in groups: groups[g] = scan.vertex_groups.new(name=g)
    groups[g].add([i], x / s_, 'REPLACE')
scan.parent = arm; md = scan.modifiers.new('arm', 'ARMATURE'); md.object = arm
for m in scan.data.materials:   # scanned hair is matte with a soft sheen
  bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
  if bs: bs.inputs['Roughness'].default_value = 0.78; bs.inputs['Specular IOR Level'].default_value = 0.25
if CH:
  cols = []; Aw = np.array(arm.matrix_world); HR = [max(0.008, min(0.03, r)) for r in np.mean([c['rad'] for c in CH], 0)]
  for bn in ('Head', 'neck_01', 'spine_03', 'spine_02', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'):
    if bn not in arm.data.bones: continue
    bb = arm.data.bones[bn]; h_ = (Aw @ np.r_[np.array(bb.head_local), 1])[:3]; t_ = (Aw @ np.r_[np.array(bb.tail_local), 1])[:3]
    if bn.startswith('upperarm'): t_ = h_ + (t_ - h_) * 0.4
    pts = P[np.array([w.get(bn, 0) for w in VW]) > 0.5]
    if len(pts) < 20: continue
    ab = t_ - h_; tt = np.clip(((pts - h_) @ ab) / (ab @ ab), 0, 1); r_ = float(np.percentile(np.linalg.norm(pts - (h_ + tt[:, None] * ab), axis=1), 35))
    for ch in CH:
      for j, q in enumerate(ch['path'][1:], 1):
        tq = np.clip(((q - h_) @ ab) / (ab @ ab), 0, 1); r_ = min(r_, float(np.linalg.norm(q - (h_ + tq * ab))) - HR[j] - 0.002)
    if r_ < 0.02: continue
    cols.append({'bone': bn, 'head': [round(float(x), 4) for x in h_], 'tail': [round(float(x), 4) for x in t_], 'r': round(r_, 4)})
  arm['tw_springs'] = json.dumps({'version': 1, 'space': 'rest positions in metres, glTF Y-up after export (Blender Z-up here)',
    'stiffness': float(os.environ.get('SPRING_STIFF', '0.7')), 'drag': float(os.environ.get('SPRING_DRAG', '0.28')), 'gravity': float(os.environ.get('SPRING_GRAV', '0.3')),
    'wind_gain': 0.6, 'hit_radius': [round(x, 4) for x in HR], 'chains': [['hair_c%d_%d' % (c, j) for j in range(NJ)] for c in range(len(CH))], 'colliders': cols})
  rep['springs'] = {'chains': len(CH), 'colliders': [c['bone'] for c in cols]}
# ---- gates
V = np.array([(scan.matrix_world @ v.co)[:] for v in scan.data.vertices]); hb = BVHTree.FromPolygons([Vector(p) for p in V], [list(p.vertices) for p in scan.data.polygons])
scalp = hv[(hv[:, 2] > eye_z + 0.04) & (hv[:, 1] > C[1] - 0.05)][::7]; hit = 0
for p in scalp:
  d = Vector(unit(p - C)); h, _, _, _ = hb.ray_cast(Vector(p) + d * 0.0005, d, 0.25); hit += h is not None
deep = max(0.0, max(-sd(p)[0] for p in V))
rep.update({'cover': round(hit / max(1, len(scalp)), 3), 'tris': sum(len(p.vertices) - 2 for p in scan.data.polygons), 'rest_inside_mm': round(deep * 1000, 2)})
rep['gates'] = {'cover': rep['cover'] >= 0.9, 'budget': rep['tris'] <= TRIS * 1.05, 'clear': rep['rest_inside_mm'] <= 2.0, 'align': rep['align_rms_mm'] <= 4.0, 'hang': len(CH) > 0}
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
# the scan's colour lives in its texture; its imported vertex-colour layers (white 'Color' + near-black scan
# 'Color.001') exported as a white COLOR_0 + COLOR_1 (glb_audit vcol FAIL, 13 Dec): drop them and the attribute
# multiply. Name the material as hair so the shared sheen rules treat it as hair (not a dry default-0.5 surface).
for m in scan.data.materials:
  if not m or not m.node_tree: continue
  nt = m.node_tree
  for n in [n for n in nt.nodes if n.type == 'ATTRIBUTE']:
    for l in list(n.outputs['Color'].links):
      mx = l.to_node
      if mx.type == 'MIX':   # importer's texture x vertex colour: pass the texture straight through
        src = [x.from_socket for i in mx.inputs if i.is_linked and i.links[0].from_node != n for x in i.links]
        outs = [x.to_socket for o_ in mx.outputs for x in o_.links]
        if src: [nt.links.new(src[0], t) for t in outs]
        nt.nodes.remove(mx)
    nt.nodes.remove(n)
  m.name = ID + '_scan_hair'
while len(scan.data.color_attributes): scan.data.color_attributes.remove(scan.data.color_attributes[0])
for o in bpy.data.objects: o.select_set(o in (arm, scan))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_hair_bl.glb'), export_format='GLB', use_selection=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=90)
json.dump(rep, open(os.path.join(OUT, 'hair.json'), 'w'), indent=1)
print('SCAN_HAIR', ID, rep['verdict'], json.dumps({k: rep[k] for k in ('align_rms_mm', 'align_deg', 'cover', 'tris', 'rest_inside_mm', 'chains', 'hang_verts', 'pushed')}), rep['gates'])
