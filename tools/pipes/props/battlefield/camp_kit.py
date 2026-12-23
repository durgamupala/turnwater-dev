#!/usr/bin/env python3
"""Battle camp cluster prop (town round, 22-23 Dec): town_camp_kit, set beside the tents in the fields outside Deadstill.

  python3 camp_kit.py CELLS_JSON OUTDIR     (pip bpy; OUTDIR/town_camp_kit_raw.glb + _build.json)

One ~4.4 x 3.6 m cluster, one mesh, one material (the shared battlefield atlas):
  - four rifles piled in a tripod (stacked arms): walnut stocks, blued barrels, butts on the ground, muzzles crossed;
  - three supply crates (two on the ground, one across them) with plank joints, iron corner straps and rope beckets;
  - a cook fire: a ring of nine field stones round an ash bed, charred logs and embers, an iron pot on a chain from a
    tripod of three poles lashed at the top;
  - three rolled blankets (bedrolls) with leather straps and one blanket spread on the ground.
Origin on the ground at the cluster centre; glTF +Z is the 'front' (the side the camp faces the tents from).
Empties: fire (centre of the fire, for flame/smoke), use_cook (where a man kneels to stir the pot), use_sit (on the crate),
use_take_rifle (in front of the stack).
"""
import sys, os, json, math, random
import bpy
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit
from kit import vn, fbm, sstep, lerp3, mul3, clamp3

def lathe(mb, AT, cell, o, prof, n=12, col=(1, 1, 1), colfn=None, cap_top=False):
  """surface of revolution about +Z at o: prof [(r, z)] bottom to top (outside); shared verts round, uv around x up"""
  o = Vector(o); rings = []
  for r, z in prof:
    rings.append([mb.v(o + Vector((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z))) for k in range(n)])
  for i in range(len(prof) - 1):
    for k in range(n):
      k2 = (k + 1) % n; q = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
      uv = [AT.uv(cell, k / n, i / (len(prof) - 1)), AT.uv(cell, (k + 1) / n, i / (len(prof) - 1)), AT.uv(cell, (k + 1) / n, (i + 1) / (len(prof) - 1)), AT.uv(cell, k / n, (i + 1) / (len(prof) - 1))]
      mb.f(q, uv, [colfn(Vector(mb.V[x])) if colfn else col for x in q])
  if cap_top:
    r, z = prof[-1]; c = mb.v(o + Vector((0, 0, z)))
    for k in range(n):
      mb.f([rings[-1][k], rings[-1][(k + 1) % n], c], [AT.uv(cell, 0.5 + 0.4 * math.cos(2 * math.pi * k / n), 0.5 + 0.4 * math.sin(2 * math.pi * k / n)),
           AT.uv(cell, 0.5 + 0.4 * math.cos(2 * math.pi * (k + 1) / n), 0.5 + 0.4 * math.sin(2 * math.pi * (k + 1) / n)), AT.uv(cell, 0.5, 0.5)], [col] * 3)

def blk(mb, AT, cell, c, s, R=None, col=(1, 1, 1), rnd=None, skip=(), colfn=None):
  c = Vector(c); hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2; R = R or Matrix.Identity(3)
  pts = [c + R @ Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
  kit.box_faces(mb, AT, cell, pts, col, rnd or random.Random(1), skip=skip, colfn=colfn)

def beam(mb, AT, cell, p0, p1, w, h, col=(1, 1, 1), rnd=None, up=(0, 0, 1)):
  p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L_ = d.length; d.normalize(); a = d.cross(Vector(up))
  a = a.normalized() if a.length > 1e-6 else Vector((1, 0, 0)); b = a.cross(d).normalized()
  R = Matrix((a, d, b)).transposed(); blk(mb, AT, cell, (p0 + p1) / 2, (w, L_, h), R, col, rnd)

def rifle(mb, AT, butt, muzzle, rnd, side):
  """a service rifle leant in a stack (generic bolt-action, no maker's pattern): a shaped walnut stock in side profile
  (deep butt with a heel and toe, slim wrist, pistol grip, fore-end), blued barrel and action, bolt knob, a slung strap"""
  butt, muzzle = Vector(butt), Vector(muzzle); d = (muzzle - butt).normalized(); Lr = (muzzle - butt).length
  up = d.cross(Vector(side)).normalized()
  if up.z < 0: up = -up
  wx = d.cross(up).normalized()   # right-handed frame (a mirrored one turned every shell inside out)
  lift = max(0.078 * up.z, 0.05 * up.z) + 0.002 - min(0.0, 0.0)   # the toe of the butt rests on the ground, not below it
  butt = butt + Vector((0, 0, lift))
  M = Matrix.Translation(butt) @ Matrix((wx, d, up)).transposed().to_4x4()
  k = Lr / 1.12; loc = kit.MB('r')
  prof = [(0.0, -0.075), (0.02, -0.078), (0.30, -0.035), (0.34, -0.045), (0.37, -0.030), (0.40, -0.022), (0.86, -0.018), (0.86, 0.012),
          (0.40, 0.018), (0.33, 0.016), (0.28, 0.022), (0.0, 0.050)]
  prof = [(y * k, z) for y, z in prof]
  kit.prism(loc, AT, 'walnut', prof, -0.021, 0.021, (1.0, 0.95, 0.9), rnd, along=(0, 1, 0))
  kit.prism(loc, AT, 'steel', [(0.0, -0.077), (0.012, -0.077), (0.012, 0.052), (0.0, 0.052)], -0.022, 0.022, (1, 1, 1), rnd, along=(0, 0, 1))   # butt plate
  kit.prism(loc, AT, 'steel', [(0.35 * k, 0.012), (0.52 * k, 0.012), (0.52 * k, 0.040), (0.35 * k, 0.040)], -0.016, 0.016, (1, 1, 1), rnd, along=(0, 1, 0))   # action
  kit.tube(loc, AT, 'steel', [Vector((0, 0.50 * k, 0.026)), Vector((0, 1.12 * k, 0.026))], 0.0095, n=6, col=(1, 1, 1))   # barrel
  kit.tube(loc, AT, 'steel', [Vector((0, 0.41 * k, 0.03)), Vector((0.06, 0.41 * k, 0.015))], 0.006, n=4, col=(1, 1, 1))  # bolt handle
  for y in (0.55, 0.78): kit.tube(loc, AT, 'steel', [Vector((0, y * k, -0.022)), Vector((0, y * k + 0.02, -0.022))], 0.024, n=6, col=(1, 1, 1), caps=False)   # barrel bands
  kit.tube(loc, AT, 'leather', [Vector((0, 0.15 * k, -0.06)), Vector((0, 0.40 * k, -0.16)), Vector((0, 0.62 * k, -0.12)), Vector((0, 0.80 * k, -0.03))], 0.01, n=3, caps=False, col=(0.9, 0.85, 0.8))   # sling
  mb.add(loc, M)

def stone(mb, AT, c, s, yaw, rnd, tone):
  """a rounded field stone of the hearth ring (bevelled block), its fire side sooted"""
  c = Vector(c)
  def cf(p, n):
    soot = sstep(0.45, 0.25, (p.xy - Vector(FIRE[:2])).length) * 0.75   # inner faces blackened by the fire
    return clamp3(lerp3(tone, mul3(tone, (0.25, 0.24, 0.23)), soot))
  kit.rblock(mb, AT, 'stone', (c.x, c.y, s[2] / 2), s, Matrix.Rotation(yaw, 3, 'Z'), tone, rnd, bevel=min(s) * 0.3, jitter=0.012, skip_bottom=True, colfn=cf)

FIRE = (0.75, 0.35, 0.0)

def build(AT, out):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat = kit.atlas_material(AT); wid = 'town_camp_kit'; root = kit.empty(wid, size=0.5); mb = kit.MB(wid + '_geo'); r = random.Random(1906)
  # --- rifle stack: four rifles, butts on a 0.55 m circle, muzzles crossing at 1.12 m
  sc = Vector((-1.35, 0.75, 0)); top = sc + Vector((0, 0, 1.12))
  for k in range(4):
    a = 2 * math.pi * k / 4 + 0.4; b = sc + Vector((0.30 * math.cos(a), 0.30 * math.sin(a), 0.0))
    m = top + Vector((-0.10 * math.cos(a), -0.10 * math.sin(a), 0.0)) + Vector((0, 0, 0.04 * (k % 2)))
    rifle(mb, AT, b, m + (m - b).normalized() * 0.0, r, (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2), 0))
  # --- crates: two on the ground, one across the top
  def crate(c, s, yaw):
    R = Matrix.Rotation(yaw, 3, 'Z'); blk(mb, AT, 'crate', c, s, R, (1, 1, 1), r, skip=(0,) if c[2] > s[2] else (), colfn=lambda p, n_: lerp3(lerp3((1.0, 0.95, 0.88), (0.62, 0.58, 0.52), 0.6 * sstep(0.45, 0.75, vn(p.x * 6, p.y * 6 + p.z * 6, 0.3, 51))), (0.5, 0.43, 0.35), sstep(0.14, 0.0, p.z)))   # weathered: grey stains + mud at the foot
    for sx in (-1, 1):   # iron corner straps (vertical bands near each end), rope becket handles
      for sy in (-1, 1):
        blk(mb, AT, 'iron', Vector(c) + R @ Vector((sx * (s[0] / 2 - 0.04), sy * (s[1] / 2 + 0.004), 0)), (0.035, 0.008, s[2] + 0.006), R, rnd=r)
      kit.tube(mb, AT, 'rope', [Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.012), -0.07, 0.05)), Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.04), 0, 0.0)), Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.012), 0.07, 0.05))], 0.01, n=4, caps=False, col=(0.55, 0.5, 0.42))
    blk(mb, AT, 'crate', Vector(c) + Vector((0, 0, s[2] / 2 + 0.006)), (s[0] - 0.02, s[1] - 0.02, 0.012), R, (0.9, 0.88, 0.85), r, skip=(0,))   # lid
  crate((-0.95, -0.95, 0.18), (0.72, 0.42, 0.36), 0.25)
  crate((-1.78, -0.62, 0.18), (0.72, 0.42, 0.36), 0.05)
  crate((-1.36, -0.78, 0.36 + 0.012 + 0.17), (0.62, 0.38, 0.34), 1.25)
  # --- cook fire: stone ring, ash bed, logs, embers, tripod, chain, pot
  fx, fy, _ = FIRE; F = Vector(FIRE)
  for k in range(9):
    a = 2 * math.pi * k / 9 + r.uniform(-0.1, 0.1); rr = 0.42 + r.uniform(-0.02, 0.03)
    stone(mb, AT, (fx + rr * math.cos(a), fy + rr * math.sin(a), 0), (r.uniform(0.17, 0.24), r.uniform(0.13, 0.18), r.uniform(0.10, 0.15)), a + r.uniform(-0.3, 0.3), r, mul3((0.78, 0.76, 0.72), (r.uniform(0.75, 1.0),) * 3))
  # ash bed: a low grey heap, darker charcoal at the middle, a few glowing coals (small spots, not a disc)
  n = 12; rings_ = [(0.36, 0.0), (0.26, 0.025), (0.14, 0.04)]
  RG_ = [[F + Vector((rr * math.cos(2 * math.pi * k / n + 0.13 * i), rr * math.sin(2 * math.pi * k / n + 0.13 * i), z + r.uniform(0, 0.01) * (i > 0))) for k in range(n)] for i, (rr, z) in enumerate(rings_)]
  for i in range(2):
    for k in range(n):
      k2 = (k + 1) % n; P = [RG_[i][k], RG_[i][k2], RG_[i + 1][k2], RG_[i + 1][k]]
      kit.face_uv(mb, AT, 'ash', P, (P[1] - P[0]).cross(P[3] - P[0]).normalized(), (1, 1, 1), r, colfn=lambda p, nn: lerp3((0.50, 0.45, 0.40), (0.16, 0.14, 0.13), sstep(0.3, 0.1, (p.xy - F.xy).length)))
  kit.face_uv(mb, AT, 'ash', RG_[2], Vector((0, 0, 1)), (0.16, 0.14, 0.13), r)
  for k in range(7):   # coals
    a = r.uniform(0, 6.28); rr = r.uniform(0.0, 0.13); c = F + Vector((rr * math.cos(a), rr * math.sin(a), 0.045)); sz = r.uniform(0.025, 0.045)
    kit.rblock(mb, AT, 'ember' if k % 2 == 0 else 'soot', tuple(c), (sz, sz * 0.8, sz * 0.6), Matrix.Rotation(a, 3, 'Z'), (1, 1, 1), r, bevel=0.006, jitter=0.003)
  for k in range(4):   # charred logs, ends in the embers (a star fire)
    a = 2 * math.pi * k / 4 + 0.5; p0 = F + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.09)); p1 = F + Vector((0.5 * math.cos(a), 0.5 * math.sin(a), 0.045))
    kit.tube(mb, AT, 'wood', [p1, p0], 0.04, n=6, colfn=lambda p, nn: lerp3((0.30, 0.26, 0.22), (0.06, 0.055, 0.05), sstep(0.45, 0.2, (p.xy - F.xy).length)))   # charred along, black where burnt
  apex = F + Vector((0, 0, 1.35))
  for k in range(3):   # tripod poles, feet outside the ring
    a = 2 * math.pi * k / 3 + 0.3; foot = F + Vector((0.78 * math.cos(a), 0.78 * math.sin(a), 0.0))
    kit.tube(mb, AT, 'wood', [foot, apex + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.12))], 0.022, n=5, col=(0.78, 0.68, 0.55))
  kit.tube(mb, AT, 'leather', [apex + Vector((0, 0, -0.03)), apex + Vector((0, 0, 0.07))], 0.03, n=6, col=(0.45, 0.4, 0.36))   # lashing: tarred cord wrapped round the crossing (a light block read as a white card)
  pz = 0.36; kit.tube(mb, AT, 'iron', [apex + Vector((0, 0, -0.02)), F + Vector((0, 0, pz + 0.33))], 0.007, n=4, caps=False)
  lathe(mb, AT, 'iron', F + Vector((0, 0, pz)), [(0.0, 0.0), (0.10, 0.01), (0.15, 0.06), (0.16, 0.14), (0.15, 0.20), (0.135, 0.22), (0.145, 0.23)], n=12,
        colfn=lambda p: lerp3((1, 1, 1), (0.55, 0.5, 0.45), sstep(pz + 0.1, pz + 0.0, p.z)))
  lathe(mb, AT, 'soot', F + Vector((0, 0, pz)), [(0.12, 0.20), (0.0, 0.17)], n=12)   # the stew surface inside the rim
  kit.tube(mb, AT, 'iron', [F + Vector((-0.145, 0, pz + 0.22)), F + Vector((-0.08, 0, pz + 0.31)), F + Vector((0, 0, pz + 0.335)), F + Vector((0.08, 0, pz + 0.31)), F + Vector((0.145, 0, pz + 0.22))], 0.006, n=4, caps=False)
  # --- bedrolls: three rolled blankets with straps, one blanket spread
  for k, (c, yaw, cell) in enumerate((((1.35, -1.0), 0.3, 'wool'), ((1.55, -0.55), 0.15, 'wool2'), ((1.25, -1.45), 0.45, 'wool'))):
    tint = (0.74, 0.70, 0.62) if cell == 'wool2' else (0.62, 0.64, 0.66); cell = 'wool'
    c = Vector((c[0], c[1], 0.0)); d = Vector((math.cos(yaw), math.sin(yaw), 0)); rr = 0.11
    rings = [c - d * 0.36 + Vector((0, 0, rr)), c + d * 0.36 + Vector((0, 0, rr))]
    kit.tube(mb, AT, cell, rings, rr, n=10, caps=False, col=tint)   # muted grey / grey-khaki blanket rolls   # grey army blanket / khaki canvas roll
    for e, sg in ((rings[0], -1), (rings[1], 1)):   # rolled end: the layers spiral in (alternating rings, centre off-set)
      a_ = d.cross(Vector((0, 0, 1))).normalized(); b_ = Vector((0, 0, 1)); prev = None
      for li, (ra, off) in enumerate(((rr, 0.0), (rr * 0.72, 0.012), (rr * 0.45, 0.02), (rr * 0.2, 0.026))):
        cc = e + a_ * off * 0.5 + b_ * -off * 0.3
        ringp = [cc + a_ * ra * math.cos(2 * math.pi * q / 10) + b_ * ra * math.sin(2 * math.pi * q / 10) + d * sg * 0.004 * li for q in range(10)]
        if prev:
          for q in range(10):
            q2 = (q + 1) % 10; P = [prev[q], prev[q2], ringp[q2], ringp[q]]
            if sg < 0: P = P[::-1]
            kit.face_uv(mb, AT, cell, P, d * sg, (0.35, 0.35, 0.36) if li % 2 else (0.66, 0.67, 0.68), r)
        prev = ringp
      for pp_, nn_ in ((prev, d), (prev[::-1], -d)): kit.face_uv(mb, AT, cell, pp_, nn_, (0.5, 0.48, 0.45), r)   # closed both ways (one end read as a hollow shell)
    for t in (-0.22, 0.22): kit.tube(mb, AT, 'leather', [c + d * t + Vector((0, 0, rr))], rr + 0.006, n=10) if False else kit.tube(mb, AT, 'leather', [c + d * (t - 0.02) + Vector((0, 0, rr)), c + d * (t + 0.02) + Vector((0, 0, rr))], rr + 0.007, n=10, caps=False, col=(0.5, 0.42, 0.38))
  # rubberised groundsheet spread on the turf: rumpled cloth (8 x 6 grid), continuous uv over the canvas scan (a per-quad
  # window of the 64 px rubber cell read as a mosaic), one corner turned back showing its paler underside
  bl = Vector((0.15, -1.25, 0.0)); dx, dy = Vector((0.95, 0.25, 0)), Vector((-0.2, 0.75, 0)); NX, NY = 8, 6
  def gz(i, j):
    if not (0 < i < NX and 0 < j < NY): return 0.003
    return 0.004 + 0.028 * max(0.0, math.sin(i * 1.3 + j * 0.9)) * vn(i, j, 1.5, 34) + 0.006 * vn(i, j, 1, 33)
  G_ = [[bl + dx * (i / NX) + dy * (j / NY) + Vector((0, 0, gz(i, j))) + (dx.normalized() * 0.03 * (vn(i, j, 1, 36) - 0.5) + dy.normalized() * 0.03 * (vn(j, i, 1, 37) - 0.5)) * (1 if (i in (0, NX) or j in (0, NY)) else 0.5) for j in range(NY + 1)] for i in range(NX + 1)]   # edges not ruler-straight
  G_[NX][NY] = G_[NX][NY].lerp(G_[NX - 1][NY - 1], 1.7) + Vector((0, 0, 0.035))   # turned-back corner
  S_ = AT.size('canvas')[0]
  for i in range(NX):
    for j in range(NY):
      P = [G_[i][j], G_[i + 1][j], G_[i + 1][j + 1], G_[i][j + 1]]
      uv = [AT.uv('canvas', 0.1 + (p - bl).dot(dx.normalized()) / S_, 0.1 + (p - bl).dot(dy.normalized()) / S_) for p in P]
      cs = [lerp3((0.42, 0.40, 0.36), (0.30, 0.28, 0.25), vn(p.x * 3, p.y * 3, 0.3, 35)) for p in P]
      mb.f([mb.v(p) for p in P], uv, cs)
      if i == NX - 1 and j == NY - 1: mb.f([mb.v(p) for p in P[::-1]], uv[::-1], [(0.6, 0.56, 0.5)] * 4)
  ob = kit.to_blender(mb, mat, root, sharp_deg=45)
  kit.empty('fire', root, tuple(F)); kit.empty('use_cook', root, tuple(F + Vector((0.0, -0.85, 0))), (0, 0, 0))
  kit.empty('use_sit', root, (-0.95, -0.95, 0.37)); kit.empty('use_take_rifle', root, tuple(sc + Vector((0.0, -0.75, 0))))
  n = kit.tris_of(root)
  tw = {'kind': 'prop', 'type': 'camp_cluster', 'frame': 'glTF: Y up, metres; origin on the ground at the cluster centre',
        'footprint_m': [4.4, 3.6], 'contents': ['4 rifles in a stacked-arms tripod', '3 supply crates', 'cook fire: stone ring, ash, logs, tripod, chain, iron pot', '3 bedrolls + a spread blanket'],
        'fire': {'node': 'fire', 'note': 'centre of the embers: flame + smoke FX here; the pot hangs 0.36-0.6 m above it'},
        'uses': [{'use': 'cook', 'from': 'use_cook'}, {'use': 'sit', 'from': 'use_sit'}, {'use': 'take', 'what': 'rifle', 'from': 'use_take_rifle'}],
        'tris': n}
  root['tw'] = json.dumps(tw)
  assert 800 <= n <= 5200, ('CAMP_BUDGET', n)
  kit.export(root, os.path.join(out, wid + '_raw.glb'))
  json.dump({'id': wid, 'tris': n, 'tw': tw}, open(os.path.join(out, wid + '_build.json'), 'w'), indent=1)
  print('BUILD', wid, n)

if __name__ == '__main__':
  A = sys.argv[1:]; AT = kit.Atlas(A[0]); out = A[1]; os.makedirs(out, exist_ok=True); build(AT, out)
