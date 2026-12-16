# NECK_CLEAN (16 Dec; owner on Ama: "neck is still mess"): where the GNM head (material 'skin', its own texture) meets
# the D body (material with the body texture) the neck showed (a) a tone step and a ragged patch under the jaw and
# (b) small ridges at the throat base and the nape. Runs on the dressed W glb (before posing):
#  - shape: Taubin smoothing (no shrink) of the body verts round the join, NECK_ITERS (24) passes, fading out over
#    NECK_SMOOTH_CM (12) from the join; the face (front, above the jaw) and open boundaries stay put
#  - tone: head texels take the body's skin tone at the join (per-channel ratio measured on blurred albedo just below
#    vs just above the join): full at the join, NECK_TONE_GLOBAL (0.5) of it over the rest of the head, so the face
#    matches the body it sits on (detail kept: a multiply, not a paint)
# Usage: blender -b -P neck_clean.py -- IN.glb OUT.glb
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
body = next(o for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name.startswith('skin') for m in o.data.materials) and len(o.data.vertices) > 5000)
me = body.data; Mw = body.matrix_world; Mi = Mw.inverted()
mats = [m.name if m else '' for m in me.materials]
hi = mats.index('skin') if 'skin' in mats else None
bi = next((i for i, n in enumerate(mats) if n.startswith('skin') and i != hi), None)
rep = {'head_mat': hi, 'body_mat': bi}
if hi is None or bi is None:
  print('NECK_CLEAN skipped', json.dumps(rep)); sys.exit(0)
def img_of(m):
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image is not None and n.image.colorspace_settings.name != 'Non-Color':
      b = next((l.to_node for l in n.outputs['Color'].links), None)
      if b is not None and b.type == 'BSDF_PRINCIPLED': return n.image
  return next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image is not None), None)
hImg, bImg = img_of(me.materials[hi]), img_of(me.materials[bi])
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
nv = len(bm.verts); P = np.array([(Mw @ v.co)[:] for v in bm.verts])
vh = np.zeros(nv, bool); vb = np.zeros(nv, bool)
for f in bm.faces:
  for v in f.verts:
    if f.material_index == hi: vh[v.index] = True
    elif f.material_index == bi: vb[v.index] = True
seam = vh & vb
if seam.sum() < 10:   # head and body may be separate shells: seam = body verts nearest the head's lowest boundary
  hb = [v.index for v in bm.verts if vh[v.index] and v.is_boundary]
  if hb:
    kd = KDTree(int(vb.sum())); ids = np.nonzero(vb)[0]
    for k, i in enumerate(ids): kd.insert(Vector(P[i]), k)
    kd.balance(); zl = np.percentile(P[hb, 2], 30)
    for i in hb:
      if P[i, 2] <= zl + 0.02:
        co, k, d = kd.find(Vector(P[i]))
        if d < 0.01: seam[ids[k]] = True; seam[i] = True
rep['seam_verts'] = int(seam.sum())
if seam.sum() < 10:
  print('NECK_CLEAN no seam', json.dumps(rep)); sys.exit(0)
kd = KDTree(int(seam.sum())); sid = np.nonzero(seam)[0]
for k, i in enumerate(sid): kd.insert(Vector(P[i]), k)
kd.balance()
dS = np.array([kd.find(Vector(p))[2] for p in P])
zs = float(np.median(P[sid, 2])); rep['seam_z'] = round(zs, 3)
# ---- shape: Taubin smoothing round the join (body side and the head's neck stub, not the face)
R = float(E('NECK_SMOOTH_CM', '12')) / 100
wgt = np.clip(1 - dS / R, 0, 1) ** 0.7
yc = float(np.median(P[sid, 1]))
wgt[(P[:, 2] > zs + 0.035) & vh & (P[:, 1] < yc + 0.01)] = 0   # the face and jaw keep their shape (front half, -Y);
# the back of the head's neck stub is smoothed too (the nape creases sat there), up to NECK_NAPE_CM above the join
wgt[vh & (P[:, 2] > zs + float(E('NECK_NAPE_CM', '9')) / 100)] = 0
fix = np.array([v.is_boundary for v in bm.verts])
wgt[fix] = 0
nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
X = P.copy(); act = np.nonzero(wgt > 0)[0]
for it in range(int(E('NECK_ITERS', '24'))):
  for lam in (0.5, -0.53):
    L = np.zeros_like(X)
    for i in act:
      if nb[i]: L[i] = X[nb[i]].mean(0) - X[i]
    X[act] += lam * wgt[act, None] * L[act]
mv = np.linalg.norm(X - P, axis=1); rep['shape'] = {'verts': int(len(act)), 'moved_mm_p95': round(float(np.percentile(mv[act], 95)) * 1000, 2) if len(act) else 0, 'moved_mm_max': round(float(mv.max()) * 1000, 2)}
for i in act: bm.verts[i].co = Mi @ Vector(X[i])
# ---- tone: body/head ratio at the join (blurred albedo at each vertex's UV)
uvl = bm.loops.layers.uv.active
def pix(im):
  w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)
def blur(a, r):
  for ax in (0, 1):
    c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'), axis=ax)
    a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
  return a
rep['tone'] = 'skipped'
if hImg is not None and bImg is not None and hImg != bImg:
  Hp, Bp = pix(hImg), pix(bImg)
  Hl, Bl = blur(Hp[..., :3].astype(np.float64), max(2, Hp.shape[0] // 256)), blur(Bp[..., :3].astype(np.float64), max(2, Bp.shape[0] // 256))
  def samp(Ip, uv): h, w = Ip.shape[:2]; return Ip[int(np.clip(uv[1] * h, 0, h - 1)), int(np.clip(uv[0] * w, 0, w - 1))]
  band = float(E('NECK_TONE_BAND_CM', '4')) / 100
  hs, bs = [], []
  for f in bm.faces:
    for l in f.loops:
      i = l.vert.index
      if dS[i] > band: continue
      if f.material_index == hi and P[i, 2] >= zs - 0.005: hs.append(samp(Hl, l[uvl].uv))
      elif f.material_index == bi and P[i, 2] <= zs + 0.005: bs.append(samp(Bl, l[uvl].uv))
  if len(hs) > 20 and len(bs) > 20:
    hm, bmn = np.median(hs, 0), np.median(bs, 0); ratio = np.clip(bmn / np.maximum(hm, 1e-4), 0.5, 2.0)
    rep['tone'] = {'head': np.round(hm, 3).tolist(), 'body': np.round(bmn, 3).tolist(), 'ratio': np.round(ratio, 3).tolist()}
    # per-texel weight on the head image: 1 at the join, NECK_TONE_GLOBAL elsewhere, by distance from the join
    g = float(E('NECK_TONE_GLOBAL', '0.5')); fade = float(E('NECK_TONE_FADE_CM', '6')) / 100
    h, w = Hp.shape[:2]; Wt = np.full((h, w), g, np.float32); best = np.full((h, w), np.inf, np.float32)
    for f in bm.faces:
      if f.material_index != hi: continue
      vs = [l.vert.index for l in f.loops]
      if min(dS[vs]) > fade: continue
      uv = np.array([l[uvl].uv[:] for l in f.loops]) * (w, h); dv = dS[vs]
      x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
      x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w - 1), min(y1, h - 1)
      if x1 < x0 or y1 < y0: continue
      for t in range(1, len(vs) - 1):
        a, b, c = uv[0], uv[t], uv[t + 1]; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den; l2 = 1 - l0 - l1
        m = (l0 >= -0.02) & (l1 >= -0.02) & (l2 >= -0.02)
        dd = l0 * dv[0] + l1 * dv[t] + l2 * dv[t + 1]
        yy, xx = (ys[m] - 0.5).astype(int), (xs[m] - 0.5).astype(int)
        best[yy, xx] = np.minimum(best[yy, xx], dd[m])
    near = np.isfinite(best); s_ = np.clip(1 - best[near] / fade, 0, 1); s_ = s_ * s_ * (3 - 2 * s_)
    Wt[near] = g + (1 - g) * s_
    Wt = blur(Wt.astype(np.float64), 3).astype(np.float32)
    mul = ratio[None, None, :] ** Wt[..., None]
    Hp[..., :3] = np.clip(Hp[..., :3] * mul, 0, 1); hImg.pixels.foreach_set(Hp.ravel()); hImg.pack()
    rep['tone']['texels_near'] = int(near.sum()); rep['tone']['global'] = g
bm.to_mesh(me); bm.free(); me.update()
# ---- sheen: the GNM head keeps glTF's default specular 0.5 while the body skin carries ~0.2 (hand_real/skin_real);
# the head then reads ashy-grey under sky light next to a warm neck. Give the head the body's specular level and
# a skin roughness (NECK_HEAD_SPEC=0 skips; NECK_HEAD_ROUGH default 0.6).
if E('NECK_HEAD_SPEC', '1') != '0':
  def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
  hb = bsdf(me.materials[hi]); bod = [bsdf(m) for m in me.materials if m and m.name.lower().startswith('skin') and m is not me.materials[hi]]
  bod = [b for b in bod if b] or [bsdf(me.materials[bi])]
  sp = min(b.inputs['Specular IOR Level'].default_value for b in bod if b); sp = min(sp, 0.25)
  if hb:
    hb.inputs['Specular IOR Level'].default_value = sp
    if not hb.inputs['Roughness'].is_linked: hb.inputs['Roughness'].default_value = float(E('NECK_HEAD_ROUGH', '0.6'))
    rep['head_spec'] = round(sp, 3)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_extras=True, export_image_format='AUTO')
print('NECK_CLEAN', OUT, json.dumps(rep))
