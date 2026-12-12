# Nature pipeline, tree generator (Blender, CPU) for species no scan covers (fruit trees first): the tree's form is
# GROWN, the surfaces are photographic.
#   * form: space colonisation (Runions, Lane & Prusinkiewicz 2007): attraction points fill the species' crown
#     envelope; branch tips grow toward the points they are nearest to, with phototropism and gravity per species;
#     branch radii from the pipe model (da Vinci / West-Brown-Enquist: r_parent^a = sum r_child^a, a ~ 2.3-2.5),
#     scaled so the trunk matches the species' measured trunk diameter at breast height
#   * bark: a real Poly Haven bark scan (public/tex/pbr <bark>_d/_n/_arm), UVs in metres so the texel density is real
#   * leaves: cards cut from leaf-sprig photographs (RGBA atlas, 2x2 cells) set on the last branch orders, each sprig
#     facing out of the crown and up toward the light, as real shoots do
#   * output: same node layout as scatter/cards.py (ID_v0_LOD0 / LOD1, leaf material alpha-linked) so plant.py adds
#     fruit, uses, stages and wind exactly as for scanned trees
#   blender -b -P grow.py -- SPECIES.json ID LEAF_ATLAS.png TEX_DIR OUT.glb [seed]
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, ATLAS, TEX, OUT = A[:5]; SEED = int(A[5]) if len(A) > 5 else 1
S = next(p for p in json.load(open(SPEC))['plants'] if p['id'] == ID); G = S['grow']; rng = np.random.default_rng(SEED)
H = S['height_m']; cb = G['crown_base_m']; rx, rz = G['crown_rx_m'], (H - cb) / 2; D = G.get('seg_m', 0.12)
# ---- attraction points: crown envelope (ellipsoid, flattened top for spreading fruit trees), denser toward the shell
# open-grown crowns are not spheres: a few lobes (one per scaffold limb) of different size and height, each hollow
n = G.get('points', 2200); P = []; nl = G.get('lobes', 5)
lob = [(np.array([math.cos(2 * math.pi * k / nl + rng.uniform(-0.4, 0.4)), math.sin(2 * math.pi * k / nl + rng.uniform(-0.4, 0.4)), 0]) * rx * rng.uniform(0.35, 0.6)
        + np.array([0, 0, cb + rz * rng.uniform(0.7, 1.3)]), rng.uniform(0.5, 0.75)) for k in range(nl)] + [(np.array([0, 0, cb + 1.35 * rz]), 0.55)]
while len(P) < n:
  c0, s0 = lob[int(rng.integers(len(lob)))]; q = rng.uniform(-1, 1, 3)
  r = np.linalg.norm(q)
  if r > 1 or (r < G.get('hollow', 0.35) and rng.random() < 0.8): continue   # real crowns are hollow inside (shaded-out shoots die)
  p = c0 + q * np.array([rx * s0, rx * s0 * G.get('ry_scale', 1.0), rz * s0 * 1.1])
  if p[2] > H * G.get('flat_top', 1.0) or p[2] < cb * 0.9 or np.hypot(p[0], p[1] / G.get('ry_scale', 1.0)) > rx: continue
  P.append(p)
P = np.array(P)
# ---- trunk to the crown base, then colonise
nodes = [np.array([0.0, 0.0, 0.0])]; parent = [-1]; lean = rng.normal(0, G.get('trunk_wander', 0.05), 2)
z = 0.0
while z < cb + 0.25 * rz:
  z += D; nodes.append(np.array([lean[0] * z + 0.02 * math.sin(z * 2.1), lean[1] * z + 0.02 * math.cos(z * 1.7), z])); parent.append(len(nodes) - 2)
di, dk = G.get('influence_m', 1.1), G.get('kill_m', 0.22); trop = np.array([0, 0, G.get('tropism', 0.12)]); grav = G.get('gravity', 0.0)
alive = np.ones(len(P), bool)
for it in range(G.get('iters', 260)):
  N = np.array(nodes); ap = P[alive]
  if len(ap) == 0: break
  d2 = ((ap[:, None, :] - N[None, :, :]) ** 2).sum(-1); near = d2.argmin(1); dn = np.sqrt(d2[np.arange(len(ap)), near])
  ok = dn < di
  if not ok.any(): break
  grow = {}
  for a_, j in zip(np.where(ok)[0], near[ok]):
    v = ap[a_] - N[j]; grow.setdefault(j, []).append(v / (np.linalg.norm(v) + 1e-9))
  added = 0
  for j, vs in grow.items():
    v = np.mean(vs, 0) + trop - np.array([0, 0, grav * max(0, (N[j][2] - cb) / (2 * rz))])
    if np.linalg.norm(v) < 1e-6: continue
    v /= np.linalg.norm(v); p = N[j] + D * v
    if any(np.linalg.norm(p - nodes[k]) < 0.3 * D for k in range(max(0, len(nodes) - 400), len(nodes))): continue
    nodes.append(p); parent.append(j); added += 1
  N = np.array(nodes); idx = np.where(alive)[0]
  kd = np.sqrt(((P[idx][:, None, :] - N[None, -max(added, 1):, :]) ** 2).sum(-1)).min(1)
  alive[idx[kd < dk]] = False
  if added == 0: break
N = np.array(nodes); parent = np.array(parent); nn = len(N)
kids = [[] for _ in range(nn)]
for i in range(1, nn): kids[parent[i]].append(i)
# ---- pipe-model radii, scaled to the species' trunk
a = G.get('pipe_exp', 2.4); rtip = G.get('tip_r_m', 0.004); r = np.zeros(nn)
for i in range(nn - 1, -1, -1):
  r[i] = rtip if not kids[i] else sum(r[k] ** a for k in kids[i]) ** (1 / a)
k_ = (G['trunk_d_m'] / 2) / r[min(len(r) - 1, int(1.3 / D))]
r = np.maximum(r * k_, rtip)
# thin-branch and leaf thresholds are given for an apple-sized tree; a big trunk scales every radius up (oak: tips
# 1.5 cm, no node under leaf_r_m -> a bare tree that passed), so they follow the scaled tip radius
SC = float(r.min()) / rtip
# ---- bark tubes along chains (each chain follows its thickest child)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); TILE = G.get('bark_tile_m', 0.9)
def chain_from(i):
  c = [i]
  while kids[c[-1]]: c.append(max(kids[c[-1]], key=lambda k: r[k]))
  return c
starts = [0] + [k for i in range(nn) for k in kids[i] if k != (max(kids[i], key=lambda q: r[q]) if kids[i] else -1)]
leaf_nodes = []; tri_b = 0
for s0 in starts:
  c = chain_from(s0); pts = ([parent[s0]] if parent[s0] >= 0 else []) + c
  pts = [p_ for p_ in pts if r[p_] >= SC * G.get('min_branch_r_m', 0.006) or p_ == pts[0]]
  if len(pts) < 2: continue
  K = 10 if r[pts[0]] > 0.06 else 7 if r[pts[0]] > 0.02 else 5
  ring_prev = None; vacc = 0.0; up = Vector((1, 0, 0)) if abs(float(N[pts[-1]][0] - N[pts[0]][0])) < 0.7 * float(np.linalg.norm(N[pts[-1]] - N[pts[0]]) + 1e-9) else Vector((0, 0, 1))
  for m_, p_ in enumerate(pts):
    t = Vector(N[pts[min(m_ + 1, len(pts) - 1)]] - N[pts[max(m_ - 1, 0)]]).normalized()
    # parallel transport: carry the previous ring's x across, minus its component along the new tangent (a frame
    # rebuilt from a swapped 'up' each step turned the trunk into a screw thread)
    x = up - t * up.dot(t)
    if x.length < 1e-4: x = t.orthogonal()
    x = x.normalized(); y = t.cross(x); up = x
    rr = float(r[p_]) * (1.25 if p_ == 0 else 1.0)
    ring = [bm.verts.new(Vector(N[p_]) + rr * (math.cos(2 * math.pi * q / K) * x + math.sin(2 * math.pi * q / K) * y)) for q in range(K)]
    if m_: vacc += float(np.linalg.norm(N[p_] - N[pts[m_ - 1]]))
    if ring_prev:
      circ = 2 * math.pi * rr
      for q in range(K):
        f = bm.faces.new((ring_prev[0][q], ring_prev[0][(q + 1) % K], ring[(q + 1) % K], ring[q])); tri_b += 2
        for lo, (uu, vv) in zip(f.loops, ((q / K, ring_prev[1]), ((q + 1) / K, ring_prev[1]), ((q + 1) / K, vacc), (q / K, vacc))):
          lo[uvl].uv = (uu * max(circ, 0.05) / TILE, vv / TILE)
    ring_prev = (ring, vacc)
for i in range(nn):   # sprigs sit on the last two branch orders (thin, outer)
  if r[i] < SC * G.get('leaf_r_m', 0.012) and N[i][2] > cb * 0.8: leaf_nodes.append(i)
bark = bpy.data.objects.new(ID + '_bark', bpy.data.meshes.new('bark')); bm.to_mesh(bark.data); bm.free(); bpy.context.scene.collection.objects.link(bark)
def pbr(name, base, alpha=False):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(base if alpha else os.path.join(TEX, base + '_d.webp')); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
  if alpha:
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
    b.inputs['Roughness'].default_value = 0.55; b.inputs['Subsurface Weight'].default_value = 0.0
  else:
    for suf, cs in (('_n', 'Non-Color'), ('_arm', 'Non-Color')):
      tt = nt.nodes.new('ShaderNodeTexImage'); tt.image = bpy.data.images.load(os.path.join(TEX, base + suf + '.webp')); tt.image.colorspace_settings.name = cs
      if suf == '_n': nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tt.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
      else: sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tt.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness'])
  return m
def bark_tint(m, T):
  """recolour a bark scan to a species whose bark no scan has (silver birch: no birch bark on Poly Haven, 12 Dec p52
  birch came out brown). Keeps the scan's light/dark relief, moves its mean to T['srgb'] (linear-correct), and paints
  T['lenticels'] dark dashes stretched around the trunk (image x = around, y = along)"""
  t = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.filepath.endswith('_d.webp'))
  im = t.image; w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
  lin = np.where(px[..., :3] <= 0.04045, px[..., :3] / 12.92, ((px[..., :3] + 0.055) / 1.055) ** 2.4)
  lum = lin @ np.array([0.2126, 0.7152, 0.0722]); rel = lum / max(1e-6, float(lum.mean()))
  rel = 1 + (rel - 1) * T.get('relief', 0.5)   # a pale bark shows its relief much less than a dark one
  tgt = (np.array(T['srgb'], np.float32) / 255.0); tgt = np.where(tgt <= 0.04045, tgt / 12.92, ((tgt + 0.055) / 1.055) ** 2.4)
  out = rel[..., None] * tgt[None, None, :]
  rng = np.random.default_rng(3); n = int(T.get('lenticels', 0) * w * h / 65536.0)
  for _ in range(n):   # dark horizontal dashes, 2-12% of the tile wide, a few px tall, soft edges
    cx, cy = rng.integers(0, w), rng.integers(0, h); hw = int(rng.uniform(0.02, 0.12) * w / 2); hh = max(1, int(rng.uniform(0.002, 0.006) * h))
    xs = (np.arange(cx - hw, cx + hw) % w); ys = (np.arange(cy - hh, cy + hh) % h)
    fx = 1 - np.abs(np.linspace(-1, 1, len(xs))) ** 2; dark = rng.uniform(0.12, 0.3)
    out[np.ix_(ys, xs)] *= (1 - (1 - dark) * fx)[None, :, None]
  out = np.clip(out, 0, 1); sr = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
  px[..., :3] = sr; ni = bpy.data.images.new(im.name + '_tint', w, h); ni.pixels.foreach_set(px.ravel())
  ni.filepath_raw = '/tmp/%s_bark_tint.png' % ID; ni.file_format = 'PNG'; ni.save(); t.image = ni; ni.pack()
  print('BARK_TINT', json.dumps({'srgb': T['srgb'], 'lenticels': n, 'mean_lin': round(float((out @ np.array([0.2126, 0.7152, 0.0722])).mean()), 3)}))
_bm = pbr('bark_' + G['bark'], G['bark'])
if G.get('bark_tint'): bark_tint(_bm, G['bark_tint'])
bark.data.materials.append(_bm)
# ---- leaf sprig cards
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); L = G.get('sprig_m', 0.3); ctr = np.array([0, 0, cb + rz]); cells = G.get('atlas_cells', 2)
per = G.get('sprigs_per_node', 1.0); tri_l = 0
for i in leaf_nodes:
  for _ in range(int(per) + (1 if rng.random() < per % 1 else 0)):
    p = N[i]; t = Vector(N[i] - N[parent[i]]).normalized() if parent[i] >= 0 else Vector((0, 0, 1))
    out = Vector(p - ctr); out.z *= 0.5; out = out.normalized()
    nrm = (out * 0.6 + Vector((0, 0, 1)) * 0.6 + Vector([float(x) for x in rng.normal(0, 0.35, 3)])).normalized()   # faces out and up to the light
    ax = (t - nrm * t.dot(nrm)); ax = ax.normalized() if ax.length > 1e-4 else nrm.orthogonal().normalized()
    side = nrm.cross(ax).normalized(); s = float(L * rng.uniform(0.8, 1.2))
    base = Vector(p) - ax * s * 0.1
    vs = [bm.verts.new(base + side * (-s / 2)), bm.verts.new(base + side * (s / 2)), bm.verts.new(base + side * (s / 2) + ax * s), bm.verts.new(base + side * (-s / 2) + ax * s)]
    f = bm.faces.new(vs); tri_l += 2; c = int(rng.integers(cells * cells)); cu, cv = (c % cells) / cells, (c // cells) / cells
    for lo, (uu, vv) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lo[uvl].uv = (cu + uu / cells, cv + vv / cells)
lv = bpy.data.objects.new(ID + '_leaves', bpy.data.meshes.new('leaves')); bm.to_mesh(lv.data); bm.free(); bpy.context.scene.collection.objects.link(lv)
lv.data.materials.append(pbr(ID + '_leaves', ATLAS, alpha=True))
# ---- LOD0 = all; LOD1 = thick branches only + every second sprig scaled up 1.4x
def join(objs, name):
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o
b1 = bark.copy(); b1.data = bark.data.copy(); bpy.context.scene.collection.objects.link(b1)
dm = b1.modifiers.new('d', 'DECIMATE'); dm.ratio = 0.25; bpy.context.view_layer.objects.active = b1; bpy.ops.object.modifier_apply(modifier='d')
l1 = lv.copy(); l1.data = lv.data.copy(); bpy.context.scene.collection.objects.link(l1)
bm = bmesh.new(); bm.from_mesh(l1.data); fs = list(bm.faces)
bmesh.ops.delete(bm, geom=fs[1::2], context='FACES')
for f in bm.faces:
  c = f.calc_center_median()
  for v in f.verts: v.co = c + (v.co - c) * 1.4
bm.to_mesh(l1.data); bm.free()
l0 = join([bark, lv], ID + '_v0_LOD0'); l1 = join([b1, l1], ID + '_v0_LOD1')
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
for o in bpy.context.scene.objects: o.select_set(o in (l0, l1))
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB')
print('GROW', json.dumps({'id': ID, 'nodes': nn, 'iters': it, 'trunk_r': round(float(r[0]), 3), 'leaf_nodes': len(leaf_nodes), 'bark_tris': tri_b, 'leaf_tris': tri_l, 'lod_tris': [tris(l0), tris(l1)], 'height': round(float(N[:, 2].max()), 2)}))
