# Strand curls over scanned hair (owner 15 Dec, marked image: "hair is like lump, not each hair separate"; "no
# differentiation seen in hair, cloth and hair"). The scan-hair shell (hair/scan_hair.py) has the right volume and
# outline but reads as one solid mass. Here ringlets (helical tubes, each a separate strand bundle with its own
# radius, pitch, length and phase) are grown from roots sampled over the shell, hanging along the surface with
# gravity, so the silhouette and the light break up into separate curls. The shell stays underneath, shrunk and
# darkened, as the dense inner volume (no scalp shows through gaps). Roots on the headband (bright, coloured texels)
# are skipped, so the band stays clear between the curls. Ringlets take the shell's skin weights (Head + spring chains),
# so they move with the head and the hair springs.
#   blender -b -P strand_curls.py -- FIGURE.glb OUT.glb [--n 1800] [--seed 7]
# FIGURE: rigged glb with a mesh whose name contains 'hair' (scan hair) and an armature.
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
N = int(opt('--n', '1800')); SEED = int(opt('--seed', '7'))
FIG, OUT = A[:2]
rng = random.Random(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG); sc = bpy.context.scene
hair = max((o for o in bpy.data.objects if o.type == 'MESH' and 'hair' in o.name.lower()), key=lambda o: len(o.data.vertices))
arm = hair.find_armature() or next(o for o in bpy.data.objects if o.type == 'ARMATURE')
me = hair.data; Mw = hair.matrix_world
# hair colour texture (to skip the headband)
img = None
for m in me.materials:
  if m and m.use_nodes:
    for n in m.node_tree.nodes:
      if n.type == 'TEX_IMAGE' and n.image: img = n.image; break
IW, IH = img.size if img else (1, 1); IMG = np.array(img.pixels[:], np.float32).reshape(IH, IW, -1)[..., :3] if img else None
uvl = me.uv_layers.active.data if me.uv_layers else None
def face_col(p):
  if IMG is None or uvl is None: return (0.05, 0.04, 0.03)
  u = sum((Vector(uvl[li].uv) for li in p.loop_indices), Vector((0, 0))) / p.loop_total
  x = min(IW - 1, max(0, int(u.x * IW))); y = min(IH - 1, max(0, int(u.y * IH))); return tuple(IMG[y, x])
# roots: area-weighted faces, outward-facing (normal away from the head centre)
head_c = arm.matrix_world @ arm.data.bones['Head' if 'Head' in arm.data.bones else 'head'].head_local
polys = list(me.polygons); area = np.array([p.area for p in polys]); cols = [face_col(p) for p in polys]
band = np.array([(max(c) - min(c)) > 0.12 and max(c) > 0.18 for c in cols])   # coloured, bright = headband/scarf
cen = [Mw @ p.center for p in polys]; nrm = [(Mw.to_3x3() @ p.normal).normalized() for p in polys]
out = np.array([nrm[i].dot((cen[i] - head_c).normalized()) > 0.1 for i in range(len(polys))])
# keep roots away from the band (2.5 cm) so curls from beside it do not bury it
bc = [cen[i] for i in np.nonzero(band)[0]]
if bc:
  from mathutils.kdtree import KDTree
  kd = KDTree(len(bc))
  for i, c in enumerate(bc): kd.insert(c, i)
  kd.balance(); near_band = np.array([kd.find(cen[i])[2] < float(os.environ.get('BAND_CLEAR', '0.035')) for i in range(len(polys))])
else: near_band = np.zeros(len(polys), bool)
# no curls from the front of the head above the brow (they hung over the forehead like a fringe, and buried the band):
# the game skeleton faces -Y at rest
fw = (arm.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
front = np.array([(cen[i] - head_c).normalized().dot(fw) > float(os.environ.get('FRONT_COS', '0.35')) for i in range(len(polys))])
okf = out & ~band & ~near_band & ~front
w = area * okf; w = w / w.sum()
picks = np.random.default_rng(SEED).choice(len(polys), size=N, p=w)
bvh = BVHTree.FromPolygons([Mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in polys])
# ringlet parameters (type 3B/3C curls: 4-7 mm ringlet radius, ~10 mm pitch)
SIDES = int(os.environ.get('CURL_SIDES', '6')); PER_TURN = int(os.environ.get('CURL_PER_TURN', '12'))
verts = []; faces = []; vcol = []
g = Vector((0, 0, -1))
for k, fi in enumerate(picks):
  p = polys[fi]
  # random point on the face (fan triangles)
  vs = [Mw @ me.vertices[v].co for v in p.vertices]; t_ = rng.randrange(len(vs) - 2)
  a_, b_ = rng.random(), rng.random()
  if a_ + b_ > 1: a_, b_ = 1 - a_, 1 - b_
  root = vs[0] + (vs[t_ + 1] - vs[0]) * a_ + (vs[t_ + 2] - vs[0]) * b_
  n = nrm[fi]
  t = g - n * g.dot(n)
  if t.length < 0.2: t = n.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0))).normalized()
  t.normalize(); bdir = t.cross(n).normalized()
  # a ringlet is a BUNDLE of hairs, 2-3.5 mm thick (1 mm tubes read as wire springs close up, 15 Dec)
  # loose S-ringlets that HANG (axis turns from the surface tangent toward straight down along the length)
  L = rng.uniform(float(os.environ.get('CURL_LMIN', '0.07')), float(os.environ.get('CURL_LMAX', '0.15'))); R = rng.uniform(0.004, 0.007); pitch = rng.uniform(0.014, 0.020); ph = rng.uniform(0, 2 * math.pi)
  tube = rng.uniform(float(os.environ.get('TUBE_MIN_MM', '3.2')), float(os.environ.get('TUBE_MAX_MM', '4.6'))) / 2000; lift = rng.uniform(0.002, 0.006)
  turns = L / pitch; npts = max(6, int(turns * PER_TURN))
  pts = []; rad = []
  for j in range(npts + 1):
    s = j / npts; along = L * s
    # the axis follows the shell surface: step along t, then snap to the surface + a lift that grows a little toward the tip
    ax = root + t * along
    hit = bvh.find_nearest(ax)
    if hit[0] is not None and (ax - hit[0]).length < 0.03:   # near the volume: ride its surface; past its edge: hang free
      ax = hit[0] + (hit[1] if hit[1].dot(n) > 0 else -hit[1]) * (lift + R)
    else:
      ax = ax + g * (along * 0.3)
    th = ph + 2 * math.pi * along / pitch
    r_ = R * (0.6 + 0.4 * min(1.0, s * 4))   # tight at the root, open further down
    pts.append(ax + (n * math.cos(th) + bdir * math.sin(th)) * r_); rad.append(tube * (1 - 0.6 * s))
  base = len(verts)
  for j, c in enumerate(pts):
    d = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
    u = d.cross(n); u = u.normalized() if u.length > 1e-6 else bdir; v_ = d.cross(u).normalized()
    for q in range(SIDES):
      an = 2 * math.pi * q / SIDES; verts.append(c + (u * math.cos(an) + v_ * math.sin(an)) * rad[j])
  for j in range(len(pts) - 1):
    for q in range(SIDES):
      a0 = base + j * SIDES + q; a1 = base + j * SIDES + (q + 1) % SIDES
      faces.append((a0, a1, a1 + SIDES, a0 + SIDES))
  tone = rng.uniform(0.75, 1.25); vcol.append(tone)
mesh = bpy.data.meshes.new('curls'); mesh.from_pydata([tuple(v) for v in verts], [], faces); mesh.update()
co = bpy.data.objects.new('ama_hair_curls', mesh); sc.collection.objects.link(co)
# material: separate glossy dark hair (distinct from matte cloth and the coloured band)
mt = bpy.data.materials.new('hair_curls'); mt.use_nodes = True; bs = mt.node_tree.nodes['Principled BSDF']
hc = [float(x) for x in os.environ.get('CURL_RGB', '0.018,0.013,0.010').split(',')]
bs.inputs['Base Color'].default_value = (*hc, 1); bs.inputs['Roughness'].default_value = float(os.environ.get('CURL_ROUGH', '0.55'))
if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.35
if 'Coat Weight' in bs.inputs: bs.inputs['Coat Weight'].default_value = 0.0
mesh.materials.append(mt)
for f in mesh.polygons: f.use_smooth = True
# the scan shell becomes the inner volume: 3 mm inward, darker, rougher
# (the band's own faces instead come OUT a little, so it sits on top of the curls around it)
bandv = set(v for i in np.nonzero(band)[0] for v in polys[i].vertices)
bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); bm.verts.ensure_lookup_table()
for v in bm.verts:
  v.co += v.normal * (float(os.environ.get('BAND_OUT_MM', '5')) if v.index in bandv else -float(os.environ.get('SHELL_IN_MM', '3'))) / 1000
bm.to_mesh(me); bm.free()
for m in me.materials:
  if m and m.use_nodes:
    for n in m.node_tree.nodes:
      if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = 0.75
# weights from the shell (Head + spring chains), then bind to the armature
for vg in hair.vertex_groups: co.vertex_groups.new(name=vg.name)
dt = co.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = hair; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
for o in bpy.data.objects: o.select_set(o is co)
bpy.context.view_layer.objects.active = co; bpy.ops.object.modifier_apply(modifier='dt')
co.parent = arm; co.matrix_parent_inverse = arm.matrix_world.inverted(); am = co.modifiers.new('arm', 'ARMATURE'); am.object = arm
for o in [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) < 200]: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_image_format='JPEG', export_jpeg_quality=92, export_animations=False)
print('STRAND_CURLS', OUT, json.dumps({'ringlets': N, 'verts': len(verts), 'tris': 2 * len(faces), 'band_faces': int(band.sum()), 'root_faces': int(okf.sum())}))
