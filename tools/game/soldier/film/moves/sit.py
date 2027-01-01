"""people who sit on a bench, a file of their own: sit.py film_moves.bin OUT.bin [SHEET.png]  makes Sit (hands on the thighs, breathing, the head a little down) and SitUp (looks up at whoever spoke).
The seat is .46 high; the middle of the clip is the middle of his seat, his feet stand .42 in front of it."""
import sys; DEST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open('carry.py').read().split('OPEN = {}')[0]; exec(src)
N, T = 17, 4.2; SEAT = .46
def sit(up):
    def f(k):
        s = np.sin(k * 2 * np.pi); p = A0.copy(); p.keep = False
        for q in ORDER: p.R[q] = np.eye(3)
        lean = .10 * (1 - up); p.R['pelvis'] = rot(X, -.06); p.p = np.array([0, SEAT + .135, 0.])
        for q, w in ('spine_01', .5), ('spine_02', 1.), ('spine_03', 1.35): p.R[q] = rot(X, lean * w + .012 * s)
        for e in '_l', '_r': p.R['clavicle' + e] = p.R['spine_03'].copy()
        p.fk(); face(p, (0, -.42 * (1 - up) + .22 * up + .01 * s, 1))
        for s_, g in ('_l', 1), ('_r', -1):
            R = rot(Y, g * .12); p.R['foot' + s_] = p.R['ball' + s_] = R; p.fk(); leg(p, s_, (g * .125, P0['foot' + s_][1], .40), (g * .12, .55, 1.)); p.R['foot' + s_] = p.R['ball' + s_] = R; p.fk()
        for s_, g in ('_l', 1), ('_r', -1): flat(s_, (g * .125, SEAT + .190, .27), (-g * .25, -.10, 1), (0, -1, 0), p, (g * .8, -.4, -.9))
        return p
    return f
P, c = poses('AimA'); A0 = P[0]; R = []
for n, f in ('Sit', sit(0)), ('SitUp', sit(1)):
    W = []
    for i in range(N): p = f(i / (N - 1)); w = row(p); w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3] = w[0, 1, 3] = 1; W.append(w)
    print(n, 'short by', round(max(0, getattr(p, 'reach', 0)), 3), 'ankles', p.at('foot_l').round(2), 'hand', p.at('hand_l').round(2), 'head', p.at('Head').round(2)); R.append((n, np.array(W), True))
if PIC:
    S = 420; Image = view.Image; im = Image.new('RGB', (S * 5, S * len(R)))
    for l, (n, W, _) in enumerate(R):
        for i, az in enumerate((1.57, 0, -1.57, .7, 3.14)): im.paste(view.draw(W[3], az, S, .05, (0, .7, .1), 1.7), (i * S, l * S))
    im.save(PIC)
C, M2, at = {}, [], 0
for n, W, l in R: C[n] = dict(at=at, n=len(W), dur=T, loop=l, stride=0); at += len(W); M2.append(W)
h = dict(rows=at, clips=C); j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(DEST, "wb").write(struct.pack('<I', len(j)) + j + np.concatenate(M2).astype('<f2').tobytes()); print(at, 'rows')
