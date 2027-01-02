"""up onto something as high as his waist or his chest, without a ladder (a breastwork, a wagon, a window sill, the edge of a trench): mantle.py DANCE.bin [OUT.png]  puts 'Up1' (1.0 m) and 'Up15' (1.5 m)
at the end of that file, before nothing and after 'Land'. Both begin and end in the crouch in which 'Over' ends and 'Land' begins (rifle on his back): so 'Land' backwards, 'Up1', 'Land' is the whole way from standing to standing.
Origin: the spot he stands on below; the edge lies EDGE before it; he ends FAR further on and as much higher. Run after land.py (game/src/first/climbers.ts: hop)"""
import sys; DST, PIC_ = sys.argv[1], (sys.argv + [None])[2]; sys.argv = ['land.py', DST]
src = open('land.py').read(); exec(src.split("fl = lambda")[0]); EDGE2, FAR = .45, .95; PIC = PIC_
def up(t, h, T):
    u = t / T; p = a.copy() if hasattr(a, 'copy') else a; p.fk() if hasattr(p, 'fk') else None; A = a; x0, y0, z0 = A.p; end = np.array([0, h, FAR]); mid = h + .30
    p.R = {q: A.R[q].copy() for q in ORDER}; p.p = keyed(u, [(0, x0, y0, z0), (.10, x0, y0 - .07, z0 + .02), (.34, x0, max(y0 + .22, mid - .22), z0 + .10), (.52, x0, mid + .10, .30), (.74, x0, h + y0 + .03, z0 + FAR - .16), (1, x0, h + y0, z0 + FAR)])
    lean = keyed(u, [(0, 0), (.10, .10), (.34, .12), (.52, .62), (.74, .34), (1, 0)])[0]; p.turn(rot(X, lean), BODY); p.turn(rot(X, -.35 * lean), below('spine_03')); p.fk()
    fl_, fr = A.at('foot_l'), A.at('foot_r'); hang = lambda f, dy: [f[0], dy, -.02]
    K = dict(_l=[(0, 0, fl_, 0, 0), (.16, .44, hang(fl_, max(.34, h - .30)), 0, .04), (.44, .66, fl_ + end, .30, .0)], _r=[(0, 0, fr, 0, 0), (.20, .56, hang(fr, h - .28), 0, .06), (.60, .86, fr + end, .30, .0)])
    for s, sg in ('_l', 1), ('_r', -1):
        q, lift = step_(u, K[s]); w = np.clip(lift, 0, 1)
        for k in 'foot', 'ball': p.R[k + s] = rot(X, .35 * w) @ A.R[k + s]
        R_f = {k: p.R[k + s] for k in ('foot', 'ball')}; p.fk(); leg(p, s, q, pole=(sg * .28, 0, 1))
        for k in 'foot', 'ball': p.R[k + s] = R_f[k]
        p.fk()
    p.open = {}
    for s, sg, t0, t1, t2, t3 in ('_l', 1, .08, .28, .60, .90), ('_r', -1, .12, .32, .70, .97):
        on, off = sm(t0, t1, u), sm(t2, t3, u); L = np.c_[np.eye(3), [sg * .25, h + .012, EDGE2 + .10]]; R1, to1 = fist(s, [sg * .1, .12, 1], [-sg, 0, .1], [0, .034, 0], L); w1 = R1 @ P0['hand' + s] + to1; Ra = p.R['hand' + s] if on < 1 or off > 0 else R1
        wa = A.at('hand' + s) + (np.array([0, 0, 0]) if off == 0 else end); R = mix(mix(A.R['hand' + s], R1, on), A.R['hand' + s], off); w = (A.at('hand' + s) * (1 - on) + w1 * on) * (1 - off) + wa * off + np.array([0, .10, -.05]) * np.sin(np.pi * on) + np.array([0, .06, 0]) * np.sin(np.pi * off)
        if 0 < u < 1: arm(p, s, R, w - R @ P0['hand' + s], (sg * .8, -.6, -.5))
        p.open[s] = on * (1 - off) * .9
    p.rifle = A.rifle.copy(); p.rifle[:, :3] = p.R['spine_03'] @ A.R['spine_03'].T @ A.rifle[:, :3]; p.rifle[:, 3] = p.at('spine_03') + p.R['spine_03'] @ A.R['spine_03'].T @ (A.rifle[:, 3] - A.at('spine_03')); return p
NEW = {}
for name, h, T in ('Up1', 1.0, 1.15), ('Up15', 1.5, 1.4):
    n = round(T * 30) + 1; W = []
    for i in range(n): p = up(T * i / (n - 1), h, T); w = row(p); w[0] = a0[0]; w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3], w[0, 1, 3] = p.open['_r'], p.open['_l']; w[B['spark']] = a0[B['spark']]; W.append(w)
    W = np.array(W); W[0] = a0.copy(); W[0][1:, :, 3] += O; W[-1] = a0.copy(); W[-1][1:, :, 3] += O + [0, h, FAR]; J3 = np.einsum('tqij,qj->tqi', np.array([[w[B[q]][:, :3] for q in ORDER] for w in W]), np.array([P0[q] for q in ORDER])) + np.array([[w[B[q]][:, 3] for q in ORDER] for w in W]); d3 = np.linalg.norm(np.diff(J3, axis=0), axis=2); print(name, 'a joint goes at most', round(float(d3.max()), 3), 'm a picture', ORDER[int(d3.max(0).argmax())], int(d3.max(1).argmax()))
    V, Bn = skin(W, 'a'); deep_ = {}
    for i, v in enumerate(V):
        d = np.minimum(h - v[:, 1], v[:, 2] - EDGE2); d = np.maximum(d, -v[:, 1] * (v[:, 2] < EDGE2))
        for q in np.unique(Bn[:, 0]): deep_.setdefault(NAMES[q], []).append(d[Bn[:, 0] == q].max() * 1000)
    print('  in the thing, mm:', {k: (round(float(max(x))), int(np.argmax(x))) for k, x in deep_.items() if max(x) > 12}); NEW[name] = (W, T)
d = open(DST, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; h_ = json.loads(d[4:4 + k]); m = np.frombuffer(d, '<f2', h_['rows'] * 300, 4 + k).reshape(-1, 25, 3, 4)
for q in 'Up1', 'Up15':
    if q in h_['clips']: m = m[:min(len(m), h_['clips'].pop(q)['at'])]
for q, (W, T) in NEW.items(): h_['clips'][q] = dict(at=len(m), n=len(W), dur=T, loop=False, stride=0); m = np.concatenate([m, W])
h_['rows'] = len(m); j = json.dumps(h_).encode(); j += b' ' * (-len(j) % 4); open(DST, 'wb').write(struct.pack('<I', len(j)) + j + m.astype('<f2').tobytes())
if PIC:
    S = 260; im = view.Image.new('RGB', (S * 9, S * 4))
    for l, (q, az) in enumerate((('Up1', 1.57), ('Up1', .6), ('Up15', 1.57), ('Up15', .6))):
        W = NEW[q][0]; h = 1. if q == 'Up1' else 1.5
        for i in range(9):
            pic = view.draw(W[round(i * (len(W) - 1) / 8)], az, S, .02, (0, 1.3, .45), 3.0)
            if az == 1.57: D = view.ImageDraw.Draw(pic); xy = lambda y, z: (S / 2 - (z - .45) * S / 3., S / 2 - (y - 1.3) * S / 3.); D.line([xy(0, -1), xy(0, EDGE2), xy(h, EDGE2), xy(h, 2)], (180, 60, 40), 2)
            im.paste(pic, (i * S, l * S))
    im.save(PIC)
