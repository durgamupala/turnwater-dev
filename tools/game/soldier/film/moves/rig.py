"""recorded people (CMU motion capture) put onto the crowd's 25 bones, with both hands closed on the rifle"""
import sys, os, json
import numpy as np
from g import Glb, quat
from fit import B, BACK, J, swing, rot, h as HEADER, A as ARMY, NAMES
UP = dict(pelvis='root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', neck_01='spine_03', Head='neck_01', clavicle_l='spine_03', clavicle_r='spine_03'); UP |= {p + s: (q + s if q != 'pelvis' else q) for s in ('_l', '_r') for p, q in dict(upperarm='clavicle', lowerarm='upperarm', hand='lowerarm', thigh='pelvis', calf='thigh', foot='calf', ball='foot').items()}
ORDER = 'pelvis spine_01 spine_02 spine_03 neck_01 Head clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r'.split()
X, Y, Z = np.eye(3); SRC = os.environ.get('MOCAP', 'e/')
svd = lambda R: (lambda u, s, v: u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v)(*np.linalg.svd(R))
def mix(a, b, t):
    """from one turn to another the short way round, at an even pace"""
    D = svd(a).T @ svd(b); c = np.clip((np.trace(D) - 1) / 2, -1, 1); w = np.arccos(c)
    if w < 1e-6: return svd(a)
    if w > np.pi - 1e-3: S = (D + np.eye(3)) / 2; k = S[:, np.argmax(np.diag(S))]
    else: k = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    return svd(a) @ rot(k, w * t)
nrm = lambda v: v / max(1e-9, np.linalg.norm(v))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_g = {}
def src(k):
    if k not in _g:
        G = Glb(f'{SRC}{k}.glb'); R = G.bind(); at = {q: R[q][:3, 3] for q in ORDER}; S = {q: np.eye(3) for q in ORDER}
        for s in '_l', '_r':
            for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'): S[p + s] = swing(at[c + s] - at[p + s], J[c + s] - J[p + s])
        _g[k] = G, R, at, S, J['thigh_l'][1] / at['thigh_l'][1]
    return _g[k]
P0 = {}
class Pose:
    """world turns of every bone from the rest pose, and where the pelvis is"""
    def __init__(s, R, p): s.R, s.p = R, np.array(p, float); s.rifle = None
    def copy(s): q = Pose({k: v.copy() for k, v in s.R.items()}, s.p.copy()); q.rifle = None if s.rifle is None else s.rifle.copy(); return q
    def fk(s):
        C = {}
        for q in ORDER: to = s.p if q == 'pelvis' else C[UP[q]][:, :3] @ P0[q] + C[UP[q]][:, 3]; C[q] = np.c_[s.R[q], to - s.R[q] @ P0[q]]
        s.C = C; return s
    def at(s, q): return s.C[q][:, :3] @ P0[q] + s.C[q][:, 3]
    def on(s, q, p): return s.C[q][:, :3] @ p + s.C[q][:, 3]
    def turn(s, R, bones):
        for q in bones: s.R[q] = R @ s.R[q]
        return s
def blend(a, b, t):
    q = Pose({k: mix(a.R[k], b.R[k], t) for k in a.R}, a.p * (1 - t) + b.p * t)
    if a.rifle is not None and b.rifle is not None: q.rifle = np.c_[mix(a.rifle[:, :3], b.rifle[:, :3], t), a.rifle[:, 3] * (1 - t) + b.rifle[:, 3] * t]
    return q
BODY = ORDER; UPPER = [q for q in ORDER if q.startswith(('spine', 'neck', 'Head', 'clav', 'upper', 'lower', 'hand'))]; ARMS = [q for q in UPPER if q.startswith(('clav', 'upper', 'lower', 'hand'))]; ARM = lambda s: [p + s for p in ('clavicle', 'upperarm', 'lowerarm', 'hand')]
def below(q): return [k for k in ORDER if k == q or (k in UP and below_(k, q))]
def below_(k, q):
    while k in UP:
        k = UP[k]
        if k == q: return True
    return False
def take(k, times, mirror=False, yaw=0.0, stay=False):
    """a recording at these times (seconds), facing +z by its hips at the first of them, feet standing round the origin"""
    G, R0, at, S, tall = src(k)
    if not P0: P0.update({q: J.get(q, at[q] + BACK) for q in ORDER})
    W = G.world(None, np.asarray(times, float)); n = len(times); D = {q: W[q][:, :3, :3] @ np.linalg.inv(R0[q][:3, :3]) @ S[q].T for q in ORDER}; p = W['pelvis'][:, :3, 3].copy() * tall
    a = W['thigh_l'][0, :3, 3] - W['thigh_r'][0, :3, 3]; w = np.arctan2(-a[2], a[0]); T = rot(Y, -w); feet = lambda i: (W['foot_l'][i, :3, 3] + W['foot_r'][i, :3, 3]) / 2 * [1, 0, 1] * tall; c = feet(0); M = np.diag([-1., 1, 1]); o = []
    for i in range(n):
        r = {}
        for q in ORDER:
            m = T @ D[q][i]
            r[q] = m
        for e in '_l', '_r': r['hand' + e] = r['lowerarm' + e].copy()   # an empty hand hangs loose: the recordings' wrists flip over
        x = T @ (p[i] - (feet(i) if stay else c))
        if mirror: r = {(q[:-1] + ('r' if q[-1] == 'l' else 'l') if q[-2:] in ('_l', '_r') else q): M @ m @ M for q, m in r.items()}; x = M @ x
        t = rot(Y, yaw); o.append(Pose({q: svd(t @ m) for q, m in r.items()}, t @ x + BACK * 0))
    return o
CLEAR = dict(pelvis=.115, spine_01=.12, spine_02=.12, spine_03=.12, Head=.06, neck_01=.09, hand_l=.03, hand_r=.03, lowerarm_l=.045, lowerarm_r=.045, upperarm_l=.07, upperarm_r=.07, calf_l=.055, calf_r=.055, foot_l=.071, foot_r=.071, ball_l=.015, ball_r=.015)
def floor(P, flying=False):
    """feet on the ground, nothing under it"""
    y = np.array([max(CLEAR[q] - p.fk().at(q)[1] for q in CLEAR) for p in P]); y = np.full(len(P), y.max()) if flying else y
    for p, d in zip(P, y): p.p[1] += d; p.fk()
    return P
def loop(P, k):
    """the last k poses melt into the first ones"""
    n = len(P) - k; o = [p.copy() for p in P[:n]]
    for i in range(k): o[i] = blend(P[n + i], P[i], sm(0, 1, (i + .5) / k))
    return o + [o[0].copy()]
def onspot(P):
    n = len(P); x = np.array([p.p for p in P]); t = np.arange(n); 
    for a in (0, 2): c = np.polyfit(t, x[:, a], 1); x[:, a] -= np.polyval(c, t)
    for p, q in zip(P, x): p.p = q
    return P
# ---- the rifle: its own axes are x to its left, y up, z to the muzzle, middle at the small of the stock; the butt is 0.38 behind
BUTT = -0.36
M0 = {'_r': np.stack([-X, Z, -Y], 1), '_l': np.stack([X, Z, -Y], 1)}
def fist(s, m, t, at, L):
    """the hand's turn and place on the rifle L (3x4): knuckles towards m, thumb towards t, fist round the point `at`, all in the rifle's own axes"""
    m = nrm(np.array(m, float)); t = np.array(t, float); t = nrm(t - (t @ m) * m); n = np.cross(m, t) * (1 if s == '_l' else -1); R = L[:, :3] @ np.stack([m, t, n], 1) @ M0[s].T
    F = P0['hand' + s] + M0[s] @ [0.082, 0.0, 0.03]; return R, L[:, :3] @ np.array(at, float) + L[:, 3] - R @ F
def arm(p, s, R, to, pole, w=1.0):
    """bend one arm so that its hand gets there"""
    if w <= 0: return
    old = {q: p.R[q].copy() for q in ARM(s)}; S = p.at('upperarm' + s); wrist = R @ P0['hand' + s] + to; a = np.linalg.norm(P0['lowerarm' + s] - P0['upperarm' + s]); b = np.linalg.norm(P0['hand' + s] - P0['lowerarm' + s]); v = wrist - S; d = np.linalg.norm(v)
    if d > (a + b) * .985:   # the shoulder goes with it
        c = 'clavicle' + s; K = p.at(c); f = swing(S - K, S + v * (1 - (a + b) * .985 / d) - K); f = mix(np.eye(3), f, 1); p.R[c] = f @ p.R[c]; p.fk(); S = p.at('upperarm' + s); v = wrist - S; d = np.linalg.norm(v); p.reach = max(getattr(p, 'reach', 0), d - (a + b))
    d = min(d, (a + b) * .985); u = nrm(v); x = (a * a - b * b + d * d) / 2 / d; e = np.sqrt(max(0, a * a - x * x)); k = np.array(pole, float); k = nrm(k - (k @ u) * u); E = S + u * x + k * e; W = S + u * d
    r0 = P0['hand' + s] - P0['lowerarm' + s]; u0 = P0['lowerarm' + s] - P0['upperarm' + s]; fore = swing(R @ r0, W - E) @ R; ch = p.R['spine_03']; up = swing(ch @ u0, E - S) @ ch; up = mix(up, swing(fore @ u0, E - S) @ fore, .45); up = swing(up @ u0, E - S) @ up; fore = mix(fore, swing(up @ r0, W - E) @ up, .35); fore = swing(fore @ r0, W - E) @ fore
    for q, r in (('upperarm', up), ('lowerarm', fore), ('hand', R)): p.R[q + s] = mix(old[q + s], r, w) if w < 1 else r
    p.fk()
RIGHT = dict(m=(.95, -.2, .2), t=(0, .6, .78), at=(0, -.015, 0)); LEFT = dict(m=(-.86, .02, .45), t=(.45, .3, .8), at=(.010, .000, .33))
def hold(p, right=1.0, left=1.0, R=None, L=None, pr=(-.75, -.62, -.15), pl=(.3, -1, -.05)):
    if right: arm(p, '_r', *fist('_r', **{**RIGHT, **(R or {})}, L=p.rifle), pr, right)
    if left: arm(p, '_l', *fist('_l', **{**LEFT, **(L or {})}, L=p.rifle), pl, left)
    return p
def gun(d, up, at): d = nrm(np.array(d, float)); x = nrm(np.cross(up, d)); return np.c_[np.stack([x, np.cross(d, x), d], 1), at]
def face(p, d, roll=0., w=1.):
    """he looks that way"""
    d = nrm(np.array(d, float)); x = nrm(np.cross(Y, d)); R = np.stack([x, np.cross(d, x), d], 1) @ rot(Z, roll); p.R['neck_01'] = mix(p.R['neck_01'], mix(p.R['spine_03'], R, .6), w); p.R['Head'] = mix(p.R['Head'], R, w); p.fk(); return p
def row(p):
    out = np.zeros((25, 3, 4)); p.fk()
    for q in ORDER: out[B[q]] = p.C[q]
    out[B['rifle']] = p.rifle; out[0, :, :3] = np.eye(3); return out
def leg(p, s, to, pole=(0, 0, 1), w=1.):
    """bend one leg so that its ankle gets there; the foot keeps its own turn"""
    a = np.linalg.norm(P0['calf' + s] - P0['thigh' + s]); b = np.linalg.norm(P0['foot' + s] - P0['calf' + s]); S = p.at('thigh' + s); to = p.at('foot' + s) * (1 - w) + np.array(to, float) * w; v = to - S; d = min(np.linalg.norm(v), (a + b) * .995); u = nrm(v); x = (a * a - b * b + d * d) / 2 / d; e = np.sqrt(max(0, a * a - x * x)); k = np.array(pole, float); k = nrm(k - (k @ u) * u); E = S + u * x + k * e
    F = p.R['foot' + s].copy(), p.R['ball' + s].copy(); p.R['thigh' + s] = swing(p.R['thigh' + s] @ (P0['calf' + s] - P0['thigh' + s]), E - S) @ p.R['thigh' + s]; p.R['calf' + s] = swing(p.R['calf' + s] @ (P0['foot' + s] - P0['calf' + s]), S + u * d - E) @ p.R['calf' + s]; p.R['foot' + s], p.R['ball' + s] = F; p.fk()
def hinge(p, a):
    """he leans from the hips, the back stays long"""
    f = p.at('foot_l').copy(), p.at('foot_r').copy(); p.turn(rot(X, a), BODY); p.p += [0, 0, 0]
    for s in '_l', '_r': p.turn(rot(X, -a), [q + s for q in ('thigh', 'calf', 'foot', 'ball')])
    p.fk(); leg(p, '_l', f[0]); leg(p, '_r', f[1])
def straight(p, k=.8):
    a, c = p.R['pelvis'], p.R['spine_03']
    for q, t in (('spine_01', .4), ('spine_02', .72)): p.R[q] = mix(p.R[q], mix(a, c, t), k)
    p.fk()

# ---- nothing goes through his coat
_t = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'torso.npy'); TORSO = np.load(_t) if os.path.exists(_t) else np.zeros((36, 36)); ALONG = np.r_[np.arange(-.34, .75, .03), 0, .30]; ROOM = np.r_[np.full(len(ALONG) - 2, .022), .055, .055]
def inside(p, L):
    """how deep the rifle and the two fists on it lie in the coat"""
    q = L[:, :3] @ np.stack([0 * ALONG, 0 * ALONG - .01, ALONG]) + L[:, 3:]; deep = np.full(len(ALONG), 9.)
    for b, lo, hi in ('pelvis', .70, 1.06), ('spine_01', .98, 1.2), ('spine_03', 1.12, 1.41):
        C = p.C[b]; r = C[:, :3].T @ (q - C[:, 3:]); y = r[1]; i = np.clip(((y - .70) / .02).astype(int), 0, 35); j = ((np.arctan2(r[0], r[2]) + np.pi) / (2 * np.pi) * 36).astype(int) % 36; ok = (y > lo) & (y < hi); deep = np.where(ok, np.minimum(deep, TORSO[i, j] + ROOM - np.hypot(r[0], r[2])), deep)
    return max(0., float(np.where(deep == 9., 0, deep).max()))
def free(P, loop=False, most=.2):
    """the rifle held far enough before him, the same way for the pictures around, so that nothing jumps"""
    n = len(P); D = np.zeros(n); f = []
    for i, p in enumerate(P):
        p.fk(); a = np.cross(p.R['pelvis'] @ X, Y) + np.cross(p.R['spine_03'] @ X, Y); a[1] = 0; f.append(nrm(a)); L = p.rifle.copy()
        while D[i] < most and inside(p, L) > .004: D[i] += .006; L[:, 3] = p.rifle[:, 3] + f[i] * D[i]
    m = 'wrap' if loop else 'edge'; E = np.max([np.pad(D, 3, m)[k:n + k] for k in range(7)], 0); w = np.array([1, 2, 3, 2, 1]) / 9; E = np.convolve(np.pad(E, 2, m), w, 'valid')
    for p, e, a in zip(P, E, f): p.rifle[:, 3] += a * e
    return D

def bend(p, s): q = P0['hand' + s] - P0['lowerarm' + s]; a, b = p.R['lowerarm' + s] @ q, p.R['hand' + s] @ q; return np.degrees(np.arccos(np.clip(a @ b / (a @ a), -1, 1)))
def ease(P, L, pole, s='_r', at=None, away=True):
    """how a hand lies round the rifle so that the wrist hardly bends: one way for the whole movement"""
    best = (9e9,); some = P[::max(1, len(P) // 5)]; k = 1 if s == '_r' else -1; to = {} if at is None else dict(at=at)
    for w in np.arange(-180, 180, 20):
        for z in (-.3, .2, .7):
            for pr in (pole, (-.9 * k, -.1, -.8), (-.4 * k, .1, -1), (-k, .3, -.2), (-.5 * k, -1, -.2)):
                m = [np.cos(np.radians(w)), np.sin(np.radians(w)), z]; c = 0; G = dict(m=m, t=(0, 0, 1), **to)
                for p in some:
                    q = p.copy().fk(); hold(q, R=G, left=0, pr=pr) if k > 0 else hold(q, L=G, right=0, pl=pr); e = q.fk().at('lowerarm' + s); b = bend(q, s); body = q.R['spine_03'].T @ (e - q.at('spine_03')); c = max(c, b + 200 * max(0, .2 + k * body[0]) + 60 * max(0, body[1] + .12))   # the elbow stays out of his ribs and below the shoulder
                if c < best[0]: best = c, G, pr, w, z
    print('   wrist', s, round(best[0]), 'way', best[3:], 'elbow', best[2]); return best[1], best[2]
