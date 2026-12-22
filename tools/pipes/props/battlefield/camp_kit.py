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
  """a service rifle leant in a stack: walnut stock (butt to fore-end), blued barrel, a sling hanging loose"""
  butt, muzzle = Vector(butt), Vector(muzzle); d = (muzzle - butt).normalized(); L_ = (muzzle - butt).length
  P = lambda t: butt + d * (L_ * t)
  beam(mb, AT, 'walnut', P(0.0), P(0.30), 0.042, 0.11, rnd=rnd, up=side)       # butt
  beam(mb, AT, 'walnut', P(0.30), P(0.40), 0.036, 0.05, rnd=rnd, up=side)      # wrist
  beam(mb, AT, 'walnut', P(0.40), P(0.80), 0.040, 0.055, rnd=rnd, up=side)     # fore-end + action
  blk(mb, AT, 'steel', P(0.43), (0.05, 0.12, 0.05), Matrix((d.cross(Vector(side)).normalized(), d, d.cross(d.cross(Vector(side))).normalized() * -1)).transposed(), rnd=rnd)
  kit.tube(mb, AT, 'steel', [P(0.78), P(1.0)], 0.011, n=5, col=(1, 1, 1))
  kit.tube(mb, AT, 'leather', [P(0.33) + Vector((0, 0, -0.03)), P(0.55) + Vector((0, 0, -0.12)), P(0.74) + Vector((0, 0, -0.02))], 0.008, n=3, caps=False)

def stone(mb, AT, c, s, yaw, rnd, tone):
  M = Matrix.Rotation(yaw, 3, 'Z'); c = Vector(c); pts = []
  for z in (0, 1):
    for ix, iy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
      j = rnd.uniform(0.75, 0.95) if z else 1.0
      pts.append(c + M @ Vector((ix * s[0] / 2 * j, iy * s[1] / 2 * j, z * s[2] * rnd.uniform(0.8, 1.1))))
  def cf(p, n):
    soot = sstep(0.45, 0.25, (p.xy - Vector(FIRE[:2])).length) * 0.75   # inner faces blackened by the fire
    return clamp3(lerp3(tone, mul3(tone, (0.25, 0.24, 0.23)), soot))
  kit.box_faces(mb, AT, 'stone', pts, tone, rnd, skip=(0,), colfn=cf)
  kit.quad_grid(mb, AT, 'stone', [pts[1], pts[0], pts[3], pts[2]], Vector((0, 0, -1)), mul3(tone, (0.5, 0.5, 0.5)), rnd, step=max(s) / 2.5)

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
    R = Matrix.Rotation(yaw, 3, 'Z'); blk(mb, AT, 'crate', c, s, R, (0.62, 0.58, 0.52), r, skip=(0,) if c[2] > s[2] else ())
    for sx in (-1, 1):   # iron corner straps (vertical bands near each end), rope becket handles
      for sy in (-1, 1):
        blk(mb, AT, 'iron', Vector(c) + R @ Vector((sx * (s[0] / 2 - 0.04), sy * (s[1] / 2 + 0.004), 0)), (0.035, 0.008, s[2] + 0.006), R, rnd=r)
      kit.tube(mb, AT, 'rope', [Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.012), -0.07, 0.05)), Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.04), 0, 0.0)), Vector(c) + R @ Vector((sx * (s[0] / 2 + 0.012), 0.07, 0.05))], 0.01, n=4, caps=False)
    blk(mb, AT, 'crate', Vector(c) + Vector((0, 0, s[2] / 2 + 0.006)), (s[0] - 0.02, s[1] - 0.02, 0.012), R, (0.56, 0.53, 0.48), r, skip=(0,))   # lid
  crate((-0.95, -0.95, 0.18), (0.72, 0.42, 0.36), 0.25)
  crate((-1.78, -0.62, 0.18), (0.72, 0.42, 0.36), 0.05)
  crate((-1.36, -0.78, 0.36 + 0.012 + 0.17), (0.62, 0.38, 0.34), 1.25)
  # --- cook fire: stone ring, ash bed, logs, embers, tripod, chain, pot
  fx, fy, _ = FIRE; F = Vector(FIRE)
  for k in range(9):
    a = 2 * math.pi * k / 9 + r.uniform(-0.1, 0.1); rr = 0.42 + r.uniform(-0.02, 0.03)
    stone(mb, AT, (fx + rr * math.cos(a), fy + rr * math.sin(a), 0), (r.uniform(0.17, 0.24), r.uniform(0.13, 0.18), r.uniform(0.10, 0.15)), a + r.uniform(-0.3, 0.3), r, mul3((0.95, 0.93, 0.9), (r.uniform(0.75, 1.0),) * 3))
  n = 12; ring = [F + Vector((0.34 * math.cos(2 * math.pi * k / n), 0.34 * math.sin(2 * math.pi * k / n), 0.0)) for k in range(n)]
  mid = [F + Vector((0.20 * math.cos(2 * math.pi * k / n + 0.2), 0.20 * math.sin(2 * math.pi * k / n + 0.2), 0.03)) for k in range(n)]
  for k in range(n):
    k2 = (k + 1) % n; P = [ring[k], ring[k2], mid[k2], mid[k]]
    kit.face_uv(mb, AT, 'ash', P, (P[1] - P[0]).cross(P[3] - P[0]).normalized(), (1, 1, 1), r)
  kit.face_uv(mb, AT, 'ember', mid, Vector((0, 0, 1)), (0.9, 0.9, 0.9), r)
  for k in range(4):   # charred logs, ends in the embers (a star fire)
    a = 2 * math.pi * k / 4 + 0.5; p0 = F + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.09)); p1 = F + Vector((0.5 * math.cos(a), 0.5 * math.sin(a), 0.045))
    kit.tube(mb, AT, 'wood', [p1, p0], 0.04, n=6, colfn=lambda p, nn: lerp3((0.75, 0.7, 0.62), (0.08, 0.075, 0.07), sstep(0.35, 0.12, (p.xy - F.xy).length)))
  apex = F + Vector((0, 0, 1.35))
  for k in range(3):   # tripod poles, feet outside the ring
    a = 2 * math.pi * k / 3 + 0.3; foot = F + Vector((0.78 * math.cos(a), 0.78 * math.sin(a), 0.0))
    kit.tube(mb, AT, 'wood', [foot, apex + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.12))], 0.022, n=5, col=(0.78, 0.68, 0.55))
  kit.tube(mb, AT, 'rope', [apex + Vector((0, 0, -0.04)), apex + Vector((0, 0, 0.06))], 0.04, n=6)   # lashing
  pz = 0.36; kit.tube(mb, AT, 'iron', [apex + Vector((0, 0, -0.02)), F + Vector((0, 0, pz + 0.33))], 0.007, n=4, caps=False)
  lathe(mb, AT, 'iron', F + Vector((0, 0, pz)), [(0.0, 0.0), (0.10, 0.01), (0.15, 0.06), (0.16, 0.14), (0.15, 0.20), (0.135, 0.22), (0.145, 0.23)], n=12,
        colfn=lambda p: lerp3((1, 1, 1), (0.55, 0.5, 0.45), sstep(pz + 0.1, pz + 0.0, p.z)))
  lathe(mb, AT, 'soot', F + Vector((0, 0, pz)), [(0.12, 0.20), (0.0, 0.17)], n=12)   # the stew surface inside the rim
  kit.tube(mb, AT, 'iron', [F + Vector((-0.145, 0, pz + 0.22)), F + Vector((-0.08, 0, pz + 0.31)), F + Vector((0, 0, pz + 0.335)), F + Vector((0.08, 0, pz + 0.31)), F + Vector((0.145, 0, pz + 0.22))], 0.006, n=4, caps=False)
  # --- bedrolls: three rolled blankets with straps, one blanket spread
  for k, (c, yaw, cell) in enumerate((((1.35, -1.0), 0.3, 'wool'), ((1.55, -0.55), 0.15, 'khaki'), ((1.25, -1.45), 0.45, 'wool'))):
    c = Vector((c[0], c[1], 0.0)); d = Vector((math.cos(yaw), math.sin(yaw), 0)); rr = 0.11
    rings = [c - d * 0.36 + Vector((0, 0, rr)), c + d * 0.36 + Vector((0, 0, rr))]
    kit.tube(mb, AT, cell, rings, rr, n=10, col=(0.8, 0.78, 0.74) if cell == 'wool' else (0.75, 0.72, 0.66))
    for t in (-0.22, 0.22): kit.tube(mb, AT, 'leather', [c + d * t + Vector((0, 0, rr))], rr + 0.006, n=10) if False else kit.tube(mb, AT, 'leather', [c + d * (t - 0.02) + Vector((0, 0, rr)), c + d * (t + 0.02) + Vector((0, 0, rr))], rr + 0.007, n=10, caps=False)
  bl = Vector((0.15, -1.25, 0.004)); dx, dy = Vector((0.95, 0.25, 0)), Vector((-0.2, 0.75, 0))
  kit.quad_grid(mb, AT, 'wool', [bl, bl + dx, bl + dx + dy, bl + dy], Vector((0, 0, 1)), (0.85, 0.82, 0.78), r, step=0.5)   # grey army blanket (the striped cell tiled into a red/white checker)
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
