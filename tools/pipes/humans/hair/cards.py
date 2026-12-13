# Game-ready hair: CARDS (alpha strips with a strand texture), not strands (a web game can't draw 100k curves).
# Owner fault this answers: "hair sits on the forehead like a tight cap" (Duet-chat review) / helmet hair.
#   blender -b -P cards.py -- BODY_bl.glb OUT_DIR ID [--style crop|coils|long|braid] [--length M] [--rgb r,g,b]
#                              [--grey 0..1] [--cards N] [--seed S]
# Out: OUT/ID_hair_bl.glb (armature + skinned hair mesh, glTF MASK alpha), OUT/ID_hair_tex.png, OUT/hair.json (gates)
# How:
#  * hairline from the Duet branch (people_cpu/hair.py scalp_roots): high at the forehead, lower at the temples, low
#    at the nape, so the forehead shows. Roots sampled on Head-weighted skin above that line.
#  * guides grown per style over the skull (BVH clearance), combed back/down from a crown whorl; long hair falls past
#    the ears with gravity; coils stand off the scalp.
#  * each guide becomes a tapered strip in 3 LAYERS (inner 3 mm, mid, outer up to 'loft'): volume + broken silhouette
#    instead of a painted shell; tips lift a little. A scalp layer (hair-coloured, dense) stops skin showing through.
#  * texture: an atlas of 4 strand-bundle variants drawn with numpy (tapered anti-aliased strands, per-strand tone,
#    grey share), alpha in A; material exported as glTF MASK (alpha clip).
# Gates (hair.json): cover (rays from the head centre through the scalp hit hair) >= 0.95; loft = hair above scalp
# p50 >= 8 mm (crop/coils) / 12 mm (long) and its spread >= 2 mm (a uniform shell = helmet); hairline: the front
# hairline sits >= 5.5 cm above the eye line... measured from the head top (forehead shows); tris <= 14k.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, OUT, ID = A[:3]
def opt(k, d):
  return A[A.index(k) + 1] if k in A else d
STYLE = opt('--style', 'crop'); L = float(opt('--length', {'crop': 0.045, 'coils': 0.05, 'long': 0.3, 'braid': 0.35}[STYLE]))
RGB = np.array([float(x) for x in opt('--rgb', '0.05,0.035,0.025').split(',')]); GREY = float(opt('--grey', '0'))
NC = int(opt('--cards', {'crop': 520, 'coils': 600, 'long': 360, 'braid': 300}[STYLE])); rng = np.random.default_rng(int(opt('--seed', '3')))
os.makedirs(OUT, exist_ok=True); rep = {'id': ID, 'style': STYLE, 'length_m': L}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BODY); new = [o for o in bpy.data.objects if o not in b0]
arm = [o for o in new if o.type == 'ARMATURE'][0]; ms = [o for o in new if o.type == 'MESH']
body = max(ms, key=lambda o: len(o.data.vertices))
for o in [o for o in ms if o != body]: bpy.data.objects.remove(o, do_unlink=True)
Mw = np.array(body.matrix_world); P = (Mw @ np.c_[np.array([v.co[:] for v in body.data.vertices]), np.ones(len(body.data.vertices))].T).T[:, :3]
polys = [list(p.vertices) for p in body.data.polygons]; bvh = BVHTree.FromPolygons([Vector(p) for p in P], polys)
gi = {g.index: g.name for g in body.vertex_groups}
wH = np.zeros(len(P))
for v in body.data.vertices:
  for g in v.groups:
    if gi[g.group] == 'Head': wH[v.index] = g.weight
hv = P[wH > 0.5]; top = hv[:, 2].max(); cap = hv[hv[:, 2] > top - 0.13]
C = np.array([0.0, cap[:, 1].mean(), top - 0.1])   # head centre (body faces -Y)
front_y = hv[:, 1].min()
def clear(q, cl):
  loc, nrm, _, _ = bvh.find_nearest(Vector(q))
  if loc is None: return np.asarray(q), None
  d = (Vector(q) - loc).dot(nrm)
  return (np.array(loc + nrm * cl) if d < cl else np.asarray(q)), np.array(nrm)
def skull(d, cl):
  d = d / max(np.linalg.norm(d), 1e-9); hit, _, _, _ = bvh.ray_cast(Vector(C), Vector(d))
  q = (np.array(hit) if hit is not None else C + d * 0.09) + d * cl; return clear(q, cl)[0]
# ---- scalp + hairline (Duet hairline, in our head frame)
def keep(x, band=0.008):
  back = np.clip((x[:, 1] - (C[1] - 0.03)) / 0.09, 0, 1)
  drop = float(os.environ.get('HAIRLINE', '0.045')) + 0.025 * np.clip(np.abs(x[:, 0]) / 0.065, 0, 1) * (1 - back) + 0.1 * back
  return np.clip((x[:, 2] - (top - drop)) / band, 0, 1)
tris = np.array([(p[0], p[k], p[k + 1]) for p in polys for k in range(1, len(p) - 1)])
ta, tb, tc = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]; cen = (ta + tb + tc) / 3
area = 0.5 * np.linalg.norm(np.cross(tb - ta, tc - ta), axis=1)
headtri = (wH[tris].min(1) > 0.5); radial = ((cen - C) * np.cross(tb - ta, tc - ta)).sum(1) > 0
wt = area * keep(cen) ** (0.5 if STYLE == 'coils' else 1.0) * headtri * radial   # coils: dense right to the hairline
rep['scalp_m2'] = round(float((area * (keep(cen) > 0.5) * headtri).sum()), 4)
def sample(n):
  pick = rng.choice(len(tris), n, p=wt / wt.sum()); u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
  p = ta[pick] + (tb[pick] - ta[pick]) * u[:, None] + (tc[pick] - ta[pick]) * v[:, None]
  nn = np.cross(tb[pick] - ta[pick], tc[pick] - ta[pick]); return p, nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12)
def resample(path, n):
  s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
  if s[-1] <= 0: return np.repeat(path[:1], n, 0)
  u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, path[:, k]) for k in range(3)], 1)
crown = C + np.array([0.0, 0.035, 0.1])
# ---- guides per style
def guide(r, nn, layer):
  cl = 0.002 + layer * (0.003 if STYLE == 'crop' else 0.005) + 0.002 * rng.random()
  if STYLE in ('crop', 'coils'):
    # combed away from the crown whorl over the skull, length L, the tip lifts off (crop) / stands out (coils)
    away = r - crown; away -= nn * away.dot(nn); away /= max(np.linalg.norm(away), 1e-6)
    if r[1] < C[1] - 0.025: away = 0.6 * away + 0.4 * np.array([0, 0.3, 0.9]) * (1 if STYLE == 'crop' else 0.3)   # front: swept up/back, not down over the forehead
    away /= np.linalg.norm(away); pts = [r]; p = r.copy(); n = 7
    Lr = L * (0.3 + 0.7 * keep(r[None], 0.03)[0])   # fade: shorter towards the hairline (sides, nape, temples)
    for k in range(1, n + 1):
      t = k / n; lift = (0.06 if STYLE == 'crop' else 0.5) + (0.04 if STYLE == 'crop' else 0.3) * t   # crop lies along the skull
      d = away * (1 - lift) + nn * lift + rng.normal(0, 0.12 if STYLE == 'coils' else 0.05, 3); d /= np.linalg.norm(d)
      if STYLE == 'coils': d += 0.5 * np.cross(nn, away) * math.sin(k * 2.4 + rng.random() * 6.3); d /= np.linalg.norm(d)
      q = p + d * (Lr / n); q, nrm2 = clear(q, cl * (0.5 + t))
      if keep(q[None])[0] < (0.15 if STYLE == 'coils' else 0.4) and k > 1: break   # coils stand up and may overhang the line a little (12 Dec: a bare wedge at the front parting)   # short hair ends at the hairline, never over forehead/ears/nape
      p = q; pts.append(p)
    if len(pts) < 3: pts.append(p + d * 0.004)
    return resample(np.array(pts), 6)
  # long: over the skull to behind the ear, then falls (Duet loose_guide)
  az = math.atan2(r[0], r[1] - C[1]); ea = math.copysign(min(abs(az), math.radians(78)), r[0] if abs(r[0]) > 1e-4 else rng.random() - 0.5)
  ex = skull(np.array([math.sin(ea), math.cos(ea), -0.45]), cl); pts = [skull(r + (ex - r) * t - C, cl * (0.4 + 0.6 * t)) for t in np.linspace(0, 1, 8)]
  pts[0] = r; pts = np.array(pts); rest = max(0.02, L * (0.8 + 0.4 * rng.random()) - np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
  out = ex - C; out[2] = 0; out /= max(np.linalg.norm(out), 1e-9); d = 0.12 * out + np.array([0, 0.04, -1.0]); d /= np.linalg.norm(d); p = ex.copy()
  for k in range(8):
    p = p + d * (rest / 8) + out * 0.002 * math.sin(k * 0.9 + rng.random()); p, _ = clear(p, cl + 0.004); pts = np.vstack([pts, p])
  return resample(pts, 12)
# ---- strand atlas texture (4 variants side by side; v=1 root at the top, v=0 tip)
TX = 1024; img = np.zeros((TX, TX, 4)); yy = np.arange(TX)[:, None]
for col in range(4):
  x0, x1 = int(col * 0.9 * TX / 4), int((col + 1) * 0.9 * TX / 4); w = x1 - x0; ns = 110 if STYLE != 'long' else 160
  for s in range(ns):
    cx = x0 + 6 + rng.random() * (w - 12); ln = TX * (0.55 + 0.45 * rng.random()); ph = rng.random() * 6.3
    amp = (6 if STYLE == 'coils' else 2.5) * rng.random(); fr = (0.05 if STYLE == 'coils' else 0.008) * (0.5 + rng.random())
    t = np.clip(yy[:, 0] / ln, 0, 1); xs = cx + amp * np.sin(yy[:, 0] * fr + ph) + (cx - (x0 + w / 2)) * 0.25 * t
    wid = 1.3 * (1 - 0.7 * t); on = yy[:, 0] < ln
    xg = np.arange(x0, x1)[None, :]; a = np.clip(1 - np.abs(xg - xs[:, None]) / np.maximum(wid[:, None], 0.35), 0, 1) * on[:, None] * (1 - t[:, None] ** 3)
    tone = RGB * (0.65 + 0.7 * rng.random()); tone = tone * (1 - GREY) + np.array([0.62, 0.6, 0.57]) * GREY * (rng.random() < GREY * 1.2)
    sl = img[:, x0:x1]; aa = a[..., None]; sl[..., :3] = sl[..., :3] * (1 - aa) + tone * aa; sl[..., 3] = np.maximum(sl[..., 3], a)
if STYLE == 'coils':   # tight-curl tufts instead of strands: 4x4 cells of round clumps of small arcs (coily hair reads as
  img[:] = 0            # a soft curly volume; flat strips read as spikes, humans3 walker test)
  cw, chh = int(0.9 * TX / 4), TX // 4; gy, gx = np.mgrid[0:chh, 0:cw]
  for ci in range(16):
    ox, oy = (ci % 4) * cw, (ci // 4) * chh; cx, cy = cw / 2, chh / 2; R0 = min(cw, chh) * 0.46
    for _ in range(260):
      rr = R0 * math.sqrt(rng.random()) * 0.92; th0 = rng.random() * 6.3; px, py = cx + rr * math.cos(th0), cy + rr * math.sin(th0)
      cr = 3 + 5 * rng.random(); a0 = rng.random() * 6.3; span = 2.5 + 2.5 * rng.random()
      d = np.abs(np.hypot(gx - px, gy - py) - cr); ang = (np.arctan2(gy - py, gx - px) - a0) % 6.283
      a = np.clip(1 - d / 1.1, 0, 1) * (ang < span) * np.clip(1.15 - np.hypot(gx - cx, gy - cy) / R0, 0, 1)
      tone = RGB * (0.6 + 0.8 * rng.random()); sl = img[oy:oy + chh, ox:ox + cw]; aa = a[..., None]
      sl[..., :3] = sl[..., :3] * (1 - aa) + tone * aa; sl[..., 3] = np.maximum(sl[..., 3], a)
img[..., :3] = np.where(img[..., 3:] > 0.02, img[..., :3], RGB)   # colour under the clipped alpha stays hair-coloured
SOL = int(0.92 * TX); nz = rng.normal(0, 0.06, (TX, TX - SOL)); img[:, SOL:, :3] = RGB * (0.85 + nz[..., None]).clip(0.5, 1.4); 
vv = np.linspace(1, 0, TX)[:, None]; img[:, SOL:, 3] = (rng.random((TX, TX - SOL)) < 0.15 + 0.85 * vv ** 0.7).astype(float)   # scalp block: v=1 solid, v->0 sparse stubble (soft hairline)
from PIL import Image
tex_path = os.path.join(OUT, ID + '_hair_tex.png'); Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(tex_path)
# ---- cards
roots, nrms = sample(NC); V, F, UV, LAYER = [], [], [], []
WID = {'crop': 0.016, 'coils': 0.018, 'long': 0.026, 'braid': 0.02}[STYLE]
if STYLE == 'coils':   # tufts: two crossed quads per root, lifted to the curl volume, smaller and lower towards the fade
  roots, nrms = sample(NC * 3)
  for r, nn in zip(roots, nrms):
    kf = keep(r[None], 0.045)[0] * np.clip(1.6 - abs(r[0] - C[0]) / 0.06, 0.35, 1); h = L * (0.15 + 0.85 * kf ** 1.5) * (0.5 + 0.5 * rng.random()); sz = 0.012 + 0.016 * kf * (0.6 + 0.4 * rng.random())   # faded sides: low over the ears
    c = r + nn * h * 0.6; t1 = np.cross(nn, [0.3, 0.2, 0.9]); t1 /= np.linalg.norm(t1); t1 = t1 * math.cos(rng.random() * 3.1) + np.cross(nn, t1) * math.sin(rng.random() * 3.1)
    ci = rng.integers(16); u0, v0 = (ci % 4) * 0.9 / 4, 1 - (ci // 4 + 1) / 4
    for ax in (t1, np.cross(nn, t1)):
      up = nn * 0.6 + np.cross(ax, nn) * 0.4; up /= np.linalg.norm(up); base = len(V)
      V += [c - ax * sz / 2 - up * sz / 2, c + ax * sz / 2 - up * sz / 2, c + ax * sz / 2 + up * sz / 2, c - ax * sz / 2 + up * sz / 2]
      UV += [(u0, v0), (u0 + 0.9 / 4, v0), (u0 + 0.9 / 4, v0 + 0.25), (u0, v0 + 0.25)]; LAYER += [1] * 4; F.append((base, base + 1, base + 2, base + 3))
  roots_all = roots; roots, nrms = roots[:0], nrms[:0]
for i, (r, nn) in enumerate(zip(roots, nrms)):
  layer = i % 3; g = guide(r, nn, layer); n = len(g); col = rng.integers(4)
  for k in range(n):
    tg = g[min(k + 1, n - 1)] - g[max(k - 1, 0)]; tg /= max(np.linalg.norm(tg), 1e-9)
    rad = g[k] - C; side = np.cross(tg, rad); side /= max(np.linalg.norm(side), 1e-9)
    w = WID * (1 - 0.55 * k / (n - 1)) * (0.8 + 0.4 * rng.random()); base = len(V)
    V += [g[k] - side * w / 2, g[k] + side * w / 2]; v = 1 - k / (n - 1)
    UV += [((col + 0.04) * 0.9 / 4, v), ((col + 0.96) * 0.9 / 4, v)]; LAYER += [layer, layer]
    if k: F.append((base - 2, base - 1, base + 1, base))
# scalp layer: hair-coloured skin copy 1 mm out, where hair grows (stops bald patches between cards)
sv = np.nonzero((wH > 0.5))[0]; kv = keep(P[sv], 0.02) > 0.02; sv = sv[kv]; kd = {int(q): float(keep(P[q][None], 0.02)[0]) for q in sv}; sset = set(sv.tolist()); mp = {}
vn = np.array([v.normal[:] for v in body.data.vertices]); vn = (Mw[:3, :3] @ vn.T).T; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
for p in polys:
  if all(q in sset for q in p):
    for q in p:
      if q not in mp: mp[q] = len(V); V.append(P[q] + vn[q] * 0.0012); UV.append((0.94 + 0.05 * rng.random(), 0.05 + 0.93 * kd[q])); LAYER.append(-1)
    F.append(tuple(mp[q] for q in p))
V = np.array(V)
me = bpy.data.meshes.new(ID + '_hair'); me.from_pydata(V.tolist(), [], F); me.update()
uvl = me.uv_layers.new(name='UVMap')
for lp in me.loops: uvl.data[lp.index].uv = UV[lp.vertex_index]
ho = bpy.data.objects.new(ID + '_hair', me); sc.collection.objects.link(ho)
mat = bpy.data.materials.new('hair'); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(tex_path); nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
rd = nt.nodes.new('ShaderNodeMath'); rd.operation = 'ROUND'; nt.links.new(tn.outputs['Alpha'], rd.inputs[0]); nt.links.new(rd.outputs[0], bs.inputs['Alpha'])
bs.inputs['Roughness'].default_value = 0.65; bs.inputs['Specular IOR Level'].default_value = 0.2
try: mat.surface_render_method = 'DITHERED'
except Exception: pass
mat.use_backface_culling = False; me.materials.append(mat)
# ---- skin: Head; long hair below the head joint blends to neck/spine by height
hz = (np.array(arm.matrix_world) @ np.r_[np.array(arm.pose.bones['Head'].head), 1])[2]
for nm in ('Head', 'neck_01', 'spine_03'):
  if nm in arm.pose.bones: ho.vertex_groups.new(name=nm)
for i, p in enumerate(V):
  below = float(np.clip((hz - p[2]) / 0.12, 0, 1)) if STYLE in ('long', 'braid') else 0.0
  ho.vertex_groups['Head'].add([i], 1 - below, 'REPLACE')
  if below > 0 and 'spine_03' in ho.vertex_groups: ho.vertex_groups['spine_03'].add([i], below, 'REPLACE')
ho.parent = arm; md = ho.modifiers.new('arm', 'ARMATURE'); md.object = arm
# ---- gates
hbvh = BVHTree.FromPolygons([Vector(p) for p in V], F)
sp = P[sv[keep(P[sv]) > 0.5]]; hit = 0; th = []   # core scalp (the fade band is meant to thin out)
for p in sp[::max(1, len(sp) // 600)]:
  d = Vector((p - C) / np.linalg.norm(p - C)); far = None; o = Vector(C) + d * (np.linalg.norm(p - C) + 0.0005)
  while True:
    h, _, _, dist = hbvh.ray_cast(o, d, 0.2)
    if h is None: break
    far = h; o = h + d * 0.0003
  if far is not None: hit += 1; th.append((far - Vector(p)).length)
th = np.array(th) if th else np.zeros(1); n_t = len(sp[::max(1, len(sp) // 600)])
roots = roots_all if STYLE == 'coils' else roots
fr = np.nonzero((np.abs(roots[:, 0]) < 0.03) & (roots[:, 1] < np.percentile(roots[:, 1], 10)))[0]
rep.update({'cover': round(hit / max(1, n_t), 3), 'loft_p50_mm': round(float(np.median(th)) * 1000, 1), 'loft_spread_mm': round(float(np.std(th)) * 1000, 1),
            'hairline_below_top_mm': round(float(top - roots[fr, 2].min()) * 1000, 1) if len(fr) else None, 'tris': int(sum(len(f) - 2 for f in F)), 'cards': NC})
lmin = 12 if STYLE in ('long', 'braid') else 8
rep['gates'] = {'cover': rep['cover'] >= 0.95, 'loft': rep['loft_p50_mm'] >= lmin and rep['loft_spread_mm'] >= 2,
                'hairline': rep['hairline_below_top_mm'] is not None and rep['hairline_below_top_mm'] <= 75, 'budget': rep['tris'] <= 14000}
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
for o in bpy.data.objects: o.select_set(o in (arm, ho))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_hair_bl.glb'), export_format='GLB', use_selection=True, export_animations=False)
json.dump(rep, open(os.path.join(OUT, 'hair.json'), 'w'), indent=1)
print('HAIR', ID, rep['verdict'], json.dumps({k: rep[k] for k in ('cover', 'loft_p50_mm', 'loft_spread_mm', 'hairline_below_top_mm', 'tris')}), rep['gates'])
