# Hair that reads as hair, not a helmet (Duet, 15 Dec, CPU, flag HAIR_BREAK). Ama's W hair is the scan person's own
# hair surface (scan_hair.py): one closed shell, so its outline is a smooth cap and its edge at the brow is a cut line.
# Real hair is never one surface: the outline breaks into clumps, the clumps into strands, a few hairs stray out of the
# mass, and the hairline is a soft gradient of finer, shorter hairs into the skin.
# This lays alpha-cut strand cards over the existing hair mesh (shell or cards), at four scales:
#   clumps     wide cards (8-14 mm) lying along the hair, 25-60 mm, coiled for curly hair
#   strands    narrow cards (1.5-3 mm), 15-45 mm, many, in and over the clumps
#   flyaways   very fine single hairs (0.5 mm) leaving the surface at 25-60 deg, 25-70 mm, curving
#   hairline   short fine cards (5-12 mm) rooted on the shell's front and side edge, laid down onto the skin
# Each card flows down the hair (gravity in the surface plane, away from the crown), sits 0.5-2 mm off the surface,
# takes the hair's own colour (dark texels of its albedo, else its BSDF colour) with strand-by-strand variation, and the
# weights of the nearest hair vertex (it moves with the head and any spring chains). Cards that would enter the body
# are dropped. Original procedural atlas (no photo textures).
#   blender -b -P hair_break.py -- IN.glb OUT.glb [--curl 1.0] [--density 1.0]    (env HAIR_CURL, HAIR_DENSITY)
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
CURL = float(opt('--curl', os.environ.get('HAIR_CURL', '1.0'))); DEN = float(opt('--density', os.environ.get('HAIR_DENSITY', '1.0'))); IN, OUT = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
def is_hair(o): return any(m and m.name.lower().startswith('hair') and 'band' not in m.name.lower() for m in o.data.materials) or ('hair' in o.name.lower() and 'band' not in o.name.lower())
hairs = [o for o in ms if is_hair(o)]
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices), default=None)
if not hairs or body is None: print('HAIR_BREAK', OUT, json.dumps({'skipped': 'no hair or no body'})); sys.exit(0)
hair = max(hairs, key=lambda o: len(o.data.vertices)); arm = hair.find_armature() or body.find_armature()
rng = np.random.default_rng(5)
# ---- hair surface and colour
hm = hair.data; Hw = hair.matrix_world
bm = bmesh.new(); bm.from_mesh(hm); bm.transform(Hw); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
tex = None
for m in hm.materials:
  if m and m.use_nodes:
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b and b.inputs['Base Color'].is_linked and b.inputs['Base Color'].links[0].from_node.type == 'TEX_IMAGE': tex = b.inputs['Base Color'].links[0].from_node.image
    if b: base_rgb = np.array(b.inputs['Base Color'].default_value[:3])
col = None
if tex is not None and tex.size[0] > 0:
  px = np.array(tex.pixels[:], np.float32).reshape(-1, 4)[:, :3]; lum = px @ np.array((0.2126, 0.7152, 0.0722))
  dark = px[lum < np.percentile(lum, 40)]
  if len(dark): col = np.median(dark, 0)   # sRGB-ish texel values
  if col is not None and float(col @ np.array((0.2126, 0.7152, 0.0722))) > 0.5: col = None   # a pale strand mask tinted elsewhere (groom cards): not the hair colour
if col is None:
  c = np.array(os.environ.get('HAIR_RGB', '').split(','), float) if os.environ.get('HAIR_RGB') else base_rgb   # linear, as cast.json hair rgb
  col = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - 0.055)   # linear -> sRGB
# outer faces only: a shell's inside, and card backs, face the head
Bw = body.matrix_world; tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
Bi = Bw.inverted()
def inside(p):   # p world; closest body point with its normal
  loc, nrm, i, d = tree.find_nearest(Bi @ Vector(p))
  if loc is None: return False, 1
  w = Bw @ loc; n = (Bw.to_3x3() @ nrm).normalized(); return (Vector(p) - w).dot(n) < -0.001, (Vector(p) - w).length
head_c = np.array((arm.matrix_world @ arm.data.bones['Head'].head_local)[:]) if 'Head' in arm.data.bones else np.array(bm.verts[0].co[:])
crown = np.array([head_c[0], head_c[1] + 0.01, max(v.co.z for v in bm.verts)])
faces = []; areas = []
for f in bm.faces:
  c = np.array(f.calc_center_median()[:]); n = np.array(f.normal[:])
  if np.dot(n, c - head_c) <= 0.1 * np.linalg.norm(c - head_c): continue   # inward-facing
  faces.append(f); areas.append(f.calc_area())
areas = np.array(areas); total = float(areas.sum()); cdf = np.cumsum(areas) / max(total, 1e-12)
def sample(n):
  out = []
  for k in np.searchsorted(cdf, rng.random(n)):
    f = faces[min(k, len(faces) - 1)]; vs = [v.co for v in f.verts]; a, b = rng.random(2)
    if a + b > 1: a, b = 1 - a, 1 - b
    p = vs[0] + (vs[1] - vs[0]) * a + (vs[-1] - vs[0]) * b; out.append((np.array(p[:]), np.array(f.normal[:]), f.verts[0].index))
  return out
def flow(p, n):   # down the hair: gravity in the surface plane, blended with away-from-crown
  g = np.array((0, 0, -1.0)); d = g - n * g.dot(n); a = (p - crown); a = a - n * a.dot(n)
  t = 0.6 * d / max(1e-6, np.linalg.norm(d)) + 0.4 * a / max(1e-6, np.linalg.norm(a))
  if np.linalg.norm(t) < 1e-6: t = np.cross(n, (1, 0, 0))
  return t / np.linalg.norm(t)
# ---- cards
V, Fc, UV, SRC = [], [], [], []
def card(p, n, t, L, w, lift, out_ang=0.0, coil_r=0.0, coil_turns=0.0, seg=5, atlas=0, src=0):
  b = np.cross(n, t); b /= max(1e-9, np.linalg.norm(b))
  dirv = math.cos(out_ang) * t + math.sin(out_ang) * n
  pts = []
  for i in range(seg + 1):
    s = i / seg; q = p + n * lift + dirv * L * s + n * (0.15 * L * s * s * (1 if out_ang else 0.25))
    if coil_r:
      ph = 2 * math.pi * coil_turns * s + rng.random() * 0.2; q = q + (b * math.cos(ph) + n * math.sin(ph) * 0.6) * coil_r * min(1, s * 3)
    pts.append(q)
  # drop the card if any point enters the body
  for q in pts[1:]:
    if inside(q)[0]: return False
  base = len(V); u0 = (atlas % 4) / 4
  for i, q in enumerate(pts):
    s = i / seg; ww = w * (1 - 0.75 * s)
    V.extend([q - b * ww / 2, q + b * ww / 2]); UV.extend([(u0 + 0.01, s), (u0 + 0.24, s)]); SRC.extend([src, src])
  for i in range(seg):
    a_ = base + 2 * i; Fc.append((a_, a_ + 1, a_ + 3, a_ + 2))
  return True
is_cards = any(m_ and m_.use_nodes and any(l.to_socket.name == 'Alpha' for l in m_.node_tree.links) for m_ in hair.data.materials)
if not faces or is_cards:   # card hair (cards.py / groom.py) has no outward shell: its silhouette is broken already, leave it as it is
  print('HAIR_BREAK', OUT, json.dumps({'hair_mesh': hair.name, 'skipped': 'card hair (alpha-cut cards): silhouette already broken' if is_cards else 'no outward shell faces'}))
  bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO'); sys.exit(0)
rep = {'hair_mesh': hair.name, 'hair_srgb': [round(float(x), 3) for x in col], 'outer_faces': len(faces), 'area_cm2': round(total * 1e4, 1)}
dens = DEN * min(1.5, total / 0.06)   # counts scale with hair area (0.06 m2 ~ a full head), capped: card hair counts both faces
cnt = {'clumps': 0, 'strands': 0, 'flyaways': 0, 'hairline': 0}; dropped = 0
for p, n, vi in sample(int(380 * dens)):
  t = flow(p, n); ok = card(p, n, t, rng.uniform(0.025, 0.06), rng.uniform(0.006, 0.010), rng.uniform(0.0008, 0.002), coil_r=0.004 * CURL, coil_turns=rng.uniform(1.0, 2.2) * CURL, atlas=0, src=vi)
  cnt['clumps'] += ok; dropped += not ok
for p, n, vi in sample(int(1400 * dens)):
  t = flow(p, n); t = t + np.cross(n, t) * rng.normal(0, 0.25); t /= np.linalg.norm(t)
  ok = card(p, n, t, rng.uniform(0.015, 0.045), rng.uniform(0.0015, 0.003), rng.uniform(0.0015, 0.004), coil_r=0.0025 * CURL, coil_turns=rng.uniform(1.2, 2.8) * CURL, atlas=1 + int(rng.random() * 2), src=vi)
  cnt['strands'] += ok; dropped += not ok
for p, n, vi in sample(int(70 * dens)):
  t = flow(p, n); ok = card(p, n, t, rng.uniform(0.025, 0.07), 0.0006, 0.002, out_ang=math.radians(rng.uniform(25, 60)), coil_r=0.005 * CURL, coil_turns=rng.uniform(0.6, 1.6), seg=7, atlas=3, src=vi)
  cnt['flyaways'] += ok; dropped += not ok
# hairline: the shell's open edge in front and at the sides (a card mesh has no clean edge: use its lowest front faces)
edge = [e for e in bm.edges if e.is_boundary]
if edge:
  E = [(np.array(((e.verts[0].co + e.verts[1].co) / 2)[:]), e.verts[0].index) for e in edge]
else:
  vz = sorted(bm.verts, key=lambda v: v.co.z); E = [(np.array(v.co[:]), v.index) for v in vz[:len(vz) // 12]]
E = [(p, i) for p, i in E if p[2] > head_c[2] - 0.02 and p[1] < head_c[1] + 0.03]   # front and sides, above the ears' middle
for k in range(int(300 * DEN)) if E else []:
  p, vi = E[rng.integers(len(E))]; n = p - head_c; n /= np.linalg.norm(n)
  t = np.array((0, 0, -1.0)) - n * (-n[2]); t = 0.7 * t / max(1e-6, np.linalg.norm(t)) + 0.3 * np.cross(n, (0, 0, 1)) * rng.choice((-1, 1)); t /= np.linalg.norm(t)
  ok = card(p + n * 0.001, n, t, rng.uniform(0.005, 0.012), rng.uniform(0.001, 0.002), 0.0006, coil_r=0.0012 * CURL, coil_turns=0.8, seg=3, atlas=3, src=vi)
  cnt['hairline'] += ok; dropped += not ok
rep.update(cnt); rep['dropped_inside_body'] = dropped
# ---- mesh, atlas, material, weights
me = bpy.data.meshes.new('hair_strands'); me.from_pydata([tuple(v) for v in V], [], Fc); me.update()
uvl = me.uv_layers.new(name='UVMap')
for p in me.polygons:
  for li in p.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
ob = bpy.data.objects.new('hair_strands', me); bpy.context.scene.collection.objects.link(ob)
S = 512; img = np.zeros((S, S, 4), np.float32); xs = np.arange(S)
for a, (nst, wpx) in enumerate(((16, 8.0), (7, 6.0), (6, 7.0), (1, 3.5))):   # 4 columns: clump, strand A, strand B, single hair
  x0 = a * S // 4; wcol = S // 4
  for k in range(nst):
    # each strand starts and ends at its own height, so a card has no straight root or tip edge (read as tiles)
    cx = x0 + 8 + (wcol - 16) * (k + 0.5) / nst + rng.normal(0, 3); wob = rng.uniform(0, 6.28)
    y0, y1 = int(S * rng.uniform(0, 0.3)), int(S * rng.uniform(0.6, 1.0)); w0 = wpx * (0.6 + 0.8 * rng.random()); tone = rng.uniform(0.55, 0.9)   # at or under the matted shell's tone: lighter cards read as grey shards (15 Dec)
    for y in range(y0, y1):
      s = (y - y0) / max(1, y1 - y0); x = cx + 2.5 * math.sin(s * 9 + wob); wd = w0 * (1 - 0.8 * s)
      d = np.abs(xs[x0:x0 + wcol] - x); al = np.clip(1.4 - d / max(0.6, wd / 2), 0, 1) * min(1, s * 8) * (1 - s ** 3)
      sel = al > img[y, x0:x0 + wcol, 3]
      img[y, x0:x0 + wcol][sel, :3] = np.clip(col * tone * (0.85 + 0.2 * s), 0, 1); img[y, x0:x0 + wcol][sel, 3] = al[sel]
im = bpy.data.images.new('hair_strands_atlas', S, S, alpha=True); im.pixels.foreach_set(img.ravel()); im.pack()
m = bpy.data.materials.new('hair_strands'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = im; nt.links.new(t_.outputs['Color'], b.inputs['Base Color'])
gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.3   # glTF alphaMode MASK
nt.links.new(t_.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.7
if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value = 0.3   # flat cards facing the sky caught a sheet of sky sheen
try: m.surface_render_method = 'DITHERED'
except Exception: pass
m.use_backface_culling = False; me.materials.append(m)
# the shell under the cards becomes the deep, shadowed under-layer of the hair: matte and a little darker, so its smooth
# cap stops catching one broad highlight (the helmet read)
for m_ in hm.materials:
  if m_ and m_.use_nodes:
    b_ = next((n for n in m_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b_ is None: continue
    if not b_.inputs['Roughness'].is_linked: b_.inputs['Roughness'].default_value = max(0.8, b_.inputs['Roughness'].default_value)
    if 'Specular IOR Level' in b_.inputs and not b_.inputs['Specular IOR Level'].is_linked: b_.inputs['Specular IOR Level'].default_value = 0.15
    if not b_.inputs['Base Color'].is_linked: b_.inputs['Base Color'].default_value = tuple(x * 0.7 for x in b_.inputs['Base Color'].default_value[:3]) + (1,)
    rep['shell_matte'] = m_.name
for g in hair.vertex_groups: ob.vertex_groups.new(name=g.name)
hv = hm.vertices
for i, s in enumerate(SRC):
  for g in hv[s].groups: ob.vertex_groups[g.group].add([i], g.weight, 'REPLACE')
ob.parent = arm; ob.matrix_parent_inverse = arm.matrix_world.inverted(); md = ob.modifiers.new('Armature', 'ARMATURE'); md.object = arm
rep['verts'] = len(V); rep['tris'] = 2 * len(Fc)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_image_format='AUTO')
print('HAIR_BREAK', OUT, json.dumps(rep))
