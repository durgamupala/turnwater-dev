# deck.py: stage C of island.py (exec'd there: C, S, R, D, F, LODS, root, REPORT, TEX, HERE in scope).
# The 96 m deck as the Highward fight ground (Season 0, third person at 3.6 m: the surface, the rim and the furniture
# are seen at 1.5-10 m all fight long). The batch-2 review saw a ground-level promenade of one repeated checker paving
# (the game's world-planar paving shader on the baked deck) with nothing at the edge to say "2 km up". Rebuilt as:
#  - real paving zones, each its own scanned material with macro variation in COLOR_0 (no visible tile repeat):
#    blue-grey stone flags in the garden rooms, granite slabs down the promenade between the towers, warm concrete
#    pavers on the outer walk, hardwood decking on the bridge-side overlook, the deck line (a tram track: grooved
#    rails set flush in asphalt between granite kerbs), a granite rim band
#  - slot drains, point drains, steel vent grates, inlaid LED strips (promenade edges, radial wayfinding lines to the
#    overlook, a ring light along the rim band), worn darker walking lines
#  - raised beds with low hedges (scanned shrubs) round the outer walk, cover planters, stone benches with timber
#    tops, bins, bollards, a tram-stop shelter, wayfinding pylons (abstract map + arrows, no text), rescue-line
#    cabinets and viewing telescopes at the rim
#  - the rim: an anodised base-shoe channel clamping the glass balustrade, green laminated glass edges, an LED
#    handrail strip; the existing glass panes, posts and stainless handrail stay
#  - open fight space ~30 x 32 m between the towers' east end and the overlook (x 15..46, |y| < 15): only flush
#    things in it (paving, rails, drains, grates, light strips); cover sits at its edges.
# Built at the forms.py scale (deck top 370.0) and scaled by S like the shipped build. New nodes hw_deck_LOD0/1/2.
import bmesh, random as _rnd
from mathutils import Vector as V3, Matrix
DK = os.path.join(TEX, 'deck'); SC = os.environ.get('SCATTER_BL', os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))), 'assets', 'scatter_bl'))
Z0 = F['keel_d'] + F.get('deck_t', 3.0)   # 370.0: top of the old paving (forms.py zd)
rng = _rnd.Random(2212)
R_TI, R_TO, R_OB, R_RB = 0.72 * R, 0.82 * R, 46.6, R - 0.15   # track in/out, outer band end, rim band end (old paving edge)
GAUGE = 1.435; R_RAIL = (R_TI + R_TO) / 2
TOWERS = F['towers']
def in_apron(x, y, m=0.0):
  return any(abs(x - t['x']) < t['w'] / 2 + 3.5 + m and abs(y - (t['y'] + (0.5 if t['y'] >= 0 else -0.5))) < t['d'] / 2 + 2.5 + m for t in TOWERS)
FIGHT = (15.0, 44.8, -15.0, 15.0)   # x0, x1, y0, y1: keep clear of anything but flush surfaces

# ------------------------------------------------------------------ materials (scan maps graded in tex_deck.py)
def T(n): return os.path.join(DK, n)
MAT = {}
def mat(key, **kw):
  if key not in MAT: MAT[key] = C.pbr(key, **kw)
  return MAT[key]
def scanmat(key, base, tile, rough=0.8, nstr=1.0, spec=0.15, arm=False):
  """a scanned surface: diffuse + normal; roughness a constant (the scans' rough maps sit at 0.77-0.87 with little
  spread, not worth 1-2 MB a map on a phone), arm only where it carries real variation (oiled decking)"""
  m = C.pbr(key, col=(1, 1, 1), rough=rough, d=T(base + '_d.png'), n=T(base + '_n.png'),
            arm=T(base + '_arm.png') if arm else None, scale=(1 / tile, 1 / tile), nstr=nstr, spec=spec)
  vcol_multiply(m); MAT[key] = m; return m
def vcol_multiply(m):
  """base colour x COLOR_0 (macro variation, worn lines): the exporter writes COLOR_0 when a Color Attribute node
  feeds the base colour through a multiply, and three.js multiplies it in"""
  nt = m.node_tree; b = nt.nodes['Principled BSDF']; lk = b.inputs['Base Color'].links
  if not lk: return
  src = lk[0].from_socket; ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(src, mx.inputs[6]); nt.links.new(ca.outputs['Color'], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
M_IN = scanmat('hw_deck_stone_flags', 'large_floor_tiles_02', 3.0, rough=0.82)
M_PROM = scanmat('hw_deck_granite_slabs', 'granite_tile_04', 2.0, rough=0.75)
M_OUT = scanmat('hw_deck_concrete_pavers', 'rectangular_paving', 2.0, rough=0.86)
M_RIM = scanmat('hw_deck_granite_rim', 'granite_tile_04', 2.0, rough=0.75)
M_ASPH = scanmat('hw_deck_line_asphalt', 'worn_asphalt', 2.0, rough=0.88)
M_WOOD = scanmat('hw_deck_hardwood_decking', 'wood_floor_deck', 1.8, arm=True)
M_CAST = scanmat('hw_cast_stone', 'cast', 2.0, rough=0.7)
M_GRATE = C.pbr('hw_vent_grating_painted_steel', col=(1, 1, 1), rough=0.5, d=T('grating_d.png'), n=T('grating_n.png'), arm=T('grating_arm.png'), scale=(1 / 0.6, 1 / 0.6), spec=0.5)
M_HEDGE = C.pbr('hw_hedge_privet_leaves', col=(0.62, 0.7, 0.55), rough=0.8, d=T('hedge_d.png'), n=T('hedge_n.png'), scale=(2.0, 2.0), nstr=1.2, spec=0.2)
M_SOIL = C.pbr('hw_bed_soil', col=(1, 1, 1), rough=0.9, d=T('soil_d.png'), n=T('soil_n.png'), scale=(1.0, 1.0), spec=0.1)
M_STEEL = mat('hw_stainless_steel', col=(0.62, 0.62, 0.6), rough=0.32, metal=1.0)
M_FRAME = mat('hw_drain_frame_steel', col=(0.36, 0.36, 0.35), rough=0.55, metal=1.0)   # galvanised, dull: a bright line at grazing read as a painted stripe
M_ALU = mat('hw_anodised_aluminium_metal', col=(0.13, 0.13, 0.14), rough=0.38, metal=1.0)
M_RAIL = mat('hw_rail_steel', col=(0.52, 0.51, 0.49), rough=0.22, metal=1.0)
M_SLOT = mat('hw_drain_slot_dark', col=(0.17, 0.17, 0.17), rough=0.9, spec=0.1)
M_LED = mat('hw_led_strip', col=(0.06, 0.055, 0.05), rough=0.3, emit=(1.0, 0.82, 0.58), emit_str=0.9, spec=0.15)
M_LEDC = mat('hw_led_strip_cool', col=(0.05, 0.055, 0.06), rough=0.3, emit=(0.62, 0.82, 1.0), emit_str=0.8, spec=0.15)
M_DPAINT = mat('hw_dark_grey_paint', col=(0.16, 0.165, 0.17), rough=0.5, spec=0.25)
M_RED = mat('hw_rescue_red_paint', col=(0.42, 0.035, 0.025), rough=0.45, spec=0.25)
M_WHITE = mat('hw_white_paint', col=(0.7, 0.7, 0.68), rough=0.5, spec=0.2)
M_TIMBER = scanmat('hw_bench_timber', 'wood_floor_deck', 1.0, arm=True)
M_GLASS = mat('hw_glass_shelter', col=(0.86, 0.93, 0.91), rough=0.03, transmission=1.0, ior=1.52, spec=0.5)
M_GEDGE = mat('hw_glass_edge_green', col=(0.12, 0.3, 0.24), rough=0.05, transmission=0.6, ior=1.52, spec=0.5)
M_SIGN = mat('hw_sign_glass_screen', col=(0.02, 0.02, 0.025), rough=0.08, spec=0.5)
def _sign_emit(m):
  nt = m.node_tree; b = nt.nodes['Principled BSDF']; t = C.img_tex(nt, T('sign_e.png'), True)
  nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6
_sign_emit(M_SIGN)

BMS = {}
def B(m):
  if m.name not in BMS: BMS[m.name] = (bmesh.new(), m)
  return BMS[m.name][0]

# ------------------------------------------------------------------ macro variation (COLOR_0), smooth value noise
def _h(ix, iy, s): return ((ix * 374761393 + iy * 668265263 + s * 982451653) & 0xffffffff) / 4294967295.0
def vnoise(x, y, sc, s=0):
  x /= sc; y /= sc; ix, iy = math.floor(x), math.floor(y); fx, fy = x - ix, y - iy
  ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
  a, b_, c_, d_ = _h(ix, iy, s), _h(ix + 1, iy, s), _h(ix, iy + 1, s), _h(ix + 1, iy + 1, s)
  return (a * (1 - ux) + b_ * ux) * (1 - uy) + (c_ * (1 - ux) + d_ * ux) * uy
PATHS = [((-34.0, 0.0), (46.0, 0.0), 1.8), ((16.0, -12.0), (44.0, -4.0), 1.2), ((16.0, 12.0), (44.0, 4.0), 1.2),
         ((0.0, 3.6), (0.0, 34.0), 1.3), ((0.0, -3.6), (0.0, -34.0), 1.3), ((-16.0, 0.0), (-44.0, 0.0), 1.4)]
def _dseg(x, y, a, b_):
  ax, ay = a; bx, by = b_; dx, dy = bx - ax, by - ay; t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
  return math.hypot(x - ax - t * dx, y - ay - t * dy)
def vcol(x, y):
  n = 0.6 * vnoise(x, y, 9.0, 1) + 0.4 * vnoise(x, y, 3.2, 2)
  c = 0.9 + 0.2 * n                                      # +-10 % macro tone: no two slabs alike at 10 m
  w = max([math.exp(-(_dseg(x, y, a, b_) / wd) ** 2) for a, b_, wd in PATHS] + [0.0])
  c *= 1.0 - 0.1 * w                                     # walked lines: darker, a touch warmer (grime polished in)
  r = math.hypot(x, y)
  c *= 1.0 - 0.12 * max(0.0, (r - (R_RB - 1.2)) / 1.2) ** 1.5   # dirt drifts against the parapet
  warm = 1.0 + 0.03 * w
  return (min(1.0, c * warm), min(1.0, c), min(1.0, c * (1 - 0.02 * w)), 1.0)

# ------------------------------------------------------------------ surfaces
TWO = 2 * math.pi; NA_FULL = 180
def ring_faces(bm, r0, r1, a0, a1, z, cell=1.25, uv='planar', vc=True):
  """flat annular sector at height z, ~cell m cells; uv planar (x, y) or polar (arc length, radius) in metres"""
  nr = max(1, int(math.ceil((r1 - r0) / cell)))
  # one angular step for every band (NA_FULL round the circle): bands with their own chord counts overlapped in slivers
  # along every band edge (world_rules surfaces: 1700 coplanar pairs, z-fight lines at range)
  na = max(3, int(math.ceil((a1 - a0) / TWO * (NA_FULL if r1 > 3.01 else 48) - 1e-6)))
  uvl = bm.loops.layers.uv.verify(); cl = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
  grid = [[bm.verts.new(V3(((r0 + (r1 - r0) * i / nr) * math.cos(a0 + (a1 - a0) * j / na), (r0 + (r1 - r0) * i / nr) * math.sin(a0 + (a1 - a0) * j / na), z))) for j in range(na + 1)] for i in range(nr + 1)]
  fs = []
  for i in range(nr):
    for j in range(na):
      q0 = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]   # wound so the top faces up
      q = []
      for v_ in q0:
        if not any((v_.co - w_.co).length < 1e-6 for w_ in q): q.append(v_)
      if len(q) < 3: continue
      if z < Z0 + 0.001 and all(in_apron(v_.co.x, v_.co.y, -0.02) for v_ in q): continue   # under a kept tower apron (2 cm over): z-fought at range
      try: f = bm.faces.new(q)
      except ValueError: continue
      fs.append(f)
      for l in f.loops:
        p = l.vert.co
        if uv == 'planar': l[uvl].uv = (p.x, p.y)
        else:
          a_ = math.atan2(p.y, p.x)
          while a_ < a0 - 1e-6: a_ += 2 * math.pi
          l[uvl].uv = (a_ * R_RAIL, math.hypot(p.x, p.y))
        l[cl] = vcol(p.x, p.y) if vc else (1, 1, 1, 1)
  return fs
def disc_zone(m, r0, r1, uv='planar', bands=None):
  bands = bands or [r0, r1]
  for k in range(len(bands) - 1): ring_faces(B(m), bands[k], bands[k + 1], 0.0, TWO, Z0, uv=uv)
disc_zone(M_IN, 0.0, R_TI, bands=[0.0, 3.0, 8.0, 16.0, 26.0, R_TI - 0.2])
disc_zone(M_RIM, R_TI - 0.2, R_TI, uv='polar')                  # granite kerb, inner side of the deck line
disc_zone(M_ASPH, R_TI, R_TO, uv='polar', bands=[R_TI, R_RAIL - 1.2, R_RAIL + 1.2, R_TO])
disc_zone(M_RIM, R_TO, R_TO + 0.3, uv='polar')                  # kerb, outer side
disc_zone(M_OUT, R_TO + 0.3, R_OB, bands=[R_TO + 0.3, 43.0, R_OB])
disc_zone(M_RIM, R_OB, R_RB, uv='polar')

def slab(m, pts, z_top, z_bot, uvm=1.0, vc=True):
  """closed slab from a 2D outline (counter-clockwise), top at z_top"""
  bm = B(m); uvl = bm.loops.layers.uv.verify(); cl = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
  top = [bm.verts.new(V3((x, y, z_top))) for x, y in pts]; bot = [bm.verts.new(V3((x, y, z_bot))) for x, y in pts]
  fs = [bm.faces.new(top)]
  n = len(pts)
  for i in range(n):
    j = (i + 1) % n; fs.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
  C.boxuv(bm, fs, uvm)
  for f in fs:
    for l in f.loops: l[cl] = vcol(l.vert.co.x, l.vert.co.y) if vc else (1, 1, 1, 1)
  return fs
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def sector(r0, r1, a0, a1, n=None):
  n = n or max(4, int((a1 - a0) * r1 / 1.0))
  return [(r1 * math.cos(a0 + (a1 - a0) * k / n), r1 * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)] + \
         [(r0 * math.cos(a1 - (a1 - a0) * k / n), r0 * math.sin(a1 - (a1 - a0) * k / n)) for k in range(n + 1)]
def sector_slab(m, r0, r1, a0, a1, z_top, z_bot, cell=1.25, uv='polar'):
  bm = B(m); fs = ring_faces(bm, r0, r1, a0, a1, z_top, cell=cell, uv=uv)
  na = max(3, int(math.ceil((a1 - a0) * r1 / cell)))
  def edge(r, flip):
    for j in range(na):
      a_, b_ = a0 + (a1 - a0) * j / na, a0 + (a1 - a0) * (j + 1) / na
      p = [V3((r * math.cos(a_), r * math.sin(a_), z_bot)), V3((r * math.cos(b_), r * math.sin(b_), z_bot)), V3((r * math.cos(b_), r * math.sin(b_), z_top)), V3((r * math.cos(a_), r * math.sin(a_), z_top))]
      if flip: p = p[::-1]
      f = bm.faces.new([bm.verts.new(q) for q in p]); C.boxuv(bm, [f], 1.0)
  edge(r1, False); edge(r0, True)
  for a_, flip in ((a0, True), (a1, False)):
    p = [V3((r0 * math.cos(a_), r0 * math.sin(a_), z_bot)), V3((r1 * math.cos(a_), r1 * math.sin(a_), z_bot)), V3((r1 * math.cos(a_), r1 * math.sin(a_), z_top)), V3((r0 * math.cos(a_), r0 * math.sin(a_), z_top))]
    if flip: p = p[::-1]
    f = bm.faces.new([bm.verts.new(q) for q in p]); C.boxuv(bm, [f], 1.0)

def arc_strip(m, rc, w, a0, a1, z_top, h, seg_m=1.0, sides=True):
  """a strip of width w centred on radius rc (drain frames, rails, kerbs, LED lines): top + both sides"""
  bm = B(m); n = max(2, int(math.ceil((a1 - a0) * rc / seg_m))); uvl = bm.loops.layers.uv.verify()
  ri, ro = rc - w / 2, rc + w / 2
  P = lambda r, a, z: bm.verts.new(V3((r * math.cos(a), r * math.sin(a), z)))
  for k in range(n):
    a_, b_ = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
    q = [P(ri, a_, z_top), P(ro, a_, z_top), P(ro, b_, z_top), P(ri, b_, z_top)]; f = bm.faces.new(q)
    for l in f.loops: l[uvl].uv = (math.atan2(l.vert.co.y, l.vert.co.x) * rc, math.hypot(l.vert.co.x, l.vert.co.y))
    if sides:
      for r_, fl in ((ri, True), (ro, False)):
        q = [P(r_, a_, z_top - h), P(r_, b_, z_top - h), P(r_, b_, z_top), P(r_, a_, z_top)]
        if fl: q = q[::-1]
        bm.faces.new(q)
def line_strip(m, p0, p1, w, z_top, h):
  p0 = V3((p0[0], p0[1], 0)); p1 = V3((p1[0], p1[1], 0)); d = p1 - p0; L = d.length; yaw = math.atan2(d.y, d.x); c = (p0 + p1) / 2
  C.box(B(m), (c.x, c.y, z_top - h / 2), (L, w, h), yaw=yaw)

# promenade between the towers: granite slabs 12 mm proud, slot drain on the centre line, LED lines at both edges
slab(M_PROM, rect(-R_TI + 0.3, -4.0, R_TI - 0.3, 4.0), Z0 + 0.012, Z0 - 0.01)
line_strip(M_FRAME, (-R_TI + 0.8, 0.0), (R_TI - 0.8, 0.0), 0.12, Z0 + 0.016, 0.03)
line_strip(M_SLOT, (-R_TI + 0.85, 0.0), (R_TI - 0.85, 0.0), 0.025, Z0 + 0.0175, 0.03)
for sy in (-3.75, 3.75): line_strip(M_LED, (-R_TI + 1.0, sy), (R_TI - 1.0, sy), 0.03, Z0 + 0.016, 0.03)
# deck line: grooved tram rails flush in the asphalt (head 60 mm steel, groove 40 mm dark), granite kerbs both sides
for rr in (R_RAIL - GAUGE / 2, R_RAIL + GAUGE / 2):
  arc_strip(M_RAIL, rr, 0.06, 0.0, TWO, Z0 + 0.003, 0.03, seg_m=0.8, sides=False)   # flush: the head is all that shows
  arc_strip(M_SLOT, rr - 0.05, 0.04, 0.0, TWO, Z0 + 0.003, 0.03, seg_m=0.8, sides=False)
arc_strip(M_LEDC, R_OB - 0.12, 0.05, 0.0, TWO, Z0 + 0.004, 0.03, seg_m=1.0)   # ring light along the rim band
# overlook decking on the bridge side (east), on battens 20 mm proud, an LED line at its inner edge, drain at the step
A_OV = math.radians(28)
sector_slab(M_WOOD, R_TO + 0.9, R_OB - 0.2, -A_OV, A_OV, Z0 + 0.02, Z0 - 0.01)
arc_strip(M_LED, R_TO + 0.75, 0.05, -A_OV, A_OV, Z0 + 0.016, 0.03)
# east fight plaza: radial LED wayfinding lines toward the overlook and the bridge, four steel vent grates in frames,
# a slot drain along its west edge; nothing raised inside FIGHT
for a_deg in (-16, 16):
  a_ = math.radians(a_deg); r0_ = 16.5 / math.cos(a_)
  line_strip(M_LED, (r0_ * math.cos(a_), r0_ * math.sin(a_)), ((R_TI - 0.6) * math.cos(a_), (R_TI - 0.6) * math.sin(a_)), 0.025, Z0 + 0.010, 0.02)
# plaza 'carpet': flush granite bands (0.5 m) on a 7.5 m grid over the stone flags (east and west plazas), as real
# squares are laid; they break the flag field into rooms and give the eye a scale at 3-10 m
for sx in (1, -1):
  for xb in (19.0, 26.5):
    x_ = sx * xb; slab(M_PROM, rect(x_ - 0.25, -14.0, x_ + 0.25, -4.0), Z0 + 0.005, Z0 - 0.01); slab(M_PROM, rect(x_ - 0.25, 4.0, x_ + 0.25, 14.0), Z0 + 0.005, Z0 - 0.01)
  for yb in (-11.25, 11.25):   # 3 mm over the cross bands: crossing tops in one plane z-fight
    slab(M_PROM, rect(min(sx * 16.0, sx * 33.6), yb - 0.25, max(sx * 16.0, sx * 33.6), yb + 0.25), Z0 + 0.008, Z0 - 0.01)
for gx, gy in ((22.0, -9.0), (22.0, 9.0), (29.5, -6.9), (29.5, 6.9)):
  for (fx, fy, fw, fh) in ((gx, gy - 1.25, 1.4, 0.1), (gx, gy + 1.25, 1.4, 0.1), (gx - 0.65, gy, 0.1, 2.4), (gx + 0.65, gy, 0.1, 2.4)):   # side bars butt the end bars (corner overlaps z-fought)
    if fh > 2: fh = 2.4 - 0.2 - 0.0005
    C.box(B(M_FRAME), (fx, fy, Z0 + 0.003), (fw, fh, 0.008))          # angle frame round the grate
  bmg = B(M_GRATE); f = C.box(bmg, (gx, gy, Z0 + 0.0025), (1.2, 2.4, 0.004))
  for gf in f: C.boxuv(bmg, [gf], 1.0)
for y0_, y1_ in ((-14.0, -4.05), (4.05, 14.0)):   # stops at the promenade slab (its LED lines crossed it in one plane)
  line_strip(M_FRAME, (15.4, y0_), (15.4, y1_), 0.12, Z0 + 0.016, 0.03); line_strip(M_SLOT, (15.4, y0_ + 0.05), (15.4, y1_ - 0.05), 0.025, Z0 + 0.0175, 0.03)
# point drains by the planters and kerbs (300 mm square steel grates)
for k in range(8):
  a_ = TWO * (k + 0.5) / 8 + 0.12; x_, y_ = 0.66 * R * math.cos(a_), 0.66 * R * math.sin(a_)
  for (fx, fy, fw, fh) in ((x_, y_ - 0.16, 0.34, 0.03), (x_, y_ + 0.16, 0.34, 0.03), (x_ - 0.16, y_, 0.03, 0.2895), (x_ + 0.16, y_, 0.03, 0.2895)): C.box(B(M_FRAME), (fx, fy, Z0 + 0.003), (fw, fh, 0.008))
  C.box(B(M_GRATE), (x_, y_, Z0 + 0.0025), (0.3, 0.3, 0.004))

# ------------------------------------------------------------------ the rim: base shoe, glass edge, LED handrail
RG = R - 0.12   # glass line (forms.py)
arc_strip(M_ALU, RG + 0.02, 0.24, 0.0, TWO, Z0 + 0.24, 0.26, seg_m=1.0)   # to r 48.02: covers the slab edge (its top is gone)
# safety balustrade at the 2 km drop (round 3 review D8: the old 1 m panes did not read; matches hw_cover_rail_broken):
# brushed stainless round posts on base plates every ~1.3 m, laminated glass panes clamped between them (green edge),
# a 54 mm round handrail at 1.10 m with an LED line in its underside
M_BGLASS = mat('hw_rim_safety_glass_pane', col=(0.9, 0.96, 0.94), rough=0.04, transmission=1.0, ior=1.52, spec=0.5)
def ring_tube(bm, rc, zc, rad, sides=8, n=480):
  rings = []
  for j in range(n):
    a = TWO * j / n; c_ = V3((math.cos(a), math.sin(a), 0))
    rings.append([bm.verts.new(c_ * (rc + rad * math.cos(TWO * k / sides)) + V3((0, 0, zc + rad * math.sin(TWO * k / sides)))) for k in range(sides)])
  uvl = bm.loops.layers.uv.verify()
  for j in range(n):
    for k in range(sides):
      f = bm.faces.new((rings[j][k], rings[(j + 1) % n][k], rings[(j + 1) % n][(k + 1) % sides], rings[j][(k + 1) % sides])); f.smooth = True
      for l, (u, v) in zip(f.loops, ((j, k), (j + 1, k), (j + 1, k + 1), (j, k + 1))): l[uvl].uv = (u * TWO * rc / n, v * TWO * rad / sides)
NPOST = 188; RP_ = RG - 0.07; ZR = Z0 + 1.10
for k in range(NPOST):
  a = TWO * k / NPOST; c_ = V3((math.cos(a), math.sin(a), 0)); t_ = V3((-math.sin(a), math.cos(a), 0))
  p0 = c_ * RP_ + V3((0, 0, Z0 + 0.24)); fs = C.cyl(B(M_STEEL), p0 + V3((0, 0, 0.012)), p0 + V3((0, 0, ZR - 0.03 - (Z0 + 0.24))), 0.024, sides=8, cap=False)   # stands on its plate (a bottom cap there was coplanar)
  for f in fs: f.smooth = True
  C.box(B(M_STEEL), tuple(p0 + V3((0, 0, 0.006))), (0.14, 0.14, 0.012), yaw=a)                     # base plate on the shoe
  for zc in (Z0 + 0.62,):                                                                             # one clamp each side, glass edge in it
    for sd in (-1, 1):
      q = c_ * (RG - 0.02) + t_ * (sd * 0.05) + V3((0, 0, zc))
      C.box(B(M_STEEL), (q.x, q.y, q.z), (0.08, 0.05, 0.12), yaw=a)
  # pane between this post and the next (12 mm gaps), set 0.1 m into the shoe channel
  a1 = TWO * (k + 1) / NPOST; am = (a + a1) / 2; w = (a1 - a) * RG - 0.13 - 0.024
  cm = V3((math.cos(am), math.sin(am), 0)) * RG
  C.box(B(M_BGLASS), (cm.x, cm.y, (Z0 + 0.14 + Z0 + 1.02) / 2), (0.0215, w, 0.88), yaw=am)
  ce = V3((math.cos(am), math.sin(am), 0)) * RG
  C.box(B(M_GEDGE), (ce.x, ce.y, Z0 + 1.0235), (0.0235, w, 0.003), yaw=am)                          # its laminated top edge reads green
ring_tube(B(M_STEEL), RP_ + 0.03, ZR, 0.027, sides=8, n=360)
arc_strip(M_LED, RP_ + 0.03, 0.012, 0.0, TWO, ZR - 0.0265, 0.003, seg_m=0.8, sides=False)

# ------------------------------------------------------------------ furniture and planting
def bench(c, yaw, L=2.0):
  C.box(B(M_CAST), (c[0], c[1], Z0 + 0.2), (L, 0.5, 0.4), yaw=yaw, uvm=1.0)
  t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-math.sin(yaw), math.cos(yaw), 0))
  for k in range(5): C.box(B(M_TIMBER), (c[0] + n_.x * (-0.2 + 0.1 * k), c[1] + n_.y * (-0.2 + 0.1 * k), Z0 + 0.42), (L - 0.04, 0.085, 0.04), yaw=yaw)
  USE_PTS.append(('sit', c[0], c[1], Z0 + 0.44))
def bollard(c, h=0.9):
  bm = B(M_STEEL); C.cyl(bm, (c[0], c[1], Z0), (c[0], c[1], Z0 + h - 0.1), 0.1, sides=12); C.cyl(bm, (c[0], c[1], Z0 + h - 0.04), (c[0], c[1], Z0 + h), 0.1, sides=12)
  C.cyl(B(M_LED), (c[0], c[1], Z0 + h - 0.1), (c[0], c[1], Z0 + h - 0.04), 0.095, sides=12)
def bin_(c):
  C.cyl(B(M_STEEL), (c[0], c[1], Z0), (c[0], c[1], Z0 + 0.82), 0.26, sides=14); C.cyl(B(M_ALU), (c[0], c[1], Z0 + 0.82), (c[0], c[1], Z0 + 0.95), 0.27, sides=14)
def pylon(c, yaw):
  C.box(B(M_ALU), (c[0], c[1], Z0 + 1.15), (0.56, 0.16, 2.3), yaw=yaw)
  n_ = V3((-math.sin(yaw), math.cos(yaw), 0))
  for s_ in (1, -1):
    bm = B(M_SIGN); uvl = bm.loops.layers.uv.verify(); t_ = V3((math.cos(yaw), math.sin(yaw), 0)) * s_; o_ = V3((c[0], c[1], 0)) + n_ * (0.081 * s_)
    q = [o_ - t_ * 0.24 + V3((0, 0, Z0 + 0.35)), o_ + t_ * 0.24 + V3((0, 0, Z0 + 0.35)), o_ + t_ * 0.24 + V3((0, 0, Z0 + 2.15)), o_ - t_ * 0.24 + V3((0, 0, Z0 + 2.15))]
    f = bm.faces.new([bm.verts.new(p) for p in q])
    for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = uv

def hedge_box(L, W, H, place, cell=0.2, rr=0.22, seed=0):
  seed = int(seed * 7) % 997
  """a clipped hedge: a subdivided box with rounded top edges, lumpy by 3 cm (smooth noise), real-leaf foliage map in
  box UVs (metres); place(u, v, z) maps hedge-local coordinates (u along its length, v across, z up) to the deck"""
  bm = B(M_HEDGE); uvl = bm.loops.layers.uv.verify(); nu, nv, nz = max(2, int(L / cell)), max(2, int(W / cell)), max(2, int(H / cell))
  def P(u, v, z):   # rounded box: clamp to the inner box, push out by rr (bottom edges square, they sit in the soil)
    cu = max(-L / 2 + rr, min(L / 2 - rr, u)); cv = max(-W / 2 + rr, min(W / 2 - rr, v)); cz = max(-1e9, min(H - rr, z))
    d = V3((u - cu, v - cv, z - cz)); q = V3((cu, cv, cz)) + (d.normalized() * min(rr, d.length) if d.length > 1e-9 else d)
    k = 0.10 * (vnoise(u * 1.4 + seed, v * 1.4 + z * 1.4, 1.0, 5) - 0.5) + 0.05 * (vnoise(u * 4.5, v * 4.5 + z * 4.5, 1.0, 6) - 0.5) + 0.02 * (vnoise(u * 12, v * 12 + z * 12, 1.0, 7) - 0.5)
    nrm = d.normalized() if d.length > 1e-9 else V3((0, 0, 1)); return q + nrm * k, (u, v, z)
  faces = []
  def grid(a0, a1, b0, b1, n_a, n_b, fn):
    vs = [[None] * (n_b + 1) for _ in range(n_a + 1)]
    for i in range(n_a + 1):
      for j in range(n_b + 1):
        p, loc = fn(a0 + (a1 - a0) * i / n_a, b0 + (b1 - b0) * j / n_b); w = place(p); vs[i][j] = (bm.verts.new(w), loc)
    for i in range(n_a):
      for j in range(n_b):
        q = [vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]]
        try: f = bm.faces.new([x[0] for x in q])
        except ValueError: continue
        f.smooth = True; faces.append((f, [x[1] for x in q]))
  grid(-L / 2, L / 2, -W / 2, W / 2, nu, nv, lambda a, b: P(a, b, H))                  # top
  grid(-L / 2, L / 2, 0.0, H, nu, nz, lambda a, b: P(a, -W / 2, b))                    # long sides
  grid(L / 2, -L / 2, 0.0, H, nu, nz, lambda a, b: P(a, W / 2, b))
  grid(W / 2, -W / 2, 0.0, H, nv, nz, lambda a, b: P(-L / 2, a, b))                    # ends
  grid(-W / 2, W / 2, 0.0, H, nv, nz, lambda a, b: P(L / 2, a, b))
  for f, locs in faces:
    f.normal_update(); n = f.normal
    for l, (u, v, z) in zip(f.loops, locs): l[uvl].uv = (u, v) if abs(n.z) > 0.7 else ((u + v), z)
  bmesh.ops.recalc_face_normals(bm, faces=[f for f, _ in faces])
def place_box(c, yaw, z0):
  t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-math.sin(yaw), math.cos(yaw), 0))
  return lambda p: V3((c[0], c[1], z0)) + t_ * p.x + n_ * p.y + V3((0, 0, p.z))
def place_arc(rm, am, z0):
  return lambda p: V3(((rm + p.y) * math.cos(am + p.x / rm), (rm + p.y) * math.sin(am + p.x / rm), z0 + p.z))
def planter(c, yaw, L=2.4, Wd=1.0, H=0.6, shrubs=3):
  C.box(B(M_CAST), (c[0], c[1], Z0 + H / 2), (L, Wd, H), yaw=yaw)
  C.box(B(M_SOIL), (c[0], c[1], Z0 + H - 0.04), (L - 0.16, Wd - 0.16, 0.04), yaw=yaw)
  hedge_box(L - 0.3, Wd - 0.3, 0.42, place_box(c, yaw, Z0 + H - 0.05), seed=c[0])   # clipped box hedge: cover tops out ~1 m
def shelter(c, yaw):
  t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-math.sin(yaw), math.cos(yaw), 0)); o = V3((c[0], c[1], Z0))
  for s_ in (-2.4, 2.4): C.cyl(B(M_STEEL), o + t_ * s_ - n_ * 0.7, o + t_ * s_ - n_ * 0.7 + V3((0, 0, 2.75)), 0.07, sides=12)
  C.box(B(M_ALU), tuple(o - n_ * 0.1 + V3((0, 0, 2.82))), (6.2, 2.1, 0.14), yaw=yaw)
  C.box(B(M_GLASS), tuple(o - n_ * 0.1 + V3((0, 0, 2.9))), (6.0, 1.9, 0.02), yaw=yaw)
  C.box(B(M_GLASS), tuple(o - n_ * 0.78 + V3((0, 0, 1.45))), (5.6, 0.02, 2.2), yaw=yaw)
  C.box(B(M_ALU), tuple(o - n_ * 0.78 + V3((0, 0, 0.3))), (5.6, 0.06, 0.08), yaw=yaw); C.box(B(M_ALU), tuple(o - n_ * 0.78 + V3((0, 0, 2.58))), (5.6, 0.06, 0.08), yaw=yaw)
  bench((o.x - n_.x * 0.35, o.y - n_.y * 0.35), yaw, L=3.0)
  C.box(B(M_LED), tuple(o - n_ * 0.1 + V3((0, 0, 2.745))), (5.8, 0.05, 0.01), yaw=yaw)
def telescope(c, yaw):
  """coin-free viewing telescope: a painted pedestal on a base plate, a fork and a twin-barrel head with a hood"""
  o = V3((c[0], c[1], Z0)); d_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-d_.y, d_.x, 0))
  C.cyl(B(M_DPAINT), o, o + V3((0, 0, 0.06)), 0.24, sides=16); C.cyl(B(M_DPAINT), o + V3((0, 0, 0.06)), o + V3((0, 0, 0.95)), 0.075, sides=14)
  C.cyl(B(M_DPAINT), o + V3((0, 0, 0.95)), o + V3((0, 0, 1.02)), 0.11, sides=14)
  for s_ in (-0.17, 0.17): C.box(B(M_DPAINT), tuple(o + n_ * s_ + V3((0, 0, 1.12))), (0.08, 0.03, 0.22), yaw=yaw)
  h_ = o + V3((0, 0, 1.24))
  C.box(B(M_DPAINT), tuple(h_), (0.5, 0.3, 0.26), yaw=yaw)
  C.box(B(M_DPAINT), tuple(h_ + d_ * 0.3 + V3((0, 0, 0.1))), (0.14, 0.32, 0.05), yaw=yaw)    # rain hood over the lenses
  for s_ in (-0.07, 0.07):
    C.cyl(B(M_DPAINT), h_ + d_ * 0.25 + n_ * s_, h_ + d_ * 0.36 + n_ * s_, 0.055, sides=12)
    C.cyl(B(M_SLOT), h_ + d_ * 0.36 + n_ * s_, h_ + d_ * 0.362 + n_ * s_, 0.045, sides=12)       # dark objective glass
    C.cyl(B(M_ALU), h_ - d_ * 0.25 + n_ * s_, h_ - d_ * 0.33 + n_ * s_, 0.03, sides=10)          # eyepieces with rubber cups
  USE_PTS.append(('look', c[0] - d_.x * 0.6, c[1] - d_.y * 0.6, Z0))
def rescue(c, yaw):
  o = V3((c[0], c[1], Z0)); C.box(B(M_ALU), tuple(o + V3((0, 0, 0.45))), (0.14, 0.14, 0.9), yaw=yaw)
  C.box(B(M_RED), tuple(o + V3((0, 0, 1.25))), (0.62, 0.26, 0.8), yaw=yaw)
  n_ = V3((-math.sin(yaw), math.cos(yaw), 0)); bm = B(M_WHITE)   # a ring on the face (pictogram, no words)
  for k in range(16):
    a_, b_ = TWO * k / 16, TWO * (k + 1) / 16; t_ = V3((math.cos(yaw), math.sin(yaw), 0))
    P = lambda a, r: o + n_ * 0.132 + t_ * (r * math.cos(a)) + V3((0, 0, 1.25 + r * math.sin(a)))
    bm.faces.new([bm.verts.new(P(a_, 0.13)), bm.verts.new(P(b_, 0.13)), bm.verts.new(P(b_, 0.2)), bm.verts.new(P(a_, 0.2))])
  USE_PTS.append(('hold', c[0] + n_.x * 0.4, c[1] + n_.y * 0.4, Z0 + 1.0))
def fountain(c):
  o = V3((c[0], c[1], Z0)); C.cyl(B(M_STEEL), o, o + V3((0, 0, 0.9)), 0.16, sides=14); C.cyl(B(M_STEEL), o + V3((0, 0, 0.9)), o + V3((0, 0, 0.96)), 0.24, sides=16)
  C.cyl(B(M_SLOT), o + V3((0, 0, 0.955)), o + V3((0, 0, 0.962)), 0.2, sides=16)
def bed(r0, r1, a0, a1, hedge=True):
  """raised bed on the outer walk: cast-stone kerb 0.45 m (a seat edge), soil, a clipped low hedge (rounded lumpy box, real-leaf map) + grasses"""
  sector_slab(M_CAST, r0, r1, a0, a1, Z0 + 0.45, Z0 - 0.005, cell=2.0, uv='planar')
  sector_slab(M_SOIL, r0 + 0.15, r1 - 0.15, a0 + 0.15 / r0, a1 - 0.15 / r0, Z0 + 0.455, Z0 + 0.3, cell=3.0, uv='planar')
  rm = (r0 + r1) / 2; L = (a1 - a0) * rm; n = max(2, int(L / 0.95))
  if hedge: hedge_box(L - 0.5, (r1 - r0) - 0.7, 0.55, place_arc(rm, (a0 + a1) / 2, Z0 + 0.4), seed=rm * a0)
  for k in range(max(1, n // 4)):
    a_ = a0 + (a1 - a0) * rng.uniform(0.1, 0.9); rr = rm + rng.choice((-0.55, 0.55))
    PLANTS.append(('grass_medium_02_bl.glb', V3((rr * math.cos(a_), rr * math.sin(a_), Z0 + 0.44)), rng.uniform(0.35, 0.5), rng.uniform(0, 6.28), k))
USE_PTS = []; PLANTS = []
# outer-walk beds all round except the overlook (east) and the gaps where paths run out to the rim
for a_deg in (52, 84, 118, 150, 210, 242, 276, 308):
  a_ = math.radians(a_deg); half = 5.0 / 42.0
  bed(R_TO + 1.6, R_TO + 3.6, a_ - half, a_ + half)
  bench((43.6 * math.cos(a_ + half + 0.06), 43.6 * math.sin(a_ + half + 0.06)), a_ + half + 0.06 + math.pi / 2, L=1.8)
# the fight plaza's edges: cover planters (waist high) and benches on its north and south sides, a fountain
for (x_, y_, yw) in ((19.5, 15.9, 0.0), (19.5, -15.9, 0.0), (42.4, 15.9, 0.0), (42.4, -15.9, 0.0)):
  planter((x_, y_), yw)
bench((25.5, 15.65), 0.0); bench((25.5, -15.65), 0.0)
bin_((22.6, 15.8)); bin_((22.6, -15.8)); fountain((39.6, -17.6))
# rim: telescopes facing out (east toward the bridge, west), rescue-line cabinets
telescope((46.9, 2.2), 0.0); telescope((46.9, -2.2), 0.0); telescope((-46.9, 0.0), math.pi)
for a_deg in (40, 140, 220, 320): a_ = math.radians(a_deg); rescue((45.9 * math.cos(a_), 45.9 * math.sin(a_)), a_ - math.pi / 2)
# where the promenade meets the deck line: bollards (the tram crosses here) and wayfinding pylons
for k in range(5): bollard((-(R_TI - 0.9), -3.0 + 1.5 * k))   # west end only: the east end opens into the fight plaza
pylon((-(R_TI - 2.6), 5.0), math.pi); pylon((16.4, -16.6), math.pi / 2)
# tram stop on the deck line (north-west), a shelter on the inner side facing the rails
a_ = math.radians(135); shelter((32.2 * math.cos(a_), 32.2 * math.sin(a_)), a_ - math.pi / 2)
pylon((32.0 * math.cos(a_ + 0.12), 32.0 * math.sin(a_ + 0.12)), a_ + math.pi / 2)
bin_((32.0 * math.cos(a_ - 0.11), 32.0 * math.sin(a_ - 0.11)))

# built fabric (round 3 D12: 'a flat lawn ring, not a city'): a glazed cafe pavilion pair on the west plaza with
# cantilever canopies, two kiosks on the inner ring, timber-slat pergolas over the north/south walks, lamp columns
# round the outer walk. All outside FIGHT, none on the deck line.
M_MULL = mat('hw_pavilion_mullion_aluminium_metal', col=(0.2, 0.21, 0.22), rough=0.4, metal=1.0)
M_ROOFP = mat('hw_pavilion_roof_dark_grey_paint', col=(0.22, 0.23, 0.24), rough=0.6, spec=0.2)
M_LAMP = mat('hw_lamp_lens_warm', col=(0.9, 0.85, 0.75), rough=0.3, emit=(1.0, 0.84, 0.62), emit_str=2.0, spec=0.2)
def pavilion(c, yaw, L=6.0, Dp=4.0, H=3.2, canopy=2.2):
  o = V3((c[0], c[1], Z0)); t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-t_.y, t_.x, 0))
  P = lambda u, v, z: o + t_ * u + n_ * v + V3((0, 0, z))
  C.box(B(M_CAST), tuple(P(0, 0, 0.075)), (L + 0.3, Dp + 0.3, 0.15), yaw=yaw)                        # plinth
  for (w_, lw, dv) in ((L, L, Dp / 2), (L, L, -Dp / 2)):
    C.box(B(M_GLASS), tuple(P(0, dv, 0.157 + (H - 0.36) / 2)), (lw - 0.1, 0.024, H - 0.36), yaw=yaw)
  for du in (L / 2, -L / 2):
    C.box(B(M_GLASS), tuple(P(du, 0, 0.157 + (H - 0.36) / 2)), (0.024, Dp - 0.1, H - 0.36), yaw=yaw)
  nm = int(L / 1.2)
  for k in range(nm + 1):                                                                              # mullions
    for dv in (Dp / 2, -Dp / 2): C.box(B(M_MULL), tuple(P(-L / 2 + L * k / nm, dv, 0.15 + (H - 0.35) / 2)), (0.06, 0.08, H - 0.35), yaw=yaw)
  for k in range(1, 3):
    for du in (L / 2, -L / 2): C.box(B(M_MULL), tuple(P(du, -Dp / 2 + Dp * k / 3, 0.15 + (H - 0.35) / 2)), (0.08, 0.06, H - 0.35), yaw=yaw)
  C.box(B(M_MULL), tuple(P(0, 0, 0.204)), (L + 0.02, Dp + 0.02, 0.1), yaw=yaw)                                       # sill frame
  C.box(B(M_ROOFP), tuple(P(0, canopy / 2, H - 0.1)), (L + 1.0, Dp + canopy + 0.6, 0.22), yaw=yaw)   # roof slab, cantilevered over the terrace
  C.box(B(M_LED), tuple(P(0, Dp / 2 + canopy + 0.25, H - 0.215)), (L + 0.8, 0.04, 0.01), yaw=yaw)
  for du in (-L / 2 - 0.3, L / 2 + 0.3): C.cyl(B(M_STEEL), P(du, Dp / 2 + canopy, 0.0), P(du, Dp / 2 + canopy, H - 0.21), 0.06, sides=12)
  for k in range(3):                                                                                   # terrace tables
    q = P(-L / 3 + L / 3 * k, Dp / 2 + canopy / 2 + 0.2, 0.0)
    C.cyl(B(M_STEEL), q, q + V3((0, 0, 0.72)), 0.03, sides=8); C.cyl(B(M_STEEL), q + V3((0, 0, 0.72)), q + V3((0, 0, 0.75)), 0.38, sides=16)
    C.cyl(B(M_STEEL), q, q + V3((0, 0, 0.015)), 0.22, sides=12)
def kiosk(c, yaw):
  o = V3((c[0], c[1], Z0)); t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-t_.y, t_.x, 0))
  C.box(B(M_DPAINT), tuple(o + V3((0, 0, 1.1))), (2.4, 1.8, 2.2), yaw=yaw)
  C.box(B(M_GLASS), tuple(o + n_ * 0.91 + V3((0, 0, 1.45))), (2.0, 0.02, 1.0), yaw=yaw)              # serving window
  C.box(B(M_ALU), tuple(o + n_ * 1.05 + V3((0, 0, 0.95))), (2.2, 0.35, 0.05), yaw=yaw)               # counter
  C.box(B(M_ROOFP), tuple(o + n_ * 0.3 + V3((0, 0, 2.35))), (3.0, 2.6, 0.12), yaw=yaw)
  C.box(B(M_SIGN), tuple(o - n_ * 0.905 + V3((0, 0, 1.5))), (1.6, 0.02, 0.9), yaw=yaw)              # back: textless screen
def pergola(c, yaw, L=7.0, Wd=3.0, H=2.7):
  o = V3((c[0], c[1], Z0)); t_ = V3((math.cos(yaw), math.sin(yaw), 0)); n_ = V3((-t_.y, t_.x, 0))
  for du in (-L / 2 + 0.2, 0.0, L / 2 - 0.2):
    for dv in (-Wd / 2 + 0.1, Wd / 2 - 0.1):
      q = o + t_ * du + n_ * dv; C.box(B(M_DPAINT), tuple(q + V3((0, 0, H / 2))), (0.12, 0.12, H), yaw=yaw)
  for dv in (-Wd / 2 + 0.1, Wd / 2 - 0.1): C.box(B(M_DPAINT), tuple(o + n_ * dv + V3((0, 0, H + 0.08))), (L, 0.1, 0.16), yaw=yaw)
  for k in range(int(L / 0.3)):
    q = o + t_ * (-L / 2 + 0.15 + 0.3 * k); C.box(B(M_TIMBER), tuple(q + V3((0, 0, H + 0.21))), (0.06, Wd + 0.3, 0.1), yaw=yaw)
  bench((o.x, o.y), yaw, L=3.0)
def lamp(c):
  o = V3((c[0], c[1], Z0)); C.cyl(B(M_DPAINT), o, o + V3((0, 0, 0.02)), 0.18, sides=12)
  C.cyl(B(M_DPAINT), o, o + V3((0, 0, 4.2)), 0.07, sides=10); C.cyl(B(M_DPAINT), o + V3((0, 0, 4.2)), o + V3((0, 0, 4.32)), 0.24, sides=16)
  C.cyl(B(M_LAMP), o + V3((0, 0, 4.17)), o + V3((0, 0, 4.2)), 0.2, sides=16)
def _free(x, y, m=1.0): return not (FIGHT[0] - m < x < FIGHT[1] + m and FIGHT[2] - m < y < FIGHT[3] + m)
pavilion((-22.75, 9.2), math.pi); pavilion((-22.75, -9.2), 0.0)
kiosk((-21.5, -22.5), math.radians(225) + math.pi / 2); kiosk((22.5, 23.5), math.radians(45) + math.pi / 2)
pergola((0.0, 30.6), 0.0); pergola((0.0, -30.6), math.pi)
for k in range(16):
  a_ = TWO * (k + 0.5) / 16; x_, y_ = 45.3 * math.cos(a_), 45.3 * math.sin(a_)
  if _free(x_, y_, 1.5) and all(abs(((math.degrees(a_) - d + 180) % 360) - 180) > 4 for d in (0, 40, 140, 180, 220, 320)): lamp((x_, y_))

# fight space stays clear: nothing raised in FIGHT (flush surfaces <= 25 mm proud only)
def _raised(bm_name):
  return bm_name in (M_CAST.name, M_SOIL.name, M_ALU.name, M_SIGN.name, M_GLASS.name, M_RED.name, M_WHITE.name, M_TIMBER.name)
viol = []
for nm, (bm, m) in BMS.items():
  for v in bm.verts:
    if FIGHT[0] < v.co.x < FIGHT[1] and FIGHT[2] < v.co.y < FIGHT[3] and v.co.z > Z0 + 0.03 and math.hypot(v.co.x, v.co.y) < RG - 0.3: viol.append((nm, tuple(round(c, 2) for c in v.co))); break
assert not viol, 'FIGHT_SPACE raised parts inside the open fight space: %s' % viol[:5]

# ------------------------------------------------------------------ plants (scanned, one material per scan)
_PC = {}
def _plant(glb, pos, height, yaw, var):
  """one variant of a scanned scatter plant (its LOD1: 130-580 tris), baked to world, scaled to height"""
  import re
  if glb not in _PC:
    b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(SC, glb)); new_ = [o for o in set(bpy.data.objects) - b0]
    bpy.context.view_layer.update(); vs = {}
    for o in new_:
      if o.type == 'MESH' and re.search(r'_LOD1(\.\d+)?$', o.name):
        me = o.data.copy(); me.transform(o.matrix_world); vs[re.sub(r'_LOD\d+(\.\d+)?$', '', o.name)] = me
    for o in new_: bpy.data.objects.remove(o)
    _PC[glb] = [vs[k] for k in sorted(vs)]
  me = _PC[glb][var % len(_PC[glb])].copy(); o = bpy.data.objects.new('plant', me); bpy.context.scene.collection.objects.link(o)
  zs_ = [v.co.z for v in me.vertices]; k_ = height / max(1e-3, max(zs_) - min(zs_))
  me.transform(Matrix.Translation(V3(pos)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k_, 4) @ Matrix.Translation(V3((0, 0, -min(zs_)))))
  return o
PL = {}
for glb, pos, h, yaw, var in PLANTS:
  o = _plant(glb, pos, h, yaw, var)
  PL.setdefault(glb + '_list', []).append(o)

# ------------------------------------------------------------------ objects, LODs, scale, parent
objs = []
for nm, (bm, m) in BMS.items():
  o = C.new_obj('deck_' + nm, bm, [m]); objs.append(o)
plant_objs = [o for k, v in PL.items() if k.endswith('_list') for o in v]
for o in objs + plant_objs: o.select_set(False)
def _join(name, parts):
  parts = [p for p in parts if p is not None]
  for o in bpy.context.scene.objects: o.select_set(False)
  for p in parts: p.select_set(True)
  bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
  return o
tris0 = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs + plant_objs)
small = {M_LED.name, M_LEDC.name, M_SLOT.name, M_WHITE.name, M_GEDGE.name}
# far LODs (the game switches at 12x / 40x the island's 460 m size: never inside the city): the paving zones and the
# rim shoe only, one mesh shared by LOD1 and LOD2
lod1_parts = [o.copy() for o in objs if o.data.materials[0].name in (M_IN.name, M_PROM.name, M_OUT.name, M_RIM.name, M_ASPH.name, M_WOOD.name, M_ALU.name)]
for o in lod1_parts: o.data = o.data.copy(); bpy.context.scene.collection.objects.link(o)
RO = globals().get('ROOF_OBJS', [])
def _cp(o):
  c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); return c
lod1_parts += [_cp(o) for o in RO[:1]]
tris0 += sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in RO)
d0 = _join('hw_deck_LOD0', objs + plant_objs + list(RO)); d1 = _join('hw_deck_LOD1', lod1_parts)
d2 = bpy.data.objects.new('hw_deck_LOD2', d1.data); bpy.context.scene.collection.objects.link(d2)
for o in (d0, d1):
  o.data.transform(Matrix.Scale(S, 4))
for o in (d0, d1, d2):
  o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4); o.location = (0, 0, 0)
  if 'Col' in o.data.color_attributes: o.data.color_attributes.active_color = o.data.color_attributes['Col']
for o in bpy.data.objects:
  if o.type == 'MESH' and o.parent is None and o.name not in (d0.name, d1.name, d2.name): bpy.data.objects.remove(o)
# old surface out: every baked paving/street face between the slab top and 25 mm over the deck (paving disc, ring street,
# cross street, the bottoms of things standing on it), except the tower aprons; nothing of the slab (369.891) itself
zlo, zhi = (Z0 - 0.045) * S, (Z0 + 0.03) * S
def _old(c, nrm, mat, vs):
  if not mat.startswith('baked_lacquer'): return False
  if not all(zlo < v.z < zhi for v in vs): return False
  if max(math.hypot(v.x, v.y) for v in vs) > R - 0.1: return False
  return not all(in_apron(v.x / S, v.y / S, -0.2) for v in vs)
# the slab top itself (369.891) lies 5 cm under the new paving: from 1.5 km (hall hi045) it z-fought through as a mosaic.
# Dropped 3 m it still did (the hall camera's depth steps are metres there): deleted; paving + aprons + base shoe cover  (z in shipped, scaled metres like zlo/zhi)
def _slab_top(c, nrm, mat, vs):
  return mat.startswith('baked_lacquer') and nrm.z > 0.9 and all(369.85 < v.z < 369.895 for v in vs) and \
         max(math.hypot(v.x, v.y) for v in vs) / S < R + 0.01   # the whole disc top (48 pie faces to r 48): the base shoe + parapet cover its last 2-20 cm
M_PADG = C.pbr('hw_tower_pad_dark_granite', col=(0.42, 0.42, 0.44), rough=0.7, d=T('granite_tile_04_d.png'), n=T('granite_tile_04_n.png'), scale=(0.5, 0.5), spec=0.15)   # flamed dark granite: lin ~0.1, the promenade grey read blown white over 520 m2
def _pad_regrade(L):
  # the tower pads (370.25, 26 x 20 m) were blown-white baked slabs in every view without the towers (round 3 D5):
  # granite slabs in metre UVs, like the promenade
  me = L.data
  if M_PADG.name not in [m.name for m in me.materials if m]: me.materials.append(M_PADG)
  names = [m.name if m else '' for m in me.materials]; pi = names.index(M_PADG.name)
  bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new(); n = 0
  for f in bm.faces:
    if not names[f.material_index].startswith('baked_lacquer') or f.normal.z < 0.9: continue
    if not all(370.2 < v.co.z / S < 370.3 and abs(v.co.x / S) < 13.2 and 4.9 < abs(v.co.y / S) < 25.2 for v in f.verts): continue
    f.material_index = pi; n += 1
    for l in f.loops: l[uvl].uv = (l.vert.co.x / S, l.vert.co.y / S)
  bm.to_mesh(me); bm.free(); me.update(); return n
def _old_pane(c, nrm, mat, vs):   # forms.py's rim panes (hw_glass, r 47.8-47.9, 370-371): the new balustrade replaces them
  return mat.startswith('hw_glass') and all(47.6 < math.hypot(v.x, v.y) / S < 48.1 and 369.8 < v.z / S < 371.3 for v in vs)
for k, L in enumerate(LODS):
  n = C.delete_faces(L, _old); n2 = C.delete_faces(L, _slab_top); n3 = C.delete_faces(L, _old_pane); n4 = _pad_regrade(L); print('DECK LOD%d: %d old rim pane faces out, %d pad faces regraded' % (k, n3, n4))
  print('DECK LOD%d: %d old paving/street faces out, %d slab-top faces out' % (k, n, n2))
# use points into the root extras (round 3): use_points [{kind, pos_m}] and tw.uses [{use, pos_m, from}] in the
# corner frame (x, y offset by the half size, z up, shipped scale); the old rim 'hold' moves to the new handrail
def _plain(v):
  if hasattr(v, 'to_dict'): return {k: _plain(x) for k, x in v.to_dict().items()}
  if hasattr(v, 'to_list'): return [_plain(x) for x in v.to_list()]
  if isinstance(v, dict): return {k: _plain(x) for k, x in v.items()}
  if isinstance(v, (list, tuple)): return [_plain(x) for x in v]
  return v
HALF = 97.295; up = _plain(root['use_points']) if 'use_points' in root.keys() else []
tw = _plain(root['tw']) if 'tw' in root.keys() else {}
def _pos(x, y, z): return [round(HALF + x * S, 3), round(HALF + y * S, 3), round(z * S, 3)]
for lst, key in ((up, 'kind'), (tw.get('uses', []), 'use')):
  for p_ in lst:
    if p_.get(key) == 'hold' and abs(p_['pos_m'][2] - 370.99) < 0.05: p_['pos_m'] = _pos(-(RP_ + 0.03), 0.0, ZR + 0.027)
new_pts = [{'kind': k, 'pos_m': _pos(x, y, z)} for k, x, y, z in USE_PTS]
up += new_pts
if isinstance(tw.get('uses'), list): tw['uses'] += [{'use': p_['kind'], 'pos_m': p_['pos_m'], 'from': p_['kind']} for p_ in new_pts]
root['use_points'] = up
if tw: root['tw'] = tw
REPORT['deck'] = {'tris_lod0': tris0, 'materials': sorted(BMS.keys()), 'plants': len(PLANTS), 'use_points_added': USE_PTS,
                  'fight_space_m': [FIGHT[1] - FIGHT[0], FIGHT[3] - FIGHT[2]]}
print('DECK', REPORT['deck']['tris_lod0'], 'tris LOD0,', len(PLANTS), 'plants')
