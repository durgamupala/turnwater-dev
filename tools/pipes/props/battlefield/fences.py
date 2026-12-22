#!/usr/bin/env python3
"""Field fences for the fight outside Deadstill (town round, 22-23 Dec).

  python3 fences.py CELLS_JSON OUTDIR [rail] [gate]     (pip bpy; OUTDIR/<id>_raw.glb + _build.json)

  town_fence_post_rail  4.00 m of mortised post-and-rail: cleft oak posts at x = 0 and x = 2 (1.25 m out of the ground,
                        weathered sloping tops, an earth collar where each goes in), three cleft rails (0.38 / 0.72 /
                        1.06 m) running through the posts' mortises and on into the next section's first post.
  town_fence_gate       a 4.00 m section that is a five-bar field gate: a stout hanging post at x = 0, the leaf (heel and
                        head stiles, five bars, a diagonal brace from the heel foot to the head top, iron strap hinges,
                        a latch) hung on the empty node 'gate' (pivot on the hinge pins, swings about +Y glTF), and it
                        shuts against the next section's post at x = 4.

TILING: X along the fence, origin on the ground at the centre of the section's first post. Sections every 4.000 m
(tw.snap_length_m): each brings its own first post; its rails end at x = 4.000 in the centre of the next section's post.
The node 'end_post' is the post that closes a RUN: show it only on the last section of a run (hide it otherwise, or the
two posts coincide). Gate and fence share the post and the snap. qa: bf_gate.py 'tile'.
"""
import sys, os, json, math, random
import bpy
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit
from kit import vn, fbm, sstep, lerp3, mul3, clamp3

L = 4.0; PW, PD = 0.13, 0.11; PH = 1.25; RAILS = (0.38, 0.72, 1.06)
WOOD = (0.92, 0.90, 0.86)   # silver-grey weathered oak (atlas wood cell) - a touch darker low down, green lichen on tops

def wood_col(p, n=None, per=L):
  c = WOOD
  c = mul3(c, (0.86 + 0.14 * vn(p.x * 3, p.z * 3, 0.4, 3, per),) * 3)
  up = (n.z if n is not None else 0.0)
  lich = sstep(0.55, 0.8, fbm(p.x * 2, p.y + p.z, 0.2, 9, per)) * (0.3 + 0.7 * max(0.0, up))
  c = lerp3(c, mul3(c, (0.72, 0.80, 0.55)), lich * 0.8)
  c = lerp3(c, mul3(c, (0.55, 0.47, 0.37)), sstep(0.22, 0.0, p.z))   # damp + mud at the foot
  return clamp3(c)

def post(mb, AT, x, rnd, w=PW, d=PD, h=PH, bed=0.0, name_rnd=None):
  """cleft post: an irregular 6-sided section (split oak), slight lean, sloped weathered top, earth collar"""
  r = name_rnd or rnd
  sec = []
  for k in range(6):
    a = 2 * math.pi * k / 6 + 0.3
    sec.append((math.cos(a) * w / 2 * r.uniform(0.85, 1.05), math.sin(a) * d / 2 * r.uniform(0.85, 1.05)))
  lean = (r.uniform(-0.012, 0.012), r.uniform(-0.015, 0.015))
  slope = r.uniform(0.04, 0.08); sd = r.choice((-1, 1))
  rings = []
  for z in (0.0, 0.45, 0.9, h):
    ring = []
    for sx, sy in sec:
      zz = z if z < h else h - slope * (0.5 + sd * sy / d)   # sloping top (cut to shed rain)
      ring.append(Vector((x + sx + lean[0] * zz, sy + lean[1] * zz, zz)))
    rings.append(ring)
  n = len(sec)
  for i in range(len(rings) - 1):
    for k in range(n):
      k2 = (k + 1) % n; P = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
      nn = (P[1] - P[0]).cross(P[3] - P[0]).normalized()
      kit.face_uv(mb, AT, 'wood', P, nn, WOOD, rnd, colfn=wood_col, along=(0, 0, 1))
  top = rings[-1]; ctr = sum(top, Vector()) / n
  kit.face_uv(mb, AT, 'wood', top, Vector((0, 0, 1)), WOOD, rnd, colfn=lambda p, nn: mul3(wood_col(p, Vector((0, 0, 1))), (0.8, 0.8, 0.78)))
  # earth collar: a low mound where the post goes in (reads the post as planted, hides the cut)
  m = 10; R0, R1 = max(w, d) * 0.95, max(w, d) * 0.42
  outer = [Vector((x + R0 * math.cos(2 * math.pi * k / m) * r.uniform(0.85, 1.15), R0 * math.sin(2 * math.pi * k / m) * r.uniform(0.85, 1.15), 0.0)) for k in range(m)]
  inner = [Vector((x + R1 * 1.25 * math.cos(2 * math.pi * k / m), R1 * 1.25 * math.sin(2 * math.pi * k / m), 0.045)) for k in range(m)]
  for k in range(m):
    k2 = (k + 1) % m; P = [outer[k], outer[k2], inner[k2], inner[k]]
    kit.face_uv(mb, AT, 'earth', P, (P[1] - P[0]).cross(P[3] - P[0]).normalized(), (0.9, 0.85, 0.8), rnd)
  kit.face_uv(mb, AT, 'earth', inner, Vector((0, 0, 1)), (0.9, 0.85, 0.8), rnd)
  return rings

def rail(mb, AT, x0, x1, z, rnd, w=0.10, h=0.065, sag=0.012, per=L):
  """cleft rail: a 5-sided irregular section, gently bowed, twisted a little along its length"""
  segs = max(2, round((x1 - x0) / 0.5)); n = 5; rot0 = rnd.uniform(0, math.pi)
  sec = [(math.cos(2 * math.pi * k / n) * w / 2 * rnd.uniform(0.8, 1.05), math.sin(2 * math.pi * k / n) * h / 2 * rnd.uniform(0.8, 1.05)) for k in range(n)]
  rings = []
  for i in range(segs + 1):
    t = i / segs; x = x0 + (x1 - x0) * t; zz = z - sag * 4 * t * (1 - t); yy = 0.005 * math.sin(t * 5 + rot0)
    tw_ = rot0 * 0.1 + 0.15 * t
    ring = []
    for sy, sz in sec:
      c, s = math.cos(tw_), math.sin(tw_); ring.append(Vector((x, yy + sy * c - sz * s, zz + sy * s + sz * c)))
    rings.append(ring)
  S = AT.size('wood')[0]
  idx = [[mb.v(p) for p in ring] for ring in rings]
  for i in range(segs):
    for k in range(n):
      k2 = (k + 1) % n; q = [(i, k), (i + 1, k), (i + 1, k2), (i, k2)]
      P = [rings[a][b] for a, b in q]; nn = (P[1] - P[0]).cross(P[3] - P[0]).normalized()
      # grain along the rail: u = x (period-safe: 1.2 m cell, each segment its own window lane per face)
      uvs = [AT.uv('wood', 0.02 + 0.96 * (rings[a][0].x - x0) / (x1 - x0), (k + (1 if b != k else 0)) / n * 0.9 + 0.05) for a, b in q]   # grain stretched along the rail
      mb.f([idx[a][b] for a, b in q], uvs, [wood_col(rings[a][b], nn, per) for a, b in q], flat=True)
  return rings

def gate_leaf(mb, AT, rnd, x0, x1):
  """five-bar gate leaf in the leaf's local frame: hinge axis at x = 0 (local), leaf from x0 to x1, z 0.12..1.2"""
  zb, zt = 0.12, 1.20; gw = 0.09
  def bar(p0, p1, w, h, col=None):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); a = d.cross(Vector((0, 1, 0))).normalized() if abs(d.y) < 0.9 else Vector((1, 0, 0))
    b = Vector((0, 1, 0)) * (w / 2); a = a * (h / 2)
    c8 = [p0 - a - b, p0 + a - b, p0 + a + b, p0 - a + b, p1 - a - b, p1 + a - b, p1 + a + b, p1 - a + b]
    # box_faces expects bottom ring then top ring: order (p0 ring, p1 ring) works for any direction (normals re-oriented)
    kit.box_faces(mb, AT, 'wood', c8, WOOD, rnd, colfn=lambda p, n: mul3(wood_col(p, n), (1.03, 1.03, 1.03)))
  bar((x0, 0, zb), (x0, 0, zt), 0.085, 0.10)            # heel (hinge stile)
  bar((x1, 0, zb), (x1, 0, zt - 0.02), 0.07, 0.08)      # head (latch stile)
  for k in range(5):
    z = zb + 0.06 + (zt - zb - 0.12) * (k / 4) ** 0.85
    bar((x0 + 0.04, 0, z), (x1 - 0.035, 0, z), 0.045 if k else 0.05, 0.075 if k < 4 else 0.09)
  bar((x0 + 0.05, -0.002, zb + 0.06), (x1 - 0.05, -0.002, zt - 0.06), 0.035, 0.07)   # brace, on the face of the bars
  bar((x1 * 0.55, -0.003, zb + 0.05), (x1 * 0.55, -0.003, zt - 0.05), 0.03, 0.06)  # mid upright
  # strap hinges: iron straps on the top and bottom bars from the heel, the eyes round the pins (at the axis)
  for z in (zb + 0.06 + 0.005, zt - 0.06):
    kit.box_faces(mb, AT, 'iron', [Vector(v) for v in ((-0.012, -0.028, z - 0.02), (0.55, -0.028, z - 0.02), (0.55, 0.028, z - 0.02), (-0.012, 0.028, z - 0.02),
                                                        (-0.012, -0.028, z + 0.02), (0.55, -0.028, z + 0.02), (0.55, 0.028, z + 0.02), (-0.012, 0.028, z + 0.02))], (1, 1, 1), rnd)
  # latch: an iron catch on the head stile
  kit.box_faces(mb, AT, 'iron', [Vector(v) for v in ((x1 - 0.05, -0.04, 0.98), (x1 + 0.03, -0.04, 0.98), (x1 + 0.02, -0.025, 0.98), (x1 - 0.05, -0.025, 0.98),
                                                      (x1 - 0.05, -0.04, 1.02), (x1 + 0.02, -0.04, 1.02), (x1 + 0.02, -0.025, 1.02), (x1 - 0.05, -0.025, 1.02))], (1, 1, 1), rnd)

def build(which, AT, out):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat = kit.atlas_material(AT); wid = {'rail': 'town_fence_post_rail', 'gate': 'town_fence_gate'}[which]
  root = kit.empty(wid, size=0.5); rnd = random.Random(7)
  posts = kit.MB('posts'); rails_ = kit.MB('rails'); endp = kit.MB('end_post_geo')
  if which == 'rail':
    post(posts, AT, 0.0, rnd, name_rnd=random.Random(1)); post(posts, AT, 2.0, rnd, name_rnd=random.Random(2))
    for j, z in enumerate(RAILS): rail(posts, AT, 0.0, L, z + random.Random(j).uniform(-0.02, 0.02), random.Random(10 + j))   # one mesh: one draw call (+ end_post)
    post(endp, AT, L, rnd, name_rnd=random.Random(1))
    ph = PW / 2 * 1.06
    tw = {'kind': 'prop', 'type': 'field_fence', 'style': 'mortised post and rail, cleft oak, three rails',
          'frame': 'glTF: Y up, metres; X along the fence, origin on the ground at the centre of the first post',
          'snap_length_m': L, 'tile_axis': [1, 0, 0], 'post_half_m': round(ph, 3), 'height_m': PH, 'rails_m': list(RAILS),
          'end_post': 'node end_post: the post closing a run; show it only on the last section of a run',
          'tiling': 'sections every 4.000 m along +X (snap_end = next snap_start); rails end inside the next section\'s first post; town_fence_gate uses the same post and snap',
          'cover': 'none: rails stop no bullet; a horse jumps it, a man climbs it'}
    gate_piv = None
  else:
    HW = 0.20; post(posts, AT, 0.0, rnd, w=HW, d=HW, h=1.45, name_rnd=random.Random(3))   # hanging post
    post(endp, AT, L, rnd, name_rnd=random.Random(1))
    hx = HW / 2 + 0.075   # hinge pins off the post face: the heel stile (0.085) clears the post closed and swung 95 deg
    # pins (in the post) for the leaf's strap eyes
    for z in (0.185, 1.145):
      kit.tube(posts, AT, 'iron', [Vector((HW / 2 - 0.05, 0, z)), Vector((hx, 0, z))], 0.012, n=6, col=(1, 1, 1))
      kit.tube(posts, AT, 'iron', [Vector((hx, 0, z - 0.05)), Vector((hx, 0, z + 0.03))], 0.011, n=6, col=(1, 1, 1))
    leaf = kit.MB('gate_geo'); gate_leaf(leaf, AT, rnd, 0.0, L - PW / 2 - 0.075 - hx)
    # shutting stop on the next section's post side: the latch keeper lives on end_post (and on a following fence's post)
    ph = PW / 2 * 1.06
    tw = {'kind': 'prop', 'type': 'field_fence_gate', 'style': 'five-bar field gate, cleft oak, iron strap hinges',
          'frame': 'glTF: Y up, metres; X along the fence, origin on the ground at the centre of the hanging post',
          'snap_length_m': L, 'tile_axis': [1, 0, 0], 'post_half_m': round(ph, 3), 'height_m': 1.45,
          'gate': {'node': 'gate', 'pivot_m': [round(hx, 4), 0.0, 0.0], 'axis': [0, 1, 0], 'closed_deg': 0, 'open_deg': 95, 'swing_deg': [-95, 95],
                   'leaf_m': [round(L - PW / 2 - 0.075 - hx, 3), 1.2], 'note': 'rotate the gate node about +Y (glTF); swings either way, opens 95 deg into the field',
                   'latch': 'head stile at x = %.3f, shuts on the next post (end_post or the following section\'s first post) with a %.0f mm gap' % (L - PW / 2 - 0.075, 1000 * (0.075 - 0.035 - PW / 2 * 0.06))},
          'end_post': 'node end_post: the shutting post when the gate ends a run; hide it when a fence section follows',
          'uses': [{'use': 'open', 'from': 'gate'}], 'movers': [{'name': 'gate', 'kind': 'hinge', 'pivot_m': [round(hx, 4), 0.0, 0.0], 'axis': [0, 1, 0], 'open_deg': 95}],
          'tiling': 'a 4.000 m section like town_fence_post_rail: put it anywhere in a run'}
    gate_piv = kit.empty('gate', root, (hx, 0, 0))
  kit.to_blender(posts, mat, root, sharp_deg=30)
  if which == 'gate': kit.to_blender(leaf, mat, gate_piv, sharp_deg=30)
  ep = kit.empty('end_post', root, (0, 0, 0)); kit.to_blender(endp, mat, ep, sharp_deg=30)
  kit.empty('snap_start', root, (0, 0, 0), (0, 0, math.pi)); kit.empty('snap_end', root, (L, 0, 0))
  n = kit.tris_of(root); tw['tris'] = n; root['tw'] = json.dumps(tw)
  assert 300 <= n <= 5200, ('FENCE_BUDGET', wid, n)
  kit.export(root, os.path.join(out, wid + '_raw.glb'))
  json.dump({'id': wid, 'tris': n, 'tw': tw}, open(os.path.join(out, wid + '_build.json'), 'w'), indent=1)
  print('BUILD', wid, n)

if __name__ == '__main__':
  A = sys.argv[1:]; AT = kit.Atlas(A[0]); out = A[1]; os.makedirs(out, exist_ok=True)
  for w in A[2:] or ['rail', 'gate']: build(w, AT, out)
