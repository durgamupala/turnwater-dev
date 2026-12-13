# Palm + sole mask in MakeHuman UV space (13 Dec): palms and soles carry far less melanin than the backs of hands and
# feet (most visible on dark skin), but B paint and D fill gave them the same tone (palm/back 1.0). One mask for every
# B and D body (shared MH UVs); param/palms.py recolours through it. MPFB2 (CC0) base mesh + joints.
#   python3 palm_uvmask.py MPFB_SRC OUT.png [--size 2048]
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
FB = [f for f in F if all(body[a] for a, _ in f) and min(b for _, b in f) >= 0]
FC = np.array([V[[a for a, _ in f]].mean(0) for f in FB])
FN = np.array([np.cross(V[f[1][0]] - V[f[0][0]], V[f[2][0]] - V[f[0][0]]) for f in FB]); FN /= np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-12)
wr = V[rng('joint-l-hand')].mean(0); an = V[rng('joint-l-ankle')].mean(0)   # dm; arms hang, palms toward the thighs
hand = (np.abs(FC[:, 0]) > abs(wr[0]) - 0.1) & (FC[:, 1] < wr[1] + 0.1) & (FC[:, 1] > wr[1] - 2.2)
inward = -(FN[:, 0] * np.sign(FC[:, 0]))
w = np.zeros(len(FB))
w[hand] = np.clip((inward[hand] - 0.15) / 0.45, 0, 1)                      # palm + palmar fingers, soft over the side
foot = FC[:, 1] < an[1] + 0.3
w[foot] = np.maximum(w[foot], np.clip((-FN[foot, 1] - 0.35) / 0.4, 0, 1))   # sole, soft up the edge
im = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(im)
for f, x in zip(FB, w):
  if x > 0.02: dr.polygon([(VT[b, 0] * S, (1 - VT[b, 1]) * S) for _, b in f], fill=int(255 * x))
im = im.filter(ImageFilter.GaussianBlur(S / 400)); im.save(A[1])
print('PALM_UVMASK', A[1], 'faces', int((w > 0.02).sum()))
