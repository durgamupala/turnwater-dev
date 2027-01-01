"""people who lie in a bed, a file of their own: bed.py film_moves.bin OUT.bin [SHEET.png]  makes Abed (on the back, arms along the sides, breathing, now and then the head turns).
He lies on y = 0, his middle in the middle of the clip, his head towards -z."""
import sys; DEST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open('carry.py').read().split('OPEN = {}')[0]; exec(src)
N, T = 25, 7.0
def abed(k):
    s = np.sin(k * 2 * np.pi); p = A0.copy(); p.keep = False
    for q in ORDER: p.R[q] = np.eye(3)
    for e in '_l', '_r': p.R['clavicle' + e] = np.eye(3)
    p.p = P0['pelvis'].copy() if 'pelvis' in P0 else np.array([0, .95, 0.]); p.fk()
    face(p, (.22 * np.sin(k * 2 * np.pi), .10, 1))
    for s_, g in ('_l', 1), ('_r', -1):
        p.fk(); leg(p, s_, (g * .10, P0['foot' + s_][1] + .012, -.01), (g * .1, .5, 1.)); p.R['foot' + s_] = p.R['ball' + s_] = rot(Y, g * .30) @ rot(X, .55); p.fk()
    for s_, g in ('_l', 1), ('_r', -1): flat(s_, (g * .265, .80, .045), (0, -1, .05), (-g, 0, 0), p, (g * .8, 0, -.5))
    L = rot(X, -np.pi / 2)
    if not np.allclose(L @ np.array([0, 1, 0]), [0, 0, -1]): L = L.T
    for q in p.R: p.R[q] = L @ p.R[q]
    p.p = L @ p.p + np.array([0, .125, .86]); p.fk(); return p
P, c = poses('AimA'); A0 = P[0]; W = []
for i in range(N): p = abed(i / (N - 1)); w = row(p); w[0, 0, 1] = w[0, 1, 0] = 1; w[0, 0, 3] = w[0, 1, 3] = 1; W.append(w)
print({q: p.at(q).round(2).tolist() for q in ('pelvis', 'Head', 'foot_l', 'ball_l', 'hand_l', 'hand_r')})
W = np.array(W)
if PIC:
    S = 420; im = view.Image.new('RGB', (S * 4, S))
    for i, (az, el) in enumerate(((1.57, .05), (0, .05), (.8, .5), (0, 1.3))): im.paste(view.draw(W[3], az, S, el, (0, .2, 0), 2.1), (i * S, 0))
    im.save(PIC)
h = dict(rows=len(W), clips=dict(Abed=dict(at=0, n=N, dur=T, loop=True, stride=0))); j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(DEST, "wb").write(struct.pack('<I', len(j)) + j + W.astype('<f2').tobytes()); print(len(W), 'rows')
