#!/usr/bin/env python3
"""Rig check for a finished, skinned person glb, played the way the game plays it (numpy, CPU, no Blender).
  python3 rig_check.py BODY.glb [--motion MOTION.glb] [--skeleton SKELETON.glb] [--json OUT.json] [--quiet]
MOTION defaults to motion/game_motion_fit.glb, SKELETON to people/assets/skeleton.glb (the game's 65-joint bind
skeleton, the one mh_rig.py and people/rig.py fit; public/models/people bodies match it exactly). The clips' own
armature has other rests (neck 23 deg, clavicles 14 deg): three.js never reads them, so they are no reference.
Prints RIG_CHECK <file> PASS|FIX {gates}; exit 1 on FIX. Every failing gate carries a reason.

Why a new check (12 Dec, planted-fault tests in qa/tests/rig_faults.py): the rig gates inside param/mh_rig.py and
people/rig.py pose the body in Blender. Blender plays a clip RELATIVE to each bone's own rest and normalises skin
weights at deform time, while the game (three.js) sets each joint's LOCAL rotation outright and reads the glb's own
weights. So a flipped bone roll, raw weights that don't sum to 1, a centimetre rig under a 0.01 node or a renamed
foot bone all passed those gates. Their edge percentiles also never see one stray vertex, and no clip poses a fist
or lifts the arm to 90 degrees. Gates here (thresholds set on the cast, see THRESH):
  units     node scales 1, rest height 0.7-2.3 m (toddlers to tall adults; cm rigs read 70+), feet on the ground at rest and in the idle clip
  bones     every joint of the clips' skeleton present with the same parent (foot IK chain and grip socket named)
  roll      each joint's local rest rotation matches the clips' skeleton (direction and roll)
  weights   raw glb weights: sum 1, none empty, at most 4 influences, valid joints; cross-side leak (as mh_rig)
  far       no vertex weighted to a bone far from it (one stray vertex is enough to fail)
  motion    edge stretch / squash on every clip (mh_rig's numbers: p99.5 <= 2.4, p0.5 >= 0.2)
  hinge     knees and elbows never bend the wrong way in any clip
  fist      no fingertip centre goes inside the palm skin, in the fist pose (motion/hands.py) or any clip
  shoulder  arm forward, up and down from the T rest: the shoulder keeps its volume (no collapse, no balloon)
"""
import json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio as G

HERE = os.path.dirname(os.path.abspath(__file__))
THRESH = {
  'scale_tol': 0.01, 'height_m': (0.7, 2.3), 'ground_rest_m': 0.05, 'ground_idle_m': 0.15,
  'roll_deg': 10.0,
  'wsum_tol': 0.01, 'leak_share': 0.02,
  'far_w': 0.1, 'far_h': 0.16,           # a weight >= 0.1 on a bone more than 0.16 x height away (cast worst: see README)
  'stretch': 2.4, 'squash': 0.2, 'samples': 8,
  'hinge_min_deg': 25.0, 'hinge_dot': -0.3, 'hinge_samples': 16,
  'fist_mm': 0.0,                       # fingertip centre (the finger's leaf joint) may touch, not enter, the palm skin
  'shoulder_vol': 0.010,                 # body volume change per arm pose, share of the body (cast worst 0.85%; was 0.012)
}
IK = {'foot IK chain': ['thigh', 'calf', 'foot', 'ball'], 'grip socket (motion/grip.py)': ['hand', 'index_01', 'middle_01', 'middle_02', 'pinky_01']}
FING = ('index', 'middle', 'ring', 'pinky')
# motion/hands.py POSES['fist'] (MCP, PIP, DIP flex in degrees; thumb 01 toward palm, 02, 03), same spread. Keep in step.
FIST = {'index': (77, 67, 27), 'middle': (81, 71, 31), 'ring': (81, 72, 31), 'pinky': (81, 70, 29), 'thumb': (60, 35, 40), 'spread': 0.25}
B2G = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # Blender world axes -> glTF (hands.py works in Blender axes)

def rot3(M):
  R = M[:3, :3]; return R / np.linalg.norm(R, axis=0, keepdims=True)
def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)

class Body:
  def __init__(self, path, motion, skeleton):
    self.path = path; self.g = G.Glb(path); self.r = G.Rig(self.g); r = self.r
    self.m = G.Glb(motion); self.c = G.Clips(self.m)
    mn = self.m.names(); self.mpar = self.m.parents(); self.mN = mn
    self.ref_local = {mn[i]: G.trs(n) for i, n in enumerate(self.m.J['nodes'])}   # clips' armature (hands.py poses)
    s = G.Glb(skeleton); sn = s.names(); self.sN = sn; self.spar = s.parents()
    self.skel_index = {n: i for i, n in enumerate(sn)}
    self.ref_joints = [sn[j] for j in s.J['skins'][0]['joints']]; self.skel_local = {sn[i]: G.trs(n) for i, n in enumerate(s.J['nodes'])}
    W = {}
    def w(i):
      if i not in W: W[i] = (w(self.mpar[i]) @ G.trs(self.m.J['nodes'][i])) if i in self.mpar else G.trs(self.m.J['nodes'][i])
      return W[i]
    self.ref_world = {mn[i]: w(i) for i in range(len(mn))}
    self.ji = {r.N[j]: k for k, j in enumerate(r.joints)}            # joint name -> skin index
    self.ni = {n: i for i, n in enumerate(r.N)}                        # node name -> node index
    self.W0 = r.world(); self.rest = r.skin(self.W0)
    self.H = float(np.ptp(self.rest[:, 1]))
    self.jpos = {n: self.W0[self.ni[n]][:3, 3] for n in self.ji}
    # body facing: toes ahead of the ankles
    f = [self.jpos['ball_' + s] - self.jpos['foot_' + s] for s in 'lr' if 'ball_' + s in self.jpos and 'foot_' + s in self.jpos]
    F = np.mean(f, 0) if f else np.array([0, 0, 1.0]); F[1] = 0; self.F = unit(F); self.U = np.array([0, 1.0, 0])
    self.palm = {}   # palm-side skin per hand: on the hand bone, facing down in the T rest (palms down)
    for sd in 'lr':
      if 'hand_' + sd in self.ji:
        wh = (r.W * (r.Ji == self.ji['hand_' + sd])).sum(1); self.palm[sd] = np.where((wh >= 0.6) & (r.Nrm @ -self.U > 0.5))[0]

  def tip_depth(self, W, p, n):
    """Deepest fingertip centre (leaf joint of index..pinky) inside the palm skin, metres (< 0: outside)."""
    best = (-1.0, None)
    for sd, palm in self.palm.items():
      if not len(palm): continue
      for f in FING:
        nm = '%s_04_leaf_%s' % (f, sd)
        if nm not in self.ni: continue
        t = W[self.ni[nm]][:3, 3]; d = t - p[palm]; k = int(np.argmin((d ** 2).sum(1))); dep = -float(d[k] @ n[palm][k])
        if np.linalg.norm(d[k] + dep * n[palm][k]) < 0.012 and dep > best[0]: best = (dep, '%s_%s' % (f, sd))
    return best

  def near(self, p):
    """The bone (joint to its child) nearest a point, to say where a vertex is."""
    if not hasattr(self, '_segs'):
      self._segs = [(self.r.N[p_], self.jpos[self.r.N[p_]], self.jpos[self.r.N[c]]) for c, p_ in self.r.par.items()
                    if self.r.N[c] in self.ji and self.r.N[p_] in self.ji and 'leaf' not in self.r.N[c] and self.r.N[p_] != 'root']
    return min(self._segs, key=lambda s: float(seg_dist(np.asarray(p)[None], s[1], s[2])[0]))[0]

  def pelvis_scale(self):
    """armature extras tw.pelvis_scale (param/mh_rig.py): the game scales the clips' pelvis translation by it, so a
    child or a tall body is not lifted or sunk by adult root heights"""
    if not hasattr(self, '_psc'):
      self._psc = 1.0
      for n in self.r.nodes:
        tw = (n.get('extras') or {}).get('tw')
        if tw:
          try: self._psc = float(json.loads(tw).get('pelvis_scale', 1.0)) if isinstance(tw, str) else float(tw.get('pelvis_scale', 1.0))
          except Exception: pass
    return self._psc

  def pose(self, sample):
    """Clip sample -> node local overrides, the way three.js plays it: rotations set outright, plus the pelvis
    position; the root's tracks are dropped (src/cast.ts)."""
    L = {}
    for name, s in sample.items():
      if name == 'root' or name not in self.ni: continue
      i = self.ni[name]; n = self.r.nodes[i]; M = G.trs(n)
      if 'rotation' in s:
        S = np.linalg.norm(M[:3, :3], axis=0); M[:3, :3] = G.q2m(s['rotation']) * S
      if name == 'pelvis' and 'translation' in s: M[:3, 3] = np.asarray(s['translation']) * self.pelvis_scale()
      L[i] = M
    return L

  def frames(self, n):
    for nm in self.c.clips:
      t0, t1 = self.c.span(nm)
      for t in np.linspace(t0, t1, n): yield nm, float(t), self.r.world(self.pose(self.c.sample(nm, t)))

def res(ok, reason='', **kw): return dict(ok=bool(ok), reason=reason if not ok else '', **kw)

# ---------------------------------------------------------------- checks
def check_units(b):
  r = b.r; bad = []
  chain = set(r.joints) | {r.mesh_node}
  for i in list(chain):
    while i in r.par: i = r.par[i]; chain.add(i)
  for i in sorted(chain):
    n = r.nodes[i]; s = np.array(n.get('scale', [1, 1, 1]), float)
    if 'matrix' in n: s = np.linalg.norm(np.array(n['matrix'], float).reshape(4, 4)[:3, :3], axis=1)
    if np.abs(s - 1).max() > THRESH['scale_tol']: bad.append('%s scale %s' % (r.N[i], np.round(s, 4).tolist()))
  lo, hi = THRESH['height_m']; why = []
  if bad: why.append('node scale not 1 (' + '; '.join(bad[:3]) + (' ...' if len(bad) > 3 else '') + '): the rig is not in metres at scale 1')
  if not lo <= b.H <= hi: why.append('rest height %.3g m (expected %.1f-%.1f m): the rig is not in metres' % (b.H, lo, hi))
  g0 = float(b.rest[:, 1].min())
  if abs(g0) > THRESH['ground_rest_m']: why.append('feet %.3f m off the ground at rest' % g0)
  idle = next((n for n in b.c.clips if n.startswith('Idle_Loop')), next((n for n in b.c.clips if n.startswith('Idle')), None)); gi = None
  if idle:
    t0, t1 = b.c.span(idle); p = r.skin(r.world(b.pose(b.c.sample(idle, (t0 + t1) / 2)))); gi = float(p[:, 1].min())
    if abs(gi) > THRESH['ground_idle_m']: why.append('in %s the lowest skin point is %.2f m from the ground (clips put the pelvis in metres)' % (idle, gi))
  return res(not why, '; '.join(why), height_m=round(b.H, 4), ground_rest_m=round(g0, 4), ground_idle_m=None if gi is None else round(gi, 4), scaled_nodes=bad)

def check_bones(b):
  have = set(b.ji); miss = [n for n in b.ref_joints if n not in have]
  J = set(b.ref_joints); rp = {b.sN[c]: b.sN[p] for c, p in b.spar.items() if b.sN[p] in J}
  bp = {b.r.N[c]: b.r.N[p] for c, p in b.r.par.items() if b.r.N[p] in b.ji}
  wrongp = ['%s (parent %s, skeleton has %s)' % (n, bp.get(n), rp.get(n)) for n in b.ref_joints if n in have and bp.get(n) != rp.get(n)]
  extra = [n for n in b.ji if n not in set(b.ref_joints)]
  why = []
  for n in miss:
    tag = next(('%s needs it' % k for k, v in IK.items() for s in 'lr' if n in ['%s_%s' % (x, s) for x in v]), 'clips key it')
    why.append('missing joint %s (%s)' % (n, tag))
  why += ['wrong parent: ' + x for x in wrongp]
  if extra and why: why.append('joints the clips never drive: ' + ', '.join(extra[:5]))
  return res(not why, '; '.join(why), missing=miss, wrong_parent=wrongp, extra=extra)

def check_roll(b):
  out = {}; why = []; flagged = set(); kids = {}
  for n in b.ref_joints:
    if n not in b.ni: continue
    Rb = rot3(G.trs(b.r.nodes[b.ni[n]])); Rr = rot3(b.skel_local[n])
    tot = G.rot_angle(Rr.T @ Rb); dr = math.degrees(math.acos(np.clip(unit(Rb[:, 1]) @ unit(Rr[:, 1]), -1, 1)))
    out[n] = round(tot, 2)
    if tot > THRESH['roll_deg']:
      p = b.sN[b.spar[b.skel_index[n]]] if b.skel_index[n] in b.spar else None
      flagged.add(n)
      if p in flagged: kids[p] = kids.get(p, 0) + 1; continue
      kind = 'roll' if dr < THRESH['roll_deg'] / 2 else 'direction'
      why.append('%s rest %s is %.0f deg off the game skeleton (bone direction %.0f deg): the game sets local rotations '
                 'outright, so its skin turns %.0f deg against the bind' % (n, kind, tot, dr, tot))
  worst = max(out.items(), key=lambda x: x[1]) if out else (None, 0)
  # a turned joint usually drags its children's local rests with it: name the top joint once
  if kids: why.append('(their child joints are off too: ' + ', '.join('%d under %s' % (v, k) for k, v in kids.items()) + ')')
  return res(not why, '; '.join(why), worst_joint=worst[0], worst_deg=worst[1])

def check_weights(b):
  r = b.r; s = r.Wraw.sum(1); why = []
  off = np.abs(s - 1) > THRESH['wsum_tol']; zero = s <= 1e-6; off &= ~zero
  if off.any():
    v = int(np.argmax(np.abs(s - 1) * off))
    why.append('%d vertices have weights summing to %.2f-%.2f, not 1 (worst %.2f near %s); Blender and three.js renormalise, other engines and the glTF validator do not'
               % (off.sum(), s[off].min(), s[off].max(), s[v], b.near(b.rest[v])))
  if zero.any(): why.append('%d vertices carry no weight (three.js pins them to one joint), e.g. near %s' % (zero.sum(), b.near(b.rest[np.argmax(zero)])))
  if r.Wraw.shape[1] > 4 and (r.Wraw[:, 4:] > 1e-4).any(): why.append('%d vertices have more than 4 influences (the game reads 4)' % (r.Wraw[:, 4:] > 1e-4).any(1).sum())
  badj = ((r.Jraw >= len(r.joints)) & (r.Wraw > 0)).any(1)
  if badj.any(): why.append('%d vertices point at joints the skin does not have' % badj.sum())
  # cross-side leak, as param/mh_rig.py: skin beside the centre line following the other side's bones
  side = np.array([1 if n.endswith('_l') else (-1 if n.endswith('_r') else 0) for n in r.jn])
  x = b.rest[:, 0]; far = np.abs(x) > 0.05 * b.H; sd = np.sign(x)
  other = (r.W * (side[r.Ji] == -sd[:, None])).sum(1)
  leak = float(np.mean(other[far] > 0.2)) if far.any() else 0.0
  if leak > THRESH['leak_share']: why.append('cross-side leak %.1f%% of side skin follows the other side' % (100 * leak))
  return res(not why, '; '.join(why), sum_min=round(float(s.min()), 4), sum_max=round(float(s.max()), 4), cross_side_leak=round(leak, 4))

def seg_dist(p, a, c):
  d = c - a; L2 = float(d @ d)
  if L2 < 1e-12: return np.linalg.norm(p - a, axis=1)
  t = np.clip((p - a) @ d / L2, 0, 1); return np.linalg.norm(p - (a + t[:, None] * d), axis=1)

def check_far(b):
  r = b.r; P = b.rest; kids = {}
  for c, p in r.par.items():
    if r.N[c] in b.ji and r.N[p] in b.ji: kids.setdefault(r.N[p], []).append(r.N[c])
  best = np.zeros(len(P)); who = np.full(len(P), -1)
  for k, n in enumerate(r.jn):
    m = (r.Ji == k) & (r.W >= THRESH['far_w']); v = np.where(m.any(1))[0]
    if not len(v): continue
    a = b.jpos[n]; ds = [seg_dist(P[v], a, b.jpos[c]) for c in kids.get(n, [])] or [np.linalg.norm(P[v] - a, axis=1)]
    d = np.min(ds, 0); up = d > best[v]; best[v[up]] = d[up]; who[v[up]] = k
  lim = THRESH['far_h'] * b.H; bad = best > lim
  i = int(np.argmax(best))
  if bad.any():
    reason = ('%d vertices are weighted to a bone far from them: worst a vertex near %s follows %s from %.2f m away (limit %.2f m)'
              % (bad.sum(), b.near(P[i]), r.jn[who[i]], best[i], lim))
  else: reason = ''
  return res(not bad.any(), reason, worst_m=round(float(best[i]), 4), worst_bone=r.jn[who[i]] if who[i] >= 0 else None, limit_m=round(lim, 4))

def check_motion_hinge(b):
  r = b.r; E = r.E; L0 = np.linalg.norm(b.rest[E[:, 0]] - b.rest[E[:, 1]], axis=1); ok_ = L0 >= 0.001; E = E[ok_]; L0 = L0[ok_]
  dom = r.Ji[np.arange(len(r.Ji)), np.argmax(r.W, 1)]
  per = {}; blame = {}; hinge_bad = []; hinge_n = 0
  # hinge axes at rest, in the parent bone's frame: knees flex the shin backward, elbows flex the forearm forward
  H = []
  for s in 'lr':
    for a, m, e, bend in (('thigh', 'calf', 'foot', -b.F), ('upperarm', 'lowerarm', 'hand', b.F)):
      nm = [x + '_' + s for x in (a, m, e)]
      if all(n in b.ni for n in nm):
        t = unit(b.jpos[nm[1]] - b.jpos[nm[0]]); h = unit(np.cross(t, bend))
        H.append((nm, rot3(b.W0[b.ni[nm[0]]]).T @ h, rot3(b.W0[b.ni[nm[1]]]).T @ h))
  n_s, n_h = THRESH['samples'], THRESH['hinge_samples']
  for nm, t, W in b.frames(n_h):
    for (a, m, e), e1, e2 in H:
      pa, pm, pe = (W[b.ni[x]][:3, 3] for x in (a, m, e))
      u, v = unit(pm - pa), unit(pe - pm); ang = math.degrees(math.acos(np.clip(u @ v, -1, 1)))
      if ang < THRESH['hinge_min_deg']: continue
      # the bend axis seen from the upper bone AND from the lower bone: mocap often carries the upper-arm twist on the
      # forearm, which turns the axis in one frame by up to 120 deg (cast: Death01, Roll), never in both
      hinge_n += 1; hw = unit(np.cross(u, v)); d1 = rot3(W[b.ni[a]]).T @ hw @ e1; d2 = rot3(W[b.ni[m]]).T @ hw @ e2
      if max(d1, d2) < THRESH['hinge_dot']: hinge_bad.append((nm, round(t, 3), m, round(ang)))
  b.clip_tip = (-1.0, None, None, None)
  for nm in b.c.clips:
    t0, t1 = b.c.span(nm); worst = []
    for t in np.linspace(t0, t1, n_s):
      Wf = r.world(b.pose(b.c.sample(nm, t))); p, nrm = r.skin(Wf, normals=True)
      td = b.tip_depth(Wf, p, nrm)
      if td[0] > b.clip_tip[0]: b.clip_tip = (td[0], td[1], nm, round(float(t), 3))
      rr = np.linalg.norm(p[E[:, 0]] - p[E[:, 1]], axis=1) / L0
      worst.append((float(np.percentile(rr, 99.5)), float(np.percentile(rr, 0.5)), float(rr.max())))
      for k in dom[E[rr > 2.0][:, 0]]: blame[r.jn[k]] = blame.get(r.jn[k], 0) + 1
    per[nm] = {'stretch_p995': round(max(w[0] for w in worst), 3), 'squash_p005': round(min(w[1] for w in worst), 3), 'stretch_max': round(max(w[2] for w in worst), 2)}
  st = max(per.items(), key=lambda x: x[1]['stretch_p995']); sq = min(per.items(), key=lambda x: x[1]['squash_p005'])
  why = []
  if st[1]['stretch_p995'] > THRESH['stretch']: why.append('skin stretches %.2fx in %s (limit %.1f), most around %s' % (st[1]['stretch_p995'], st[0], THRESH['stretch'], ', '.join(list(dict(sorted(blame.items(), key=lambda x: -x[1])))[:3])))
  if sq[1]['squash_p005'] < THRESH['squash']: why.append('skin collapses to %.2fx in %s (limit %.1f)' % (sq[1]['squash_p005'], sq[0], THRESH['squash']))
  motion = res(not why, '; '.join(why), clips=len(per), worst_stretch=[st[0], st[1]['stretch_p995']], worst_squash=[sq[0], sq[1]['squash_p005']],
               stretch_by_bone=dict(sorted(blame.items(), key=lambda x: -x[1])[:6]), per_clip=per)
  if hinge_bad:
    j = sorted({x[2] for x in hinge_bad}); f = hinge_bad[0]
    hr = '%s bend the wrong way in %d bent frames (first: %s at %.2f s, %s bent %d deg backward)' % (', '.join(j), len(hinge_bad), f[0], f[1], f[2], f[3])
  else: hr = ''
  hinge = res(not hinge_bad, hr, bent_frames=hinge_n, wrong=len(hinge_bad), clips=sorted({x[0] for x in hinge_bad}))
  return motion, hinge

def fist_local(b):
  """Fist pose from motion/hands.py, made on the clips' skeleton, as local joint matrices for this body."""
  rw = lambda n: rot3(b.ref_world[n]); hp = lambda n: b.ref_world[n][:3, 3]
  kid = {}
  for c, p in b.mpar.items(): kid.setdefault(b.mN[p], []).append(b.mN[c])
  dirn = lambda n: unit(hp(kid[n][0]) - hp(n)) if kid.get(n) else rw(n)[:, 1]
  L = {}
  def put(bn, R):
    if bn not in b.ni or bn not in b.ref_local: return
    Rl = rot3(b.ref_local[bn]) @ (rw(bn).T @ R @ rw(bn)); M = G.trs(b.r.nodes[b.ni[bn]])
    M[:3, :3] = Rl * np.linalg.norm(M[:3, :3], axis=0); L[b.ni[bn]] = M
  for sd, sx in (('l', 1), ('r', -1)):
    if 'hand_' + sd not in b.ref_world: continue
    ax = B2G @ np.array([0, sx, 0.0]); zg = B2G @ np.array([0, 0, 1.0]); mid = dirn('middle_01_' + sd)
    for f in FING:
      for j, ang in zip(('01', '02', '03'), FIST[f]):
        bn = '%s_%s_%s' % (f, j, sd)
        if bn not in b.ref_world: continue
        R = G.axis_angle(ax, ang)
        if j == '01' and f != 'middle':
          d = dirn(bn); yaw = math.degrees(math.atan2(np.cross(d, mid) @ zg, d @ mid)) * FIST['spread']
          R = G.axis_angle(zg, yaw) @ R
        put(bn, R)
    th = hp('thumb_01_' + sd); tax = unit(np.cross(dirn('thumb_01_' + sd), unit(hp('middle_02_' + sd) - th)))
    for j, ang in zip(('01', '02', '03'), FIST['thumb']): put('thumb_%s_%s' % (j, sd), G.axis_angle(tax, ang))
  return L

def check_fist(b):
  W = b.r.world(fist_local(b)); p, n = b.r.skin(W, normals=True); dep, f = b.tip_depth(W, p, n)
  ct = getattr(b, 'clip_tip', (-1.0, None, None, None)); lim = THRESH['fist_mm'] / 1000; why = []
  if dep > lim: why.append('in the fist pose the %s fingertip sits %.0f mm inside the palm' % (f, dep * 1000))
  if ct[0] > lim: why.append('in %s at %.2f s the %s fingertip sits %.0f mm inside the palm' % (ct[2], ct[3], ct[1], ct[0] * 1000))
  return res(not why, '; '.join(why), fist_tip_mm=round(dep * 1000, 1), fist_finger=f, clips_tip_mm=round(ct[0] * 1000, 1), clips_where=list(ct[1:]))

def body_volume(p, F):
  a, b_, c = p[F[:, 0]], p[F[:, 1]], p[F[:, 2]]; return float(np.einsum('ij,ij->i', a, np.cross(b_, c)).sum() / 6)

def open_rim(p, F):
  """Rim edges (used by one face) after welding by position, so UV seams do not count; and the edge count."""
  q = np.round(p / 1e-5).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); f = inv.reshape(-1)[F]
  f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
  e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
  u, c = np.unique(e, axis=0, return_counts=True); return int((c == 1).sum()), len(u)

def check_shoulder(b):
  """Each arm forward, up (90 deg) and down (75 deg) from the T rest at the shoulder alone: the body's volume must
  hold. Rigid parts keep theirs, so the change is the shoulder's (collapse = loss, ballooning = gain). Whole-body
  signed volume needs no region or apex (a region cone around a misplaced joint gives nonsense ratios)."""
  r = b.r; out = {}; why = []; V0 = body_volume(b.rest, r.F); lim = THRESH['shoulder_vol']
  rim, ne = open_rim(b.rest, r.F)
  if rim > max(8, 0.002 * ne):
    # a worn figure has the skin under its clothes cut away, so whole-body volume means nothing: skip, say why
    return res(True, '', skipped='body is open (%d rim edges, skin cut under the clothes): signed volume needs a closed body; '
               'run the shoulder gate on the closed body before scan_wear' % rim, rim_edges=rim)
  for sd in 'lr':
    ua = 'upperarm_' + sd
    if ua not in b.ji or 'lowerarm_' + sd not in b.ji: continue
    h = b.jpos[ua]; a = unit(b.jpos['lowerarm_' + sd] - h); i = b.ni[ua]; Gw = rot3(b.W0[i])
    for pose, toward, deg in (('forward', b.F, 90), ('up', b.U, 90), ('down', -b.U, 75)):
      M = G.trs(r.nodes[i]); M[:3, :3] = rot3(M) @ (Gw.T @ G.axis_angle(np.cross(a, toward), deg) @ Gw) * np.linalg.norm(M[:3, :3], axis=0)
      dv = (body_volume(r.skin(r.world({i: M})), r.F) - V0) / abs(V0); out['%s_%s' % (sd, pose)] = round(100 * dv, 2)
      if abs(dv) > lim:
        why.append('%s shoulder %s %.1f L (%.1f%% of the body) with the arm %s %d deg (limit %.1f%%)' % ('left' if sd == 'l' else 'right',
                   'loses' if dv < 0 else 'gains', abs(dv * V0) * 1000, 100 * abs(dv), pose, deg, 100 * lim))
  return res(not why, '; '.join(why), volume_change_pct=out, body_litres=round(abs(V0) * 1000, 1))

ORDER = ['units', 'bones', 'roll', 'weights', 'far', 'motion', 'hinge', 'fist', 'shoulder']
def run(path, motion=None, skeleton=None):
  motion = motion or os.path.join(HERE, '..', 'motion', 'game_motion_fit.glb')
  skeleton = skeleton or os.path.join(HERE, '..', '..', 'people', 'assets', 'skeleton.glb')
  b = Body(path, motion, skeleton); R = {}
  R['units'] = check_units(b); R['bones'] = check_bones(b); R['roll'] = check_roll(b); R['weights'] = check_weights(b)
  R['far'] = check_far(b); R['motion'], R['hinge'] = check_motion_hinge(b); R['fist'] = check_fist(b); R['shoulder'] = check_shoulder(b)
  gates = {k: R[k]['ok'] for k in ORDER}
  return {'file': os.path.basename(path), 'body_mesh': b.r.nodes[b.r.mesh_node].get('name', ''), 'verdict': 'PASS' if all(gates.values()) else 'FIX', 'gates': gates,
          'reasons': {k: R[k]['reason'] for k in ORDER if not R[k]['ok']}, 'checks': R, 'thresholds': THRESH}

if __name__ == '__main__':
  a = sys.argv[1:]; motion = out = None; quiet = '--quiet' in a; a = [x for x in a if x != '--quiet']
  if '--motion' in a: i = a.index('--motion'); motion = a[i + 1]; del a[i:i + 2]
  skel = None
  if '--skeleton' in a: i = a.index('--skeleton'); skel = a[i + 1]; del a[i:i + 2]
  if '--json' in a: i = a.index('--json'); out = a[i + 1]; del a[i:i + 2]
  try:
    rep = run(a[0], motion, skel)
  except NotImplementedError as e:
    print('RIG_CHECK', a[0], 'SKIP', '(%s)' % e); sys.exit(2)
  if out: json.dump(rep, open(out, 'w'), indent=1, default=float)
  sk = {k: v['skipped'] for k, v in rep['checks'].items() if isinstance(v, dict) and v.get('skipped')}
  print('RIG_CHECK', rep['file'], rep['verdict'], json.dumps(rep['gates']) + (' skipped=' + ','.join(sk) if sk else ''))
  for k, v in sk.items():
    if not quiet: print('  %s skipped: %s' % (k, v))
  if not quiet:
    for k, v in rep['reasons'].items(): print('  %s: %s' % (k, v))
  sys.exit(0 if rep['verdict'] == 'PASS' else 1)
