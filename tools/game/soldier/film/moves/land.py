"""over the wall and on his feet: land.py DANCE.bin [OUT.png]  puts the movement 'Land' at the end of that file (again, if it is there). From the last picture of 'Over' (crouched, rifle on his back)
to the first of 'Guard' (upright, rifle before him): before, both happened between two pictures. Run after dance.py and ladder.py. Its origin is the spot he stands on"""
import sys; DST, PIC = sys.argv[1], (sys.argv + [None])[2]; sys.argv = ['ladder.py', '/home/user/turnwater-dev/game/public/next/film_moves.bin']
exec(open('ladder.py').read().split("if __name__ ==")[0]); C = H['clips']; T = .5; N = 15
def quat(R): w = np.sqrt(max(0, 1 + np.trace(R))) / 2; return np.array([w, *((np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])) / (4 * max(w, 1e-4)))])
def slerp(A, D, u):
    d = D @ A.T; an = np.arccos(np.clip((np.trace(d) - 1) / 2, -1, 1)); ax = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]); return rot(nrm(ax), an * u) @ A if an > 1e-4 else A
def load(w, off=(0, 0, 0)):
    p = Pose({q: w[B[q]][:, :3].copy() for q in ORDER}, [0, 0, 0]); p.p = w[B['pelvis']][:, :3] @ P0['pelvis'] + w[B['pelvis']][:, 3] + off; base = Pose({q: np.eye(3) for q in ORDER}, [0, 0, 0]); base.fk(); p.fk(); p.p = p.p - (p.at('pelvis') - p.p); p.fk(); r = w[B['rifle']].copy(); r[:, 3] += off; p.rifle = r; return p
a0, b0 = M[C['Over']['at'] + C['Over']['n'] - 1], M[C['Guard']['at']]; O = np.array([0, -DECK_, -1.93]); a, b_ = load(a0, O), load(b0)
err = max(np.abs(a.at(q) - (a0[B[q]][:, :3] @ P0[q] + a0[B[q]][:, 3] + O)).max() for q in ORDER); print('read back to', round(float(err), 4)); print('feet', a.at('foot_l').round(2), a.at('foot_r').round(2), '->', b_.at('foot_l').round(2), b_.at('foot_r').round(2))
fl = lambda p, q: (np.eye(3) if q == 'pelvis' else p.R[UP[q]].T) @ p.R[q]
W = []; cen = np.array([0, .25, .0])
for i in range(N + 1):
    t = i / N; u = sm(0, 1, t); R = {}
    for q in ORDER: l = slerp(fl(a, q), fl(b_, q), u); R[q] = l if q == 'pelvis' else R[UP[q]] @ l
    p = Pose(R, [0, 0, 0]); p.p = a.p * (1 - u) + b_.p * u; p.fk()
    for s, t0, t1 in ('_l', .05, .5), ('_r', .45, .95):
        v = sm(t0, t1, t); F = slerp(a.R['foot' + s], b_.R['foot' + s], v); Bl = slerp(a.R['ball' + s], b_.R['ball' + s], v); to = a.at('foot' + s) * (1 - v) + b_.at('foot' + s) * v + [0, .07 * np.sin(np.pi * v), 0]; p.R['foot' + s] = F; p.R['ball' + s] = Bl; p.fk(); leg(p, s, to, (.2 if s == '_l' else -.2, 0, 1)) if 0 < t < 1 else None; p.R['foot' + s] = F; p.R['ball' + s] = Bl; p.fk()
    # the rifle swings round his right side, and both hands close on it
    g = sm(.12, .8, t); ra, rb = a.rifle, b_.rifle; c0 = np.array([0, 1.27, 0]); G = np.zeros((3, 4)); G[:, :3] = slerp(ra[:, :3], rb[:, :3], g); ca, cb = ra[:, :3] @ c0 + ra[:, 3], rb[:, :3] @ c0 + rb[:, 3]; mid = np.array([-.42, .0, .05]) * np.sin(np.pi * g); G[:, 3] = ca * (1 - g) + cb * g + mid - G[:, :3] @ c0; p.rifle = G
    for s, t0, t1 in ('_r', .25, .62), ('_l', .45, .9):
        v = sm(t0, t1, t); h = rb[:, :3].T @ b_.R['hand' + s]; wr = rb[:, :3].T @ (b_.at('hand' + s) - rb[:, 3]); HR = slerp(p.R['hand' + s], G[:, :3] @ h, v); to = p.at('hand' + s) * (1 - v) + (G[:, :3] @ wr + G[:, 3]) * v
        if 0 < t < 1 and v > 0: arm(p, s, HR, to - HR @ P0['hand' + s], ((.8 if s == '_l' else -.8), -1, -.35))
    w = row(p); w[0] = a0[0] * (1 - u) + b0[0] * u; w[B['spark']] = b0[B['spark']]; W.append(a0 * 1. if False else w)
W = np.array(W); W[-1] = b0; step = np.abs(np.diff(np.einsum('tqij,qj->tqi', np.array([[w[B[q]][:, :3] for q in ORDER] for w in W]), np.array([P0[q] for q in ORDER])) + np.array([[w[B[q]][:, 3] for q in ORDER] for w in W]), axis=0)); print('a joint goes at most', round(float(step.max()), 3), 'm a picture', ORDER[int(step.max((0, 2)).argmax())]); 
d = open(DST, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; h = json.loads(d[4:4 + k]); m = np.frombuffer(d, '<f2', h['rows'] * 300, 4 + k).reshape(-1, 25, 3, 4)
if 'Land' in h['clips']: m = m[:h['clips'].pop('Land')['at']]
h['clips']['Land'] = dict(at=len(m), n=len(W), dur=T, loop=False, stride=0); h['rows'] = len(m) + len(W); j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(DST, 'wb').write(struct.pack('<I', len(j)) + j + np.concatenate([m, W]).astype('<f2').tobytes())
if PIC:
    S = 300; im = view.Image.new('RGB', (S * 8, S * 2))
    for l, az in enumerate((1.57, .5)):
        for i in range(8): im.paste(view.draw(W[round(i * N / 7)], az, S, .05, (0, .95, 0), 2.1), (i * S, l * S))
    im.save(PIC)
