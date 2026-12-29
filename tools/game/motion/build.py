"""Recorded people -> one small file for the game (game/src/foot/motion.ts reads it).
   python3 build.py CMU_DIR STYLE_DIR OUT.bin
Every picture: 22 turns of joints seen from where the person faces (relative to the T pose, so it fits any body), the hips, how far the
person goes to the next picture, and which foot stands. 30 a second.
CMU_DIR: motions/<subject>/<clip>.npz of huggingface.co/datasets/kakakim/CMU-Mocap-SOMA (CMU Graphics Lab, free also for paid games, the
raw data may not be sold on). STYLE_DIR: Neutral_*.npz of seu-zuxing/100STYLE-SOMA (100STYLE by Ian Mason, CC BY 4.0: name him)."""
import sys, json, struct, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as R
import soma
CMU, STY, OUT = sys.argv[1:4]; FPS = 30
soma.rest(f'{STY}/FW.npz'); LEG = soma.REST['at'][soma.idx('LeftLeg')][1] - soma.REST['at'][soma.idx('LeftFoot')][1]
n16 = lambda a, b: [f'16_{i:02d}' for i in range(a, b)]
# (file, folder, first second, last second, kind, leg length beside the 100STYLE body)
SET = [(c, CMU, 0, 99, 'go', 0.96) for c in n16(11, 35) + n16(35, 47) + n16(47, 59) + ['16_08']]
SET += [('36_02', CMU, 0, 14, 'turn', 1.0), ('36_09', CMU, 0, 14, 'turn', 1.0)]
SET += [('ID', STY, 0, 15, 'idle', 1.05), ('SW', STY, 4, 22, 'side', 1.05), ('BW', STY, 4, 18, 'back', 1.05)]
def soft(x, s):
    n = min(len(x) - 1, int(s * 4)); a = 2 * x[0] - x[1:n + 1][::-1]; b = 2 * x[-1] - x[-n - 1:-1][::-1]
    return gaussian_filter1d(np.concatenate([a, x, b]), s, axis=0)[n:n + len(x)]
clips, Q, H, D, C = [], [], [], [], []
for name, d, t0, t1, kind, leg in SET:
    m = soma.load(f'{d}/{name}.npz'); st = int(round(m['fps'] / FPS)); a, b = int(t0 * m['fps']), int(t1 * m['fps'])
    G, T = m['G'][a:b], m['T'][a:b].copy(); X = soma.places(dict(G=G, T=T), leg); G, T, X = G[::st], T[::st], X[::st]; n = len(T)
    toes = X[:, [soma.idx('LeftToeBase'), soma.idx('RightToeBase')]]; heels = X[:, [soma.idx('LeftFoot'), soma.idx('RightFoot')]]
    ground = np.percentile(np.minimum(toes[:, 0, 1], toes[:, 1, 1]), 10); T[:, 1] -= ground - 0.022
    fw = G[:, 0, :, 2] + G[:, soma.idx('Chest'), :, 2]; yaw = np.unwrap(np.arctan2(fw[:, 0], fw[:, 2])); yaw = soft(yaw, 0.28 * FPS); P = np.stack([soft(T[:, i], 0.22 * FPS) for i in (0, 2)], 1)
    v = np.linalg.norm(np.diff(toes, axis=0, append=toes[-1:]), axis=2) * FPS; vh = np.linalg.norm(np.diff(heels, axis=0, append=heels[-1:]), axis=2) * FPS; sp = np.linalg.norm(np.gradient(P, axis=0), axis=1) * FPS
    lim = 0.5 + 0.28 * sp; on = (np.minimum(v, vh) < lim[:, None]) & (toes[:, :, 1] - ground < 0.07); on[-1] = on[-2]
    Y = R.from_rotvec(np.stack([0 * yaw, yaw, 0 * yaw], 1)).as_matrix(); L = np.einsum('nji,nkjl->nkil', Y, G[:, [soma.idx(k) for k in soma.KEEP]]); q = R.from_matrix(L.reshape(-1, 3, 3)).as_quat().reshape(n, 22, 4); q[q[..., 3] < 0] *= -1
    off = np.einsum('nji,nj->ni', Y, np.stack([T[:, 0] - P[:, 0], T[:, 1], T[:, 2] - P[:, 1]], 1)) / (LEG * leg)
    d2 = np.diff(P, axis=0, append=(2 * P[-1:] - P[-2:-1])); step = np.stack([d2[:, 0] * np.cos(yaw) - d2[:, 1] * np.sin(yaw), d2[:, 0] * np.sin(yaw) + d2[:, 1] * np.cos(yaw), np.diff(yaw, append=2 * yaw[-1] - yaw[-2])], 1); step[:, :2] /= LEG * leg
    clips.append(dict(name=name, kind=kind, at=sum(len(x) for x in Q), n=n)); Q.append(q); H.append(off); D.append(step); C.append(on[:, 0] * 1 + on[:, 1] * 2)
    print(name, kind, n, 'speed %.2f..%.2f' % (sp.min(), sp.max()), 'turn %.0f' % np.degrees(yaw[-1] - yaw[0]), 'stands L %.2f R %.2f' % (on[:, 0].mean(), on[:, 1].mean()), 'hip %.2f' % off[:, 1].mean())
Q, H, D, C = map(np.concatenate, (Q, H, D, C)); N = len(Q)
head = json.dumps(dict(fps=FPS, n=N, joints=soma.KEEP, clips=clips, thanks='CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (NSF EIA-0196217); 100STYLE, Ian Mason, CC BY 4.0'), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
with open(OUT, 'wb') as f:
    f.write(struct.pack('<I', len(head)) + head); f.write((Q * 32767).round().astype('<i2').tobytes()); f.write((np.concatenate([H, D * 10], 1) * 8192).round().clip(-32767, 32767).astype('<i2').tobytes()); f.write(C.astype('u1').tobytes())
print(N, 'pictures,', N / FPS, 's')
