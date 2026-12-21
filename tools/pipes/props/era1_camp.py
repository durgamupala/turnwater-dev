# Era I camp + chapter props recipe (factory fix 21 Dec, review batch5: water_skin read as roast meat with a crumpled
# paper neck; wood_store logs were octagons with saw-cut ends passing through each other; clay_pit a black disc with a
# sawtooth rim; dugout interior a black void; fish_trap square rusty battens; bone_flute a recorder; offering_stone a
# box + flowerpot). Same method as props/era1_stone.py (and its helpers): high-res procedural mesh with per-vertex
# colour/roughness (Poly Haven CC0 scans as shader images) -> decimated low mesh, LOD0/1/2 -> Cycles CPU bake of colour
# (x AO), roughness, tangent normal -> glb (webp + meshopt, low specular).
#   python3 era1_camp.py OUT_DIR ITEM [ITEM ...]       (system python, bpy 5.x)
# Era I rule: no metal, no sawn or machined wood, no plastic, no printed patterns: wood is branch wood with bark, ends
# broken or stone-axe chopped; cord is twisted plant fibre / sinew; leather is dull and matte.
import bpy, bmesh, sys, os, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault('PH_DIR', '/tmp/ph5')
sys.path.append(os.environ.get('QA_DIR', os.path.join(HERE, '..', 'qa')))
import era1_stone as S
from era1_stone import fbm, vattr, verts_np, normals_np, set_verts, activate, remesh, smooth_verts, hi_mat, mk_obj
PH = os.environ['PH_DIR']

# ------------------------------------------------------------------ shared builders
def frames(path):
  """parallel-transport frames along a polyline: tangents T, normals N, binormals B"""
  P = np.asarray(path, np.float64); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
  a = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
  N = [np.cross(T[0], a)]; N[0] /= np.linalg.norm(N[0])
  for i in range(1, len(P)):
    n = N[-1] - T[i] * (N[-1] @ T[i]); N.append(n / (np.linalg.norm(n) + 1e-12))
  N = np.array(N); B = np.cross(T, N); return P, T, N, B

def tube(path, radius, nring=10, strands=0, lay=0.012, caps=True, rfn=None):
  """closed tube mesh along path. radius scalar or per-point array; strands > 0 adds the twisted-cord ridges
  (strands lobes rotating once per `lay` metres). rfn(i, phi) -> extra radial factor (bark, knots). Returns V, F."""
  P, T, N, B = frames(path); n = len(P); r = np.broadcast_to(np.asarray(radius, np.float64), (n,))
  s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
  phi = np.linspace(0, 2 * math.pi, nring, endpoint=False)
  V = []
  for i in range(n):
    f = np.ones(nring)
    if strands: f = 1 + 0.2 * np.cos(strands * (phi - 2 * math.pi * s[i] / lay))
    if rfn is not None: f = f * rfn(i, phi)
    V.append(P[i][None] + r[i] * f[:, None] * (np.cos(phi)[:, None] * N[i][None] + np.sin(phi)[:, None] * B[i][None]))
  V = np.concatenate(V); F = []
  for i in range(n - 1):
    for j in range(nring):
      a, b = i * nring + j, i * nring + (j + 1) % nring; F += [(a, b, b + nring), (a, b + nring, a + nring)]
  if caps:
    c0 = len(V); c1 = c0 + 1; V = np.concatenate([V, P[:1], P[-1:]])
    for j in range(nring):
      F.append((c0, (j + 1) % nring, j)); F.append((c1, (n - 1) * nring + j, (n - 1) * nring + (j + 1) % nring))
  return V, np.array(F)

def join(objs, name):
  activate(objs[0])
  for o in objs[1:]: o.select_set(True)
  bpy.ops.object.join(); objs[0].name = name; return objs[0]

def to_ground(objs):
  z = min(verts_np(o)[:, 2].min() for o in objs)
  for o in objs: V = verts_np(o); V[:, 2] -= z; set_verts(o, V)

def finish(his, lows, item, size, cage, tw, out_dir, ratios=(0.4, 0.14), matname=None, part_names=None):
  """join low meshes, unwrap, bake his -> low, LODs, export"""
  lo = join(lows, item + '_low') if len(lows) > 1 else lows[0]; S.uv_unwrap(lo, 0.003)
  col, rough, nrm = S.bake(his, lo, size, cage, item)
  m = S.game_mat(matname or item, out_dir, col, rough, nrm); lo.data.materials.clear(); lo.data.materials.append(m)
  for h in his: bpy.data.objects.remove(h)
  lods = S.lod_chain(lo, item, ratios)
  S.export(lods, item, tw, os.path.join(out_dir, item + '.glb'))

def cord_mat_cols(P, seed, tone=(0.16, 0.12, 0.075)):
  """twisted plant-fibre / sinew cord: dull straw-brown, darker in the twist grooves"""
  c = np.array(tone)[None] * (0.8 + 0.35 * fbm(P, 300, 2, seed)[:, None]); return c, 0.9 + 0.04 * fbm(P, 100, 2, seed + 1)

# ================================================================== water skin
def build_water_skin(out_dir):
  """a whole goat skin turned into a water bag: plump body lying on its belly (full of water), four leg stumps tied off
  with cord, the neck gathered in soft pleats and bound with a cord wrap and knot, the mouth closed. Dull tanned leather
  (brown/tan, matte) with patches of hair left on along the back; about 48 x 30 x 26 cm."""
  S.reset(); seed = 21; rnd = np.random.default_rng(seed)
  mb = bpy.data.metaballs.new('skin'); mb.resolution = 0.006; mb.render_resolution = 0.006; mb.threshold = 0.6
  def ball(p, r, sx=1, sy=1, sz=1, stiff=2.0):
    e = mb.elements.new(type='ELLIPSOID'); e.co = p; e.radius = r; e.size_x, e.size_y, e.size_z = sx, sy, sz; e.stiffness = stiff
  # torso (barrel, fuller at the haunch), lying long along x, belly flattened later by the ground
  ball((0.0, 0, 0.135), 0.19, 1.2, 0.9, 1.0); ball((-0.08, 0, 0.13), 0.15, 1.0, 0.9, 1.0); ball((0.07, 0, 0.13), 0.14, 1.0, 0.9, 0.95)
  # neck: tapering, drooping toward the ground
  neck = [(0.19, 0.0, 0.125, 0.085), (0.235, 0.0, 0.105, 0.068), (0.275, 0.0, 0.088, 0.056), (0.305, 0.0, 0.08, 0.05)]
  for x, y, z, r in neck: ball((x, y, z), r, 1, 1, 1, 2.5)
  # leg stumps: the skin lies on its side, so all four stumps leave the belly side (+y): short, tied off, a little splayed
  legs = []
  for sx, sz, dz in ((0.11, 0.085, -0.25), (0.13, 0.175, 0.35), (-0.15, 0.085, -0.25), (-0.17, 0.17, 0.35)):
    a = np.array((sx, 0.085, sz)); d = np.array((0.3 * np.sign(sx), 1.0, dz)); d /= np.linalg.norm(d)
    for k, (t, r) in enumerate(((0.0, 0.036), (0.022, 0.025), (0.04, 0.017), (0.054, 0.016))): ball(tuple(a + d * t), r, 1, 1, 1, 2.5)
    legs.append((a, d))
  ob = bpy.data.objects.new('skin_mb', mb); bpy.context.scene.collection.objects.link(ob)
  bpy.context.view_layer.update(); activate(ob)
  dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
  body = bpy.data.objects.new('skin_hi', me); bpy.context.scene.collection.objects.link(body); bpy.data.objects.remove(ob)
  remesh(body, 0.0028); smooth_verts(body, 4, fac=0.5)
  V = verts_np(body)
  # sag onto the ground: everything under z0 squashes into a soft flat belly
  z0 = 0.03; zl = V[:, 2]; V[:, 2] = np.where(zl < z0, z0 - (z0 - zl) * 0.3, zl)
  # neck tie: pinch the neck to a waist at x_tie; past it the gathered mouth (short, closed)
  ax0 = np.array((0.19, 0, 0.13)); ax1 = np.array((0.32, 0, 0.076)); axd = (ax1 - ax0) / np.linalg.norm(ax1 - ax0); L = np.linalg.norm(ax1 - ax0)
  rel = V - ax0; t = rel @ axd; radv = rel - t[:, None] * axd[None]; rad = np.linalg.norm(radv, axis=1) + 1e-9
  ttie = 0.105
  ref = np.cross(axd, (0, 1, 0)); ref /= np.linalg.norm(ref); th = np.arctan2(radv @ np.array((0, 1.0, 0)), radv @ ref)
  w = np.exp(-((t - ttie) / 0.012) ** 2) * (t > 0.03)
  rtie = 0.028; V = V - radv * (w * np.clip(1 - rtie / rad, 0, 1))[:, None]
  rel = V - ax0; radv = rel - t[:, None] * axd[None]; rad = np.linalg.norm(radv, axis=1) + 1e-9
  # soft pleats gathered toward the tie (6-7 broad folds, irregular), and the bunched mouth past it
  ph = fbm(np.stack([th * 0.6, t * 8, np.zeros_like(t)], 1), 1.5, 2, seed) * 2.0
  near = np.clip(1 - np.abs(t - ttie) / 0.06, 0, 1) ** 1.5 * (t > 0.03)
  pleat = (np.cos(7 * th + ph) * 0.5 + 0.5) ** 2 - 0.4
  V = V + radv / rad[:, None] * (near * 0.006 * pleat)[:, None]
  # tied-off leg ends: a pinch near the tip and a little bunched pucker past it
  ltie = []; TL = 0.042
  for a, d in legs:
    rel = V - a; tl = rel @ d; rv = rel - tl[:, None] * d[None]; rr = np.linalg.norm(rv, axis=1) + 1e-9
    wl = np.exp(-((tl - TL) / 0.006) ** 2) * (rr < 0.05) * (tl > 0.02)
    V = V - rv * (wl * np.clip(1 - 0.0105 / rr, 0, 1))[:, None]
    # past the tie: the skin bunches into a short gathered tuft (pleats), not a round knob
    rf = np.cross(d, (0, 0, 1.0)); rf /= np.linalg.norm(rf); thl = np.arctan2(rv @ np.cross(d, rf), rv @ rf)
    past = np.clip((tl - TL - 0.002) / 0.008, 0, 1) * (rr < 0.05)
    V = V + rv / rr[:, None] * (past * (0.002 + 0.005 * (np.cos(5 * thl + 1.3 * np.sin(3 * thl)) ** 2)))[:, None]
    ltie.append((a + d * TL, d))
  set_verts(body, V); smooth_verts(body, 2, fac=0.4)
  # gentle crumple wrinkles where the skin bunches (neck, leg roots), faint elsewhere
  V = verts_np(body); Nn = normals_np(body)
  rid = 1 - np.abs(fbm(V * np.array((0.6, 1, 1)), 9, 2, seed + 3)); rid = np.clip((rid - 0.8) / 0.2, 0, 1) ** 1.2
  legw = sum(np.exp(-np.linalg.norm(V - a_, axis=1) ** 2 / 0.05 ** 2) for a_, d_ in legs)
  t = (V - ax0) @ axd; neckw = np.clip((t - 0.0) / 0.06, 0, 1)
  V = V - Nn * (rid * (0.0028 + 0.002 * neckw + 0.002 * np.clip(legw, 0, 1)))[:, None]; set_verts(body, V); smooth_verts(body, 1, fac=0.3)
  print('HI skin', len(body.data.polygons), [round(x, 3) for x in body.dimensions])
  Vb = verts_np(body)
  cr = 0.0032
  def surf_r(c, d, tc):   # skin radius around axis (c, d) at axial position tc
    rel = Vb - c; tt = rel @ d; m = np.abs(tt - tc) < 0.004; rv = rel[m] - tt[m][:, None] * d[None]
    return np.percentile(np.linalg.norm(rv, axis=1), 70) if m.sum() > 10 else 0.02
  def wrap(c, d, tc, turns, rad, spread):
    ref = np.cross(d, (0, 0, 1.0)); ref /= np.linalg.norm(ref); up = np.cross(ref, d)
    s = np.linspace(0, turns * 2 * math.pi, int(turns * 48))
    return c[None] + d[None] * (tc + spread * (s / s[-1] - 0.5))[:, None] + (rad + cr * 0.75) * (np.cos(s)[:, None] * ref[None] + np.sin(s)[:, None] * up[None])
  cords = []
  rn = surf_r(ax0, axd, ttie)
  P = wrap(ax0, axd, ttie, 3.2, rn, 0.016); cords.append(P)
  # knot on top of the wrap + a short tail lying along the neck back toward the body
  top = ax0 + axd * ttie
  ref = np.cross(axd, (0, 0, 1.0)); ref /= np.linalg.norm(ref); up = np.cross(ref, axd)
  k0 = top + up * (rn + cr * 1.6)
  s = np.linspace(0, 2 * math.pi, 30); knot = k0[None] + 0.006 * (np.cos(s)[:, None] * axd[None] + np.sin(s)[:, None] * ref[None]) + up[None] * 0.002 * np.sin(2 * s)[:, None]
  cords.append(knot)
  for a_, d_ in legs:
    rl = surf_r(a_, d_, TL); cords.append(wrap(a_, d_, TL, 2.2, rl, 0.007))
  objs = []
  for k, P in enumerate(cords):
    Vc, Fc = tube(P, cr, 8, strands=3, lay=0.01); o = mk_obj('cord%d' % k, Vc, Fc); objs.append(o)
  # tail: from the knot, lying over the neck top and dropping to the ground beside the neck
  ts = np.linspace(0, 1, 30); tail = k0[None] + (-axd * 0.05 + ref * 0.025)[None] * ts[:, None]
  for i, p in enumerate(tail):
    rel = Vb - p; dd = np.linalg.norm(rel, axis=1); j = np.argmin(dd)
  # simple: drape the tail on the skin by pushing each point out of the skin along its nearest-vertex normal
  Nb = normals_np(body); from mathutils.bvhtree import BVHTree
  bm = bmesh.new(); bm.from_mesh(body.data); bvh = BVHTree.FromBMesh(bm); bm.free()
  tail2 = []
  for p in tail:
    loc, nrm, idx, dist = bvh.find_nearest(p)
    tail2.append(np.array(loc) + np.array(nrm) * cr * 1.05)
  Vc, Fc = tube(np.array(tail2), cr, 8, strands=3, lay=0.01); objs.append(mk_obj('cord_tail', Vc, Fc))
  cord = join(objs, 'cord_hi')
  to_ground([body, cord])
  # ---- colour: dull tanned goat leather; hair left on in patches along the back; darker greasy neck and creases
  Pv = verts_np(body); Nn = normals_np(body)
  f = fbm(Pv, 6, 4, seed + 5); g = fbm(Pv, 40, 3, seed + 6)
  base = np.array((0.082, 0.056, 0.035))[None] * (0.82 + 0.35 * f[:, None] + 0.12 * g[:, None])
  hi_pts = np.clip(Nn[:, 2], 0, 1)[:, None]; base = base * (1 + 0.12 * hi_pts)                    # sun-faded top
  t = (Pv - ax0 - np.array((0, 0, 0))) @ axd
  grease = np.clip((t - 0.02) / 0.08, 0, 1)[:, None] * 0.5; base = base * (1 - 0.45 * grease)
  mott = fbm(Pv, 11, 3, seed + 12)[:, None]; base = base * (1 + 0.25 * mott)
  # hair patches: on the back (upper side), streaky along the body axis, greyish dark brown with light tips
  hp = 0.9 * np.clip(fbm(Pv, 4, 2, seed + 8) * 3 + 0.2, 0, 1) ** 2 * np.clip((Nn[:, 2] + 0.1) / 0.4, 0, 1) * np.clip(-t / 0.05, 0, 1)
  streak = fbm(Pv * np.array((0.06, 1, 1)), 420, 2, seed + 9)
  hair = np.array((0.048, 0.038, 0.029))[None] * (0.9 + 0.5 * np.clip(streak, -0.35, 0.5)[:, None])
  col = base * (1 - hp[:, None]) + hair * hp[:, None]
  belly = np.clip(1 - Pv[:, 2] / 0.03, 0, 1)[:, None]; col = col * (1 - 0.3 * belly) + np.array((0.07, 0.05, 0.03))[None] * 0.3 * belly   # earth on the belly
  rough = 0.8 + 0.05 * f + 0.12 * hp - 0.06 * grease[:, 0]
  LW = os.path.join(PH, 'leather_white_Diffuse.jpg')
  vattr(body, 'col', col / np.array((0.311, 0.296, 0.221))[None]); vattr(body, 'rgh', rough)
  body.data.materials.append(hi_mat('skin_hi', LW, 0.16, LW, 0.0004))
  for p_ in body.data.polygons: p_.use_smooth = True
  Pc = verts_np(cord); cc, cr_ = cord_mat_cols(Pc, seed + 30); vattr(cord, 'col', cc); vattr(cord, 'rgh', cr_)
  cord.data.materials.append(hi_mat('cord_hi', None, 0.05, 'noise', 0.0003))
  for p_ in cord.data.polygons: p_.use_smooth = True
  lb = S.make_low(body, 7000, 'skin_low'); lc = S.make_low(cord, 2600, 'cord_low')
  tw = {"kind": "item", "era": "I", "type": "water_skin", "form": "whole goat skin water bag: leg stumps tied off, neck gathered and bound with cord, full",
        "sources": "procedural form + Poly Haven CC0 leather_white grain (props/era1_camp.py)", "materials": ["tanned goat skin, hair patches (baked)", "plant-fibre cord"]}
  finish([body, cord], [lb, lc], 'water_skin', 1024, 0.006, tw, out_dir, matname='water_skin goat leather matte')

ITEMS = {'water_skin': build_water_skin}
if __name__ == '__main__':
  a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
  out = a[0]; os.makedirs(out, exist_ok=True)
  for it in a[1:]: ITEMS[it](out)
