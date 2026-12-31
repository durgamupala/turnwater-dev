"""men on horseback, a file of their own: ride.py film_moves.bin OUT.bin [SHEET.png]  makes Ride (reins in the left hand, rifle upright in the right), RideF, RideL, RideB (aims ahead, to his left, back over his left shoulder), RideHit.
The seat is .85 over the feet of a standing man, so he keeps the height of one; the horse is .70 wide at the knees. One round is one gallop of the horse, 0.4167 s."""
import sys; DEST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open('carry.py').read().split('OPEN = {}')[0]; exec(src)
N, T = 13, .4167; SEAT = .85
def sit(p, k, lean, twist=0.):
    """k = 0..1 through the gallop: he goes with it"""
    s = np.sin(k * 2 * np.pi); c = np.cos(k * 2 * np.pi); p.R['pelvis'] = rot(Y, twist * .16) @ rot(X, lean * .5 + .05 * s); p.p = np.array([0, SEAT + .125 + .012 * c, -.02 + .015 * s])
    for i, q in enumerate(('spine_01', 'spine_02', 'spine_03')): p.R[q] = rot(Y, twist * (.35, .6, .85)[i]) @ rot(X, lean * (.7, .9, 1)[i] + .05 * np.sin(k * 2 * np.pi - .5 * i)) if twist or not p.keep else mix(p.R[q], rot(X, lean), .3 * (2 - i))
    for s_ in '_l', '_r':
        g = 1 if s_ == '_l' else -1; p.fk(); f = rot(Y, g * .30) @ rot(X, -.12); p.R['foot' + s_] = p.R['ball' + s_] = f; p.fk(); leg(p, s_, (g * .455, .20 + .02 * s, .03), (g * .9, .25, 1.)); p.R['foot' + s_] = p.R['ball' + s_] = f; p.fk()
def reins(p, k): s = np.sin(k * 2 * np.pi); arm(p, '_l', *fist('_l', [0, -.15, 1], [0, 1, .1], (0, 0, 0), np.c_[np.eye(3), [.05, 1.16 + .02 * s, .40 + .04 * s]]), (1, -.6, -.5))
def ride(k):
    p = A0.copy(); p.keep = False; s = np.sin(k * 2 * np.pi)
    for q in ORDER: p.R[q] = np.eye(3)
    sit(p, k, .24); p.fk()
    for e, g in ('_l', 1), ('_r', -1): p.R['clavicle' + e] = p.R['spine_03'].copy()
    p.fk(); face(p, (0, -.04, 1)); p.rifle = gun((-.10, 1, .22), (0, -.2, 1), (-.33, 1.24 + .015 * s, .30)); arm(p, '_r', *fist('_r', [.25, .1, 1], [0, 0, 1], (0, -.015, -.02), p.rifle), (-1, -.7, -.5)); reins(p, k); return p
def aims(tw):
    def f(k):
        """the rifle at the shoulder, turned by tw; both hands on it, the horse finds its way"""
        p = A0.copy(); p.keep = False; s = np.sin(k * 2 * np.pi); d0 = nrm(A0.rifle[:, 2] * [1, 0, 1]); a = np.arctan2(d0[0], d0[2]); chest = tw + .75   # he stands half sideways behind it, as when he aims on foot
        up = {q: p.R[q].copy() for q in UPPER}; ch0 = A0.at('spine_03').copy(); S = rot(Y, tw - a); sit(p, k, .10, 0.)
        want = S @ up['spine_03']; base = p.R['pelvis'].copy()
        for i, q in enumerate(('spine_01', 'spine_02', 'spine_03')): p.R[q] = mix(base, want, (.33, .68, 1)[i])
        for q in UPPER:
            if not q.startswith('spine'): p.R[q] = S @ up[q]
        p.fk(); g = p.at('spine_03'); L = A0.rifle; p.rifle = np.c_[S @ L[:, :3], S @ (L[:, 3] - ch0) + g]; return p
    return f
def hit(k):
    p = ride(k); q = nrm(np.array([.0, 1., 0])); a = -.65 * np.sin(min(1, k * 1.3) * np.pi / 2); piv = p.p.copy()
    for b, w in ('spine_01', .4), ('spine_02', .7), ('spine_03', 1), ('neck_01', 1.1), ('Head', 1.2), ('clavicle_l', 1), ('clavicle_r', 1), ('upperarm_l', 1), ('lowerarm_l', 1), ('hand_l', 1), ('upperarm_r', 1), ('lowerarm_r', 1), ('hand_r', 1): p.R[b] = rot(X, a * w) @ p.R[b]
    o = p.at('hand_r').copy(); r0 = p.R['hand_r']; p.fk(); return p
P, c = poses('AimA'); A0 = P[0]; R = []
for n, f, loop in ('Ride', ride, True), ('RideF', aims(0), True), ('RideL', aims(1.45), True), ('RideB', aims(2.35), True), ('RideHit', hit, False):
    W = []
    for i in range(N): p = f(i / (N - 1)); w = row(p); w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3] = w[0, 1, 3] = 0; W.append(w)
    print(n, 'short by', round(max(0, getattr(p, 'reach', 0)), 3), 'ankles', p.at('foot_l').round(2), p.at('foot_r').round(2), 'muzzle way', p.rifle[:, 2].round(2)); R.append((n, np.array(W), loop))
if PIC:
    S = 420; Image = view.Image; im = Image.new('RGB', (S * 5, S * len(R)))
    for l, (n, W, _) in enumerate(R):
        for i, az in enumerate((1.57, 0, -1.57, .7, 3.14)): im.paste(view.draw(W[3], az, S, .05, (0, 1.0, .1), 2.2), (i * S, l * S))
    im.save(PIC)
C, M2, at = {}, [], 0
for n, W, l in R: C[n] = dict(at=at, n=len(W), dur=T if l else .5, loop=l, stride=0); at += len(W); M2.append(W)
h = dict(rows=at, clips=C); j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(DEST, "wb").write(struct.pack('<I', len(j)) + j + np.concatenate(M2).astype('<f2').tobytes()); print(at, 'rows')
