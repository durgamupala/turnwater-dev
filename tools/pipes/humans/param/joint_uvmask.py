# Knuckle / elbow / knee mask in MakeHuman UV space (13 Dec): the skin over joints is darker and more creased than
# around it (strongest on deep skin); B paint and D fill had it even. One soft mask for every B/D body (shared MH UVs),
# applied by param/joint_dark.py. MPFB2 (CC0) joints. MH rest (dm): arms hang, palms in -> finger backs face +-X,
# elbow points back (-Z), knee forward (+Z).
#   python3 joint_uvmask.py MPFB_SRC OUT.png [--size 2048]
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
def ctr(g): return V[rng(g)].mean(0)
body = np.zeros(len(V), bool); body[rng('body')] = True
FB = [f for f in F if all(body[a] for a, _ in f) and min(b for _, b in f) >= 0]
FC = np.array([V[[a for a, _ in f]].mean(0) for f in FB])
FN = np.array([np.cross(V[f[1][0]] - V[f[0][0]], V[f[2][0]] - V[f[0][0]]) for f in FB]); FN /= np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12)
spots = []   # (centre, dorsal dir, sigma dm, strength)
for s in 'lr':
  out = np.array([np.sign(ctr('joint-%s-hand' % s)[0]), 0, 0])
  for k in range(2, 6):
    for j, sg, st in ((1, 0.09, 1.0), (2, 0.06, 0.8), (3, 0.045, 0.5)):   # MCP, PIP, DIP knuckles
      spots.append((ctr('joint-%s-finger-%d-%d' % (s, k, j)), out, sg, st))
  spots.append((ctr('joint-%s-finger-1-2' % s), None, 0.06, 0.6))
  spots.append((ctr('joint-%s-elbow' % s), np.array([0, 0, -1.0]), 0.3, 1.0))
  spots.append((ctr('joint-%s-knee' % s), np.array([0, 0, 1.0]), 0.4, 0.8))
w = np.zeros(len(FB))
for c, d, sg, st in spots:
  r2 = ((FC - c) ** 2).sum(1); g = np.exp(-r2 / (2 * (2.2 * sg) ** 2))   # surface sits ~a radius off the joint centre
  if d is not None: g *= np.clip((FN @ d - 0.2) / 0.5, 0, 1)
  w = np.maximum(w, st * g)
im = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(im)
for f, x in zip(FB, w):
  if x > 0.03: dr.polygon([(VT[b, 0] * S, (1 - VT[b, 1]) * S) for _, b in f], fill=int(255 * min(1, x)))
im = im.filter(ImageFilter.GaussianBlur(S / 500)); im.save(A[1])
print('JOINT_UVMASK', A[1], 'faces', int((w > 0.03).sum()))
