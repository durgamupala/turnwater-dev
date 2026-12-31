"""the Late: late.py FOLDER_OF_NPZ OUT.bin [SHEET.png]. How the ones who got lost in the storm walk, stand, run, pull, beat and crawl.
Recordings: 100STYLE (CC BY 4.0, Ian Mason, Sebastian Starke, Taku Komura), the SOMA form of it. Only the arms of some, the crawl and the melting are put there by hand."""
import sys, json, struct, numpy as np
FROM, OUT, PIC = sys.argv[1], sys.argv[2], (sys.argv + [None] * 3)[3]; HERE = '/home/user/turnwater-dev/'; sys.argv = ['fit', HERE + 'game/public/next/army.bin']; sys.path[:0] = [HERE + 'tools/game/soldier', HERE + 'tools/game/motion']
import soma, view; from rig import *
FILM = HERE + 'game/public/next/film_moves.bin'; H0, M = view.load(FILM)
for q in ORDER:
    if q in J: P0[q] = J[q]; continue
    if q == 'pelvis': continue
    D = M[:, B[q]] - M[:, B[UP[q]]]; P0[q] = np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]
P0['pelvis'] = np.array([0, J['thigh_l'][1] + .05, J['thigh_l'][2]]); soma.rest(f'{FROM}/Zombie_FW.npz')
MAP = dict(zip(ORDER, ['Hips', 'Spine1', 'Spine2', 'Chest', 'Neck1', 'Head'] + [s + k for s in ('Left', 'Right') for k in ('Shoulder', 'Arm', 'ForeArm', 'Hand')] + [s + k for s in ('Left', 'Right') for k in ('Leg', 'Shin', 'Foot', 'ToeBase')]))
at = {q: soma.REST['at'][soma.idx(n)] for q, n in MAP.items()}; TALL = (J['thigh_l'][1] - J['foot_l'][1]) / (at['thigh_l'][1] - at['foot_l'][1]); S = {q: np.eye(3) for q in ORDER}
for s in '_l', '_r':
    for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'): S[p + s] = swing(at[c + s] - at[p + s], J[c + s] - J[p + s])
_c = {}
def read(f):
    if f not in _c: m = soma.load(f'{FROM}/{f}.npz'); m['X'] = soma.places(m); _c[f] = m
    return _c[f]
def head(m):
    a = m['X'][:, soma.idx('LeftLeg')] - m['X'][:, soma.idx('RightLeg')]; return np.unwrap(np.arctan2(-a[:, 2], a[:, 0]))
def cut(f, i, j, step=1):
    """pictures i to j of a recording, facing +z on the whole way, on the spot"""
    m = read(f); w = head(m)[i:j].mean(); T = rot(Y, -w); o = []; hip = (m['X'][:, soma.idx('LeftLeg')] + m['X'][:, soma.idx('RightLeg')]) / 2
    for k in range(i, j + 1, step):
        r = {q: svd(T @ m['G'][k, soma.idx(MAP[q])] @ S[q].T) for q in ORDER}; p = T @ hip[k] * TALL
        for e in '_l', '_r': r['hand' + e] = mix(r['lowerarm' + e], r['hand' + e], .5)
        o.append(Pose(r, p + [0, .05, 0]))
    return o
def cycle(f, lo, hi, n=0, least=0):
    """the stretch that closes on itself best: one or two whole steps while he goes straight on"""
    m = read(f); fps = m['fps']; w = head(m); keys = [soma.idx(MAP[q]) for q in ORDER]; X = m['X'][:, keys] - m['X'][:, keys[:1]] * [1, 0, 1]; c, s = np.cos(-w), np.sin(-w); F = X.copy(); F[..., 0] = X[..., 0] * c[:, None] + X[..., 2] * s[:, None]; F[..., 2] = -X[..., 0] * s[:, None] + X[..., 2] * c[:, None]; best = []
    for i in range(int(fps), len(w) - int(hi * fps) - 8, 2):
        for L in range(int(lo * fps), int(hi * fps), 1):
            j = i + L; d = m['T'][j] - m['T'][i]; way = np.hypot(d[0], d[2])
            if np.ptp(w[i:j]) > .7 or abs(w[j] - w[i]) > .12: continue
            if abs(np.sin(np.arctan2(d[0], d[2]) - w[i:j].mean())) > .3 or np.cos(np.arctan2(d[0], d[2]) - w[i:j].mean()) < 0: continue
            if way * TALL / hi < 0 or way * TALL * fps / L < least: continue
            e = np.abs(F[i] - F[j]).mean() + 4 * np.abs((F[i + 4] - F[i]) - (F[j + 4] - F[j])).mean(); best.append((e, i, j, way * TALL))
    best.sort(); o = []
    for b in best:
        if all(abs(b[1] - q[1]) > fps * 2 for q in o): o.append(b)
        if len(o) > n: break
    return o[n] + (fps,)
CL, ROWS = {}, []
def put(name, P, dur, loop_=False, stride=0., open_=.55):
    r = []
    for p in P:
        p.fk(); p.rifle = np.c_[np.eye(3), p.at('pelvis') + [0, 0, .1]]; w = row(p); w[0, 0, 1] = w[0, 1, 0] = 0; w[0, 0, 3] = w[0, 1, 3] = open_; r.append(w)
    CL[name] = dict(at=sum(map(len, ROWS)), n=len(P), dur=round(float(dur), 4), loop=loop_, stride=round(float(stride), 3)); ROWS.append(np.array(r)); print(name, len(P), round(dur, 2), 'stride', round(stride, 2), 'short', round(max(getattr(p, 'reach', 0) for p in P), 3))
def walk(f, lo, hi, n=0, step=2, least=0):
    e, i, j, way, fps = cycle(f, lo, hi, n, least); j -= (j - i) % step; P = cut(f, i, j, step); k = 5
    onspot(P); P[-1] = P[0].copy(); N = len(P) - 1
    for a in range(1, k): u = a / k; P[N - a] = blend(P[N - a], P[0], .5 * (1 - u)) if a else P[N - a]
    floor(P); y = np.array([p.p[1] for p in P]); ys = np.convolve(np.pad(y[:-1], 3, 'wrap'), np.ones(7) / 7, 'valid')
    for p, a in zip(P, np.r_[ys, ys[0]]): p.p[1] = a; p.fk()
    print(f, 'fault %.3f' % e, 'from', i, 'to', j, 'way', round(way, 2)); dur = (j - i) / fps; return P, dur, way / dur
def stand(f, a, b, step=3):
    m = read(f); fps = m['fps']; P = cut(f, int(a * fps), int(b * fps), step); P = floor(loop(P, 14)); c = (P[0].at('foot_l') + P[0].at('foot_r')) / 2
    for p in P: p.p[0] -= c[0]; p.p[2] -= c[2]; p.fk()
    return P, (len(P) - 1) * step / fps
def paw(p, s, to, fingers, palm, pole=(0, -1, -.3), w=1.):
    """an open hand: where the middle of its palm is, where its fingers point, which way the palm looks"""
    f = nrm(np.array(fingers, float)); n = np.array(palm, float); n = nrm(n - (n @ f) * f); sg = 1 if s == '_l' else -1; M1 = np.stack([X * sg, -Y, np.cross(X * sg, -Y)], 1); M2 = np.stack([f, n, np.cross(f, n)], 1); R = M2 @ M1.T; mid = P0['hand' + s] + np.array([sg * .085, -.03, 0]); arm(p, s, R, np.array(to, float) - R @ mid, np.array(pole, float) * [sg, 1, 1], w)
def hang(p, a=0, only=('_l', '_r')):
    p.fk()
    for s, sg in ('_l', 1), ('_r', -1):
        if s in only: c = p.at('upperarm' + s); paw(p, s, c + [sg * .10, -.60, .07 + a * sg], (sg * .05, -1, .12), (-sg * 1, 0, -.35), (.5, .1, -1))
E = []
for name, f, lo, hi, n in ('LateWalkA', 'Zombie_FW', 1.2, 3.2, 0), ('LateWalkB', 'Zombie_FW', 1.2, 3.2, 1), ('LateDragL', 'DragLeftLeg_FW', .9, 2.6, 0), ('LateDragR', 'DragRightLeg_FW', .9, 2.6, 0), ('LateSway', 'Drunk_FW', 1.0, 2.8, 0), ('LateRunA', 'Zombie_FR', .5, 1.4, 0), ('LateRunB', 'ArmsBySide_FR', .5, 1.3, 0), ('LateRunC', 'BentForward_FR', .5, 1.3, 0):
    P, d, w = walk(f, lo, hi, n, *((2, .3) if 'Run' not in name else (1, 1.5)))
    if name == 'LateWalkB':
        for i, p in enumerate(P): hang(p, .06 * np.sin(2 * np.pi * i / (len(P) - 1)), ('_r',)); face(p, (.05, -.1, 1), -.28, .8)
    put(name, P, d, True, w); E.append((name, P, d, w))
A, d = stand('Zombie_ID', 1, 7); H1 = [p.copy() for p in A]
for i, p in enumerate(H1):
    u = 2 * np.pi * i / (len(H1) - 1); hang(p, .02 * np.sin(u)); face(p, (.10, -.12 + .05 * np.sin(u), 1), .30 + .05 * np.sin(u), .9)
H1[-1] = H1[0].copy(); put('LateStandA', H1, d, True); C, d2 = stand('Depressed_ID', 1, 7); put('LateStandB', C, d2, True)
# he has heard you: arms come up while he walks
name, P, d, w = E[0]; P = [p.copy() for p in P]
for i, p in enumerate(P):
    a = 2 * np.pi * i / (len(P) - 1); face(p, (0, -.05, 1), .12 * np.sin(a), .7)
    for s, sg in ('_l', 1), ('_r', -1): c = p.at('upperarm' + s); paw(p, s, c + [sg * -.02 + .03 * np.sin(a + sg), .02 + .05 * np.sin(a + 1.3 * sg), .47 + .03 * np.cos(a)], (sg * -.1, -.12 + .1 * np.sin(a), 1), (0, -1, -.1), (.7, -1, -.2), .95)
P[-1] = P[0].copy(); put('LateReach', P, d, True, w, .8)
# he pulls: both hands on something before him, the whole back in it
P = [A[i % (len(A) - 1)].copy() for i in range(0, 25)]; n = 24
for i in range(n + 1):
    p = P[i] = A[0].copy(); a = 2 * np.pi * i / n; k = .5 - .5 * np.cos(a); p.turn(rot(X, .22 - .30 * k), [q for q in below('spine_01')]); p.p[2] -= .03 * k; p.fk(); face(p, (.12 * np.sin(a), -.1, 1), .25 * np.sin(a), .85)
    for s, sg in ('_l', 1), ('_r', -1): paw(p, s, (sg * .17, 1.33 + .05 * np.sin(a + sg), .50 - .10 * k), (sg * -.25, .1, 1), (-sg * .3, -1, 0), (.8, -1, -.2))
P[-1] = P[0].copy(); floor(P); put('LatePull', P, 1.5, True, 0, .35)
# he beats at a door with both fists, one after the other
P = []
for i in range(n + 1):
    p = A[0].copy(); a = 2 * np.pi * i / n; p.turn(rot(X, .10) @ rot(Y, .16 * np.sin(a)), below('spine_01')); p.fk(); face(p, (0, -.1, 1), .1 * np.sin(a), .8)
    for s, sg in ('_l', 1), ('_r', -1): u = max(0, np.sin(a + (0 if sg > 0 else np.pi))) ** .6; paw(p, s, (sg * .15, 1.62 - .34 * (1 - u), .55 - .22 * u), (sg * -.05, .9, .25 + .3 * (1 - u)), (0, -.25, 1), (.8, -.9, -.1))
    P.append(p)
P[-1] = P[0].copy(); floor(P); put('LateBeat', P, 1.1, True, 0, .1)
# the one who writes on the board without chalk
P = []
for i in range(n + 1):
    p = C[0].copy(); a = 2 * np.pi * i / n; face(p, (-.25, .22, 1), .15, .9); paw(p, '_r', (-.28 + .10 * np.sin(a), 1.60 + .035 * np.sin(a * 5), .47), (.1, .75, .5), (0, -.5, 1), (.8, -1, -.1)); P.append(p)
P[-1] = P[0].copy(); floor(P); put('LateWrite', P, 4.0, True, 0, .2)
# legs gone: flat on the ground, one elbow after the other. He gets on .62 m with each round
P = []
for i in range(n + 1):
    p = A[0].copy(); a = 2 * np.pi * i / n; p.turn(rot(X, np.pi / 2 - .06), ORDER)
    for q in ('spine_02', 'spine_03'): p.turn(rot(X, -.27), below(q))
    p.turn(rot(Y, .16 * np.sin(a)), below('spine_01')); p.p = np.array([.03 * np.sin(a), .16, -.12])
    for s, sg in ('_l', 1), ('_r', -1):   # the legs come after, toes behind
        tr = .05 * np.sin(a + sg); L = swing(P0['calf' + s] - P0['thigh' + s], np.array([sg * (.10 + tr), -.055, -1])); p.R['thigh' + s] = L; p.R['calf' + s] = swing(P0['foot' + s] - P0['calf' + s], np.array([sg * (-.04 + tr), -.03, -1])); p.R['foot' + s] = p.R['ball' + s] = rot(X, 1.35 + np.pi * 0) @ np.eye(3)
    p.fk(); face(p, (0, .10, 1), .18 * np.sin(a), 1.)
    for s, sg in ('_l', 1), ('_r', -1):
        ph = (a + (0 if sg > 0 else np.pi)) % (2 * np.pi); u = ph / 2 / np.pi; z = .78 - .62 * (u / .55) if u < .55 else .16 + .62 * sm(.55, 1, u); y = .035 + (0 if u < .55 else .13 * np.sin((u - .55) / .45 * np.pi)); c = p.at('upperarm' + s); paw(p, s, (sg * .27, y, c[2] - .30 + z), (sg * -.1, 0, 1), (0, -1, 0), (1, .55, -.4))
    P.append(p)
P[-1] = P[0].copy(); lo = [max(CLEAR[q] - p.fk().at(q)[1] for q in CLEAR if q[:4] not in ('hand', 'ball', 'foot', 'lowe')) for p in P]
for p in P: p.p[1] += max(lo); p.fk()
put('LateCrawl', P, 1.7, True, .62 / 1.7, .7)
# struck hard enough: he keeps his shape for a blink and then goes straight down
P = []
for i in range(17):
    u = i / 16; p = A[0].copy().fk(); k = sm(.12, 1, u) ** 1.4; g = p.at('foot_l').copy(), p.at('foot_r').copy(); p.p[1] -= .72 * k; p.p[2] -= .10 * k; p.fk(); leg(p, '_l', g[0], (.5, 0, 1)); leg(p, '_r', g[1], (-.5, 0, 1)); p.turn(rot(X, .8 * k), below('spine_02')); p.fk(); P.append(p)
put('LateMelt', P, .55, False, 0, .8)
Q = np.concatenate(ROWS); H = dict(bones=25, rows=len(Q), clips=CL); j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(OUT, 'wb').write(struct.pack('<I', len(j)) + j + Q.astype('<f2').tobytes()); print(len(Q), 'rows', len(j) + len(Q) * 600)
if PIC:
    c, m = view.load(OUT); ks = list(c); view.sheet(c, m, ','.join(f'{k}:{c[k]["dur"] * u}:{az}' for k in ks for u, az in ((0, 1.57), (.25, 1.57), (.5, 1.57), (.75, .5))), PIC, 8, 230)
