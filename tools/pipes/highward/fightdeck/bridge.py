"""hw_glass_bridge fight-deck round (22 Dec). Runs in Blender 4.5 on the gated, shipped bridge glb (forms.py
_glass_suspension -> craft bake -> lod -> webp re-export), frame = the forms.py frame (span centred on x, deck top 1.6).
Batch-2 review (BLOCK) and what this does about it:
  D5 the glass floor read as an opaque dark strip: every 1.5 m bay had a full-size black rubber 'pad strip' under its
     glass (forms.py), so the transmission showed black rubber. Out; real setting blocks are narrow pads on the beams.
     The floor glass becomes real laminated structural glass: clear with a faint green body, a ceramic frit dot field
     with a solid frit border (anti-slip, the way glass walkways are made), green edges, sharp reflections; under it
     two longitudinal stringers join the cross beams so the support grid reads through the glass.
  D6 short thin towers and a flat cable: portals rebuilt as tapered box-section legs 19 m tall with a cross head and
     cast saddles, a portal beam over head height; main cables re-hung on a deeper sag (span/8.3) at 140 mm, hangers
     and clamps re-drawn on the new cable line.
  D7 small blocks hanging off the abutment: the wind-cable anchor blocks sat 2.4 m outside the landing; the landings
     get stone wings under them.
  D8 backstays ended in a flat slab: anchor blocks rebuilt as stepped gravity anchorages with a steel socket plate,
     bolts and a splay collar where each backstay enters.
  /tmp/bpy45/bin/python bridge.py -- IN.glb SPEC.json TEXDIR OUT.glb"""
import bpy, bmesh, sys, os, json, math, time
from mathutils import Vector as V3, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import common as C
A = sys.argv[sys.argv.index('--') + 1:]; IN, SPEC, TEX, OUT = A[:4]
spec = json.load(open(SPEC)); F = spec['fit']; ID = spec['id']
t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=IN)
root = bpy.data.objects[ID]; LODS = C.lod_objects(ID)
span = F['span_m']; Wd = F['deck_w']; W2 = Wd / 2; zd = F['deck_z']; zgt = zd - 0.09
yc = W2 + F.get('cable_out_m', 0.3); back = F.get('backstay_m', 7.0); land = F.get('landing_m', 2.0)
s_h = F.get('hanger_m', 1.5); nb = max(2, int(round(span / s_h))); s_h = span / nb
x0, x1 = -span / 2, span / 2
# the new portal and cable line (fight-deck round): deck clear height under the portal beam >= 4.4 m
SAG = float(os.environ.get('HW_BR_SAG', 14.5)); LOW = F.get('cable_low_m', 1.7); RC = 0.07; zc0 = zd + LOW; zt = zc0 + SAG
def zc(x): return zc0 + 4 * SAG * (x / span) ** 2
REPORT = {'id': ID, 'sag_m': SAG, 'saddle_z': zt}
DK = os.path.join(TEX, 'deck')

# ------------------------------------------------------------------ old parts out
def old_part(c, nrm, mat, vs):
  x, y, z = c.x, c.y, c.z; ax = abs(abs(x) - span / 2)
  if mat.startswith('hw_cable_paint'): return z > 1.0                      # main cables + backstays (wind cables stay at 0.76)
  if mat.startswith('hw_paint_scan'):                                        # white steel: tower legs, cross head, strut
    return ax < 1.0 and (z > 2.75 or (abs(y) > 1.74 and z > 1.45))
  if mat.startswith('baked_lacquer'):
    if ax < 0.8 and abs(abs(y) - yc) < 0.62 and (z > 2.75 or 1.45 < z < 1.72): return True      # saddles, base plates
    if abs(x) < span / 2 - 0.1 and abs(abs(y) - yc) < 0.07 and z > 1.55: return True             # hangers + clamps above the deck
    if abs(x) < span / 2 + 0.1 and abs(y) < W2 - 0.04 and 1.495 < z < 1.545 and all(1.49 < v.z < 1.55 for v in vs): return True   # black rubber sheets under the glass
    bx = span / 2 + back + 0.4; ab = F.get('anchor_m', [2.4, 1.6, 1.4])
    if abs(abs(x) - bx) < ab[0] / 2 + 0.05 and abs(abs(y) - yc) < ab[1] / 2 + 0.05 and z > zd - 0.15: return True   # old anchor blocks
  return False
for k, L in enumerate(LODS):
  n = C.delete_faces(L, old_part); print('BRIDGE LOD%d: %d old faces out' % (k, n))

# ------------------------------------------------------------------ materials
def T(n): return os.path.join(DK, n)
WHITE = C.pbr('hw_white_steel_paint', col=tuple(F.get('paint', (0.62, 0.62, 0.6))), rough=0.42, spec=0.25)
CABLE = C.pbr('hw_cable_white_paint', col=tuple(F.get('cable_paint', (0.5, 0.5, 0.49))), rough=0.45, spec=0.25)
STAIN = C.pbr('hw_stainless_steel', col=(0.62, 0.62, 0.6), rough=0.3, metal=1.0)
CAST = C.pbr('hw_cast_stone', col=(1, 1, 1), rough=0.7, d=T('cast_d.png'), n=T('cast_n.png'), arm=T('cast_arm.png'), scale=(0.5, 0.5), spec=0.15)
PAD = C.pbr('hw_setting_block_rubber', col=(0.03, 0.03, 0.032), rough=0.7, spec=0.2)
GEDGE = C.pbr('hw_glass_edge_green', col=(0.12, 0.3, 0.24), rough=0.05, transmission=0.6, ior=1.52, spec=0.5)
def glass_floor_mat():
  """laminated structural glass: clear (green body tint), frit dots + a solid frit border in the base colour and the
  transmission map (frit = opaque ceramic), sharp reflections"""
  m = bpy.data.materials.new('hw_glass_floor_fritted'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  uv = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / s_h, 1 / (Wd - 0.12), 1)
  nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])
  td = C.img_tex(nt, os.path.join(TEX, 'frit_d.png'), True); nt.links.new(mp.outputs['Vector'], td.inputs['Vector']); nt.links.new(td.outputs['Color'], b.inputs['Base Color'])
  tt = C.img_tex(nt, os.path.join(TEX, 'frit_t.png'), False); nt.links.new(mp.outputs['Vector'], tt.inputs['Vector'])
  sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tt.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Red'], b.inputs['Transmission Weight'])
  b.inputs['Roughness'].default_value = 0.04; b.inputs['Metallic'].default_value = 0.0; b.inputs['IOR'].default_value = 1.52; b.inputs['Specular IOR Level'].default_value = 0.5
  return m
GFLOOR = glass_floor_mat()

# floor glass: the panel UVs become bay-local (u along the span per bay, v across), the side faces get the green edge
for L in LODS:
  me = L.data; names = [m.name for m in me.materials]
  if 'hw_glass_floor' not in names: continue
  for mm in (GFLOOR, GEDGE): me.materials.append(mm)
  gi, ei = len(me.materials) - 2, len(me.materials) - 1; fi = names.index('hw_glass_floor')
  bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
  for f in bm.faces:
    if f.material_index != fi: continue
    if abs(f.normal.z) < 0.5: f.material_index = ei; continue
    f.material_index = gi; cx = f.calc_center_median().x; i0 = math.floor((cx - x0) / s_h)
    for l in f.loops: l[uvl].uv = (((l.vert.co.x - x0) - i0 * s_h), (l.vert.co.y + (W2 - 0.06)))
  bm.to_mesh(me); bm.free()

bm_ = {}
def B(m):
  if m.name not in bm_: bm_[m.name] = (bmesh.new(), m)
  return bm_[m.name][0]
def tube(m, pts, r, sides=12):
  for a, b in zip(pts[:-1], pts[1:]): C.cyl(B(m), a, b, r, sides=sides, cap=False)
def taper_box(m, p0, p1, w0, d0, w1, d1):
  """box section from p0 (w0 x d0) to p1 (w1 x d1), w along x, d along y"""
  bm = B(m); vs = []
  for p, w, d in ((p0, w0, d0), (p1, w1, d1)):
    vs.append([bm.verts.new(V3(p) + V3((sx * w / 2, sy * d / 2, 0))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
  fs = [bm.faces.new((vs[0][i], vs[0][(i + 1) % 4], vs[1][(i + 1) % 4], vs[1][i])) for i in range(4)]
  fs += [bm.faces.new(vs[0][::-1]), bm.faces.new(vs[1])]; C.boxuv(bm, fs, 1.0)

# ------------------------------------------------------------------ portals
LEAN = 0.35   # legs lean in 0.35 m over the height (A-portal)
for sx in (-1, 1):
  xt = sx * span / 2
  for sy in (-1, 1):
    yb, ytop = sy * (yc + LEAN), sy * yc
    taper_box(WHITE, (xt, yb, zd - 0.02), (xt, ytop, zt - 0.35), 0.95, 0.75, 0.62, 0.5)
    C.box(B(STAIN), (xt, yb, zd + 0.04), (1.5, 1.25, 0.1))                                    # base plate
    for bx in (-0.6, 0.6):
      for by in (-0.48, 0.48): C.cyl(B(STAIN), (xt + bx, yb + by, zd + 0.09), (xt + bx, yb + by, zd + 0.16), 0.035, sides=6)
    # cast saddle: a block with the cable groove curved over it (drawn as a short arc of cable bearing on it)
    C.box(B(STAIN), (xt, ytop, zt - 0.2), (1.3, 0.55, 0.32))
    C.box(B(STAIN), (xt, ytop, zt - 0.02), (0.9, 0.36, 0.1))
  C.box(B(WHITE), (xt, 0, zt - 0.65), (0.8, 2 * yc + 0.9, 0.7))                                 # cross head under the saddles
  C.box(B(WHITE), (xt, 0, zd + 4.6), (0.55, 2 * (yc + LEAN * (4.6 / (zt - zd))) - 0.2, 0.45))   # portal beam, 4.4 m clear over the deck
  for sy in (-1, 1):   # aircraft warning lamp on each tower top, a small lens housing
    C.cyl(B(STAIN), (xt, sy * yc, zt + 0.12), (xt, sy * yc, zt + 0.3), 0.08, sides=10)

# ------------------------------------------------------------------ cables, hangers, clamps, backstays, anchorages
ab_x = span / 2 + back
for sy in (-1, 1):
  ys = sy * yc
  pts = [V3((x0 + span * i / 60, ys, zc(x0 + span * i / 60) + RC)) for i in range(61)]
  tube(CABLE, pts, RC, sides=14)
  for sx in (-1, 1):
    za = zd + 1.55; pa = V3((sx * (ab_x - 0.6), ys, za)); pt = V3((sx * span / 2, ys, zt + RC))
    tube(CABLE, [pt, pt + (pa - pt) * 0.5, pa], RC, sides=14)
    # anchorage: stepped gravity block (cast stone) rising to meet the backstay, steel socket plate square to it
    d = (pt - pa).normalized()
    C.box(B(CAST), (sx * (ab_x + 0.9), ys, zd + 0.55), (4.2, 2.3, 1.1))
    C.box(B(CAST), (sx * (ab_x + 0.5), ys, zd + 1.25), (2.6, 1.9, 0.5))
    sock = pa + d * 0.05
    C.cyl(B(STAIN), sock - d * 0.3, sock + d * 0.25, 0.26, sides=16)                            # socket housing
    C.cyl(B(STAIN), sock + d * 0.25, sock + d * 0.7, 0.12, sides=14)                            # splay collar
    plate = V3((sx * (ab_x - 0.25), ys, zd + 1.25))
    C.box(B(STAIN), tuple(plate), (0.06, 1.2, 0.9))
    for by in (-0.42, 0.42):
      for bz in (-0.3, 0.3): C.cyl(B(STAIN), plate + V3((-sx * 0.03, by, bz)), plate + V3((-sx * 0.12, by, bz)), 0.035, sides=6)
  for i in range(1, nb):
    x = x0 + s_h * i; ztop = zc(x)
    C.cyl(B(STAIN), (x, ys, zd - 0.06), (x, ys, ztop - 0.02), 0.02, sides=8, cap=False)
    C.box(B(STAIN), (x, ys, ztop + RC * 0.1), (0.12, 0.2, 0.18))                                # cable clamp band

# ------------------------------------------------------------------ under the glass: setting blocks, stringers
for i in range(nb + 1):
  x = x0 + s_h * i
  for yy in (-1.0, 0.0, 1.0):
    C.box(B(PAD), (x, yy * (W2 - 0.4), zgt + 0.012), (0.14, 0.5, 0.024))
for yy in (-0.85, 0.85):
  C.box(B(WHITE), (0, yy, zgt - 0.113), (span, 0.08, 0.2))   # T-stringers between the cross beams (top 3 mm under the beam tops: coplanar there)
# landing wings under the wind-cable anchors (they hung 2.4 m outside the landing)
wo = F.get('wind_out_m', 3.0); yw_ = yc + 0.25 + wo
Lw = W2 + 2 * (yc - W2) / 2 + F.get('tower_r', 0.3) + 0.6
for sx in (-1, 1):
  for sy in (-1, 1):
    y0_, y1_ = sy * 2.95, sy * (yw_ + 0.8)   # butts the landing side; its underside sat coplanar on the landing's (world_rules surfaces)
    fs = C.box(B(CAST), (sx * (span / 2 + 1.0), (y0_ + y1_) / 2, (zd - 0.1) / 2 + 0.001), (3.4, abs(y1_ - y0_), zd - 0.1))
    bmesh.ops.delete(B(CAST), geom=[f for f in fs if f.normal.z < -0.9], context='FACES_ONLY')

objs = []
for nm, (bm, m) in bm_.items():
  objs.append(C.new_obj('br_' + nm, bm, [m]))
ntri = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
for k, L in enumerate(LODS):
  cp = []
  for o in objs:
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); cp.append(c)
  C.join_into(L, cp)
for o in objs: bpy.data.objects.remove(o)
# the collider/frame extras: height grows with the portals (origin and x/z extent unchanged)
ph = root.get('physics')
try:
  ph = ph.to_dict() if hasattr(ph, 'to_dict') else dict(ph)
  for c in ph.get('colliders', []):
    c['size'][2] = round(zt + 0.5, 3); c['centre'][2] = round((zt + 0.5) / 2, 3)
  root['physics'] = ph
except Exception as e: print('PHYSICS_EXTRAS_KEPT', e)
REPORT['new_tris_per_lod'] = ntri
for o in bpy.context.scene.objects: o.select_set(False)
root.select_set(True)
for c in root.children_recursive: c.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
  export_image_format='WEBP', export_image_quality=int(os.environ.get('HW_WEBP_Q', 88)), export_apply=False, export_animations=False)
REPORT['seconds'] = round(time.time() - t0, 1)
json.dump(REPORT, open(OUT + '.report.json', 'w'), indent=1)
print('BRIDGE_OUT', OUT, os.path.getsize(OUT), REPORT)
