"""harvest work, a file of its own: mow.py film_moves.bin OUT.bin [SHEET.png]  makes Mow (scythe: right hand on the lower handle, left on the upper one, from right to left just over the ground, 1.6 s) and Beat (a wet sack in both hands, 0.95 s).
What he holds is drawn in the rifle's frame: the scythe's pole runs along +z, 1.12 m on from the right hand, its blade along +x; the sack hangs along +z."""
import sys; DEST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = [sys.argv[0], sys.argv[1]]
src = open('carry.py').read().split('OPEN = {}')[0]; exec(src)
def body(lean, tw, dip, dz=0., dx=0.):
    p = A0.copy()
    for q in ORDER: p.R[q] = np.eye(3)
    p.R['pelvis'] = rot(Y, tw * .35) @ rot(X, lean * .35); p.p = P0['pelvis'] + [dx, -.05 - dip, dz]
    for i, q in enumerate(('spine_01', 'spine_02', 'spine_03')): p.R[q] = rot(Y, tw * (.55, .78, 1)[i]) @ rot(X, lean * (.6, .85, 1)[i])
    p.fk()
    for s, g, z in ('_l', 1, .20), ('_r', -1, -.14):
        f = rot(Y, g * .34); p.R['foot' + s] = p.R['ball' + s] = f; p.fk(); a = P0['foot' + s].copy(); leg(p, s, (g * .215, a[1], z), (g * .35, .1, 1.)); p.R['foot' + s] = p.R['ball' + s] = f; p.fk(); p.R['clavicle' + s] = p.R['spine_03'].copy()
    p.fk(); return p
def mow(k):
    a = -np.cos(k * 2 * np.pi); a = np.sign(a) * abs(a) ** .85; back = k > .5; tw = .62 * a; p = body(.34, tw, .03 + .02 * np.cos(4 * np.pi * k), .02, .05 * a); R = rot(Y, tw * 1.15); up = (.05 if back else 0.) * np.sin((k - .5) * 2 * np.pi) if back else 0.
    d = R @ nrm(np.array([-.22, -.70, .68])); at = R @ np.array([-.10, .845, .47]) + [0, up, 0]; face(p, (.35 * np.sin(tw), -.55, 1), 0, .9); p.rifle = gun(d, Y, at)
    arm(p, '_r', *fist('_r', [0, .35, 1], [1, 0, 0], (0, 0, 0), p.rifle) if 0 else fist('_r', [.2, 1, 0], [0, 0, -1], (0, 0, 0), p.rifle), (-1, -.5, -.5)); arm(p, '_l', *fist('_l', [-.2, 1, 0], [0, 0, -1], (0, 0, -.46), p.rifle), (1, -.4, -.2)); return p
def beat(k):
    u = sm(.0, .42, k) * (1 - sm(.46, .66, k)); hit = sm(.46, .66, k) * (1 - sm(.80, 1., k)); p = body(.16 - .20 * u + .42 * hit, -.10 * u + .05 * hit, .02 + .09 * hit, .02 * u + .04 * hit); y = 1.02 + .66 * u - .20 * hit; z = .38 - .10 * u + .16 * hit; an = -.9 + 2.5 * u - .15 * hit
    d = np.array([0, np.sin(an), np.cos(an)]); p.rifle = gun(d, (0, np.cos(an), -np.sin(an)), (0, y, z)); face(p, (0, -.35, 1), 0, .9)
    arm(p, '_r', *fist('_r', [.1, .5, 1] if 0 else [.3, 1, 0], [0, 0, 1], (-.035, 0, 0), p.rifle), (-1, -.6, -.3)); arm(p, '_l', *fist('_l', [-.3, 1, 0], [0, 0, 1], (.035, 0, -.09), p.rifle), (1, -.6, -.3)); return p
P, c = poses('IdleA'); A0 = P[0]; R = []
for n, f, N, T in ('Mow', mow, 33, 1.6), ('Beat', beat, 25, .95):
    W = [row(f(i / (N - 1))) for i in range(N)]; print(n, 'short by', [round(getattr(f(i / 8), 'reach', 0), 3) for i in range(9)]); R.append((n, np.array(W), T))
if PIC:
    S = 420; Image = view.Image; im = Image.new('RGB', (S * 6, S * len(R)))
    for l, (n, W, _) in enumerate(R):
        for i in range(6): im.paste(view.draw(W[(i % 3) * (len(W) - 1) // 4 + (1 if n == 'Beat' and i % 3 == 2 else 0) * 3], (1.57, .3)[i // 3], S, .05, (0, 1.0, .1), 2.2), (i * S, l * S))
    im.save(PIC)
C, M2, at = {}, [], 0
for n, W, T in R: C[n] = dict(at=at, n=len(W), dur=T, loop=True, stride=0); at += len(W); M2.append(W)
j = json.dumps(dict(rows=at, clips=C)).encode(); j += b' ' * (-len(j) % 4); open(DEST, "wb").write(struct.pack('<I', len(j)) + j + np.concatenate(M2).astype('<f2').tobytes()); print(at, 'rows')
