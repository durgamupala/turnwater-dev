# Year 0 people of Veyra: real human bodies (MPFB 2 / MakeHuman CC0 base), lightly stylised: smooth skin with
# subsurface light, no photo textures. Clothing is grown from the body's own surface (so it bends with the
# skeleton): a hide tunic with sleeves to the elbow, leg wraps, foot wraps, and a deep hood, wrap skirt.
# Animations are hand-keyed loops on MPFB's game-engine rig: idle, walk, run, point, cheer, brace.
#   /tmp/bpyenv/bin/python tools/art/people.py VARIANT public/models/people_VARIANT.glb [preview.png]
#   VARIANT: man | woman | elder
import bpy, bmesh, sys, importlib, addon_utils, math, os
from mathutils import Vector, Euler, noise

VAR = [a for a in sys.argv if a in ('man', 'woman', 'elder')][0]
args = [a for a in sys.argv if a.endswith('.glb') or a.endswith('.png')]
OUT = args[0]; PREVIEW = args[1] if len(args) > 1 else None
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True, persistent=True)
def imp(pkg, key):
  for m in list(sys.modules):
    if m.endswith(pkg): return getattr(importlib.import_module(m), key)
  raise ValueError(pkg)
HS = imp("mpfb.services.humanservice", "HumanService"); TS = imp("mpfb.services.targetservice", "TargetService")
HP = imp("mpfb.entities.objectproperties", "HumanObjectProperties")
for o in list(bpy.data.objects): bpy.data.objects.remove(o)

MACROS = {
  'man':   {"gender": 1.0, "age": 0.42, "muscle": 0.62, "weight": 0.48, "height": 0.55, "proportions": 0.6, "african": 0.35, "asian": 0.35, "caucasian": 0.3},
  'woman': {"gender": 0.0, "age": 0.38, "muscle": 0.55, "weight": 0.44, "height": 0.45, "proportions": 0.65, "african": 0.45, "asian": 0.25, "caucasian": 0.3},
  'elder': {"gender": 0.8, "age": 0.85, "muscle": 0.4, "weight": 0.5, "height": 0.42, "proportions": 0.5, "african": 0.3, "asian": 0.45, "caucasian": 0.25},
}[VAR]
SKIN_RGB = {'man': (0.34, 0.17, 0.095), 'woman': (0.42, 0.22, 0.13), 'elder': (0.4, 0.23, 0.15)}[VAR]
TUNIC_RGB = {'man': (0.26, 0.075, 0.03), 'woman': (0.035, 0.11, 0.12), 'elder': (0.17, 0.13, 0.075)}[VAR]
HOOD_RGB = {'man': (0.085, 0.06, 0.04), 'woman': (0.3, 0.16, 0.05), 'elder': (0.2, 0.19, 0.17)}[VAR]

h = HS.create_human()
for k, v in MACROS.items():
  try: HP.set_value(k, v, entity_reference=h)
  except Exception as e: print("macro", k, e)
TS.reapply_macro_details(h)
HS.add_builtin_rig(h, "game_engine")
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
arm.name = 'person_rig'; h.name = 'person_body'; body = h

def mat(name, rgb, rough, sss=0.0, sheen=0.0):
  m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
  p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough
  if sss: p.inputs['Subsurface Weight'].default_value = sss; p.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
  if sheen: p.inputs['Sheen Weight'].default_value = sheen
  return m
SKIN = mat('skin', SKIN_RGB, 0.5, sss=0.08)
BROW = mat('brow', (0.02, 0.012, 0.008), 0.7)
TUNIC = mat('tunic', TUNIC_RGB, 0.85)
WRAP = mat('wrap', (0.07, 0.045, 0.028), 0.9)
HOOD = mat('hood', HOOD_RGB, 0.9)
EYE = mat('eye', (0.8, 0.78, 0.74), 0.1)
IRIS = mat('iris', (0.025, 0.014, 0.008), 0.05)
LIP = mat('lip', tuple(c * 0.8 for c in SKIN_RGB), 0.45, sss=0.2)
HAIR_RGB = {'man': (0.03, 0.018, 0.01), 'woman': (0.06, 0.025, 0.012), 'elder': (0.35, 0.33, 0.31)}[VAR]
HAIR = mat('hair', HAIR_RGB, 0.45)
MATS = [SKIN, TUNIC, WRAP, HOOD, EYE, LIP, IRIS, BROW, HAIR]

# bake the macro shape keys into the mesh, so the clothes are made on the real body shape
if body.data.shape_keys:
  mix = body.shape_key_add(name='baked', from_mix=True)
  co = [Vector(d.co) for d in mix.data]
  body.shape_key_clear()
  for v, c in zip(body.data.vertices, co): v.co = c
# keep skin and eyes; the rest of MakeHuman's helper geometry goes
keep = {body.vertex_groups[n].index for n in ('body', 'helper-l-eye', 'helper-r-eye')}
eyes = {body.vertex_groups[n].index for n in ('helper-l-eye', 'helper-r-eye')}
lips = body.vertex_groups['lips'].index
bm = bmesh.new(); bm.from_mesh(body.data); dl = bm.verts.layers.deform.active
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not (keep & set(v[dl].keys()))], context='VERTS')
for m in list(body.modifiers):
  if m.type == 'MASK': body.modifiers.remove(m)
body.data.materials.clear()
for m in MATS: body.data.materials.append(m)

def bone_head(n): return arm.matrix_world @ arm.data.bones[n].head_local
elbow_x = abs(bone_head('lowerarm_l').x); wrist_x = abs(bone_head('hand_l').x)
zs = [v.co.z for v in bm.verts]; z0, z1 = min(zs), max(zs); H = z1 - z0
neck_z = bone_head('neck_01').z; head_c = bone_head('head') + Vector((0, 0, 0.08))
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
def u(z): return (z - z0) / H

tunic_faces = []
eye_c = {}
for gname in ('helper-l-eye', 'helper-r-eye'):
  gi_ = body.vertex_groups[gname].index; pts = [v.co for v in bm.verts if gi_ in v[dl]]
  eye_c[gi_] = (sum(pts, Vector()) / len(pts), min(p.y for p in pts))
for f in bm.faces:
  c = f.calc_center_median(); uu = u(c.z); ax = abs(c.x)
  g = set(f.verts[0][dl].keys())
  if g & eyes:
    ec, ymin = eye_c[list(g & eyes)[0]]
    f.material_index = 6 if c.y < ymin + 0.004 else 4; continue
  if lips in g: f.material_index = 5; continue
  f.material_index = 0
  if uu < 0.44: f.material_index = 2                                      # leg and foot wraps
  if 0.4 <= uu and (c.z < neck_z - 0.02 or (ax > 0.075 and c.z < bone_head('head').z - 0.05)) and ax < elbow_x * 0.92: f.material_index = 1; tunic_faces.append(f)   # tunic + sleeves

for v in bm.verts:   # wraps: soft bands
  if u(v.co.z) < 0.4: v.co += v.normal * 0.004 * (1 + math.sin(v.co.z * 90))
for v in {v for f in tunic_faces for v in f.verts}:
  uu = u(v.co.z); v.co += v.normal * (0.01 + max(0, 0.53 - uu) * 0.1 + noise.noise(v.co * 9) * 0.003)

# wrap skirt from the belt to mid-thigh, flaring; weighted to the pelvis at the top and to each thigh below
G = lambda n: body.vertex_groups[n].index
def ring_at(zc):
  pts = [v.co for v in bm.verts if abs(v.co.z - zc) < 0.012 and abs(v.co.x) < elbow_x * 0.5 and not (eyes & set(v[dl].keys()))]
  return max(max(abs(p.x) for p in pts), 0.1), max(max(abs(p.y - sum(q.y for q in pts) / len(pts)) for p in pts), 0.08), sum(q.y for q in pts) / len(pts)
zt, zb = z0 + H * 0.555, z0 + H * 0.42
rx0, ry0, yc0 = ring_at(zt); rx1, ry1, yc1 = ring_at(zb + 0.04)
srings, ssegs = 8, 36; sk = []
for j in range(srings + 1):
  t = j / srings; z = zt + (zb - zt) * t; row = []
  for i in range(ssegs):
    a = i / ssegs * 2 * math.pi
    fl = 1.0 + t * 0.32 + noise.noise(Vector((a * 2, t * 3, 1))) * 0.03 * t
    rx = (rx0 + (rx1 * 1.05 - rx0) * t) * fl; ry = (ry0 + (ry1 - ry0) * t) * fl * 1.05
    v = bm.verts.new((math.sin(a) * rx, (yc0 + (yc1 - yc0) * t) - math.cos(a) * ry, z - (0.015 * t if abs(math.sin(a)) > 0.7 else 0)))
    side = math.sin(a); w = min(1, t * 1.4)
    v[dl][G('pelvis')] = 1 - w * 0.85
    if side > 0.15: v[dl][G('thigh_l')] = w * 0.85
    elif side < -0.15: v[dl][G('thigh_r')] = w * 0.85
    else: v[dl][G('thigh_l')] = w * 0.42; v[dl][G('thigh_r')] = w * 0.43
    row.append(v)
  sk.append(row)
skirt_faces = []
for j in range(srings):
  for i in range(ssegs):
    f = bm.faces.new((sk[j][i], sk[j][(i + 1) % ssegs], sk[j + 1][(i + 1) % ssegs], sk[j + 1][i])); f.material_index = 2 if j == 0 else 1; skirt_faces.append(f)
bmesh.ops.recalc_face_normals(bm, faces=skirt_faces)
for f in skirt_faces:
  if f.normal.dot(f.calc_center_median() - Vector((0, yc0, f.calc_center_median().z))) < 0: f.normal_flip()

# hood: a smooth ellipsoid shell round the skull with the face open, flowing into a cowl on the shoulders.
head_z = bone_head('head').z
hp = [v.co for v in bm.verts if v.co.z > head_z - 0.01 and abs(v.co.x) < 0.13 and not (eyes & set(v[dl].keys()))]
lo = Vector((min(p.x for p in hp), min(p.y for p in hp), min(p.z for p in hp))); hi = Vector((max(p.x for p in hp), max(p.y for p in hp), max(p.z for p in hp)))
hc = (lo + hi) / 2; ext = (hi - lo) / 2
rings, segs = 22, 40; grid = []
for j in range(rings + 1):
  t = j / rings                      # 0 top .. 1 bottom of the cowl
  row = []
  for i in range(segs):
    a = i / segs * 2 * math.pi       # a=0 at the front (-y)
    if t < 0.62:                     # skull part
      th = t / 0.62 * math.pi * 0.62
      r = math.sin(th); z = hc.z + math.cos(th) * ext.z * 1.22 + 0.02
      x = math.sin(a) * r * ext.x * 1.3; y = hc.y - math.cos(a) * r * ext.y * 1.28 + 0.012
    else:                            # cowl: widens down to the shoulders
      k = (t - 0.62) / 0.38; th = math.pi * 0.62
      rr = math.sin(th) * (1 + k * 0.75); z = hc.z + math.cos(th) * ext.z * 1.22 + 0.02 - k * 0.16
      x = math.sin(a) * rr * ext.x * 1.3; y = hc.y - math.cos(a) * rr * ext.y * 1.28 + 0.012 + k * 0.03
    pk = 0.02 * max(0, 1 - t * 3) * max(0, math.cos(a))   # a soft peak at the brow
    y -= pk
    v = bm.verts.new((x, y, z))
    if t < 0.5: v[dl][G('head')] = 1.0
    elif t < 0.75: v[dl][G('head')] = 0.5; v[dl][G('neck_01')] = 0.5
    else: v[dl][G('spine_03')] = 0.7; v[dl][G('neck_01')] = 0.3
    row.append(v)
  grid.append(row)
hood_faces = []
for j in range(rings):
  for i in range(segs):
    a = (i + 0.5) / segs * 2 * math.pi; front = math.cos(a); t = (j + 0.5) / rings
    if front > 0.55 - max(0, t - 0.6) * 1.2 and t > 0.2: continue   # face opening, widening into an open front below the chin
    f = bm.faces.new((grid[j][i], grid[j][(i + 1) % segs], grid[j + 1][(i + 1) % segs], grid[j + 1][i])); f.material_index = 3; hood_faces.append(f)
top = bm.verts.new((hc.x, hc.y + 0.012, hc.z + ext.z * 1.22 + 0.02)); top[dl][G('head')] = 1.0
for i in range(segs): f = bm.faces.new((top, grid[0][(i + 1) % segs], grid[0][i])); f.material_index = 3; hood_faces.append(f)
bmesh.ops.recalc_face_normals(bm, faces=hood_faces)

# Face: brows and a fringe as thin strips laid on the skin (stylised, readable at a distance)
skin_pts = [v.co.copy() for v in bm.verts if v.co.z > neck_z and not (eyes & set(v[dl].keys())) and v[dl].get(G('head'), 0) > 0.5]
def front_y(x, z):
  best = None
  for q in skin_pts:
    if abs(q.x - x) < 0.006 and abs(q.z - z) < 0.006 and (best is None or q.y < best): best = q.y
  return best
def strip(path, width, mi, out=0.0018):
  # path: list of (x, z, w-scale); builds a ribbon hugging the face, weighted to the head
  rows = []
  for x, z, ws in path:
    y = front_y(x, z)
    if y is None: return
    w = width * ws
    a = bm.verts.new((x, y - out, z + w / 2)); b = bm.verts.new((x, y - out, z - w / 2))
    for v in (a, b): v[dl][G('head')] = 1.0
    rows.append((a, b))
  for (a0, b0), (a1, b1) in zip(rows, rows[1:]):
    f = bm.faces.new((a0, a1, b1, b0)); f.material_index = mi
    if f.normal.y > 0: f.normal_flip()
for ec, ymin in eye_c.values():
  side = 1 if ec.x > 0 else -1
  pts = []
  for i in range(9):
    t = i / 8; x = ec.x + side * (-0.017 + t * 0.04)
    z = ec.z + 0.021 + math.sin(t * math.pi) * 0.004 - t * 0.002
    pts.append((x, z, 0.55 + math.sin(t * math.pi) * 0.45 if t > 0.1 else 0.6))
  strip(pts, 0.0055 if VAR != 'woman' else 0.0042, 7)
# fringe: one band of hair across the upper forehead, its lower edge cut into soft locks
def front_y2(x, z):
  best = None
  for q in skin_pts:
    if abs(q.x - x) < 0.012 and abs(q.z - z) < 0.01 and (best is None or q.y < best): best = q.y
  return best
eyez = sum(ec.z for ec, _ in eye_c.values()) / 2
cols, rows_ = 17, 6; grid_ = []
for r in range(rows_):
  row = []
  for c_ in range(cols):
    u_ = c_ / (cols - 1) * 2 - 1; x = u_ * 0.074
    lock = 0.006 * math.cos(c_ * 1.9) + 0.004 * math.cos(c_ * 0.7 + 1)
    zt = eyez + 0.112 - abs(u_) ** 2 * 0.02; zb = eyez + 0.038 + abs(u_) ** 2 * 0.03 + lock
    z = zt + (zb - zt) * r / (rows_ - 1)
    y = front_y2(x, z)
    if y is None: y = front_y2(x * 0.8, z) or (hc.y - ext.y)
    v = bm.verts.new((x, y - 0.003 - (1 - r / (rows_ - 1)) * 0.003, z)); v[dl][G('head')] = 1.0; row.append(v)
  grid_.append(row)
fr = []
for r in range(rows_ - 1):
  for c_ in range(cols - 1):
    f = bm.faces.new((grid_[r][c_], grid_[r][c_ + 1], grid_[r + 1][c_ + 1], grid_[r + 1][c_])); f.material_index = 8; fr.append(f)
for f in fr:
  if f.normal.y > 0: f.normal_flip()
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True
sol = body.modifiers.new('hood_thick', 'SOLIDIFY'); sol.thickness = 0.008; sol.offset = 1.0
hood_v = {v for p in body.data.polygons if p.material_index == 3 for v in p.vertices}
vgh = body.vertex_groups.new(name='hood'); vgh.add(list(hood_v), 1.0, 'REPLACE'); sol.vertex_group = 'hood'

# ---------------- animation: keyed loops, rotations in each bone's own axes (calibrated on the A-pose rest)
FPS = 24
# Axes measured on this rig: upperarm z raises/lowers sideways (+ raises left, - raises right), upperarm x swings
# forward; lowerarm x bends the elbow; thigh x negative = forward; calf x bends the knee; spine/neck x leans forward.
ARMS_DOWN = {'upperarm_l': (0.05, 0, -0.68), 'upperarm_r': (0.05, 0, 0.68), 'lowerarm_l': (0.2, 0, 0), 'lowerarm_r': (0.2, 0, 0)}
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def pose(extra):
  p = dict(ARMS_DOWN)
  for k, v in extra.items(): p[k] = add(p.get(k, (0, 0, 0)), v)
  return p
def cycle(phase_fn, frames):
  return [(f, phase_fn(f / frames * 2 * math.pi)) for f in range(0, frames + 1, 2)]

def walk(t, s=1.0):
  a = math.sin(t); b = math.cos(t)
  return pose({'thigh_l': (-0.42 * a * s, 0, 0), 'thigh_r': (0.42 * a * s, 0, 0),
               'calf_l': (max(0, b) * 0.8 * s + 0.08, 0, 0), 'calf_r': (max(0, -b) * 0.8 * s + 0.08, 0, 0),
               'foot_l': (0.15 * a * s, 0, 0), 'foot_r': (-0.15 * a * s, 0, 0),
               'upperarm_l': (-0.38 * a * s, 0, 0), 'upperarm_r': (0.38 * a * s, 0, 0),
               'lowerarm_l': (0.25 * s + 0.15 * max(0, -a), 0, 0), 'lowerarm_r': (0.25 * s + 0.15 * max(0, a), 0, 0),
               'spine_01': (0.04 * s, 0.07 * a * s, 0), 'spine_03': (0, -0.1 * a * s, 0), 'neck_01': (0, 0.05 * a, 0)})
def run(t): p = walk(t, 1.7); p['spine_01'] = add(p['spine_01'], (0.22, 0, 0)); p['neck_01'] = add(p['neck_01'], (-0.18, 0, 0)); p['lowerarm_l'] = (1.3, 0, 0); p['lowerarm_r'] = (1.3, 0, 0); return p
def idle(t): return pose({'spine_01': (0.02 * math.sin(t), 0, 0.015 * math.sin(t * 0.5)), 'spine_03': (0.02 * math.sin(t + 1), 0, 0),
                          'neck_01': (0.03 * math.sin(t * 0.5 + 2), 0.08 * math.sin(t * 0.5), 0),
                          'upperarm_l': (0.04 * math.sin(t), 0, 0), 'upperarm_r': (-0.04 * math.sin(t), 0, 0)})
def point(t): p = idle(t); p['upperarm_r'] = (1.45, 0, -0.1); p['lowerarm_r'] = (0.05, 0, 0); p['neck_01'] = (-0.05, -0.2, 0); p['spine_03'] = (0, -0.15, 0); return p
def cheer(t):
  w = math.sin(t * 2)
  return pose({'upperarm_l': (-0.2, 0, 2.9 + 0.15 * w), 'upperarm_r': (-0.2, 0, -2.9 - 0.15 * w), 'lowerarm_l': (0.3 + 0.3 * w, 0, 0), 'lowerarm_r': (0.3 - 0.3 * w, 0, 0),
               'spine_01': (-0.1, 0, 0), 'neck_01': (-0.25, 0, 0), 'thigh_l': (-0.15 * max(0, w), 0, 0), 'calf_l': (0.3 * max(0, w), 0, 0)})
def brace(t):
  return pose({'spine_01': (0.45, 0, 0), 'spine_02': (0.2, 0, 0), 'neck_01': (0.3, 0, 0),
               'thigh_l': (-0.75, 0, 0), 'thigh_r': (-0.75, 0, 0), 'calf_l': (1.3, 0, 0), 'calf_r': (1.3, 0, 0), 'foot_l': (-0.45, 0, 0), 'foot_r': (-0.45, 0, 0),
               'upperarm_l': (1.5, 0, 0.9), 'upperarm_r': (1.5, 0, -0.9), 'lowerarm_l': (1.9, 0, 0), 'lowerarm_r': (1.9, 0, 0)})
CLIPS = {'idle': (idle, 96), 'walk': (walk, 26), 'run': (run, 16), 'point': (point, 96), 'cheer': (cheer, 24), 'brace': (lambda t: brace(t), 24)}

bpy.context.view_layer.objects.active = arm
arm.animation_data_create()
for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
for name, (fn, frames) in CLIPS.items():
  act = bpy.data.actions.new(name); act.use_fake_user = True; arm.animation_data.action = act
  for f, p in cycle(fn, frames):
    for pb in arm.pose.bones:
      pb.rotation_euler = Euler(p.get(pb.name, (0, 0, 0))); pb.keyframe_insert('rotation_euler', frame=1 + f)
    # pelvis bob for walk/run, crouch for brace
    pel = arm.pose.bones['pelvis']
    bob = {'walk': 0.025, 'run': 0.05}.get(name, 0)
    pel.location = Vector((0, 0, 0)); pel.location.y = -abs(math.cos(f / frames * 2 * math.pi)) * bob if bob else 0
    pel.keyframe_insert('location', frame=1 + f)
  tr = arm.animation_data.nla_tracks.new(); tr.name = name; tr.strips.new(name, 1, act)
arm.animation_data.action = None

if PREVIEW:
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.render.resolution_x, sc.render.resolution_y = 360, 560
  w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.35, 0.4, 1)
  bpy.ops.object.light_add(type='AREA', location=(-1.5, -2.5, 2.8)); L = bpy.context.object; L.data.energy = 400; L.data.size = 2
  L.rotation_euler = (math.radians(55), 0, math.radians(-30))
  bpy.ops.object.camera_add(location=(1.5, -3.2, 1.3)); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 50
  cam.rotation_euler = (Vector((0, 0, 0.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
  frames = []
  for name, fr in (('idle', 1), ('walk', 7), ('run', 5), ('point', 1), ('cheer', 7), ('brace', 1)):
    arm.animation_data.action = bpy.data.actions[name]; sc.frame_set(fr)
    p = PREVIEW.replace('.png', '_%s.png' % name); sc.render.filepath = p; bpy.ops.render.render(write_still=True); frames.append(p)
  arm.animation_data.action = None
  # face close-up
  cam.location = (0.25, -0.75, z1 - 0.1); cam.rotation_euler = (Vector((0, 0, z1 - 0.13)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
  arm.animation_data.action = bpy.data.actions['idle']; sc.frame_set(1)
  p = PREVIEW.replace('.png', '_face.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
  arm.animation_data.action = None
  print('PREVIEWS', frames)

for o in bpy.data.objects: o.select_set(o.name.startswith('person'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                          export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_morph=False)
print('EXPORTED', OUT, os.path.getsize(OUT))
