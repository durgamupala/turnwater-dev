# Curly hair as ringlet clumps, not one shell (Duet, 16 Dec, CPU, flag HAIR_RINGLETS). Wavecairn's real-Ama render
# with HAIR_BREAK still read as one solid block: flat strand cards on a smooth cap read as wire. Real tight curls form
# clumps: each clump a twisted coil a finger thick that hangs from the scalp, many of them shingled over each other,
# their gaps deep and dark, a few single coils springing loose.
# This replaces what you see of the scan's hair shell with geometry ringlets:
#   clumps   tube coils (radius 3.5-6 mm, coil radius 4-7 mm, a turn every 16-26 mm), seeded over the shell's outer
#            surface, each following the hair down the shell (gravity in the surface plane, away from the crown) a few mm
#            under its surface, 5-14 cm long, tapering to a point; they overlap like shingles, so the mass reads as curls
#   loose    a few single curls leaving the mass at 20-50 deg
#   shell    stays as the under-layer, pulled in 6 mm (never into the head) and made matte, so the gaps read as shadow
# Headband (bright texels of the scan texture) is left as it is: no clump starts on it and clumps stop at it.
# Clumps take the colour of the hair's dark texels, a strand-streak texture along each coil, and the bone weights of the
# nearest shell vertex (they move with the head and the spring chains). Points that would enter the body are pushed out.
#   blender -b -P ringlets.py -- IN.glb OUT.glb   env HAIR_RINGLETS_N (300), HAIR_RINGLETS_LOOSE (16), HAIR_RINGLETS_SIDES (5), HAIR_RINGLETS_PER_TURN (5), HAIR_RINGLETS_KEEP (1)
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
N = int(os.environ.get('HAIR_RINGLETS_N', '300')); NL = int(os.environ.get('HAIR_RINGLETS_LOOSE', '16'))
SIDES = int(os.environ.get('HAIR_RINGLETS_SIDES', '5')); PER_TURN = int(os.environ.get('HAIR_RINGLETS_PER_TURN', '5'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
rep = {}
for o in [o for o in ms if 'hair_strands' in o.name]:   # HAIR_BREAK cards: the ringlets replace them
  bpy.data.objects.remove(o, do_unlink=True); rep['dropped_strand_cards'] = True
ms = [o for o in bpy.data.objects if o.type == 'MESH']
def is_hair(o): return any(m and m.name.lower().startswith('hair') and 'band' not in m.name.lower() and 'strand' not in m.name.lower() for m in o.data.materials) or ('hair' in o.name.lower() and 'band' not in o.name.lower() and 'strand' not in o.name.lower())
hairs = [o for o in ms if is_hair(o)]
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices), default=None)
if body is None: body = next((o for o in ms if o.name.lower().startswith('body')), None)   # plain-coloured review builds
if not hairs or body is None:
  print('HAIR_RINGLETS', OUT, json.dumps({'skipped': 'no hair or no body'})); sys.exit(0)
hair = max(hairs, key=lambda o: len(o.data.vertices)); arm = hair.find_armature() or body.find_armature()
rng = np.random.default_rng(11)
hm = hair.data; Hw = hair.matrix_world
bm = bmesh.new(); bm.from_mesh(hm); bm.transform(Hw); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
htree = BVHTree.FromBMesh(bm)
# ---- texture: hair colour and the headband's faces (bright texels)
tex = None; base_rgb = np.array((0.02, 0.015, 0.012))
for m in hm.materials:
  if m and m.use_nodes:
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b and b.inputs['Base Color'].is_linked and b.inputs['Base Color'].links[0].from_node.type == 'TEX_IMAGE': tex = b.inputs['Base Color'].links[0].from_node.image
    elif b: base_rgb = np.array(b.inputs['Base Color'].default_value[:3])
band = np.zeros(len(bm.faces), bool); col = None
uvl = bm.loops.layers.uv.active
if tex is not None and tex.size[0] > 0 and uvl is not None:
  W_, H_ = tex.size; px = np.empty(W_ * H_ * 4, np.float32); tex.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)[:, :, :3]; LW = np.array((0.2126, 0.7152, 0.0722))   # foreach_get: pixels[:] is a Python list of floats (OOM on big maps)
  lum = px @ LW; dark = px[lum < np.percentile(lum, 40)]; col = np.median(dark, 0) if len(dark) else None
  hl = float(np.percentile(lum, 40))
  for f in bm.faces:
    u = np.mean([l[uvl].uv[:] for l in f.loops], 0); x = int(np.clip(u[0] % 1 * W_, 0, W_ - 1)); y = int(np.clip(u[1] % 1 * H_, 0, H_ - 1))
    c = px[y, x]; band[f.index] = (c @ LW) > max(0.25, 3.0 * hl) or (c.max() - c.min()) > 0.18   # bright or coloured cloth, not hair
if col is None: col = np.where(base_rgb <= 0.0031308, base_rgb * 12.92, 1.055 * np.clip(base_rgb, 0, None) ** (1 / 2.4) - 0.055)
rep['band_faces'] = int(band.sum())
# ---- body
Bw = body.matrix_world; Bi = Bw.inverted(); btree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
def push_out(p, clr=0.002):
  loc, nrm, i, d = btree.find_nearest(Bi @ Vector(p))
  if loc is None: return p
  w = np.array((Bw @ loc)[:]); n = np.array((Bw.to_3x3() @ nrm).normalized()[:]); s = (p - w) @ n
  return p + n * (clr - s) if s < clr else p
head_c = np.array((arm.matrix_world @ arm.data.bones['Head'].head_local)[:]) if arm and 'Head' in arm.data.bones else np.mean([v.co[:] for v in bm.verts], 0)
crown = np.array([head_c[0], head_c[1], max(v.co.z for v in bm.verts)])
kd = KDTree(len(bm.verts))
for v in bm.verts: kd.insert(v.co, v.index)
kd.balance()
# outer faces
faces = []; areas = []
for f in bm.faces:
  if band[f.index]: continue
  c = np.array(f.calc_center_median()[:]); n = np.array(f.normal[:]); r = c - head_c; r[2] = max(r[2], 0) if c[2] > head_c[2] else r[2]
  if np.dot(n, c - head_c) <= 0.1 * np.linalg.norm(c - head_c): continue
  faces.append(f); areas.append(f.calc_area())
areas = np.array(areas); zc = np.array([f.calc_center_median().z for f in faces]); zt, zm = zc.max(), np.percentile(zc, 50)
areas_w = areas * (1 + 2.0 * np.clip((zc - zm) / max(1e-6, zt - zm), 0, 1))   # more roots on the crown: clumps flow down, so the top needs its own
cdf = np.cumsum(areas_w) / max(areas_w.sum(), 1e-12); _cdf_unused = np.cumsum(areas) / max(areas.sum(), 1e-12); rep['hair_area_m2'] = round(float(areas.sum()), 4)
def on_shell(p):
  loc, nrm, i, d = htree.find_nearest(Vector(p))
  return np.array(loc[:]), np.array(nrm[:]), i, d
def flow(p, n):
  g = np.array((0, 0, -1.0)); d = g - n * g.dot(n); a = p - crown; a = a - n * a.dot(n)
  t = 0.7 * d / max(1e-6, np.linalg.norm(d)) + 0.3 * a / max(1e-6, np.linalg.norm(a))
  if np.linalg.norm(t) < 1e-6: t = np.cross(n, (1, 0, 0))
  return t / np.linalg.norm(t)
V, F, UV, SRC = [], [], [], []
def coil(guide, R0, rc, pitch, sides=None, per_turn=None, ph=0.0):
  """tube along a coil round the guide polyline; R0 tapers to 25 % at the tip"""
  sides = sides or SIDES; per_turn = per_turn or PER_TURN
  g = np.array(guide); seg = np.linalg.norm(np.diff(g, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)]); L = s[-1]
  if L < 0.02: return False
  ns = max(6, int(L / pitch * per_turn)); ss = np.linspace(0, L, ns)
  P = np.array([np.interp(ss, s, g[:, k]) for k in range(3)]).T
  T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
  up = np.array((0, 0, 1.0)); B1 = np.cross(T, up); bad = np.linalg.norm(B1, axis=1) < 1e-3; B1[bad] = np.cross(T[bad], (1, 0, 0))
  B1 /= np.linalg.norm(B1, axis=1, keepdims=True); B2 = np.cross(T, B1)
  ang = ph + 2 * math.pi * ss / pitch; ramp = np.clip(ss / 0.015, 0, 1)   # the coil opens over the first 1.5 cm from the root
  C = P + (B1 * np.cos(ang)[:, None] + B2 * np.sin(ang)[:, None]) * (rc * ramp)[:, None]
  CT = np.gradient(C, axis=0); CT /= np.linalg.norm(CT, axis=1, keepdims=True) + 1e-9
  N1 = np.cross(CT, up); bad = np.linalg.norm(N1, axis=1) < 1e-3; N1[bad] = np.cross(CT[bad], (1, 0, 0)); N1 /= np.linalg.norm(N1, axis=1, keepdims=True); N2 = np.cross(CT, N1)
  rad = R0 * (1 - 0.75 * (ss / L) ** 1.5)
  base = len(V); src = [kd.find(Vector(p))[1] for p in P]
  for i in range(ns):
    for j in range(sides):
      a = 2 * math.pi * j / sides
      p = C[i] + (N1[i] * math.cos(a) + N2[i] * math.sin(a)) * rad[i]
      V.append(push_out(p)); UV.append((j / sides, ss[i] / 0.06)); SRC.append(src[i])
  for i in range(ns - 1):
    for j in range(sides):
      a_, b_ = base + i * sides + j, base + i * sides + (j + 1) % sides
      F.append((a_, b_, b_ + sides, a_ + sides))
  tip = len(V); V.append(push_out(C[-1] + CT[-1] * rad[-1])); UV.append((0.5, ss[-1] / 0.06 + 0.1)); SRC.append(src[-1])
  for j in range(sides): F.append((base + (ns - 1) * sides + j, base + (ns - 1) * sides + (j + 1) % sides, tip))
  return True
def guide_from(p0, L, inset):
  pts = []; p = p0.copy()
  for k in range(int(L / 0.008)):
    loc, n, fi, d = on_shell(p)
    if d is None or d > 0.02 and k > 0: break   # left the shell's body of hair: hang on a little, then stop
    if fi is not None and band[fi] and k > 0: break
    q = loc - n * inset; pts.append(q); p = q + flow(loc, n) * 0.008 + n * inset
  if len(pts) >= 2:   # past the shell's edge the clump keeps falling for its last 1-2 cm
    t = pts[-1] - pts[-2]; t /= np.linalg.norm(t) + 1e-9; t = 0.5 * t + 0.5 * np.array((0, 0, -1.0)); t /= np.linalg.norm(t)
    for k in range(1, 3): pts.append(pts[-1] + t * 0.008)
  return pts
cnt = {'clumps': 0, 'loose': 0, 'short': 0}
for k in np.searchsorted(cdf, rng.random(N)):
  f = faces[min(k, len(faces) - 1)]; vs = [v.co for v in f.verts]; a, b = rng.random(2)
  if a + b > 1: a, b = 1 - a, 1 - b
  p = np.array((vs[0] + (vs[1] - vs[0]) * a + (vs[-1] - vs[0]) * b)[:])
  g = guide_from(p, rng.uniform(0.05, 0.14), rng.uniform(0.002, 0.006))
  ok = len(g) >= 3 and coil(g, rng.uniform(0.0035, 0.006), rng.uniform(0.004, 0.007), rng.uniform(0.016, 0.026), ph=rng.uniform(0, 6.28))
  cnt['clumps' if ok else 'short'] += 1
for k in np.searchsorted(cdf, rng.random(NL)):
  f = faces[min(k, len(faces) - 1)]; p = np.array(f.calc_center_median()[:]); n = np.array(f.normal[:]); t = flow(p, n)
  out_ = math.radians(rng.uniform(20, 50)); d = t * math.cos(out_) + n * math.sin(out_); L = rng.uniform(0.03, 0.07)
  g = [p + d * L * s + np.array((0, 0, -1.0)) * 0.25 * L * s * s for s in np.linspace(0, 1, 8)]
  cnt['loose'] += coil(g, 0.0016, 0.004, 0.014, sides=4, per_turn=6, ph=rng.uniform(0, 6.28))   # a single curl, not a wire spring
rep.update(cnt)
# ---- mesh, texture, material, weights
me = bpy.data.meshes.new('hair_ringlets'); me.from_pydata([tuple(v) for v in V], [], F); me.update()
uvL = me.uv_layers.new(name='UVMap')
for p in me.polygons:
  for li in p.loop_indices: uvL.data[li].uv = UV[me.loops[li].vertex_index]
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new('hair_ringlets', me); bpy.context.scene.collection.objects.link(ob)
S = 128; xs = np.arange(S); img = np.ones((S * 2, S, 4), np.float32)   # u round the coil, v along it: fine strands
tone = np.ones(S);
for k in range(28):
  cx = rng.uniform(0, S); w = rng.uniform(1.0, 3.0); tone *= 1 - rng.uniform(0.15, 0.45) * np.exp(-((xs - cx + S / 2) % S - S / 2) ** 2 / (2 * w * w))
yy = np.arange(S * 2)[:, None]; wav = 0.92 + 0.08 * np.sin(yy / (S * 2) * 2 * math.pi * 3 + xs[None, :] * 0.2)
img[:, :, :3] = np.clip(col[None, None, :] * (tone[None, :] * wav)[:, :, None] * 1.05, 0, 1)
im = bpy.data.images.new('hair_ringlets_alb', S, S * 2); im.pixels.foreach_set(img.ravel()); im.pack()
m = bpy.data.materials.new('hair_ringlets'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = im; nt.links.new(t_.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.55
if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.35
me.materials.append(m)
for g in hair.vertex_groups: ob.vertex_groups.new(name=g.name)
hv = hm.vertices
for i, s in enumerate(SRC):
  for g in hv[s].groups: ob.vertex_groups[g.group].add([i], g.weight, 'REPLACE')
if arm: ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
# ---- shell: the shadowed under-layer, pulled in 6 mm on hair faces (headband faces stay), matte
if os.environ.get('HAIR_RINGLETS_KEEP', '1') != '0':
  hb = [v for v in hm.vertices if not all(band[f.index] for f in bm.verts[v.index].link_faces)]
  Hi = Hw.inverted(); moved = 0
  for v in hb:
    pw = np.array((Hw @ v.co)[:]); n = np.array((Hw.to_3x3() @ v.normal).normalized()[:]); q = push_out(pw - n * 0.006, 0.0015)
    v.co = Hi @ Vector(q); moved += 1
  rep['shell_pulled_in'] = moved
  for m_ in hm.materials:
    if m_ and m_.use_nodes:
      b_ = next((n for n in m_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
      if b_ is None: continue
      if not b_.inputs['Roughness'].is_linked: b_.inputs['Roughness'].default_value = max(0.85, b_.inputs['Roughness'].default_value)
      if 'Specular IOR Level' in b_.inputs and not b_.inputs['Specular IOR Level'].is_linked: b_.inputs['Specular IOR Level'].default_value = 0.1
      if not b_.inputs['Base Color'].is_linked: b_.inputs['Base Color'].default_value = tuple(x * 0.6 for x in b_.inputs['Base Color'].default_value[:3]) + (1,)   # deep under-layer
else:
  hair.hide_render = True; bpy.data.objects.remove(hair, do_unlink=True); rep['shell'] = 'removed'
rep['verts'] = len(V); rep['tris'] = sum(2 if len(f) == 4 else 1 for f in F)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_image_format='AUTO')
print('HAIR_RINGLETS', OUT, json.dumps(rep))
