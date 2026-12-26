"""every movement gets the grips of grips.py: regrip.py hands|moves IN OUT grips.npz [man]
hands: film_a.bin -> its hands lie round the rifle as in aiming; a second shape (H) has them as in carrying and thrusting
moves: film_moves.bin -> the rifle turned so that both ways of holding are natural, hands, wrists and elbows after it. The unused root bone of each row says which
shape: a.y right and b.x left hand carrying, a.w and b.w how far each hand is open (crowd.ts crowdPose)."""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WHAT, IN, OUT, GR = sys.argv[1:5]; MAN = (sys.argv + ['a'])[5]; sys.path[:0] = [HERE, HERE + '/..']; sys.argv = ['fit', HERE + '/../../../../game/public/next/army.bin']; import grips; from grips import J, B, nrm, rel, WAYS
g = np.load(GR)
def split(f): d = open(f, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; return json.loads(d[4:4 + k]), d[4 + k:]
def join(f, h, b): j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(f, 'wb').write(struct.pack('<I', len(j)) + j + bytes(b))
if WHAT == 'hands':
    from scipy.spatial import cKDTree
    H, b = split(IN); b = bytearray(b)
    for L in H:
        v = L['verts']; at = lambda t, k, n: np.frombuffer(b, t, n, L[k]).copy(); P = at('<f4', 'P', v * 3).reshape(-1, 3).astype(float); N = at('i1', 'N', v * 4).reshape(-1, 4); S = at('u1', 'S', v * 4).reshape(-1, 4); Bn = at('u1', 'B', v * 4).reshape(-1, 4); F = at('<u2', 'F', L['index']).reshape(-1, 3); D = np.c_[N[:, 3], S[:, 2].astype(int) - 128, S[:, 3].astype(int) - 128] / 127 * .12; way = np.zeros((v, 3)); P0 = P.copy(); hand = np.zeros(v, bool)
        for s, q in ('_l', 8), ('_r', 12):
            me = np.where(((Bn[:, 0] == q) | (Bn[:, 1] == q)) & (Bn[:, 0] != 23))[0]; d, i = cKDTree(g[f'{MAN}{s}_shut']).query(P[me]); ok = d < .012; print(len(me), 'points of the hand, not found', (~ok).sum(), 'furthest %.1f mm' % (d[ok].max() * 1000)); me, i = me[ok], i[ok]; P[me] += (g[f'{MAN}{s}_A'] - g[f'{MAN}{s}_shut'])[i]; way[me] = (g[f'{MAN}{s}_S'] - g[f'{MAN}{s}_A'])[i]; hand[me] = True
        D = np.where(hand[:, None], P0 + D - P, D); print('widest opening %.3f, other shape %.3f' % (np.abs(D).max(), np.abs(way).max())); n = np.zeros((v, 3)); T = P[F]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); _, w = np.unique(P.round(5), axis=0, return_inverse=True); w = w.ravel(); acc = np.zeros((w.max() + 1, 3))
        for c in range(3): np.add.at(acc, w[F[:, c]], fn)
        n = nrm(acc[w] + 1e-12); N[hand, :3] = np.round(n[hand] * 127); d8 = np.round(np.clip(D / .12, -1, 1) * 127).astype(int); N[:, 3] = d8[:, 0]; S[:, 2:] = d8[:, 1:] + 128
        for k, a in (('P', P.astype('<f4')), ('N', N), ('S', S)): b[L[k]:L[k] + a.nbytes] = a.tobytes()
        b.extend(b'\0' * (-len(b) % 4)); L['H'] = len(b); b.extend(np.c_[np.round(way / .16 * 32767), np.zeros(v)].astype('<i2').tobytes())
    join(OUT, H, b); sys.exit()
# ---- the movements
h, b = split(IN); C = h['clips']; M = np.frombuffer(b, '<f2', h['rows'] * 300).reshape(-1, 25, 3, 4).astype(float).copy(); hom = lambda p: np.r_[p, 1]; LEN = {s: (np.linalg.norm(J['lowerarm' + s] - J['upperarm' + s]), np.linalg.norm(J['hand' + s] - J['lowerarm' + s])) for s in ('_r', '_l')}
rz = lambda p: np.array([[np.cos(p), -np.sin(p), 0], [np.sin(p), np.cos(p), 0], [0, 0, 1.]]); svd = lambda m: (lambda u, s, v: u @ np.diag([1, 1, np.linalg.det(u @ v)]) @ v)(*np.linalg.svd(m)); mix = lambda a, b, w: svd(a * (1 - w) + b * w); sm = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
def swing(a, b): a, b = nrm(a), nrm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1 + c, 1e-6)
def slerp(a, b, w): from_ = a.T @ b; an = np.arccos(np.clip((np.trace(from_) - 1) / 2, -1, 1)); ax = np.array([from_[2, 1] - from_[1, 2], from_[0, 2] - from_[2, 0], from_[1, 0] - from_[0, 1]]); return a if an < 1e-6 else a @ grips.turn(ax, an * w, np.zeros(3))[:3, :3]
def lies(s, w): """hand turn and place in the rifle's axes; the same for all three men"""; return g[f'a{s}_{w}_R'], g[f'a{s}_{w}_o']
CARRY = np.radians(-45); starts = lambda n, *a: any(n.startswith(x) for x in a)
def copy(to, frm, shift): a, c = C[frm], C[to]; n = c['n'] - 1; i = (np.arange(c['n']) * (a['n'] - 1) / n + shift * (a['n'] - 1)) % (a['n'] - 1); M[c['at']:c['at'] + c['n']] = M[a['at'] + i.astype(int)] * (1 - (i % 1))[:, None, None, None] + M[a['at'] + i.astype(int) + 1] * (i % 1)[:, None, None, None]
copy('IdleB', 'IdleA', .37); copy('IdleC', 'IdleA', .71)
def palm(s, G, H): k = 1 if s == '_l' else -1; W = H[:, :3] @ (J['hand' + s] + [k * .078, -.022, 0]) + H[:, 3]; return G[:, :3].T @ (W - G[:, 3])
PUSH = np.load(os.environ['PUSH']) if os.environ.get('PUSH') else np.load(HERE + '/moves/push.npz')['push'].astype(float)   # push.py: out of his coat
STEEP = np.radians(26)
RISE, LATE = .12, .6   # rising from behind cover: how far the rifle swings out before him (m), when the hands change their hold
AIM = json.loads(os.environ.get('AIM', '[0.01, 0, 0.115]'))   # the butt in the hollow of the shoulder, not in the shoulder: to his right, up, forward (m)
rep = []
for name, c in C.items():
    if name == 'Hat': continue
    r = np.arange(c['at'], c['at'] + c['n']); n = len(r); O = M[r].copy(); G = O[:, 23].copy(); u = np.arange(n) / max(1, n - 1)
    aim = np.ones(n) if starts(name, 'Aim', 'Fire', 'HitB', 'HitF', 'DownF', 'DownT', 'DownB') else np.zeros(n)   # 1 = the way of aiming, 0 = of carrying and thrusting
    turned = np.ones(n) if starts(name, 'Run', 'Low', 'Idle', 'DownR', 'DownK') and name != 'LowLoad' else np.zeros(n)   # the rifle lies across him
    if starts(name, 'Rise', 'Raise'): aim = sm((u - .25) / .5); turned = 1 - sm(u / .8)
    loose = starts(name, 'Down'); between = np.sqrt(np.clip(4 * aim * (1 - aim), 0, 1))
    if loose: far = np.array([np.linalg.norm(palm('_l', G[i], O[i, 8]) - palm('_l', G[0], O[0, 8])) for i in range(n)]); far2 = np.array([np.linalg.norm(palm('_r', G[i], O[i, 12]) - palm('_r', G[0], O[0, 12])) for i in range(n)])
    turn_ = CARRY * turned * (1 - sm(u / .2) if loose else 1) + (np.pi / 2 if name == 'Throw' else 0)
    for i in range(n): G[i, :, :3] = G[i, :, :3] @ rz(turn_[i]); G[i, :, 3] += PUSH[r[i]] + G[i, :, :3] @ (np.array([-AIM[0], AIM[1], AIM[2]]) * aim[i] * (1 - sm(u[i] / .25) if loose else 1))
    if starts(name, 'Rise'):   # up from behind cover with the muzzle high; only when he looks over it does the rifle come down on it
        way = sm((u - .45) / .55); at, to = G[0].copy(), G[-1].copy(); w3 = np.stack([way, sm(u / .75), sm((u - .4) / .6)], 1); aim = sm((u - LATE) / .4)
        for i in range(n): G[i, :, :3] = slerp(at[:, :3], to[:, :3], way[i]); G[i, :, 3] = at[:, 3] * (1 - w3[i]) + to[:, 3] * w3[i] + [0, 0, RISE * np.sin(np.pi * u[i] ** 1.4) ** .7]
        between = np.sqrt(np.clip(4 * aim * (1 - aim), 0, 1))
    if name == 'LowLoad':   # behind cover he holds it steeper, or the barrel would lie across the bags; the hand at the bolt goes with it
        c_, s_ = np.cos(STEEP), np.sin(STEEP); X = np.array([[1, 0, 0], [0, c_, s_], [0, -s_, c_]])
        for i in range(n): at = G[i, :, 3].copy(); G[i, :, :3] = X @ G[i, :, :3]; O[i, 12, :, 3] = X @ (O[i, 12, :, 3] - at) + at; O[i, 12, :, :3] = X @ O[i, 12, :, :3]
    O[:, 23] = G
    for s, bh in ('_r', 12), ('_l', 8):
        k = 1 if s == '_l' else -1; a, bb = LEN[s]; A_, S_ = lies(s, 'A'), lies(s, 'S'); hold = np.ones(n)
        if loose: f = np.maximum.accumulate(far if s == '_l' else far2); hold = 1 - sm((f - .015) / .05)
        if s == '_r' and name in ('Throw', 'LowLoad', 'StandLoad'): hold[:] = 0
        if name in ('Aside', 'Pulled') and s == '_l': hold = 1 - sm((np.array([np.linalg.norm(palm(s, M[r[i], 23], M[r[i], 8])[:2]) for i in range(n)]) - .022) / .02); hold = np.convolve(np.pad(hold, 3, 'edge'), np.ones(7) / 7, 'valid')
        use = G; Su = np.array([O[i, B['upperarm' + s]] @ hom(J['upperarm' + s]) for i in range(n)]); El = np.array([O[i, B['lowerarm' + s]] @ hom(J['lowerarm' + s]) for i in range(n)]); wr0 = np.array([O[i, bh] @ hom(J['hand' + s]) for i in range(n)]); T, W = [], []
        for i in range(n): R = slerp(S_[0], A_[0], aim[i]); o = S_[1] * (1 - aim[i]) + A_[1] * aim[i]; T.append(use[i, :, :3] @ R); W.append(use[i, :, :3] @ o + use[i, :, 3])
        T, W = np.array(T), np.array(W); z = use[:, :, 2]; best = None
        for dz in sorted(np.arange(-.02 if aim.max() > .5 else -.10, .061, .01), key=abs) if s == '_l' else [0]:   # the left hand slides along the wood until his arm is long enough, but never against the magazine
            over = np.max((np.linalg.norm(W + z * dz - Su, axis=1) - (a + bb) * .995) * (hold > .5))
            if best is None or over < best[0] - .002: best = over, dz
            if over <= 0: break
        W = W + z * best[1] - np.array([t @ np.array([0, -1., 0]) for t in T]) * ((.034 if s == '_l' else .022) * between if starts(name, 'Rise', 'Raise') else .1 * hold * (1 - hold) if loose else 0 * hold)[:, None]   # while he takes the other hold, the hand comes a little off the wood
        if s == '_r' and name.endswith('Load'): wr0 = wr0 + PUSH[r] - use[:, :, 0] * .026   # beside the bolt, not in it
        W = wr0 * (1 - hold)[:, None] + W * hold[:, None]; T = np.array([slerp(O[i, bh, :, :3], T[i], hold[i]) for i in range(n)]); v = W - Su; d = np.linalg.norm(v, axis=1); short = d - (a + bb) * .995; d = np.minimum(d, (a + bb) * .995); uu = nrm(v); x = (a * a - bb * bb + d * d) / 2 / d; e = np.sqrt(np.maximum(0, a * a - x * x)); p = El - Su; p = nrm(p - (p * uu).sum(1)[:, None] * uu); q = np.cross(uu, p); fg, tm, pn = T @ np.array([k, 0, 0.]), T @ np.array([0, 0, 1.]), T @ np.array([0, -1., 0]); Ch = O[:, B['spine_03']]; sw = np.radians(np.arange(-90, 91, 6)); K = []
        for w in sw:
            E = Su + uu * x[:, None] + (np.cos(w) * p + np.sin(w) * q) * e[:, None]; fo = nrm(Su + uu * d[:, None] - E); fx = np.degrees(np.arctan2((fo * pn).sum(1), (fo * fg).sum(1))); dv = np.degrees(np.arctan2((fo * tm).sum(1), np.hypot((fo * pn).sum(1), (fo * fg).sum(1)))); el = np.einsum('nji,nj->ni', Ch[:, :, :3], E - Ch[:, :, 3]); K.append((np.abs(fx) / 55) ** 2 + (np.maximum(dv, 0) / 28) ** 2 + (np.maximum(-dv, 0) / 20) ** 2 + (w / np.radians(70)) ** 2 * .5 + 40 * np.maximum(0, .19 - k * el[:, 0]) + 20 * np.maximum(0, el[:, 1] - .42 - 1e3 * 0))
        K = np.array(K); per = 0; cost = K[:, 0].copy(); back = []; step = np.abs(sw[:, None] - sw[None]) * 8   # the elbow moves softly from picture to picture
        for i in range(1, n): t = cost[None] + step; j = t.argmin(1); back.append(j); cost = t[np.arange(len(sw)), j] + K[:, i]
        j = int(cost.argmin()); way = [j]
        for bk in back[::-1]: j = int(bk[j]); way.append(j)
        w = sw[np.array(way[::-1])]; loopy = c['loop']; w = np.convolve(np.pad(w, 4, 'wrap' if loopy else 'edge'), np.hanning(11)[1:-1] / np.hanning(11)[1:-1].sum(), 'valid') if n > 6 else w; w = w * (hold if not loose else sm(hold * 1.0)); E = Su + uu * x[:, None] + (np.cos(w)[:, None] * p + np.sin(w)[:, None] * q) * e[:, None]; We = Su + uu * d[:, None]; u0, r0 = J['lowerarm' + s] - J['upperarm' + s], J['hand' + s] - J['lowerarm' + s]
        for i in range(n):
            R = T[i]; ch = Ch[i, :, :3]; fore = swing(R @ r0, We[i] - E[i]) @ R; up = swing(ch @ u0, E[i] - Su[i]) @ ch; up = mix(up, swing(fore @ u0, E[i] - Su[i]) @ fore, .45); up = swing(up @ u0, E[i] - Su[i]) @ up; fore = mix(fore, swing(up @ r0, We[i] - E[i]) @ up, .35); fore = swing(fore @ r0, We[i] - E[i]) @ fore
            if hold[i] < 1 and (loose or hold[i] == 0): ou, of = O[i, B['upperarm' + s], :, :3], O[i, B['lowerarm' + s], :, :3]; up = mix(swing(ou @ u0, E[i] - Su[i]) @ ou, up, hold[i]); up = swing(up @ u0, E[i] - Su[i]) @ up; fore = mix(swing(of @ r0, We[i] - E[i]) @ of, fore, hold[i]); fore = swing(fore @ r0, We[i] - E[i]) @ fore
            for nm, R_, at in (('upperarm' + s, up, Su[i]), ('lowerarm' + s, fore, E[i]), ('hand' + s, R, We[i])): O[i, B[nm], :, :3] = R_; O[i, B[nm], :, 3] = at - R_ @ J[nm]
        fo = nrm(We - E); bend = np.degrees(np.arccos(np.clip((fo * fg).sum(1), -1, 1))); O[:, 0, :, :] = np.where(np.arange(1), 0, O[:, 0]) if False else O[:, 0]; regrip = between if starts(name, 'Rise', 'Raise') else 0; op = np.maximum(np.minimum(1, 2.5 * (1 - hold)), regrip * .8); op = op * (.45 if name in ('LowLoad', 'StandLoad', 'Throw') else 1)
        if s == '_r': O[:, 0, 0, 1] = 1 - aim; O[:, 0, 0, 3] = op
        else: O[:, 0, 1, 0] = 1 - aim; O[:, 0, 1, 3] = op
        rep.append('%-10s %s wrist %3.0f..%3.0f  elbow turned %4.0f..%4.0f  slide %5.2f  too short %5.1f cm' % (name, s, bend[hold > .5].min() if (hold > .5).any() else 0, bend[hold > .5].max() if (hold > .5).any() else 0, np.degrees(w.min()), np.degrees(w.max()), best[1], max(0, (short * hold).max() * 100)))
    M[r] = O
print('\n'.join(rep)); join(OUT, h, M.astype('<f2').tobytes())
