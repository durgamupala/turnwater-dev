"""Close a body's own right hand round the hand axe: solves the axe's place under hand_r and the finger pose together, on the real skin and stone.
python3 fitgrip.py BODY_PLAIN.glb AXE_PLAIN.glb SKIN_MATERIAL OUT.json   (rest pose = T, right fingers along -X, palm down, thumb side +Z)"""
import sys, json
import numpy as np
from scipy.optimize import least_squares
from scipy.ndimage import binary_dilation, label, map_coordinates
from scipy.spatial import cKDTree
from rig import *
from hand import AXE_SCALE, FING
SEG = [f'{f}_0{k}_r' for f in FING for k in '123'] + [f'thumb_0{k}_r' for k in '123']
rv = lambda v: Rot.from_rotvec(v).as_matrix()


class Axe:
    """signed distance to the axe, centred and at game size, on a 2.5 mm grid (negative inside)"""
    def __init__(s, path):
        j, b = read_glb(path); n = [n for n in j['nodes'] if n.get('name', '').endswith('LOD0')][0]; pr = j['meshes'][n['mesh']]['primitives'][0]
        V = accessor(j, b, pr['attributes']['POSITION']).astype(float) * n['scale']; V = (V - (V.min(0) + V.max(0)) / 2) * AXE_SCALE; F = accessor(j, b, pr['indices']).astype(int).reshape(-1, 3); s.V = V
        A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; w = np.array([(i, k, 6 - i - k) for i in range(7) for k in range(7 - i)]) / 6.; P = np.concatenate([a * A + b_ * B + c * C for a, b_, c in w])
        N = np.cross(B - A, C - A); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; N = np.tile(N, (len(w), 1)); s.lo = V.min(0) - .05; s.h = .0025; g = [np.arange(l, u, s.h) for l, u in zip(s.lo, V.max(0) + .05)]
        X = np.stack(np.meshgrid(*g, indexing='ij'), -1); d, i = cKDTree(P).query(X.reshape(-1, 3), k=6, workers=-1); sg = np.einsum('nka,nka->nk', X.reshape(-1, 1, 3) - P[i], N[i]).mean(1); D = d[:, 0].reshape(X.shape[:3]); L = label(D > s.h * .9)[0]; out = binary_dilation(L == L[0, 0, 0], iterations=1); near = np.sign(sg).reshape(D.shape); s.D = np.where(D < s.h * 1.8, D * near, np.where(out, D, -D))
    def __call__(s, p): return map_coordinates(s.D, ((p - s.lo) / s.h).T, order=1, mode='nearest')


class Hand:
    def __init__(s, path, mat):
        j, b = read_glb(path); s.sk = sk = Skel(path); V, N, J, W = [], [], [], []
        for n in j['nodes']:
            if 'mesh' not in n: continue
            jn = np.array([sk.ix[j['nodes'][i]['name']] for i in j['skins'][n['skin']]['joints']])
            for p in j['meshes'][n['mesh']]['primitives']:
                if j['materials'][p['material']].get('name') != mat: continue
                a = [accessor(j, b, p['attributes'][k]).astype(float) for k in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0')]; V.append(a[0]); N.append(a[1]); J.append(jn[a[2].astype(int)]); W.append(a[3])
        V, N, J, W = map(np.concatenate, (V, N, J, W)); s.bones = [sk.ix[x] for x in ['hand_r'] + SEG]; dom = J[np.arange(len(J)), W.argmax(1)]; k = np.isin(dom, s.bones); s.o = sk.P0[sk.ix['hand_r']]
        s.V, s.N, s.dom = V[k] - s.o, N[k], dom[k]; s.W = np.stack([(W[k] * (J[k] == b_)).sum(1) for b_ in s.bones], 1); s.W[:, 0] += 1 - s.W.sum(1)      # forearm share rides with the hand
        p = s.p = {x: sk.P0[sk.ix[x]] - s.o for x in ['hand_r'] + SEG}; dn = np.array([0, -1., 0]); s.ax = {}
        for f in FING:
            d = p[f + '_03_r'] - p[f + '_01_r']; d[1] = 0; a = np.cross(d, dn); s.ax[f] = a / np.linalg.norm(a)
        d = p['thumb_03_r'] - p['thumb_01_r']; a = np.cross(d, p['index_02_r'] + [0, -.03, 0] - p['thumb_01_r']); s.ax['thumb'] = a / np.linalg.norm(a); s.pad = np.cross(s.ax['thumb'], d / np.linalg.norm(d)); s.pad /= np.linalg.norm(s.pad)
        s.pal = {x: (s.dom == sk.ix[x]) & (s.N @ (dn if 'thumb' not in x else np.cross(s.ax['thumb'], d / np.linalg.norm(d))) > .45) for x in ['hand_r'] + SEG}
    def rots(s, a):
        """world turn of every joint, from 12 finger flexes, the thumb root's turn (3) and its two flexes, in degrees"""
        a = np.radians(a); L = {f'{f}_0{k + 1}_r': rv(s.ax[f] * a[i * 3 + k]) for i, f in enumerate(FING) for k in range(3)}; L['thumb_01_r'] = rv(a[12:15]); L['thumb_02_r'] = rv(s.ax['thumb'] * a[15]); L['thumb_03_r'] = rv(s.ax['thumb'] * a[16]); return L
    def pose(s, a):
        L = s.rots(a); M = [(np.eye(3), np.zeros(3))]
        for f in FING + ('thumb',):
            R, t = np.eye(3), np.zeros(3)
            for k in '123': b = f'{f}_0{k}_r'; q = s.p[b]; t = R @ (q - L[b] @ q) + t; R = R @ L[b]; M.append((R, t))
        return sum(s.W[:, i, None] * (s.V @ R.T + t) for i, (R, t) in enumerate(M))
    def under(s, d, up):
        """first guess for the thumb root's turn (degrees): thumb along the stone's lower face, pad up"""
        t = s.p['thumb_03_r'] - s.p['thumb_01_r']; t = t / np.linalg.norm(t); w = np.array([0, 0, 1.]); e = d - .35 * up + .25 * w; e /= np.linalg.norm(e); n = up - e * (up @ e); n /= np.linalg.norm(n)
        A = np.stack([t, s.pad, np.cross(t, s.pad)], 1); return np.degrees(Rot.from_matrix(np.stack([e, n, np.cross(e, n)], 1) @ A.T).as_rotvec()) * .8
    def padn(s, a): L = s.rots(a); return L['thumb_01_r'] @ L['thumb_02_r'] @ L['thumb_03_r'] @ s.pad
    def locals(s, a):
        out = {}
        for b, R in s.rots(a).items(): i = s.sk.ix[b]; G = s.sk.G0[i]; out[b] = (Rot.from_quat(s.sk.q[i]) * Rot.from_matrix(G.T @ R @ G)).as_quat().round(4).tolist()
        return out


def base(tilt):
    t = np.radians(tilt); d = np.array([-np.cos(t), -np.sin(t), 0]); a = np.array([0, 0, 1.]); B = np.stack([a, np.cross(-d, a), -d], 1); B[:, 1] = np.cross(B[:, 2], B[:, 0]); return B


FIST = (46, 30, 22)
def fit(H, A, tilt=70, butt=(-.075, -.045, .005), seed=None, fist=FIST, firm=9.):
    """fist = extra flex wanted at the three finger joints on top of the rest curl; firm = how many degrees off it costs as much as a 1 cm gap"""
    B0 = base(tilt); d0 = -B0[:, 2]; up = np.sign(B0[1, 1]); c0 = np.array(butt) + d0 * .1
    t0 = H.under(d0, B0[:, 1] * up); f0 = np.array([*fist] * 4 + [*t0, 8, 18], float); x0 = np.concatenate([np.zeros(6), f0 / 30]) if seed is None else seed
    lo = np.array([-8, -5, -5] * 4 + [-75, -75, -75, -15, -10]) / 30; hi = np.array([70, 80, 50] * 4 + [75, 75, 75, 45, 50]) / 30
    def un(x): return rv(x[:3]) @ B0, c0 + x[3:6] * .03, x[6:] * 30
    soft = lambda z: -np.log(np.mean(np.exp(-np.clip(z, -.03, .08) / .002))) * .002
    def res(x):
        B, c, a = un(x); q = (H.pose(a) - c) @ B; sd = A(q); r = [np.minimum(sd + .001, 0) * 260]
        for n, m in H.pal.items():
            if n.endswith('01_r') or (n.endswith('02_r') and n[0] != 't'): continue      # a closed fist arches over the stone: palm, fingertips and thumb hold it
            y = q[m, 1] * up * (-1 if n.startswith('thumb') else 1); w = {'hand_r': 1.5, 'thumb_03_r': 1.6}.get(n, 1.); r.append([w * 100 * soft(np.maximum(sd[m], 0) + 3 * np.maximum(.004 - y, 0))])      # fingers and palm on the upper face, thumb under it
        for g_, sg in ((FING, 1), (('thumb',), -1)):       # every finger bone stays on its own side of the stone, not just the pads
            for n in g_:
                m = np.isin(H.dom, [H.sk.ix[f'{n}_0{k}_r'] for k in '23']); r.append(np.minimum(sg * up * q[m, 1], 0) * 60)
        r += [np.array([4 * min(H.padn(a) @ B[:, 1] * up - .75, 0)])]      # thumb pad faces up into the lower face
        zt = q[H.pal['thumb_03_r'], 2].min(); zi = q[H.pal['middle_03_r'], 2].min(); r += [np.array([max(zt - .055, 0), max(zi - .05, 0)]) * 60]      # butt deep in the hand: the thumb reaches 45 mm past it, the fingers 50 mm
        k = a[:12].reshape(4, 3); r += [x[:3] * [1.5, 1.5, 1.5], x[3:6] * .15, (k[1:] - k[:-1]).ravel() / 22, ((k - fist) / firm).ravel(), (a[12:15] - t0) / 50, (a[15:] - [8, 18]) / 30]; return np.concatenate(r)
    b = np.concatenate([[1.2] * 6, hi]); l = np.concatenate([[-1.2] * 6, lo]); s = least_squares(res, np.clip(x0, l + 1e-3, b - 1e-3), bounds=(l, b), diff_step=1e-3, max_nfev=80); B, c, a = un(s.x)
    sd = A((H.pose(a) - c) @ B); gap = {n[:-2]: round(float(sd[m].min()) * 1000, 1) for n, m in H.pal.items()}; return s.cost, B, c, a, float(-sd.min() * 1000), int((sd < -.002).sum()), gap


if __name__ == '__main__':
    H, A = Hand(sys.argv[1], sys.argv[3]), Axe(sys.argv[2]); out = []
    for tilt in (15, 30, 45):
        for bx in (-.035, -.055): r = fit(H, A, tilt, (bx, -.045, -.005)); out.append(r); print(tilt, bx, 'cost %.2f deepest %.1f mm, %d points over 2 mm' % (r[0], r[4], r[5]), r[6], r[3].round(), 'thumb pad up %.2f' % (H.padn(r[3]) @ r[1][:, 1] * np.sign(r[1][1, 1])), flush=True)
    G = H.sk.G0[H.sk.ix['hand_r']]; out.sort(key=lambda r: r[0])
    json.dump([dict(tilt=round(float(np.degrees(np.arcsin(B[1, 2]))), 1), bone='hand_r', position=(G.T @ c).round(4).tolist(), quaternion=Rot.from_matrix(G.T @ B).as_quat().round(4).tolist(), scale=round(AXE_SCALE, 4), fingers=H.locals(a)) for _, B, c, a, *_ in out], open(sys.argv[4], 'w'))
