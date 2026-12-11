# Parametric body (approach B): MakeHuman base mesh + macro targets (all CC0, via MPFB2's data folder), pure numpy.
#   python3 mh_body.py MPFB_DATA OUT.obj --gender 0..1 --age-years N --muscle 0..1 --weight 0..1 --height-m H
#          [--african f --asian f --caucasian f] [--proportions 0..1] [--keep eyes]
# Writes a body-only OBJ in metres (Y up, as MakeHuman), with MakeHuman UVs, + OUT.json (settings, helper joints).
# Base layer only: no clothes, hair or props (clothing pipeline adds those on the same skeleton).
import sys, os, gzip, json, argparse
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument('data'); ap.add_argument('out')
ap.add_argument('--gender', type=float, default=0.5); ap.add_argument('--age-years', type=float, default=25)
ap.add_argument('--muscle', type=float, default=0.5); ap.add_argument('--weight', type=float, default=0.5)
ap.add_argument('--height-m', type=float, default=0); ap.add_argument('--height', type=float, default=0.5)
ap.add_argument('--proportions', type=float, default=0.5)
ap.add_argument('--african', type=float, default=1/3); ap.add_argument('--asian', type=float, default=1/3); ap.add_argument('--caucasian', type=float, default=1/3)
ap.add_argument('--keep', default='eyes')
ap.add_argument('--apose', action='store_true', help='keep MakeHuman A-pose (default: T-pose with its own game_engine weights)')
a = ap.parse_args()
D = a.data; T = D + '/targets/macrodetails/'

def load_obj(p):
  V, VT, F, grp = [], [], [], None
  for l in open(p):
    if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
    elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
    elif l.startswith('g '): grp = l.split()[1]
    elif l.startswith('f '):
      F.append((grp, [tuple(int(y) - 1 for y in x.split('/')[:2]) for x in l.split()[1:]]))
  return np.array(V), np.array(VT), F
V, VT, F = load_obj(D + '/3dobjs/base.obj')

def target(name):
  p = T + name + '.target.gz'
  if not os.path.exists(p): return None
  d = np.zeros_like(V)
  for l in gzip.open(p, 'rt'):
    s = l.split()
    if len(s) == 4 and not l.startswith('#'): d[int(s[0])] = [float(x) for x in s[1:]]
  return d

def two(x, lo, mid, hi):   # MakeHuman macro weights: below .5 lo<->mid, above mid<->hi
  return {lo: max(0, 1 - 2 * x), mid: 1 - abs(2 * x - 1), hi: max(0, 2 * x - 1)}
y = a.age_years   # MakeHuman age slider: 0 = 1 yr, .1875 = 11 yr, .5 = 25 yr, 1 = 90 yr
age = (y - 1) / 10 * 0.1875 if y < 11 else (0.1875 + (y - 11) / 14 * 0.3125 if y < 25 else 0.5 + (y - 25) / 65 * 0.5)
age = float(np.clip(age, 0, 1))
if age < 0.1875: AW = {'baby': 1 - age / 0.1875, 'child': age / 0.1875}
elif age < 0.5: f = (age - 0.1875) / 0.3125; AW = {'child': 1 - f, 'young': f}
else: f = (age - 0.5) * 2; AW = {'young': 1 - f, 'old': f}
GW = {'female': 1 - a.gender, 'male': a.gender}
MW = two(a.muscle, 'minmuscle', 'averagemuscle', 'maxmuscle'); WW = two(a.weight, 'minweight', 'averageweight', 'maxweight')
es = a.african + a.asian + a.caucasian; EW = {'african': a.african / es, 'asian': a.asian / es, 'caucasian': a.caucasian / es}
cache = {}
def T_(n):
  if n not in cache: cache[n] = target(n)
  return cache[n]
def build(height_slider):
  X = V.copy(); used = []
  HW = {'minheight': max(0, 1 - 2 * height_slider), 'maxheight': max(0, 2 * height_slider - 1)}
  PW = {'uncommonproportions': max(0, 1 - 2 * a.proportions), 'idealproportions': max(0, 2 * a.proportions - 1)}
  for g, gw in GW.items():
    for ag, aw in AW.items():
      if gw * aw < 1e-4: continue
      for e, ew in EW.items():
        t = T_('%s-%s-%s' % (e, g, ag))
        if t is not None and ew > 1e-4: X += gw * aw * ew * t
      for m, mw in MW.items():
        for w, ww in WW.items():
          k = gw * aw * mw * ww
          if k < 1e-4: continue
          t = T_('universal-%s-%s-%s-%s' % (g, ag, m, w))
          if t is not None: X += k * t; used.append(('universal', g, ag, m, w, round(k, 3)))
          for h, hw in HW.items():
            t = T_('height/%s-%s-%s-%s-%s' % (g, ag, m, w, h))
            if t is not None and hw > 1e-4: X += k * hw * t
          for pp, pw in PW.items():
            t = T_('proportions/%s-%s-%s-%s-%s' % (g, ag, m, w, pp))
            if t is not None and pw > 1e-4: X += k * pw * t
  return X
keep = {'body'} | ({'helper-l-eye', 'helper-r-eye'} if 'eyes' in a.keep else set())
fb = [f for g, f in F if g in keep]
vi = sorted({i for f in fb for i, _ in f}); remap = {o: n for n, o in enumerate(vi)}
def body_h(X):
  P = X[vi]; return (P[:, 1].max() - P[:, 1].min()) / 10   # MakeHuman units = decimetres
hs = a.height
X = build(hs)
if a.height_m > 0:   # search the height slider so the body stands at the asked height (then exact scale)
  lo, hi = 0.0, 1.0
  for _ in range(18):
    hs = (lo + hi) / 2; X = build(hs)
    if body_h(X) < a.height_m: lo = hs
    else: hi = hs
  X = build(hs); X *= a.height_m / body_h(X)
# ---- T-pose with MakeHuman's own artist weights (game_engine rig, same joint names as the game skeleton). The MH
# A-pose hangs the forearms FORWARD (hand joint ~1.6 dm in front of the shoulder); rig.py only measures/bends the arm
# in the side plane, so its A->T bake left the hand mesh ~0.2 m in front of the wrist bone and heat weights then put
# the whole hand on thumb_03. Posing to T here (shortest arc per arm bone, linear blend skinning) removes both.
R_ = json.load(open(D + '/rigs/standard/rig.game_engine.json')); WJ = json.load(open(D + '/rigs/standard/weights.game_engine.json'))['weights']
BN = sorted(WJ); Wm = np.zeros((len(V), len(BN)), np.float32)
for j, bn in enumerate(BN):
  for i, w in WJ[bn]: Wm[i, j] = w
GV = {}
for g, f in F:
  if g and g.startswith('joint-'): GV.setdefault(g, set()).update(i for i, _ in f)
def J(X, cube): return X[sorted(GV[cube])].mean(0)
def rmat(u, v):   # shortest-arc rotation taking direction u to v
  u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); c = float(u @ v); ax = np.cross(u, v); s_ = np.linalg.norm(ax)
  if s_ < 1e-8: return np.eye(3)
  ax /= s_; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
  return np.eye(3) + s_ * K + (1 - c) * K @ K
tpose = {}
if not a.apose:
  G = {bn: (np.eye(3), np.zeros(3)) for bn in BN}   # world-space affine per bone: p -> R p + t
  for sd, sx in (('l', 1), ('r', -1)):
    R, t = np.eye(3), np.zeros(3); tgt = np.array([sx, 0.0, 0.0])
    for bn in ('upperarm', 'lowerarm', 'hand'):
      b = R_[bn + '_' + sd]; h = R @ J(X, b['head']['cube_name']) + t; tl = R @ J(X, b['tail']['cube_name']) + t
      Q = rmat(tl - h, tgt); R, t = Q @ R, Q @ (t - h) + h
      kids = [bn + '_' + sd] if bn != 'hand' else [k for k in BN if k.endswith('_' + sd) and (k.startswith(('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')))]
      for k in kids: G[k] = (R.copy(), t.copy())
    tpose[sd] = [round(float(x), 3) for x in (J(X, R_['hand_' + sd]['head']['cube_name']))]
  ws = Wm.sum(1, keepdims=True); Wn = np.where(ws > 0, Wm / np.maximum(ws, 1e-9), 0); rest = 1 - Wn.sum(1)
  Y = X * rest[:, None]
  for j, bn in enumerate(BN):
    if not Wn[:, j].any(): continue
    Rb, tb = G[bn]; Y += Wn[:, j:j + 1] * (X @ Rb.T + tb)
  X = Y
def JT(bn):
  t = R_[bn]['tail']
  return J(X, t['cube_name']) if 'cube_name' in t else X[t['vertex_indices']].mean(0)
JN = {bn: [round(float(c), 4) for c in (J(X, R_[bn]['head']['cube_name']) / 10.0)] for bn in BN if 'cube_name' in R_[bn]['head']}
JNT = {bn: [round(float(c), 4) for c in (JT(bn) / 10.0)] for bn in BN}
P = X[vi] / 10.0; y0 = P[:, 1].min(); P[:, 1] -= y0
for k in JN: JN[k][1] = round(JN[k][1] - y0, 4)
for k in JNT: JNT[k][1] = round(JNT[k][1] - y0, 4)
np.savez_compressed(os.path.splitext(a.out)[0] + '_mhw.npz', bones=np.array(BN), w=Wm[vi].astype(np.float16), pos=P.astype(np.float32))
with open(a.out, 'w') as o:
  o.write('# MakeHuman CC0 base mesh + macro targets (tools/pipes/humans/param/mh_body.py)\n')
  for p in P: o.write('v %.5f %.5f %.5f\n' % tuple(p))
  for t in VT: o.write('vt %.6f %.6f\n' % tuple(t))
  cur = None
  for g, f in F:
    if g not in keep: continue
    if g != cur: o.write('g %s\nusemtl %s\n' % (g, 'eye' if 'eye' in g else 'skin')); cur = g
    o.write('f ' + ' '.join('%d/%d' % (remap[i] + 1, t + 1) for i, t in f) + '\n')
json.dump({'args': vars(a), 'age_slider': age, 'height_slider': hs, 'height_m': float(P[:, 1].max()), 'verts': len(P), 'faces': len(fb), 'pose': 'A' if a.apose else 'T', 'mh_joints_objspace_m': JN, 'mh_tails_objspace_m': JNT},
          open(os.path.splitext(a.out)[0] + '.json', 'w'), indent=1)
print('MH_BODY', a.out, 'h=%.3f' % P[:, 1].max(), 'age_slider=%.3f' % age, 'height_slider=%.3f' % hs, len(P), 'verts', len(fb), 'faces')
