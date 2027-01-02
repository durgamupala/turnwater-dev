"""people at a ball, a file of their own: dance.py film_moves.bin OUT.bin [SHEET.png]  makes Waltz, Clap, Fiddle, Tray, Bow.
Waltz: the other one stands 2 x PALM in front (times his size) and is half a round ahead; they hold each other by both hands, palm on palm, on the plane half way. Fingertip to fingertip with straight arms looked like two sleepwalkers (Raju, 2 Jan).
REACH in src/first/m42/plan.ts is PALM for all figures.
One round = two bars. What is to his left is to her right, so the same movement half a round later fits it: side(t + T/2) = -side(t)."""
import sys; DEST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open('carry.py').read().split('OPEN = {}')[0]; exec(src)
PALM, SKIN = .375, .018   # the middle of his palm before him; from there to its skin
P, c = poses('AimA'); A0 = P[0]
def base(lean=0., y=.0, x=0., turn=0., bow=0.):
    p = A0.copy(); p.keep = False
    for q in ORDER: p.R[q] = np.eye(3)
    p.p = P0['pelvis'] + np.array([x, y, 0]); p.R['pelvis'] = rot(Y, turn) @ rot(X, lean * .4 + bow * .55)
    for q, w in ('spine_01', .6), ('spine_02', .9), ('spine_03', 1.): p.R[q] = rot(Y, turn) @ rot(X, lean * w + bow * (.55 + .5 * w))
    for e in '_l', '_r': p.R['clavicle' + e] = p.R['spine_03'].copy()
    return p.fk()
def stand(p, L=(0, 0, 0), R=(0, 0, 0), toe=.14, wide=.0):
    for s, g, o in ('_l', 1, L), ('_r', -1, R):
        tip = o[3] if len(o) > 3 else 0; T = rot(Y, g * toe) @ rot(X, tip); p.R['foot' + s] = p.R['ball' + s] = T; p.fk(); f = P0['foot' + s]; leg(p, s, (f[0] + g * wide + o[0], f[1] + o[1], f[2] + o[2]), (g * .10, 0, 1.)); p.R['foot' + s] = T; p.R['ball' + s] = rot(Y, g * toe); p.fk()
def hang(p, s, out=.10, fwd=.06):
    g = 1 if s == '_l' else -1; h = p.at('upperarm' + s); flat(s, (h[0] + g * out, h[1] - .60, h[2] + fwd), (g * .05, -1, .12), (-g, 0, .05), p, (g * .5, -.2, -1))
tau = 2 * np.pi; up = lambda a, b, x: float(sm(a, b, x))
def waltz(k):
    """bar one to his left, bar two back to his right: down on one, up on two and three"""
    b = (k * 2) % 1; sway = .085 * np.sin(tau * k); rise = -.035 + .030 * (.5 - .5 * np.cos(tau * b)); p = base(.025, rise, sway, .05 * np.sin(tau * k))
    def foot(ph):   # one foot: stands, then travels while it is lifted. ph = 0..1 over the round, it moves in the first third
        u = np.clip(ph / .26, 0, 1); return up(0, 1, u), np.sin(np.pi * u) * .034 if 0 < u < 1 else 0
    # left foot goes out at the beginning of bar one and comes back in bar two's second beat; the right one the other way round
    def side(k): a, h = foot(k % 1); z, j = foot((k + .36) % 1 if k % 1 > .64 else 0) ; return (.085 * (a if k % 1 < .64 else 1 - z), h + j)
    l, hl = side(k); r, hr = side(k + .5); stand(p, (l, hl, 0, .5 * hl * 4), (-r, hr, 0, .5 * hr * 4), .12)
    # they hold each other by both hands, elbows bent: his left palm up under her right one, his right one on top of her left. The same hold fits both
    sd = .035 * np.sin(tau * k); y = 1.16 + .018 * np.cos(tau * 2 * k)
    for s, g, n in ('_l', 1, 1), ('_r', -1, -1): flat(s, (g * .235 + sd, y, PALM), (-g * .22, .10 * n, 1), (0, n, 0), p, (g * .75, -1, -.30))
    face(p, (.10 * np.sin(tau * k), .02, 1)); return p
def clap(k):
    s_ = .5 - .5 * np.cos(tau * k); p = base(0, 0, 0); stand(p); w = .135 * (1 - s_) + .0
    for s, g in ('_l', 1), ('_r', -1): flat(s, (g * (SKIN + w), 1.20, .36), (g * .10, .75, .8), (-g, 0, 0), p, (g * .8, -1, -.3))
    face(p, (0, -.04, 1)); return p
VIOLIN = np.array([.13, 1.455, .12]); ALONG_ = nrm(np.array([.52, -.10, 1.]))   # its chin end, and where its neck points
def fiddle(k):
    a = np.sin(tau * k); p = base(.0, 0, .01 * a, .03 * a); stand(p, wide=.04); face(p, (.30, -.10, 1), .08)
    flat('_l', VIOLIN + ALONG_ * .40 + [.015, -.055, .0], (.25, .55, .75), (-.6, .55, -.3), p, (.5, -1, -.1))
    flat('_r', VIOLIN + ALONG_ * .20 + [-.25 - .10 * a, .03 + .03 * a, .06], (.85, -.30, .55), (.2, -1, .1), p, (-1, -.5, .1)); return p
def tray(k):
    s_ = np.sin(tau * k); p = base(.0, 0, 0, .0); stand(p); flat('_l', (.27, 1.30 + .004 * s_, .30), (.45, .05, 1), (0, 1, 0), p, (.7, -1, -.4)); hang(p, '_r'); face(p, (.06 * s_, 0, 1)); return p
def bow(k):
    b = up(0, .38, k) * (1 - up(.62, 1, k)); p = base(0, -.02 * b, 0, 0, .55 * b); stand(p); hang(p, '_l', .10, .06 - .10 * b); flat('_r', p.on('spine_03', P0['spine_03'] + [-.02, -.02, .19]), (1, .12, 0), (0, 0, -1), p, (-.8, -.9, .1)); face(p, (0, -.75 * b - .02, 1)); return p
def still(k):
    """one who waits for a dance: weight from one leg to the other, one hand in the other"""
    s_ = np.sin(tau * k); p = base(0, -.012, .022 * s_, .03 * s_); stand(p, wide=.02); flat('_l', (.012, 1.06, .320), (-.9, -.25, .25), (0, 0, -1), p, (.9, -.5, -.6)); flat('_r', (-.012, 1.06, .360), (.9, -.25, .25), (0, 0, -1), p, (-.9, -.5, -.6)); face(p, (.25 * np.sin(tau * k), -.02, 1)); return p
def glide(k):
    """in a wide gown one walks with small steps under it, one hand in the other before it"""
    t = tau * k; p = base(.02, -.02 + .008 * np.cos(2 * t), .012 * np.sin(t), .03 * np.sin(t)); st = .11
    def foot(u): u %= 1; return (st - 2 * st * u * 2, 0, 0) if u < .5 else (-st + 2 * st * up(0, 1, (u - .5) * 2), .03 * np.sin(np.pi * (u - .5) * 2), 0)
    a, b = foot(k), foot(k + .5); stand(p, (0, a[1], a[0], 0), (0, b[1], b[0], 0), .08); flat('_l', (.012, 1.06, .320), (-.9, -.25, .25), (0, 0, -1), p, (.9, -.5, -.6)); flat('_r', (-.012, 1.06, .360), (.9, -.25, .25), (0, 0, -1), p, (-.9, -.5, -.6)); face(p, (.04 * np.sin(t), -.02, 1)); return p
def greet(k):
    """a wave with an empty hand: the forearm swings, the other arm hangs"""
    a = np.sin(tau * k); p = base(0, -.006, .012, -.05); stand(p); hang(p, '_l'); flat('_r', (-.34 - .09 * a, 1.72 - .012 * a * a, .20), (-.28 * a, 1, .08), (0, -.08, 1), p, (-.9, -.9, .1)); face(p, (-.10, .03, 1)); return p
def rest(k):
    """down on his right knee with nothing in his hands: one lies on the other knee, one hangs"""
    a = np.sin(tau * k); drop = P0['pelvis'][1] - .555; p = base(.16 + .015 * a, -drop, 0, 0); f = P0['foot_l']
    for s, o, tip in ('_l', (.03, f[1], .33), 0), ('_r', (-.02, .125, -.44), 1.05):
        g = 1 if s == '_l' else -1; T = rot(Y, g * .10) @ rot(X, tip); p.R['foot' + s] = T; p.R['ball' + s] = rot(Y, g * .10); p.fk(); leg(p, s, (P0['foot' + s][0] + o[0], o[1], o[2]), (g * .12, .25 if g > 0 else -.35, 1.)); p.R['foot' + s] = T; p.R['ball' + s] = rot(Y, g * .10); p.fk()
    kn = p.at('calf_l'); flat('_l', kn + np.array([.0, .085, -.02]), (-.15, -.35, 1), (0, -1, -.25), p, (.9, -.5, -.3)); hang(p, '_r', .09, .10); face(p, (.10 * np.sin(tau * k), -.10, 1)); return p
LIST = [('Waltz', waltz, 24, 3.6, True), ('Clap', clap, 8, .62, True), ('Fiddle', fiddle, 12, 1.2, True), ('Tray', tray, 6, 3.4, True), ('Bow', bow, 16, 2.2, False), ('Wait', still, 12, 5.2, True), ('Glide', glide, 12, .5, True), ('Greet', greet, 12, .85, True), ('Rest', rest, 8, 4.6, True)]; R = []
for n, f, N, T, l in LIST:
    W = []
    for i in range(N + 1): p = f(i / N); p.rifle = A0.rifle; w = row(p); w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3] = w[0, 1, 3] = .72 if n == 'Waltz' else .95; W.append(w)
    print(n, 'short by', round(max(0, getattr(p, 'reach', 0)), 3), 'palm', p.at('hand_l').round(2), 'wrist', round(bend(p, '_l')), round(bend(p, '_r'))); R.append((n, np.array(W), l, T))
V = {}
for m in ('adam', 'victor', 'rosa', 'senior', 'tove', 'film_a'):
    F, Q, BN, _ = view.man(view.PUB + (m if m[0] == 'f' else 'folk_' + m) + '.bin'); ok = BN[:, 3] == 0; Q = np.c_[Q, np.ones(len(Q))][ok]; BN = BN[ok]; w = BN[:, 2:3] / 255.; W = R[0][1]; z = []; f = []; tips = []
    for M_ in W: q = np.einsum('vij,vj->vi', M_[BN[:, 0]], Q) * w + np.einsum('vij,vj->vi', M_[BN[:, 1]], Q) * (1 - w); hand = np.isin(BN[:, 0], [B['hand_l'], B['hand_r']]); z.append(q[hand, 2].max()); f.append(q[~hand, 2].max()); h = q[hand]; l = h[h[:, 0] > 0]; tips.append(l[l[:, 2].argmax()])
    print(m, 'REACH', np.round([min(z), max(z)], 4), 'rest of him', round(max(f), 3), 'tip', np.round(tips[0], 3), np.round(tips[12], 3))
if PIC:
    S = 330; Image = view.Image; im = Image.new('RGB', (S * 6, S * len(R)))
    for l, (n, W, _, _) in enumerate(R):
        for i, (az, q) in enumerate(((0, 0), (1.3, .15), (1.3, .5), (-.7, .3), (.5, .7), (0, .75))): im.paste(view.draw(W[int(q * (len(W) - 1))], az, S, .05, (0, .95, .1), 2.1), (i * S, l * S))
    im.save(PIC)
C, M2, at = {}, [], 0
for n, W, l, T in R: C[n] = dict(at=at, n=len(W), dur=T, loop=l, stride=.44 if n == 'Glide' else 0); at += len(W); M2.append(W)
h = dict(rows=at, clips=C); j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(DEST, "wb").write(struct.pack('<I', len(j)) + j + np.concatenate(M2).astype('<f2').tobytes()); print(at, 'rows')
