"""no shoulder blade is pulled out of its place: shoulder.py MOVES.bin [LIMIT degrees]
Where a hand had to hold something out of reach, arm() in rig.py let the shoulder go with it, as far as it liked: up to 97 degrees, and the coat tore open (Raju, 2 Jan).
Here every movement of the file is gone through: a blade turns LIMIT degrees at most against the chest, and a hand that then doesn't reach slides back along the rifle towards him until it does.
Run it after any tool that adds a movement; it changes nothing that is right already."""
import sys, json, struct, numpy as np
src = open('carry.py').read().split('OPEN = {}')[0]; LIM = float((sys.argv + [34])[2]) if len(sys.argv) > 2 else 34.; sys.argv = sys.argv[:2]; exec(src)
def vec(R):
    a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); return a, nrm(np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) + 1e-12)
def about(a, k): K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
done = {}; OUT_ = dict(Stab=(.75, -.45, .55))   # his elbow goes round his chest, not through it
for k, c in H['clips'].items():
    if k.startswith(('Down', 'Fall', 'Late')) and k != 'DownPull' or k == 'Over': continue   # Over was made and looked at by hand
    R_ = M[c['at']:c['at'] + c['n'], :, :, :3]; most = {s: max(vec(a_.T @ b_)[0] for a_, b_ in zip(R_[:, B['spine_03']], R_[:, B['clavicle' + s]])) for s in ('_l', '_r')}
    for i in range(c['at'], c['at'] + c['n']):
        W = M[i]; p = Pose({q: svd(W[B[q]][:, :3]) for q in ORDER}, W[B['pelvis']][:, :3] @ P0['pelvis'] + W[B['pelvis']][:, 3]); p.fk(); touched = False
        for s in ('_l', '_r'):
            ch = p.R['spine_03']; a, ax = vec(ch.T @ p.R['clavicle' + s]); lim = np.radians(LIM)
            if most[s] < np.radians(48) or a <= lim + .01 and k not in OUT_: continue
            soft = lim * (1 - .0) ; el = p.at('lowerarm' + s).copy(); S0 = p.at('upperarm' + s).copy(); w0 = p.at('hand' + s).copy(); R = p.R['hand' + s].copy()
            p.R['clavicle' + s] = ch @ about(min(a, soft), ax); p.fk(); S = p.at('upperarm' + s); L = (np.linalg.norm(P0['lowerarm' + s] - P0['upperarm' + s]) + np.linalg.norm(P0['hand' + s] - P0['lowerarm' + s])) * .975; w = w0.copy(); off = 0
            if np.linalg.norm(w - S) > L:
                u = W[B['rifle']][:, 2]; u = u / (np.linalg.norm(u) or 1); g = w - S; h = g @ u; rest = L * L - (g @ g - h * h)
                if rest > 0: t = -h + np.sign(h) * np.sqrt(rest); w = w + u * t; off = abs(t)
                if rest <= 0 or off > .30: w = S + nrm(w0 - S) * L; off = np.linalg.norm(w - w0)
            arm(p, s, R, w - R @ P0['hand' + s], OUT_.get(k, nrm(el - S0) + 1e-6)); d = done.setdefault(k + s, [0, 0, 0]); d[0] = max(d[0], np.degrees(a)); d[1] = max(d[1], off); d[2] += 1; touched = True
        if touched:
            for q in ORDER[6:14]: M[i, B[q]] = p.C[q]
for k, (a, o, m) in done.items(): print(f'{k:14s} blade {a:4.0f} degrees in {m:3d} pictures, hand moved by {o * 100:4.1f} cm at most')
j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(F, 'wb').write(struct.pack('<I', len(j)) + j + M.astype('<f2').tobytes())
