# roof.py: stage B of island.py (exec'd there). The cell roof round the deck (r 48-97 m, 3 m under the deck, the first
# thing seen over the glass rail): batch-2 review D5, "flat green/brown/olive pie wedges with white streak smears, a
# crop-field diagram". The wedges were sector slabs in three tinted rock/moss scans (lichen_rock's white veins = the
# streaks) split by radial gravel spokes. Rebuilt as a working biosolar roof: one continuous sedum mat (real grass scan)
# mottled per vertex the way sedum roofs are (green, bronze-red, yellow-green and dry patches, soft-edged, 2-8 m), the
# ring maintenance path kept, rows of PV modules on low frames over the planting, maintenance hatches into the cell
# bays, lightning-rod masts. The shrub clumps, edge margin, scuppers and parapet stay.
import bmesh
from mathutils import Vector as V3, Matrix
DKR = os.path.join(TEX, 'deck')
D_ = F['keel_d']; zg0 = D_ + 0.05; gt = F.get('green_t', 0.08); ZS = zg0 + gt - 0.005   # sedum top (old mats 367.13)
def krd(a): return kr(D_ - 0.01, a)
RP = lambda a: (R + krd(a)) / 2
EM = 3.02   # the sedum stops where the old gravel margin (r 93-95, 8 cm lower) starts: overlapping it z-fought at range
def _old_roof(c, nrm, mat, vs):
  if 'green_roof' in mat: return True
  if not mat.startswith('baked_lacquer'): return False
  if not all(367.02 < v.z / S + 0.0 < 367.12 for v in vs): return False   # radial gravel spokes (367.105); not the slab top (367.05)
  rs = [math.hypot(v.x, v.y) / S for v in vs]
  if min(rs) < R + 0.2 or max(rs) > 93.0: return False
  return not all(abs(r_ - 72.0) < 1.55 for r_ in rs)   # keep the ring path
for k, L in enumerate(LODS):
  n = C.delete_faces(L, _old_roof)
  # the cell-roof slab top (367.05 spec / 366.99 shipped, r 47-96, one face per bay) sat 13 cm under the sedum mat:
  # hidden, but from a few hundred metres it z-fought through as a green/brown/white block mosaic (hall c_top), and
  # dropped 0.45 m or even 3 m it still did from 1.5 km (hall hi045: the hall camera's near plane makes a depth step
  # there several metres). A hidden layer has to GO: the sedum now runs from inside the deck wall to the gravel margin,
  # so nothing looks into the slab.
  ntop = C.delete_faces(L, lambda c, nrm, mat, vs: mat == 'hw_keel_paint' and nrm.z > 0.9 and all(366.95 < v.z / S < 367.09 for v in vs))
  print('ROOF LOD%d: %d wedge/spoke faces out, %d slab-top faces out' % (k, n, ntop))
sed = C.pbr('hw_green_roof_sedum_mat', col=(1, 1, 1), rough=0.85, d=os.path.join(DKR, 'leafy_grass_d.png'), n=os.path.join(DKR, 'leafy_grass_n.png'), scale=(0.6, 0.6), spec=0.15)
sed['tw_keep'] = 1   # physics.py weighs the substrate by the 'green_roof' name
def _vc_mul(m):
  nt = m.node_tree; b = nt.nodes['Principled BSDF']; src = b.inputs['Base Color'].links[0].from_socket
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(src, mx.inputs[6]); nt.links.new(ca.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
_vc_mul(sed)
def _hh(ix, iy, s): return ((ix * 374761393 + iy * 668265263 + s * 982451653) & 0xffffffff) / 4294967295.0
def _vn(x, y, sc, s):
  x /= sc; y /= sc; ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy; ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
  return (_hh(ix, iy, s) * (1 - ux) + _hh(ix + 1, iy, s) * ux) * (1 - uy) + (_hh(ix, iy + 1, s) * (1 - ux) + _hh(ix + 1, iy + 1, s) * ux) * uy
TONES = [(1.0, 1.0, 1.0), (1.12, 0.86, 0.7), (1.12, 1.1, 0.7), (1.05, 0.95, 0.72), (0.85, 0.95, 0.85)]   # green, bronze, yellow-green, dry, deep
def sed_col(x, y):
  w = [max(0.0, _vn(x, y, 9.0, 11 + k) * 0.7 + _vn(x, y, 4.5, 31 + k) * 0.3 - 0.35) ** 2 for k in range(len(TONES))]   # noise scales over 2x the 2.2 m vertex grid: finer ones aliased into radial stripes (hall c_top); cells x0.4: the backsheet gaps lifted the mip to a pale grey slab
  w[0] += 0.05; s_ = sum(w)
  c = [sum(w[k] * TONES[k][i] for k in range(len(TONES))) / s_ for i in range(3)]
  g = 0.88 + 0.2 * _vn(x, y, 5.0, 77)
  return (min(1.0, c[0] * g * 0.8), min(1.0, c[1] * g * 0.8), min(1.0, c[2] * g * 0.8), 1.0)
bmS = bmesh.new(); uvl = bmS.loops.layers.uv.new('UVMap'); cl = bmS.loops.layers.color.new('Col')
def sed_band(r0f, r1f, cell=2.2):
  nr = 0; na = int(2 * math.pi * 95 / cell)
  rows = []
  r0m, r1m = r0f(0.0), r1f(0.0); nr = max(2, int(math.ceil((r1m - r0m) / cell)))
  grid = [[None] * na for _ in range(nr + 1)]
  for i in range(nr + 1):
    for j in range(na):
      a = 2 * math.pi * j / na; r_ = r0f(a) + (r1f(a) - r0f(a)) * i / nr
      grid[i][j] = bmS.verts.new(V3((r_ * math.cos(a), r_ * math.sin(a), ZS)))
  for i in range(nr):
    for j in range(na):
      q = [grid[i][j], grid[i + 1][j], grid[i + 1][(j + 1) % na], grid[i][(j + 1) % na]]
      f = bmS.faces.new(q)
      for l in f.loops: p = l.vert.co; l[uvl].uv = (p.x, p.y); l[cl] = sed_col(p.x, p.y)
sed_band(lambda a: R - 0.3, lambda a: RP(a) - 1.5)   # starts inside the deck wall: the slab top under it is gone
sed_band(lambda a: RP(a) + 1.5, lambda a: krd(a) - EM)
for f in bmS.faces: f.smooth = False
# soil edge where the mat stops at the ring path (the substrate's cut edge)
pv_m = C.pbr('hw_pv_module_glass', col=(0.36, 0.38, 0.48), rough=0.22, d=os.path.join(DKR, 'pv_d.png'), spec=0.2)   # anti-reflective module glass: at spec 0.5 every array mirrored the pale horizon and read as white bars (hall c_top); cells x0.4: the backsheet gaps lifted the mip to a pale grey slab
alu = bpy.data.materials.get('hw_anodised_aluminium_metal') or C.pbr('hw_anodised_aluminium_metal', col=(0.13, 0.13, 0.14), rough=0.38, metal=1.0)
frame_m = C.pbr('hw_pv_frame_aluminium_metal', col=(0.55, 0.55, 0.56), rough=0.35, metal=1.0)
cast_m = bpy.data.materials.get('hw_cast_stone')
hatch_m = C.pbr('hw_hatch_steel_paint', col=(0.16, 0.17, 0.17), rough=0.55, spec=0.2)
bmP = bmesh.new(); uvP = bmP.loops.layers.uv.new('UVMap'); bmF = bmesh.new(); bmF.loops.layers.uv.new('UVMap'); bmH = bmesh.new(); bmH.loops.layers.uv.new('UVMap')
TILT = math.radians(12); MW, ML = 1.0, 1.65
def module(c, yaw):
  """one PV module, tilted TILT about its long edge, on two aluminium legs"""
  t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-math.sin(yaw), math.cos(yaw), 0))   # t along the row, n up-slope
  h0 = 0.35; h1 = h0 + ML * math.sin(TILT); cn = ML * math.cos(TILT)
  P = lambda u, v: V3(c) + t_ * (u * MW) + n_ * (v * cn) + V3((0, 0, h0 + (h1 - h0) * (v + 0.5)))
  q = [P(-0.5, -0.5), P(0.5, -0.5), P(0.5, 0.5), P(-0.5, 0.5)]; f = bmP.faces.new([bmP.verts.new(p) for p in q])
  for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvP].uv = uv
  for v, hh in ((-0.45, h0), (0.45, h0 + (h1 - h0) * 0.95)):   # front and back leg (one each: they read at 3-50 m)
    p = V3(c) + n_ * (v * cn); C.box(bmF, (p.x, p.y, ZS + (hh - 0.02) / 2), (0.05, 0.05, hh - 0.02), yaw=yaw)
NPV = 0
def array(a_c, r_c, n_mod, rows=2):
  global NPV
  for rw in range(rows):
    r_ = r_c + (rw - (rows - 1) / 2) * 2.6
    for k in range(n_mod):
      a = a_c + ((k - (n_mod - 1) / 2) * (MW + 0.03)) / r_
      module(V3((r_ * math.cos(a), r_ * math.sin(a), ZS)), a + math.pi / 2); NPV += 1
for k in range(12):   # outer band arrays, inner band arrays between them
  array(math.radians(15 + 30 * k), 82.0, 12, rows=3)
for k in range(6):
  array(math.radians(45 + 60 * k), 60.0, 9, rows=2)
for k in range(16):   # maintenance hatches into the cell bays beside the ring path
  a = 2 * math.pi * (k + 0.25) / 16; r_ = 72.0 + (2.6 if k % 2 else -2.6); c_ = V3((r_ * math.cos(a), r_ * math.sin(a), 0))
  C.box(bmH, (c_.x, c_.y, ZS + 0.2), (1.6, 1.6, 0.4), yaw=a); C.box(bmH, (c_.x, c_.y, ZS + 0.43), (1.4, 1.4, 0.06), yaw=a)
for k in range(8):    # lightning-rod masts on the roof (a 2 km high steel island is a lightning target)
  a = 2 * math.pi * (k + 0.5) / 8 + 0.05; r_ = krd(a) - 1.0; c_ = V3((r_ * math.cos(a), r_ * math.sin(a), ZS))
  C.cyl(bmF, c_ + V3((0, 0, 0.01)), c_ + V3((0, 0, 6.0)), 0.05, sides=8); C.cyl(bmF, c_, c_ + V3((0, 0, 0.3)), 0.16, sides=10)
# roof lanterns over the cell bays (round 3 D12: the roof ring read as an empty lawn): hipped glazed lanterns on
# cast-stone kerbs between the PV arrays. Reflective tinted glass, NOT transmissive: there is no modelled interior.
lant_g = C.pbr('hw_roof_lantern_tinted_glass', col=(0.05, 0.07, 0.08), rough=0.06, spec=0.5)
bmL_ = bmesh.new(); bmL_.loops.layers.uv.new('UVMap'); bmK = bmesh.new(); bmK.loops.layers.uv.new('UVMap')
def lantern(a, r_, L=7.0, Wd=4.0, H=1.6):
  c_ = V3((r_ * math.cos(a), r_ * math.sin(a), ZS)); t_ = V3((-math.sin(a), math.cos(a), 0)); n_ = V3((math.cos(a), math.sin(a), 0))
  C.box(bmK, tuple(c_ + V3((0, 0, 0.3))), (Wd + 0.4, L + 0.4, 0.6), yaw=a)                 # kerb (radial x tangential)
  z0 = ZS + 0.6; c2 = V3((c_.x, c_.y, 0)); P = lambda u, v, z: c2 + t_ * u + n_ * v + V3((0, 0, z0 + z))
  b = [P(-L / 2, -Wd / 2, 0), P(L / 2, -Wd / 2, 0), P(L / 2, Wd / 2, 0), P(-L / 2, Wd / 2, 0)]; rd = [P(-L / 2 + Wd / 2, 0, H), P(L / 2 - Wd / 2, 0, H)]
  vb = [bmL_.verts.new(q) for q in b]; vr = [bmL_.verts.new(q) for q in rd]
  for f in ((vb[0], vb[1], vr[1], vr[0]), (vb[2], vb[3], vr[0], vr[1]), (vb[1], vb[2], vr[1]), (vb[3], vb[0], vr[0])): bmL_.faces.new(f)
  C.cyl(bmF, rd[0] + V3((0, 0, 0.03)), rd[1] + V3((0, 0, 0.03)), 0.05, sides=8)          # ridge
for k in range(12): lantern(math.radians(30 * k), 82.0)
for k in range(6): lantern(math.radians(15 + 60 * k), 60.0, L=5.0, Wd=3.2)
bmesh.ops.recalc_face_normals(bmL_, faces=bmL_.faces)
ob = [C.new_obj('roof_lanterns', bmL_, [lant_g]), C.new_obj('roof_lantern_kerbs', bmK, [cast_m or hatch_m]), C.new_obj('roof_sedum', bmS, [sed]), C.new_obj('roof_pv', bmP, [pv_m]), C.new_obj('roof_pv_frames', bmF, [frame_m]), C.new_obj('roof_hatches', bmH, [hatch_m])]
ntr = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in ob)
ROOF_OBJS = ob   # joined into the hw_deck_LOD* nodes by deck.py (they carry COLOR_0; the baked LOD meshes must not)
REPORT['roof'] = {'tris': ntr, 'pv_modules': NPV}
print('ROOF', ntr, 'tris,', NPV, 'PV modules')
