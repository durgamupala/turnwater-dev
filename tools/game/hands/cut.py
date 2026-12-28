"""rig.npz -> hand.npz: the left hand with 7 cm of forearm, middle and fine mesh, in the frame of the wrist of the T pose:
x to the fingers, y up (back of the hand), z forward (thumb). Metres. It keeps the loose pose it was modelled in; `flat` holds the turns that make it flat."""
import numpy as np, sys
SRC, OUT = sys.argv[1:3]; d = np.load(SRC); N = np.load(sys.argv[3], allow_pickle=True)
wj = [j.split('/')[-1] for j in d['wj']]; J = [j.split('/')[-1] for j in d['joints']]; B = {n: d['bind'][i].T for i, n in enumerate(J)}   # columns
tn = [str(x) for x in N['t_pose_world__v0.2.0__joint_names']]; T = {n: N['t_pose_world__v0.2.0'][i] for i, n in enumerate(tn)}
W = B['LeftHand']; R = W[:3, :3] / np.linalg.norm(W[:3, :3], axis=0); Q = T['LeftHand'] @ R.T   # world of the A pose -> T pose
F = ['LeftHand'] + [f'LeftHand{f}{i}' for f in ('Thumb',) for i in ('1', '2', '3', 'End')] + [f'LeftHand{f}{i}' for f in ('Index', 'Middle', 'Ring', 'Pinky') for i in ('1', '2', '3', '4', 'End')]
at = {n: Q @ (B[n][:3, 3] - W[:3, 3]) / 100 for n in F}
flat = {n: T[n] @ (Q @ (B[n][:3, :3] / np.linalg.norm(B[n][:3, :3], axis=0))).T for n in F}   # turn of each bone from as modelled to flat
print({n: (at[n].round(4).tolist(), np.degrees(np.arccos(np.clip((np.trace(flat[n]) - 1) / 2, -1, 1))).round()) for n in F})
out = dict(names=np.array(F), at=np.array([at[n] for n in F]), flat=np.array([flat[n] for n in F]))
from scipy.spatial import cKDTree
for k, n in (('mid', 'c_skin_mid'), ('hi', 'c_fullBody_hi')):
    P = (d[n + '_P'] - W[:3, 3]) @ Q.T / 100
    if k == 'mid': JI, JW, PM = d[n + '_J'], d[n + '_W'], P
    else: i = cKDTree(PM).query(P)[1]; JI, JW = JI[i], JW[i]
    arm = [i for i, x in enumerate(wj) if x.startswith(('LeftHand', 'LeftForeArm'))]; own = (JW * np.isin(JI, arm)).sum(1) > .5; keep = own & (P[:, 0] > -.075) & (np.linalg.norm(P[:, 1:], axis=1) < .13)
    c = d[n + '_c']; ix = d[n + '_i']; st = np.concatenate([[0], np.cumsum(c)]); assert (c == 4).all() or True; f = [ix[st[a]:st[a + 1]] for a in range(len(c)) if keep[ix[st[a]:st[a + 1]]].all()]; f = np.array([q if len(q) == 4 else [*q, q[-1]] for q in f]); u = np.unique(f); m = -np.ones(len(P), int); m[u] = np.arange(len(u))
    out[k + 'P'] = P[u]; out[k + 'F'] = m[f]
    if k == 'mid':
        G = np.zeros((len(u), len(F) + 1))
        for a in range(JI.shape[1]):
            for b, (j, w) in enumerate(zip(JI[u, a], JW[u, a])):
                x = wj[j]; G[b, F.index(x) if x in F else len(F)] += w
        out['W'] = G / G.sum(1, keepdims=True)
    print(k, len(u), len(f), P[u].min(0).round(3), P[u].max(0).round(3))
np.savez(OUT, **out)
