"""a man on a ladder: ladder.py MOVES.bin [OUT.png]  adds the movement 'Ladder' anew, in place
Not a recording: hands and boots are put on the rungs, two rungs a round, and the rest follows. His own origin is a point on the line through the middles of the rungs;
+z towards the wall; `LEAN` how the ladder leans. The time that belongs to a place s metres along the ladder is (s - 0.10) / 0.64 rounds, its rungs being at 0.30, 0.62, ... (game/src/first/view.ts).
And 'Over': from that ladder (END rounds up it) over the head of the wall and down onto the boards, told from the point on the ladder where 'Ladder' ends."""
import sys, json, struct, numpy as np
F, OUT = sys.argv[1], (sys.argv + [None])[2]; sys.argv = ['fit', '/home/user/turnwater-dev/game/public/next/army.bin']; sys.path[:0] = ['..', '../..']
import rig, view; from rig import *
LEAN, GAP, R_, HALF = np.arctan2(1.6, 6.2), .32, .018, .24
b = open(F, 'rb').read(); k = struct.unpack('<I', b[:4])[0]; H = json.loads(b[4:4 + k]); M = np.frombuffer(b, '<f2', H['rows'] * 300, 4 + k).reshape(-1, 25, 3, 4).astype(float)
for q in ORDER:
    if q in J: P0[q] = J[q]; continue
    if q == 'pelvis': continue
    D = M[:, B[q]] - M[:, B[UP[q]]]; P0[q] = np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]
P0['pelvis'] = np.array([0, (J['thigh_l'][1]) + .05, J['thigh_l'][2]])
U, N = np.array([0, np.cos(LEAN), np.sin(LEAN)]), np.array([0, np.sin(LEAN), -np.cos(LEAN)])   # along the ladder, and away from it towards him
def way(f, stance):
    """where a hand or boot is, in rungs (from the top of its rest): it stays on its rung, then goes on by two; and how far through the step it is"""
    f %= 1
    if f < stance: return 0., 0.
    u = (f - stance) / (1 - stance); return 2 * sm(0, 1, u), np.sin(np.pi * u)
def pose(f, top=.20, off=.51, handtop=.20 + 4 * GAP - .04 * 2 * GAP, step=.62, grip=.72, knee=.25, hip=.735, back=.11, out=.24, ha=(0, .05, -.035), hm=-.12, sole=.087, feet=.105):
    I = {q: np.eye(3) for q in ORDER}; p = Pose(I, [0, 0, 0]); sway = np.sin(2 * np.pi * (f + .05))
    p.p = U * (hip + .012 * np.cos(4 * np.pi * f)) + N * off + [.022 * sway, 0, 0]; p.turn(rot(X, LEAN * .95) @ rot(Z, -.05 * sway), BODY); p.turn(rot(X, .07), below('spine_01')); p.turn(rot(Z, .05 * sway) @ rot(Y, .07 * sway), below('spine_02')); p.fk()
    for s, ph, x, sg in ('_l', 0, feet, 1), ('_r', .5, -feet, -1):
        g = f - ph; r, up = way(g, step); a = top - (g % 1) * 2 * GAP + r * GAP; rung = U * a; foot = rot(Y, sg * .16) @ rot(X, .02 + .35 * up)
        for q in 'foot', 'ball': p.R[q + s] = foot
        leg(p, s, rung + [x, .018 + sole + .10 * up, -back - out * up ** .5], pole=(sg * knee, 0, 1))
    for s, ph, x, sg in ('_l', .5, .15, 1), ('_r', 0, -.15, -1):   # the other hand goes with the boot
        g = f - ph - .04; r, up = way(g, grip); a = handtop - (g % 1) * 2 * GAP + r * GAP; L = np.c_[np.eye(3), U * a + N * .055 * up + [x, 0, 0]]
        R, to = fist(s, [0, 1, hm + .25 * up], [-sg, 0, 0], ha, L); arm(p, s, R, to, (sg * .8, -1, -.35)); p.open = getattr(p, 'open', {}); p.open[s] = min(1, 1.6 * up)
    d = nrm(U + np.array([.42, 0, 0])); face(p, (0, .32, 1), 0, .8); c = p.on('spine_03', np.array([0, 1.27, -.235])); p.rifle = gun(d, N, c); return p
def crossing(n=64):
    o = []
    for i in range(n): p = over(2.1 * i / (n - 1)); r = row(p); r[0, 0, 1] = r[0, 1, 0] = 1; r[0, 0, 3], r[0, 1, 3] = p.open['_r'], p.open['_l']; o.append(r); short.append(getattr(p, 'reach', 0))
    return np.array(o)
def deep2(W, m='a'):
    V, Bn = skin(W, m); out = {}
    for v in V:
        z, y = v[:, 2], v[:, 1]; d = np.minimum(np.minimum(z - EDGE, BACK_ - z), SILL - y); d = np.maximum(d, np.where(z > BACK_ - .05, DECK_ - y, -1)); a, n = v @ U, v @ N; j = np.minimum(np.round((a - .20) / GAP), 4); d = np.maximum(d, np.where(np.abs(v[:, 0]) < HALF, R_ - np.hypot(a - .2 - j * GAP, n), -1)); d = np.maximum(d, np.minimum(np.minimum(.035 - np.abs(n), 1.61 - a), .025 - np.abs(np.abs(v[:, 0]) - HALF)))
        for q in np.unique(Bn[:, 0]): out.setdefault(NAMES[q], []).append(d[Bn[:, 0] == q].max() * 1000)
    return {k: (round(float(max(x))), round(2.1 * int(np.argmax(x)) / (len(W) - 1), 2)) for k, x in out.items() if max(x) > 3}
def rows(n=33, **k):
    o = []
    for i in range(n): p = pose((i % (n - 1)) / (n - 1), **k); r = row(p); r[0, 0, 1] = r[0, 1, 0] = 1; r[0, 0, 3], r[0, 1, 3] = p.open['_r'], p.open['_l']; o.append(r); short.append(getattr(p, 'reach', 0))
    return np.array(o)
short = []
END, SILL, EDGE, BACK_, DECK_ = 6.54, 1.51, .474, 1.584, 1.02   # rounds; how high and how far the wall's head is from where the climb ends; the boards
def keyed(t, K):
    """a smooth way through (time, value...)"""
    T, V = np.array([k[0] for k in K]), np.array([k[1:] for k in K], float); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); sl = np.gradient(V, T, axis=0); sl[0] = sl[-1] = 0; h = T[i + 1] - T[i]; u = np.clip((t - T[i]) / h, 0, 1); return V[i] * (2*u**3 - 3*u**2 + 1) + sl[i] * h * (u**3 - 2*u**2 + u) + V[i + 1] * (3*u**2 - 2*u**3) + sl[i + 1] * h * (u**3 - u**2)
def step_(t, K):
    """hand or boot: K = (leaves, lands, where, lift, back); it rests in between"""
    at, up = np.array(K[0][2], float), 0.
    for a, b_, to, lift, out in K[1:]:
        if t >= b_: at = np.array(to, float); continue
        if t > a: u = (t - a) / (b_ - a); w = sm(0, 1, u); up = np.sin(np.pi * u); at = at * (1 - w) + np.array(to, float) * w + np.array([0, lift, -out]) * up ** .6
        break
    return at, up
def over(t):
    q = pose(END); I = {k: np.eye(3) for k in ORDER}; p = Pose(I, [0, 0, 0]); rg = lambda a, x: list(U * a + [x, .018 + .087, -.10]); at0 = {k: q.at(k) for k in ('foot_l', 'foot_r', 'hand_l', 'hand_r')}; c = q.on('pelvis', P0['pelvis'])
    p.p = keyed(t, [(0, *c), (.4, 0, c[1] + .20, c[2] + .05), (.8, 0, c[1] + .58, c[2] + .10), (1.12, .02, 2.02, .20), (1.42, .03, 2.13, .80), (1.66, .02, 2.10, 1.34), (1.84, .01, 1.93, 1.68), (2.1, 0, DECK_ + .86, 1.92)])
    lean = keyed(t, [(0, LEAN * .95 + .07), (.4, .42), (.8, .78), (1.12, 1.22), (1.40, 1.12), (1.66, .62), (1.84, .42), (2.1, .16)])[0]; p.turn(rot(X, lean * .75), BODY); p.turn(rot(X, lean * .3), below('spine_02')); p.fk()
    s0 = {k: at0[k] for k in at0}; feet = dict(_l=[(0, 0, s0['foot_l'], 0, 0), (.02, .38, rg(.52, .115), .04, .16), (.78, 1.12, rg(1.16, .115), .04, .16), (1.24, 1.38, (.13, SILL + .20, .20), 0, .04), (1.38, 1.60, (.13, SILL + .17, 1.62), .06, .0), (1.60, 1.82, (.13, DECK_ + .10, 1.88), .0, -.06)], _r=[(0, 0, s0['foot_r'], 0, 0), (.40, .74, rg(.84, -.115), .04, .16), (.94, 1.12, (-.13, SILL + .20, .20), 0, .06), (1.12, 1.34, (-.13, SILL + .10, .84), .04, 0), (1.60, 1.84, (-.13, SILL + .17, 1.66), .05, 0), (1.84, 2.04, (-.14, DECK_ + .10, 1.98), 0, -.12)])
    for s, sg in ('_l', 1), ('_r', -1):
        a, up = step_(t, feet[s]); flat = rot(Y, sg * .16) @ rot(X, .02 + .22 * up)
        for k in 'foot', 'ball': p.R[k + s] = flat
        leg(p, s, a, pole=(sg * .3, 0, 1))
    p.open = {}
    for s, sg, a, b_, off in ('_l', 1, .18, .46, 1.12), ('_r', -1, .52, .80, 1.24):
        w = sm(a, b_, t); L0 = np.c_[np.eye(3), q.at('hand' + s)]; r0 = q.R['hand' + s]; L = np.c_[np.eye(3), [sg * .27, SILL + .012, EDGE + .30]]; R1, to1 = fist(s, [sg * .1, .12, 1], [-sg, 0, .1], [0, .034, 0], L); w1 = R1 @ P0['hand' + s] + to1; R = mix(r0, R1, w); wr = q.at('hand' + s) * (1 - w) + w1 * w + np.array([0, .13, -.10]) * np.sin(np.pi * w); go = sm(off, off + .34, t); blade = p.R['clavicle' + s].copy(); arm(p, s, R, wr - R @ P0['hand' + s], (sg * .8, -.6, -.5)); free_ = p.copy().fk()
        if go > 0: p.R['clavicle' + s] = mix(p.R['clavicle' + s], blade, sm(0, .45, go)); p.fk()
        if go > 0:   # the arm leaves the stone and hangs, half bent, before him
            R2 = p.R['spine_03'] @ rot(X, -.9) @ swing(P0['hand' + s] - P0['lowerarm' + s], [sg * .25, -.75, .6]); w2 = p.at('spine_03') + np.array([sg * .27, -.12, .34]); R = mix(R, R2, go); wr = wr * (1 - go) + w2 * go + np.array([0, .10, 0]) * np.sin(np.pi * go); arm(p, s, R, wr - R @ P0['hand' + s], (sg * .8, -.8, -.4))
        p.open[s] = max(sm(a, a + .08, t) * .9, 0)
    face(p, (0, -.1 + .42 * (1 - sm(0, .7, t)), 1), 0, .8); c = p.on('spine_03', np.array([0, 1.27, -.235])); s3 = p.R['spine_03']; p.rifle = gun(s3 @ nrm(np.array([.42, 1, 0])), s3 @ np.array([0, 0, -1.]), c); return p
def skin(W, m):
    d = open(f'{view.PUB}film_{m}.bin', 'rb').read(); k = struct.unpack('<I', d[:4])[0]; L = json.loads(d[4:4 + k])[0]; g = lambda t, x, n: np.frombuffer(d, t, L['verts'] * n, 4 + k + L[x]).reshape(-1, n); P, Bn, Nn, S = g('<f4', 'P', 3).astype(float), g('u1', 'B', 4), g('i1', 'N', 4), g('u1', 'S', 4); way_ = g('<i2', 'H', 4)[:, :3] / 32767 * .16 if 'H' in L else 0
    ok = np.isin(Bn[:, 3], (0, 1)); hand = np.isin(Bn[:, 0], (8, 12)); o = []
    for w in W:
        q = P.copy(); h = np.where(Bn[:, 0] < 10, w[0, 1, 0], w[0, 0, 1])[:, None]; op = np.where(Bn[:, 0] < 10, w[0, 1, 3], w[0, 0, 3])[:, None]; D = np.c_[Nn[:, 3], S[:, 2].astype(int) - 128, S[:, 3].astype(int) - 128] / 127 * .12; q = q + way_ * h * (1 - op) + D * op * hand[:, None]; q = np.c_[q, np.ones(len(q))]; t = Bn[:, 2:3] / 255; o.append((np.einsum('vij,vj->vi', w[Bn[:, 0]], q) * t + np.einsum('vij,vj->vi', w[Bn[:, 1]], q) * (1 - t))[ok])
    return np.array(o), Bn[ok]
def deep(W, f, m='a'):
    """how far his body, by bone, lies in rungs and rails, mm"""
    V, Bn = skin(W, m); out = {}
    for i, v in enumerate(V):
        a, n = v @ U, v @ N; ph = 2 * f[i]; j = (a - .20) / GAP + ph; d = np.where(np.abs(v[:, 0]) < HALF, R_ - np.hypot((j - np.round(j)) * GAP, n), -1); r = np.minimum(.035 - np.abs(n), .025 - np.abs(np.abs(v[:, 0]) - HALF)); d = np.maximum(d, r)
        for q in np.unique(Bn[:, 0]): out.setdefault(NAMES[q], []).append(d[Bn[:, 0] == q].max() * 1000)
    return {k: (round(max(x), 1), int(np.argmax(x))) for k, x in out.items() if max(x) > .5}
if __name__ == '__main__':
    K = {}; W = rows(**K); f = np.arange(33) / 32; print('arms or legs too short by', round(max(short), 3)); [print(m, deep(W[:32], f, m)) for m in 'abc']
    if OUT:
        I = Image = view.Image; S = 420; im = Image.new('RGB', (S * 6, S * 2))
        for i in range(6):
            for l, az in enumerate((1.57, 2.7)):
                w = W[i * 32 // 6]; pic = view.draw(w, az, S, .05, (0, 1, .15), 2.1); D = view.ImageDraw.Draw(pic); fv = np.array([np.sin(az) * np.cos(.05), np.sin(.05), np.cos(az) * np.cos(.05)]); r = nrm(np.cross([0, 1, 0], fv)); u = np.cross(fv, r); xy = lambda a: (S / 2 + (np.array(a) - [0, 1, .15]) @ r * S / 2.1, S / 2 - (np.array(a) - [0, 1, .15]) @ u * S / 2.1)
                for j in range(-2, 9): q = U * (.20 + GAP * j - 2 * GAP * i / 6); D.line([xy(q + [-HALF, 0, 0]), xy(q + [HALF, 0, 0])], (200, 120, 40), 6)
                for x in (-HALF, HALF): D.line([xy(U * -.4 + [x, 0, 0]), xy(U * 2.6 + [x, 0, 0])], (150, 90, 30), 5)
                im.paste(pic, (i * S, l * S))
        im.save(OUT)
    short.clear(); W2 = crossing(); print('over: too short by', round(max(short), 3)); [print(m, deep2(W2, m)) for m in 'abc']
    if OUT:
        im = Image.new('RGB', (S * 8, S))
        for i in range(8):
            pic = view.draw(W2[14 + i * 7], float(__import__('os').environ.get('AZ', 1.57)), S, .02, (0, 1.6, .9), 3.0); D = view.ImageDraw.Draw(pic); xy = lambda y, z: (S / 2 - (z - .9) * S / 3., S / 2 - (y - 1.6) * S / 3.); D.line([xy(-.3, EDGE), xy(SILL, EDGE), xy(SILL, BACK_), xy(DECK_, BACK_), xy(DECK_, 2.4)], (180, 60, 40), 3); D.line([xy(*(U * -.4)[1:]), xy(*(U * 1.61)[1:])], (150, 90, 30), 3); im.paste(pic, (i * S, 0))
        im.save(OUT.replace('.png', '2.png'))
    C = H['clips']   # both lie in the middle of the file: written over in place, other movements come after them
    for q, w in ('Ladder', W), ('Over', W2): assert C[q]['n'] == len(w); M[C[q]['at']:C[q]['at'] + len(w)] = w
    j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(F, 'wb').write(struct.pack('<I', len(j)) + j + M.astype('<f2').tobytes())
