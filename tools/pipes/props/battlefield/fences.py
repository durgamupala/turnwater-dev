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
  c = lerp3(c, mul3(c, (0.86, 0.88, 0.80)), lich * 0.35)
  low = sstep(0.45, 0.05, p.z) * sstep(0.5, 0.7, fbm(p.x * 4 + p.y, p.z * 4, 0.15, 19, per))
  c = lerp3(c, mul3(c, (0.84, 0.86, 0.76)), low * 0.4)   # less yellow-green   # green-grey lichen low down where the grass keeps it damp
  c = lerp3(c, mul3(c, (0.55, 0.47, 0.37)), sstep(0.22, 0.0, p.z))   # damp + mud at the foot
  c = mul3(c, (1.03, 0.99, 0.94))   # weathered oak: grey with a warm cast, not cold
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
  for z in (0.0, h):   # one span per face: rings at 0.45 / 0.9 broke the texture at rail height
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
  # grass clumps at the foot (no soil disc: it read as a toy base): a few thin blades leaning out, muted green-brown
  for k in range(5):
    a = 2 * math.pi * k / 5 + r.uniform(-0.4, 0.4); rr = max(w, d) / 2 + r.uniform(0.0, 0.03)
    b = Vector((x + rr * math.cos(a), rr * math.sin(a), 0.0)); o = Vector((math.cos(a), math.sin(a), 0)); t_ = o.cross(Vector((0, 0, 1))) * 0.018
    hh = r.uniform(0.09, 0.17); tip = b + o * r.uniform(0.03, 0.07) + Vector((0, 0, hh))
    gc = lerp3((0.48, 0.50, 0.34), (0.58, 0.52, 0.38), r.random())
    for P in ([b - t_, b + t_, tip], [b + t_, b - t_, tip]):   # both faces (single-sided material)
      kit.face_uv(mb, AT, 'moss', P, (P[1] - P[0]).cross(P[2] - P[0]).normalized(), gc, rnd)
  top = rings[-1]; ctr = sum(top, Vector()) / n
  kit.face_uv(mb, AT, 'wood', top, Vector((0, 0, 1)), WOOD, rnd, colfn=lambda p, nn: mul3(wood_col(p, Vector((0, 0, 1))), (0.8, 0.8, 0.78)))
  return rings

def lumber(mb, AT, p0, p1, sec, rnd, sag=0.0, per=L, twist=0.0, colmul=(1, 1, 1), step=0.4):
  """a length of cleft timber from p0 to p1: section sec [(a, b)] in the (side, up) frame, rings every <= step, gently
  bowed by sag; grain at true scale: the 1.2 m wood cell runs along it, mirrored every 1.2 m (a single window stretched
  over a 4 m rail turned each split into a long black band)"""
  p0, p1 = Vector(p0), Vector(p1); D = p1 - p0; Ln = D.length; d = D / Ln
  side = d.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-6 else Vector((0, 1, 0))
  up = side.cross(d).normalized()
  segs = max(1, math.ceil(Ln / step)); n = len(sec); W = AT.size('wood')[0]
  rings = []
  for i in range(segs + 1):
    t = i / segs; c = p0 + D * t - Vector((0, 0, sag * 4 * t * (1 - t))); a = twist * t
    ring = []
    for sy, sz in sec:
      cs, sn = math.cos(a), math.sin(a); ring.append(c + side * (sy * cs - sz * sn) + up * (sy * sn + sz * cs))
    rings.append(ring)
  idx = [[mb.v(p) for p in ring] for ring in rings]
  lane = rnd.uniform(0.0, 0.5)
  def U(i):
    x = Ln * i / segs; k = math.floor(x / W + 1e-9); f = x / W - k
    if i == segs and f < 1e-6 and k > 0: k -= 1; f = 1.0
    return f if k % 2 == 0 else 1.0 - f
  for i in range(segs):
    if math.floor(Ln * i / segs / W + 1e-9) != math.floor(Ln * (i + 1) / segs / W - 1e-9):   # straddles a 1.2 m mirror line: split
      pass
    for k in range(n):
      k2 = (k + 1) % n; q = [(i, k), (i + 1, k), (i + 1, k2), (i, k2)]
      P = [rings[a][b] for a, b in q]; nn = (P[1] - P[0]).cross(P[3] - P[0])
      nn = nn.normalized() if nn.length > 1e-12 else up
      vv = lambda b: lane + (b if b else (n if b == 0 and k == n - 1 else 0)) / n * 0.45
      uvs = [AT.uv('wood', U(a), lane + ((k + (1 if b != k else 0)) / n) * 0.45) for a, b in q]
      mb.f([idx[a][b] for a, b in q], uvs, [mul3(wood_col(rings[a][b], nn, per), colmul) for a, b in q], flat=True)
  for ring, sg in ((rings[0], -1), (rings[-1], 1)):   # end grain
    P = ring if sg > 0 else ring[::-1]
    kit.face_uv(mb, AT, 'wood', P, d * sg, mul3(WOOD, (0.8, 0.78, 0.74)), rnd)
  return rings

def rail(mb, AT, x0, x1, z, rnd, w=0.10, h=0.065, sag=0.012, per=L):
  """cleft rail: a 5-sided irregular section, each rail its own thickness, sag and tilt"""
  w *= rnd.uniform(0.75, 1.3); h *= rnd.uniform(0.75, 1.35); sag = rnd.uniform(0.03, 0.065); dz = rnd.uniform(-0.05, 0.05)
  n = 5; sec = [(math.cos(2 * math.pi * k / n) * w / 2 * rnd.uniform(0.8, 1.05), math.sin(2 * math.pi * k / n) * h / 2 * rnd.uniform(0.8, 1.05)) for k in range(n)]
  return lumber(mb, AT, (x0, rnd.uniform(-0.01, 0.01), z - dz), (x1, rnd.uniform(-0.01, 0.01), z + dz), sec, rnd, sag=sag, per=per, twist=rnd.uniform(-0.45, 0.45))

def gate_leaf(mb, AT, rnd, x0, x1):
  """five-bar gate leaf in the leaf's local frame: hinge axis at x = 0 (local), leaf from x0 to x1, z 0.12..1.2"""
  zb, zt = 0.12, 1.20; gw = 0.09
  def bar(p0, p1, w, h, col=None):
    sec = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    p0, p1 = Vector(p0), Vector(p1)
    if abs((p1 - p0).normalized().z) > 0.99:   # stiles: build along x then stand up (lumber's frame wants a horizontal run)
      sec = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    lumber(mb, AT, p0, p1, sec, rnd, colmul=(0.9, 0.89, 0.87), per=0, step=0.3)
  bar((x0, 0, zb), (x0, 0, zt), 0.085, 0.10)            # heel (hinge stile)
  lumber(mb, AT, Vector((x1, 0, zb)), Vector((x1, 0, zt - 0.02)), [(-0.035, -0.04), (0.035, -0.04), (0.035, 0.04), (-0.035, 0.04)], rnd, colmul=(0.72, 0.71, 0.69), per=0)   # head (latch stile), weathered like the rest
  for k in range(5):
    z = zb + 0.06 + (zt - zb - 0.12) * (k / 4) ** 0.85
    bar((x0 + 0.04, 0, z), (x1 - 0.035, 0, z), 0.045 if k else 0.05, 0.075 if k < 4 else 0.09)
  bar((x0 + 0.05, -0.002, zb + 0.06), (x1 - 0.05, -0.002, zt - 0.06), 0.035, 0.07)   # brace, on the face of the bars
  bar((x1 * 0.55, -0.003, zb + 0.05), (x1 * 0.55, -0.003, zt - 0.05), 0.03, 0.06)  # mid upright
  # strap hinges: iron straps on the top and bottom bars from the heel, the eyes round the pins (at the axis)
  for z in (zb + 0.06 + 0.005, zt - 0.06):
    kit.box_faces(mb, AT, 'iron', [Vector(v) for v in ((-0.012, -0.028, z - 0.02), (0.55, -0.028, z - 0.02), (0.55, 0.028, z - 0.02), (-0.012, 0.028, z - 0.02),
                                                        (-0.012, -0.028, z + 0.02), (0.55, -0.028, z + 0.02), (0.55, 0.028, z + 0.02), (-0.012, 0.028, z + 0.02))], (1, 1, 1), rnd)
  # latch: a drop bar pivoted on the head stile (staple + pin), its tail over the stile's end, a hand-grip loop
  kit.tube(mb, AT, 'iron', [Vector((x1 - 0.30, -0.045, 1.00)), Vector((x1 + 0.065, -0.045, 1.00))], 0.010, n=5, col=(1, 1, 1))   # latch bar
  kit.tube(mb, AT, 'iron', [Vector((x1 - 0.30, -0.03, 1.00)), Vector((x1 - 0.30, -0.06, 1.00))], 0.013, n=5, col=(1, 1, 1))     # pivot pin
  kit.tube(mb, AT, 'iron', [Vector((x1 - 0.06, -0.03, 0.965)), Vector((x1 - 0.06, -0.055, 0.965)), Vector((x1 - 0.06, -0.055, 1.035)), Vector((x1 - 0.06, -0.03, 1.035))], 0.006, n=4, caps=False, col=(1, 1, 1))   # guide staple
  kit.tube(mb, AT, 'iron', [Vector((x1 - 0.12, -0.045, 1.00)), Vector((x1 - 0.12, -0.085, 0.97)), Vector((x1 - 0.17, -0.085, 0.97)), Vector((x1 - 0.17, -0.045, 1.00))], 0.006, n=4, caps=False, col=(1, 1, 1))   # grip

def build(which, AT, out):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat = kit.atlas_material(AT); wid = {'rail': 'town_fence_post_rail', 'gate': 'town_fence_gate'}[which]
  root = kit.empty(wid, size=0.5); rnd = random.Random(7)
  posts = kit.MB('posts'); rails_ = kit.MB('rails'); endp = kit.MB('end_post_geo')
  if which == 'rail':
    post(posts, AT, 0.0, rnd, name_rnd=random.Random(1)); post(posts, AT, 2.0, rnd, name_rnd=random.Random(2))
    for j, z in enumerate(RAILS):
      zj = z + random.Random(j).uniform(-0.02, 0.02); rail(posts, AT, 0.0, L, zj, random.Random(10 + j))   # one mesh: one draw call (+ end_post)
      for xp in (0.0, 2.0):   # a wrought nail head each side where the rail passes the post (pinned in its mortise)
        for sy in (-1, 1):
          kit.rblock(posts, AT, 'iron', (xp + 0.012, sy * (PD / 2 + 0.004), zj), (0.016, 0.008, 0.016), None, (0.8, 0.75, 0.7), rnd, bevel=0.003, jitter=0.0)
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
    # keeper on the shutting post: an iron hook the latch bar drops into (rides with end_post; a following section's post
    # carries none, the gate then shuts on its rail ends)
    kx = L - PW / 2
    kit.tube(endp, AT, 'iron', [Vector((kx + 0.03, -0.045, 0.975)), Vector((kx - 0.01, -0.045, 0.975)), Vector((kx - 0.012, -0.045, 1.02))], 0.008, n=5, col=(1, 1, 1))
    hx = HW / 2 + 0.075   # hinge pins off the post face: the heel stile (0.085) clears the post closed and swung 95 deg
    # pins (in the post) for the leaf's strap eyes
    for z in (0.185, 1.145):
      kit.tube(posts, AT, 'iron', [Vector((HW / 2 - 0.05, 0, z)), Vector((hx, 0, z))], 0.016, n=6, col=(1, 1, 1))     # pintle arm driven into the post
      kit.tube(posts, AT, 'iron', [Vector((hx, 0, z - 0.06)), Vector((hx, 0, z + 0.04))], 0.014, n=6, col=(1, 1, 1))   # the pin the strap eye drops over
      kit.box_faces(posts, AT, 'iron', [Vector(v) for v in ((HW / 2 - 0.002, -0.03, z - 0.04), (HW / 2 + 0.008, -0.03, z - 0.04), (HW / 2 + 0.008, 0.03, z - 0.04), (HW / 2 - 0.002, 0.03, z - 0.04),
                                                             (HW / 2 - 0.002, -0.03, z + 0.04), (HW / 2 + 0.008, -0.03, z + 0.04), (HW / 2 + 0.008, 0.03, z + 0.04), (HW / 2 - 0.002, 0.03, z + 0.04))], (1, 1, 1), rnd)   # back plate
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
