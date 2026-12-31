"""people who carry and push: carry.py MOVES.bin [OUT.png]  adds or replaces CarryRun, Carry, Push, HaulL, HaulR, after 'Ladder' and 'Over'.
The legs and back are a recording's (RunA, RunC and the crowd's March); only the arms are put on what he carries. A box: 46 wide, 30 high, 34 deep, its middle at BOX. A bar to push: across, at BAR. A pole beside him at POLE."""
import sys, json, struct, numpy as np
F, OUT = sys.argv[1], (sys.argv + [None])[2]; sys.argv = ['fit', '/home/user/turnwater-dev/game/public/next/army.bin']; sys.path[:0] = ['..', '../..']
import rig, view; from rig import *
BOX, SIZE, BAR, POLE = np.array([0, 1.06, .40]), (.46, .30, .34), np.array([0, 1.02, .60]), np.array([.30, .80, .06])
def load(f): b = open(f, 'rb').read(); k = struct.unpack('<I', b[:4])[0]; H = json.loads(b[4:4 + k]); return b, k, H, np.frombuffer(b, '<f2', H['rows'] * 300, 4 + k + H.get('pose', 0)).reshape(-1, 25, 3, 4).astype(float)
b, k, H, M = load(F); A = load('/home/user/turnwater-dev/game/public/next/army.bin') if 0 else None
for q in ORDER:
    if q in J: P0[q] = J[q]; continue
    if q == 'pelvis': continue
    D = M[:, B[q]] - M[:, B[UP[q]]]; P0[q] = np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]
P0['pelvis'] = np.array([0, (J['thigh_l'][1]) + .05, J['thigh_l'][2]])
def poses(n):
    c = H['clips'][n]; o = []
    for m in M[c['at']:c['at'] + c['n']]: p = Pose({q: svd(m[B[q], :, :3]) for q in ORDER}, m[B['pelvis'], :, :3] @ P0['pelvis'] + m[B['pelvis'], :, 3]); p.fk(); p.rifle = m[B['rifle']].copy(); o.append(p)
    return o, c
def flat(s, to, fingers, palm, p, pole):
    """an open hand laid on something: where the middle of its palm is, where its fingers point, which way the palm looks"""
    f = nrm(np.array(fingers, float)); n = np.array(palm, float); n = nrm(n - (n @ f) * f); sg = 1 if s == '_l' else -1; M1 = np.stack([X * sg, -Y, np.cross(X * sg, -Y)], 1); M2 = np.stack([f, n, np.cross(f, n)], 1); R = M2 @ M1.T; mid = P0['hand' + s] + np.array([sg * .085, -.03, .0]); arm(p, s, R, np.array(to, float) - R @ mid, pole)
def upright(P, lean, k=.7):
    for p in P:
        for q in ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'): p.R[q] = mix(p.R[q], rot(X, lean), k)
        for s in '_l', '_r': p.R['clavicle' + s] = p.R['spine_03'].copy()
        p.fk(); face(p, (0, -.05, 1), 0, .8)
OPEN = {}
def make(name, base, how, lean, open_=(0., 0.), slow=1.):
    P, c = poses(base); P = [p.copy() for p in P]; upright(P, lean); n = len(P) - 1; y0 = np.mean([p.p[1] for p in P])
    for i, p in enumerate(P): how(p, (p.p[1] - y0) * .7, p.p[0] * .6)
    P[-1] = P[0].copy(); P[-1].fk(); r = []
    for p in P: w = row(p); w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3], w[0, 1, 3] = open_[1], open_[0]; r.append(w)
    print(name, 'short by', round(max(getattr(p, 'reach', 0) for p in P), 3)); return name, np.array(r), dict(c, dur=c['dur'] * slow)
def box(p, dy, dx):
    c = BOX + [dx, dy, 0]
    for s, sg in ('_l', 1), ('_r', -1): flat(s, c + [sg * (SIZE[0] / 2 - .06), -SIZE[1] / 2 - .012, .0], (-sg * .35, .06, 1), (0, 1, 0), p, (sg * .6, -1, -.5))
def push(p, dy, dx):
    for s, sg in ('_l', 1), ('_r', -1): L = np.c_[np.eye(3), BAR + [sg * .24, 0, 0]]; arm(p, s, *fist(s, [0, .25, 1], [-sg, 0, 0], (0, 0, 0), L), (sg * .8, -.8, -.2))
def haul(side):
    def f(p, dy, dx):
        s, sg = ('_l', 1) if side > 0 else ('_r', -1); L = np.c_[np.eye(3), POLE * [sg, 1, 1] + [0, dy * .5, 0]]; arm(p, s, *fist(s, [0, -1, .05], [0, 0, 1], (0, 0, 0), L), (sg * .6, -.2, -1))
        o = '_r' if sg > 0 else '_l'; g = -sg; ph = p.at('foot' + s)[2] - p.at('foot' + o)[2]; h = p.at('upperarm' + o); w = h + [g * .10, -.40 + .08 * abs(ph), .10 + .42 * ph]; e = nrm(np.array([g * .05, .15 + .5 * ph, 1.])); L = np.c_[np.eye(3), w]; arm(p, o, *fist(o, e, [0, 1, 0], (0, 0, 0), L), (g * .5, -.4, -1))
    return f
N = [make('CarryRun', 'RunA', box, .10, (.8, .8)), make('Carry', 'RunC', box, -.02, (.8, .8), 1.25), make('Push', 'RunC', push, .38, (0, 0), 1.7), make('HaulL', 'RunB', haul(1), .22), make('HaulR', 'RunD', haul(-1), .22)]
if OUT:
    S = 380; Image = view.Image; im = Image.new('RGB', (S * 6, S * len(N)))
    for l, (n, W, c) in enumerate(N):
        for i in range(6): im.paste(view.draw(W[(i // 2) * (len(W) - 1) // 3], (1.57, .5)[i % 2], S, .05, (0, .95, .1), 2.2), (i * S, l * S))
    im.save(OUT)
C = H['clips']; keep = [M]; first = min([C[n]['at'] for n, _, _ in N if n in C], default=len(M)); assert all(v['at'] < first or q in [n for n, _, _ in N] for q, v in C.items()); M = M[:first]
for n, W, c in N: C.pop(n, None); C[n] = dict(at=len(M), n=len(W), dur=round(c['dur'], 4), loop=True, stride=c['stride']); M = np.concatenate([M, W])
H['rows'] = len(M); j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); assert not H.get('pose'); open(F, 'wb').write(struct.pack('<I', len(j)) + j + M.astype('<f2').tobytes())
