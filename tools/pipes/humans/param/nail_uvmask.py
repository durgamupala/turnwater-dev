# Finger- and toenail mask in MakeHuman UV space (13 Dec). Every B and D body shares the MH UVs (D is baked onto them),
# so one mask serves all: nails.py paints nail plates + free edge + a lower roughness through it. Bare fingertips and
# toes read as plain skin mittens at close range (era I people go barefoot).
# Tip joints from MPFB2 (CC0) basemesh_vertex_groups.json; plates = the dorsal skin within reach of each tip.
#   python3 nail_uvmask.py MPFB_SRC OUT.png [--size 2048]
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
A = sys.argv[1:]; S = int(A[A.index('--size') + 1]) if '--size' in A else 2048
D = os.path.join(A[0], 'mpfb', 'data'); G = json.load(open(os.path.join(D, 'mesh_metadata', 'basemesh_vertex_groups.json')))
V, VT, F = [], [], []
for l in open(os.path.join(D, '3dobjs', 'base.obj')):
  if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
  elif l.startswith('vt '): VT.append([float(x) for x in l.split()[1:3]])
  elif l.startswith('f '): F.append([[int(y) - 1 if y else -1 for y in (x.split('/') + [''])[:2]] for x in l.split()[1:]])
V = np.array(V); VT = np.array(VT)
def rng(g): return [i for a, b in G[g] for i in range(a, b + 1)]
body = np.zeros(len(V), bool); body[rng('body')] = True
# vertex normals of the body
N = np.zeros_like(V)
for f in F:
  ids = [a for a, _ in f]
  if not all(body[ids]): continue
  n = np.cross(V[ids[1]] - V[ids[0]], V[ids[2]] - V[ids[0]]); N[ids] += n
N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def ctr(g): return V[rng(g)].mean(0)
tips = []
for s in 'lr':
  for k in range(1, 6):
    tips.append(('finger', ctr('joint-%s-finger-%d-4' % (s, k)), ctr('joint-%s-finger-%d-3' % (s, k)), k))
    last = 3 if k == 1 else 4
    tips.append(('toe', ctr('joint-%s-toe-%d-%d' % (s, k, last)), ctr('joint-%s-toe-%d-%d' % (s, k, last - 1)), k))
FB = [f for f in F if all(body[a] for a, _ in f) and min(b for _, b in f) >= 0]
FC = np.array([V[[a for a, _ in f]].mean(0) for f in FB])
FN = np.array([np.cross(V[f[1][0]] - V[f[0][0]], V[f[2][0]] - V[f[0][0]]) for f in FB]); FN /= np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12)
fsel = np.zeros(len(FB), bool)
for kind, tip, prev, k in tips:
  ax = tip - prev; L = np.linalg.norm(ax); ax /= L
  d = FC - tip; along = d @ ax; rad = np.linalg.norm(d - np.outer(along, ax), axis=1)
  # the plate: last ~60% of the end segment up to the tip, on the side the back of the digit faces
  near = (along > -0.7 * L) & (along < 0.35 * L) & (rad < 0.15)   # MH base units = dm
  if not near.any(): continue
  # MH rest: arms hang, palms toward the thighs -> back of the fingers faces outward (+-X); feet flat -> toenails +Y;
  # the thumb is turned: its dorsal side = mean normal of the outward/forward half of its tip
  up = np.array([np.sign(tip[0]), 0, 0]) if kind == 'finger' else np.array([0, 1.0, 0])
  if kind == 'finger' and k == 1:
    nn = FN[near]; up = nn[nn @ np.array([np.sign(tip[0]), 0, 0.7]) > 0].mean(0); up /= np.linalg.norm(up)
  fsel |= near & (FN @ up > 0.55)
im = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(im); n = int(fsel.sum())
for f in np.array(FB, dtype=object)[fsel]:
  dr.polygon([(VT[b, 0] * S, (1 - VT[b, 1]) * S) for _, b in f], fill=255)
im = im.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(S / 1024)); im.save(A[1])
print('NAIL_UVMASK', A[1], 'faces', n)
