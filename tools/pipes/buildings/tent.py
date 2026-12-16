# Buildings pipeline, era I: an enterable hide tent (conical frame of poles, sewn rawhide cover, smoke hole, door flap
# laced on one side so it swings open), built from parts so it is USABLE like the houses: door flap = its own node on
# its hinge line (a slanted pole), real floor with headroom, hearth/bed/store as use points.
#   python tent.py -- OUT.glb TEX_DIR [SEED] [BASE_RADIUS_M]
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; R = float(A[3]) if len(A) > 3 else 2.6
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); rnd = K.rnd
H = R * rnd.uniform(1.4, 1.6)      # real skin tents are low and broad (10 Dec photo bar: ours read as a tall clean cone)          # cover apex height (steep enough that 1.8 m headroom covers most of the floor)
HC = H * 0.9                             # cover stops below the pole crossing: smoke hole
NP = 12; DOOR_AZ = -math.pi / 2; DW0 = 1.0; DHT = 1.85
M = {'hide': K.tint(K.mat('hide', 'leather_white', breakup=True), (0.66, 0.52, 0.37)), 'pole': K.mat('pole', 'bark_willow'),
     'hide_flap': K.tint(K.mat('hide_flap', 'leather_white'), (0.55, 0.43, 0.3)), 'floor': K.mat('floor', 'brown_mud_leaves_01'), 'stone': K.mat('stone', 'rock_05'), 'fur': K.tint(K.mat('fur', 'brown_leather'), (0.8, 0.7, 0.6))}
root = bpy.data.objects.new('hide_tent', None); sc.collection.objects.link(root); K.root = root
def rad(z): return R * (1 - z / H)
DW0 = max(DW0, 0.66 * R / rad(1.5))     # edges follow slant lines, so the opening narrows: keep >= 0.66 m at shoulder height
half = (DW0 / 2) / R                     # door half-angle at the base (edges follow slant lines up to DHT)
def door_cut(a):
  da = abs((a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi); return da < half
# ---- cover: cone between z=0.03 and HC, sagging slightly between poles, door sector cut up to DHT
S, ROWS = 144, 24; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); grid = {}
zs = [0.03 + (HC - 0.03) * j / ROWS for j in range(ROWS + 1)]
jd = max(j for j, z in enumerate(zs) if z <= DHT + 0.3)   # the wall leans in over the doorway: cut higher so a 1.75 m adult walks in upright
for lay, off in (('o', 0.0), ('i', -0.02)):
  for j, z in enumerate(zs):
    for i in range(S):
      a = 2 * math.pi * i / S; ph = (a * NP / (2 * math.pi)) % 1.0
      sag = 0.15 * 0.5 * (1 - math.cos(2 * math.pi * ph))   # bld4: real skin tents read slack and lumpy (rank 0.19 vs a taut cone)
      sag = sag * (1 - z / H) ** 0.6   # hide sags between poles (smooth over them: a kink shaded as dark slits)
      sag += (0.12 * noise.noise(Vector((a * 1.7, z * 1.3, SEED + 9))) + 0.04 * noise.noise(Vector((a * 6, z * 4, SEED + 3)))) * (1 - z / H)   # slack, lumpy hides
      r = rad(z) - sag + off + noise.noise(Vector((a * 3, z, SEED))) * 0.01
      if j == 0: z_ = z + noise.noise(Vector((a * 7, SEED, 0))) * 0.02
      else: z_ = z
      grid[lay, i, j] = bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, z_)))
slant = math.hypot(R, H)
for lay in ('o', 'i'):
  for j in range(ROWS):
    for i in range(S):
      am = 2 * math.pi * (i + 0.5) / S
      if j < jd and door_cut(am): continue
      q = (grid[lay, i, j], grid[lay, (i + 1) % S, j], grid[lay, (i + 1) % S, j + 1], grid[lay, i, j + 1])
      f = bm.faces.new(q if lay == 'o' else q[::-1])
      for l, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1)) if lay == 'o' else ((0, 1), (1, 1), (1, 0), (0, 0))):
        l[uv].uv = ((i + di) / S * 2 * math.pi * R / 1.5, (zs[j + dj] / H) * slant / 1.5)
for i in range(S):                       # hem edges (bottom and smoke hole)
  am = 2 * math.pi * (i + 0.5) / S
  for j in ((0,) if door_cut(am) else (0,)) + (ROWS,):
    if j == 0 and door_cut(am): continue
    f = bm.faces.new((grid['o', i, j], grid['o', (i + 1) % S, j], grid['i', (i + 1) % S, j], grid['i', i, j]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# patchwork of hides: each hide (irregular panel by azimuth x height) its own tone, darker seams, smoke-stained top.
# Stored as vertex colour (glTF COLOR_0 multiplies base colour, so the game gets it too; shader-only tricks are lost
# on export)
col = bm.loops.layers.color.new('Col')
def tone(a, z):
  band = int((z + 0.3 * noise.noise(Vector((a * 2, SEED, 5)))) / 0.85); sec = int((a + 0.25 * noise.noise(Vector((z, SEED, 6)))) / (2 * math.pi) * (7 + band))
  h = math.sin(band * 12.9898 + sec * 78.233 + SEED) * 43758.5453; h -= math.floor(h)
  t = 0.5 + 0.7 * h ** 1.5                                   # hides differ a lot: pale scraped skin to dark smoked hide
  fa = ((a + 0.25 * noise.noise(Vector((z, SEED, 6)))) / (2 * math.pi) * (7 + band)) % 1.0; fz = ((z + 0.3 * noise.noise(Vector((a * 2, SEED, 5)))) / 0.85) % 1.0
  seam = min(fa, 1 - fa, fz * 2, (1 - fz) * 2)
  t *= 0.9 + 0.1 * min(1.0, seam / 0.06)                    # sewn seams: a faint line (strong ones read as slits)
  smoke = 1 - 0.55 * max(0.0, (z / HC - 0.6) / 0.4) ** 1.5
  return (t * smoke, t * smoke * 0.96, t * smoke * 0.9, 1.0)
for f in bm.faces:
  for l in f.loops:
    co = l.vert.co; l[col] = tone(math.atan2(co.y, co.x) % (2 * math.pi), co.z)
cov = K.obj('roof_cover', bm, M['hide'], root)
nt = M['hide'].node_tree; bs = nt.nodes['Principled BSDF']; src = bs.inputs['Base Color'].links[0].from_socket
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
mx.inputs['Factor'].default_value = 1.0; nt.links.new(src, mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])     # named roof*: usable.py checks the flap against it
# ---- poles: from the base ring, past the apex
for k in range(NP):
  a = 2 * math.pi * (k + 0.5) / NP + rnd.uniform(-0.04, 0.04)
  da = (a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi
  if abs(da) < half + 0.2: a = DOOR_AZ + math.copysign(half + 0.2, da)     # door poles stand clear of the opening
  # inside the cover all the way up (the hide is laced over the frame), crossing at the apex, tips out of the smoke hole
  p0 = Vector((math.cos(a) * (R - 0.1), math.sin(a) * (R - 0.1), 0)); apex = Vector((math.cos(a + 2.0) * 0.05, math.sin(a + 2.0) * 0.05, H - 0.12))
  top = p0 + (apex - p0) * rnd.uniform(1.12, 1.2)
  K.pole(p0, top, 0.035, 'pole_%d' % k, M['pole'])
# ---- door flap: a hide panel over the opening, hinged on its west slant edge, opens outward
aL, aR = DOOR_AZ + half, DOOR_AZ - half
def cp(a, z, off=0.04): r = rad(z) + off; return Vector((math.cos(a) * r, math.sin(a) * r, z))
bl, br, tl, tr = cp(aL, 0.02), cp(aR, 0.02), cp(aL, zs[jd] + 0.05), cp(aR, zs[jd] + 0.05)
hinge_dir = (tl - bl).normalized()
door = bpy.data.objects.new('door', None); sc.collection.objects.link(door); door.parent = root
xa = (br - bl); xa = (xa - hinge_dir * xa.dot(hinge_dir)).normalized(); za = hinge_dir; ya = za.cross(xa)
door.matrix_world = Matrix.Translation(bl) @ Matrix((xa, ya, za)).transposed().to_4x4()
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); inv = door.matrix_world.inverted()
corners = [inv @ p for p in (bl, br, tr, tl)]
vs = [bm.verts.new(c) for c in corners] + [bm.verts.new(c + Vector((0, 0.015, 0))) for c in corners]
bm.faces.new(vs[:4]); bm.faces.new(vs[4:][::-1])
for i in range(4): bm.faces.new((vs[i], vs[(i + 1) % 4], vs[4 + (i + 1) % 4], vs[4 + i]))
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x / 1.5, l.vert.co.z / 1.5)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
flap = K.obj('door_panel', bm, M['hide_flap']); flap.parent = door; flap.matrix_parent_inverse = Matrix.Identity(4)
door['tw'] = json.dumps({'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 110, 'width': DW0, 'height': DHT,
                         'opens': 'outward', 'mass_kg': 3.0, 'material': 'rawhide flap', 'tie_back': True})
# ---- hem weighed down with stones (as real skin tents are)
hs = bmesh.new()
for k in range(int(2 * math.pi * R / 0.32)):
  a = 2 * math.pi * k / int(2 * math.pi * R / 0.32) + rnd.uniform(-0.03, 0.03)
  if door_cut(a): continue
  r_ = 0.07 * rnd.uniform(0.7, 1.4); cc = Vector((math.cos(a) * (R + 0.08), math.sin(a) * (R + 0.08), r_ * 0.5))
  g_ = bmesh.ops.create_icosphere(hs, subdivisions=1, radius=r_)
  for v in g_['verts']: v.co = cc + Vector((v.co.x * rnd.uniform(1.0, 1.5), v.co.y * rnd.uniform(0.9, 1.3), v.co.z * 0.65)) + Vector((noise.noise(v.co * 11) * 0.015, 0, 0))
  if door_cut(a - 0.16 / R) or door_cut(a + 0.16 / R): bmesh.ops.delete(hs, geom=g_['verts'], context='VERTS')   # a stone beside the doorway sat 6 mm into the shut flap (walk_check 12 Dec); built then dropped so the seed's other parts stay the same
uvh = hs.loops.layers.uv.new('UVMap')
for f in hs.faces:
  for l in f.loops: l[uvh].uv = (l.vert.co.x * 3, l.vert.co.y * 3 + l.vert.co.z * 3)
K.obj('hem_stones', hs, M['stone'], root)
# ---- floor, hearth, bedding
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=R - 0.05)
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
for v in bm.verts: v.co.z = 0.005
K.obj('floor', bm, M['floor'], root)
st = bmesh.new()
for k in range(9):
  a = 2 * math.pi * k / 9; c = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 0.05))
  r_ = bmesh.ops.create_icosphere(st, subdivisions=2, radius=0.08 * rnd.uniform(0.8, 1.2))
  for v in r_['verts']: v.co = c + Vector((v.co.x * 1.2, v.co.y, v.co.z * 0.7))
uvs = st.loops.layers.uv.new('UVMap')
for f in st.faces:
  for l in f.loops: l[uvs].uv = (l.vert.co.x * 3, l.vert.co.y * 3 + l.vert.co.z * 3)
K.obj('hearth_stones', st, M['stone'], root); K.marker('use_hearth', Vector((0, 0, 0.05)), 'hearth', {'radius': 0.35})
bd = Vector((0, 1, 0)) * (R - 1.0)
K.box('bedding', bd + Vector((0, 0, 0.06)), (1.9, 0.9, 0.12), 0, M['fur'])
K.marker('use_bed', bd + Vector((0, 0, 0.13)), 'bed', {'length': 1.9, 'width': 0.9})
K.marker('use_store', Vector((math.cos(0.4), math.sin(0.4), 0)) * (R - 0.8), 'store', {'capacity_l': 40})
K.marker('use_sit', Vector((0.9, -0.4, 0)), 'sit', {'height': 0.0})
# ---- construction form (b3 building-form, 15 Dec; form.py, each part its own FORM_* flag, FORM=0 = the old build):
# the flap hangs as hide does (folds deepening toward its free edge, laced flat along its hinge), wooden lacing pins
# close the cover's front seam over the door, soil and grass meet the hem, and a seat, jar and firewood stand about
import form as FM
if any(FM.on(k) for k in ('FORM_GROUND', 'FORM_FLAP', 'FORM_CLUTTER')):
  FMM = {'soil': FM.vc_mat(K.tint(K.mat('soil', 'brown_mud_02'), (0.95, 0.88, 0.78))), 'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.31, 0.36, 0.15), 0.75)),
         'stone': M['stone'], 'wood': K.mat('wood', 'rough_wood'), 'bark': M['pole'], 'clay': K.tint(K.mat('clay_jar', 'brown_mud_02'), (1.3, 0.92, 0.66))}
  F = FM.Form(K.obj, FMM, root, SEED); rad_ = lambda a: Vector((math.cos(a), math.sin(a), 0)); tan_ = lambda a: Vector((-math.sin(a), math.cos(a), 0)); KEEP = []
  def dang(a): return (a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi
  if FM.on('FORM_CLUTTER'):
    ab = DOOR_AZ + 0.95; c_ = rad_(ab) * (R + 0.75); F.bench(c_, tan_(ab), length=1.2); KEEP.append((c_, 0.8))
    aj = DOOR_AZ - 0.62; c_ = rad_(aj) * (R + 0.3); F.jar(c_, h=0.5); KEEP.append((c_, 0.3))
    aw = DOOR_AZ + 2.4; c_ = rad_(aw) * (R + 0.5); F.woodpile(c_, tan_(aw), length=0.9, rows=3, depth=0.4); KEEP.append((c_, 0.65))
  if FM.on('FORM_FLAP'):
    mw_ = door.matrix_world.copy(); inv_ = mw_.inverted(); C_ = [inv_ @ p for p in (bl, br, tr, tl)]
    nl_ = (inv_.to_3x3() @ rad_(DOOR_AZ)).normalized(); NU, NV = 14, 18; A_ = FM.Acc(); bmf, uvf = A_.bm, A_.uv; lay_ = []
    for th in (0.0, 0.012):
      g_ = []
      for j in range(NV + 1):
        v = j / NV; row = []
        for i in range(NU + 1):
          u = i / NU; p = C_[0] * (1 - u) * (1 - v) + C_[1] * u * (1 - v) + C_[2] * u * v + C_[3] * (1 - u) * v
          fold = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 1.7 + 0.22 * noise.noise(Vector((u * 3, v * 2, SEED + 5)))))
          d = 0.085 * fold * (0.25 + 0.75 * (1 - v) ** 1.5) * min(1.0, u * 3) + 0.035 * u * (1 - v) ** 2 + 0.008 * noise.noise(Vector((u * 7, v * 7, SEED + 6)))
          if j == 0: p = p + Vector((0, 0, 0.03 * (0.6 + noise.noise(Vector((u * 6, SEED, 7))))))   # the hide's own ragged edge, not a cut line
          row.append(bmf.verts.new(p + nl_ * (max(d, 0.0) + th)))
        g_.append(row)
      lay_.append(g_)
    for k_, g_ in enumerate(lay_):
      for j in range(NV):
        for i in range(NU):
          q = (g_[j][i], g_[j][i + 1], g_[j + 1][i + 1], g_[j + 1][i]); f = bmf.faces.new(q if k_ else q[::-1])
          for l in f.loops: l[uvf].uv = (l.vert.co.x / 1.5, l.vert.co.z / 1.5)
    a_, b_ = lay_
    edges_ = [[(a_[0][i], a_[0][i + 1], b_[0][i + 1], b_[0][i]) for i in range(NU)], [(a_[NV][i + 1], a_[NV][i], b_[NV][i], b_[NV][i + 1]) for i in range(NU)],
              [(a_[j + 1][0], a_[j][0], b_[j][0], b_[j + 1][0]) for j in range(NV)], [(a_[j][NU], a_[j + 1][NU], b_[j + 1][NU], b_[j][NU]) for j in range(NV)]]
    for e_ in edges_:
      for q in e_:
        f = bmf.faces.new(q)
        for l in f.loops: l[uvf].uv = (l.vert.co.x / 1.5 + l.vert.co.y, l.vert.co.z / 1.5)
    bmesh.ops.recalc_face_normals(bmf, faces=bmf.faces); import uvfix; uvfix.fix_collapsed(bmf)
    me_old = flap.data; me_ = bpy.data.meshes.new('door_panel'); bmf.to_mesh(me_); bmf.free()
    for m in me_old.materials: me_.materials.append(m)
    for p_ in me_.polygons: p_.use_smooth = True
    flap.data = me_; bpy.data.meshes.remove(me_old); me_.name = 'door_panel'
    P_ = FM.Acc(); z = zs[jd] + 0.14
    while z < HC * 0.82:   # lacing pins up the front seam: split sticks pushed through paired holes
      c_ = rad_(DOOR_AZ) * (rad(z) + 0.012) + Vector((0, 0, z)); t_ = tan_(DOOR_AZ)
      FM.tube(P_, FM.line(c_ - t_ * 0.07, c_ + t_ * 0.07, 2), FM.sec_round(0.008, 6, F.rnd), Vector((0, 0, 1)), seed=SEED + int(z * 50), wob=0.1); z += 0.17
    P_.done(K.obj, 'lacing_pins', M['pole'], root)
  if FM.on('FORM_GROUND'):
    NS = 110; smp = [(rad_(2 * math.pi * i / NS) * R, rad_(2 * math.pi * i / NS)) for i in range(NS)]
    W_ = F.skirt(smp, width=(0.5, 0.8), bank=0.035, flatten=lambda p: math.exp(-(dang(math.atan2(p.y, p.x)) / 0.35) ** 2))
    def avoid(q):
      if abs(dang(math.atan2(q.y, q.x))) < 0.45: return True
      return any((q - c_).length < r_ for c_, r_ in KEEP)
    F.tufts(F.rim_spots(smp, W_, avoid))
root['tw'] = json.dumps({'kind': 'building', 'era': 'I', 'type': 'hide_tent', 'enterable': True, 'base_radius_m': R, 'front_az': DOOR_AZ,
                         'apex_h': round(H, 2), 'door_width': DW0, 'door_height': DHT, 'interior_floor_z': 0.0, 'portable': True,
                         'materials': ['leather_white', 'bark_willow', 'brown_mud_leaves_01', 'rock_05', 'brown_leather'],
                         'sources': 'Poly Haven CC0 scans; proportions from ethnographic hide tents'})
for o in sc.objects: o.select_set(True)
# bmesh colour layers come out with NO active colour attribute; export_vertex_color='ACTIVE' then writes a white COLOR_0
# and our weathering as COLOR_1, which every importer ignores (13 Dec: all building weathering was invisible since 12 Dec)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
print('TENT_DONE', OUT, json.dumps({'R': R, 'H': H}))
