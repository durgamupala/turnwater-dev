"""Fit the passed clips to one dressed body: where a hand, sleeve or the stone goes into his clothes, swing that arm out at the shoulder by the least that clears it, eased over the neighbouring frames. Nothing else is touched.
python3 fitbody.py BODY_PLAIN.glb AXE_PLAIN.glb GRIP.json COMBAT.glb OUT.glb"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, json
from multiprocessing import Pool
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
from rig import *
from fitgrip import Axe
BODY, AXE, GRIP, CLIPS, OUT = sys.argv[1:6]; TOL, STEP, TOP = .008, 4, 26; LOOP = ('Run', 'Sprint', 'Ready')
GR = json.load(open(GRIP)); j, b = read_glb(BODY); sk = Skel(BODY); V, J, W, TRI, nv = [], [], [], [], 0
for n in j['nodes']:
    if 'skin' not in n: continue
    sc = j['skins'][n['skin']]; jn = np.array([sk.ix[j['nodes'][i]['name']] for i in sc['joints']]); IB = accessor(j, b, sc['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
    for p in j['meshes'][n['mesh']]['primitives']:
        if j['materials'][p['material']]['name'] in ('under_hide', 'back_skin'): continue      # hidden under the clothes
        v, q, w = (accessor(j, b, p['attributes'][k]).astype(float) for k in ('POSITION', 'JOINTS_0', 'WEIGHTS_0')); q = q.astype(int); A = IB[q]
        V.append(np.einsum('vkab,vb->vka', A[..., :3, :3], v) + A[..., :3, 3]); TRI.append(accessor(j, b, p['indices']).astype(int).reshape(-1, 3) + nv); nv += len(v); J.append(jn[q]); W.append(w / w.sum(1, keepdims=True))
V, J, W = map(np.concatenate, (V, J, W)); dom = np.array([sk.name[i] for i in J[np.arange(len(J)), W.argmax(1)]])
TR = np.array([d.startswith(('pelvis', 'spine', 'neck', 'Head', 'thigh', 'calf')) for d in dom]); LIMB = {s: np.array([d.endswith('_' + s) and d.startswith(('lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for d in dom]) for s in 'lr'}; TRI = np.concatenate(TRI); TRI = TRI[TR[TRI].all(1)]; IT, TRI = np.unique(TRI, return_inverse=True); TRI = TRI.reshape(-1, 3)
for s_ in 'lr': k_ = np.flatnonzero(LIMB[s_]); LIMB[s_] = k_[::max(1, len(k_) // 260)]
STONE = Rot.from_quat(GR['quaternion']).apply(Axe(AXE).V[::40]) + GR['position']
g, B = read_glb(CLIPS); nm = [n.get('name') for n in g['nodes']]; src = Skel(CLIPS); kp = sk.t[sk.ix['pelvis'], 2] / src.t[src.ix['pelvis'], 2]
C = {a['name']: {(nm[c['target']['node']], c['target']['path']): a['samplers'][c['sampler']]['output'] for c in a['channels']} for a in g['animations']}; D = {c: {k: accessor(g, B, i) for k, i in v.items()} for c, v in C.items()}


def frame(c, f):
    q, t = sk.q.copy(), sk.t.copy()
    for (n, p), v in D[c].items():
        x = v[min(f, len(v) - 1)]
        if p == 'rotation': q[sk.ix[n]] = x
        elif n == 'pelvis': t[sk.ix[n]] = x * kp
    for n, v in GR.get('fingers', {}).items(): q[sk.ix[n]] = v
    return q, t
def skin(G, T, m): return np.einsum('vk,vkab,vkb->va', W[m], G[J[m]], V[m]) + np.einsum('vk,vka->va', W[m], T[J[m]])
def swung(q, t, G, s, phi, deg):
    """local turn of the upper arm: phi 0 = out to the side, 90 = forward, in the chest's frame"""
    F = G[sk.ix['spine_03']] @ sk.G0[sk.ix['spine_03']].T; ph = np.radians(phi); ax = F @ np.array([-np.sin(ph), 0, (-1 if s == 'r' else 1) * np.cos(ph)]); i = sk.ix['upperarm_' + s]
    Gp = G[sk.par[i]]; q = q.copy(); q[i] = Rot.from_matrix(Gp.T @ Rot.from_rotvec(ax * np.radians(deg)).as_matrix() @ G[i]).as_quat(); return q
SEGS = [('pelvis', 'pelvis', 'spine_01'), ('spine_01', 'spine_01', 'spine_02'), ('spine_02', 'spine_02', 'spine_03'), ('spine_03', 'spine_03', 'neck_01'), ('neck_01', 'neck_01', 'Head')] + [(a + s, a + s, c + s) for a, c in (('thigh_', 'calf_'), ('calf_', 'foot_')) for s in 'lr']
REACH = .09
def shell(x, P):
    """his posed clothes and skin as triangles, with the bone lines they hang on"""
    t = x[TRI]; e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; return t[:, 0], e1, e2, np.cross(e1, e2), t.mean(1), [(P[sk.ix[a]], P[sk.ix[c]]) for _, a, c in SEGS]
def depth(o, pv):
    """a point is inside when, going straight out from the nearest bone, the last cloth met within 9 cm faces outward; its depth is the way to that cloth. Works through layered, open clothes"""
    v0, e1, e2, nr, mid, S = o; best = np.full(len(pv), 9.); d = np.zeros_like(pv)
    for a, c in S:
        u = c - a; h = np.clip((pv - a) @ u / (u @ u), 0, 1); r = pv - (a + h[:, None] * u); l = np.linalg.norm(r, axis=1); m = l < best; best[m] = l[m]; d[m] = r[m] / np.maximum(l[m], 1e-6)[:, None]
    lo, hi = pv.min(0) - .12, pv.max(0) + .12; k = ((mid > lo) & (mid < hi)).all(1); out = np.zeros(len(pv))
    if not k.any(): return 0.
    v0, e1, e2, nr = v0[k], e1[k], e2[k], nr[k]
    for q in np.array_split(np.arange(len(pv)), max(1, len(pv) // 60)):
        D_ = d[q][:, None]; s_ = pv[q][:, None] - v0; det = -(D_ * nr).sum(-1); det = np.where(abs(det) < 1e-12, 1e-12, det); t = (s_ * nr).sum(-1) / det; cr = np.cross(s_, D_); u = (e2 * cr).sum(-1) / det; w = -(e1 * cr).sum(-1) / det
        hit = (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0) & (t < REACH); tt = np.where(hit, t, -1); j_ = tt.argmax(1); z = np.arange(len(q)); ok = (tt[z, j_] > 0) & (det[z, j_] < 0); out[q] = np.where(ok, tt[z, j_], 0)
    return float(np.sort(out)[-3])
GAP = .02      # the stone keeps this much clear air to his clothes, so it reads as in front of the leg and not in it
def arm(G, T, s):
    x = skin(G, T, LIMB[s]); h = sk.ix['hand_r']
    if s == 'l': return x
    st = STONE @ G[h].T + T[h]; best = np.full(len(st), 9.); to = np.zeros_like(st)
    for _, a, c in SEGS: a, c = T[sk.ix[a]], T[sk.ix[c]]; u = c - a; k = np.clip((st - a) @ u / (u @ u), 0, 1); r = a + k[:, None] * u - st; l = np.linalg.norm(r, axis=1); m = l < best; best[m] = l[m]; to[m] = r[m] / np.maximum(l[m], 1e-6)[:, None]
    return np.concatenate([x, st, st + GAP * to])
def need(cf):
    """for one frame: least swing that clears each arm, per direction"""
    c, f = cf; q, t = frame(c, f); G, T = sk.fk(q, t); tree = shell(skin(G, T, IT), T); o = {}
    for s in 'lr':
        d0 = depth(tree, arm(G, T, s)); o[s] = (d0, {})
        for phi in (0, 60, 90):
            a = 0.
            if d0 > TOL:
                for a in np.arange(STEP, TOP + .1, STEP):
                    if depth(tree, arm(*sk.fk(swung(q, t, G, s, phi, a), t), s)) <= TOL: break
            o[s][1][phi] = float(a)
    return c, f, o
def after(cfa):
    c, f, A = cfa; q, t = frame(c, f); G, T = sk.fk(q, t); tree = shell(skin(G, T, IT), T); r = []
    for s in 'lr':
        phi, a = A[s]; q = swung(q, t, G, s, phi, a) if a > .05 else q
    G, T = sk.fk(q, t); return c, f, [depth(tree, arm(G, T, s)) for s in 'lr'], {s: q[sk.ix['upperarm_' + s]] for s in 'lr'}


if __name__ == '__main__':
    only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else list(D); D = {c: D[c] for c in only}; n = {c: max(len(v) for v in D[c].values()) for c in D}; todo = [(c, f) for c in D for f in range(n[c])]; out = bytearray(B)
    with Pool(4) as pool:
        R = pool.map(need, todo, chunksize=6); plan = {}
        for c in D:
            r = sorted((x for x in R if x[0] == c), key=lambda x: x[1])
            for s in 'lr':
                best = min((0, 60, 90), key=lambda p: sum(x[2][s][1][p] for x in r)); a = np.array([x[2][s][1][best] for x in r]); m = 'wrap' if c in LOOP else 'constant'; v = a[:-1] if c in LOOP else a
                e = gaussian_filter1d(maximum_filter1d(v, 7, mode=m), 1.6, mode=m)
                if c in LOOP: e = np.append(e, e[0])
                else: e = e * np.clip(np.minimum(np.arange(len(e)), np.arange(len(e))[::-1]) / 3, 0, 1)      # one-shots still start and end on Ready
                plan[c, s] = best, e, max(x[2][s][0] for x in r)
        A2 = pool.map(after, [(c, f, {s: (plan[c, s][0], plan[c, s][1][f]) for s in 'lr'}) for c, f in todo], chunksize=6)
    if os.environ.get('WORST'):
        for c in D:
            for s in 'lr': x = max((x for x in R if x[0] == c), key=lambda x: x[2][s][0]); print('W', c, s, round(x[1] / 60, 3), round(x[2][s][0] * 100, 1))
    for c in D:
        r = [x for x in A2 if x[0] == c]; print(f'{c:9}', '   '.join(f"{'left' if s == 'l' else 'right'} {plan[c, s][2] * 100:.1f} -> {max(x[2][k] for x in r) * 100:.1f} cm, swing up to {plan[c, s][1].max():.0f} deg ({plan[c, s][0]}), ends {plan[c, s][1][0]:.0f}/{plan[c, s][1][-1]:.0f}" for k, s in enumerate('lr')))
        for s in 'lr':
            if plan[c, s][1].max() < .05: continue
            i = C[c]['upperarm_' + s, 'rotation']; ac = g['accessors'][i]; bv = g['bufferViews'][ac['bufferView']]; o = bv.get('byteOffset', 0) + ac.get('byteOffset', 0); assert ac['count'] == n[c] and ac['componentType'] == 5126 and 'byteStride' not in bv, (c, ac)
            q = np.array([x[3][s] for x in sorted(r, key=lambda x: x[1])]); q[1:] *= np.sign(np.cumprod(np.sign((q[1:] * q[:-1]).sum(1))))[:, None]; out[o:o + 16 * n[c]] = q.astype('<f4').tobytes()
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    open(OUT, 'wb').write(b'glTF' + struct.pack('<III', 2, 28 + len(js) + len(out), len(js)) [0:8] + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(out)) + b'BIN\0' + bytes(out))
