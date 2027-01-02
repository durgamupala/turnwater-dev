"""Walking and running with the rifle at the shoulder: the legs and hips of a recorded walk or run, and from the waist up the man who stands and aims.
Until 2 Jan he carried the gun low while he moved, and bent over by 40 degrees to bring it down to the line of the shot; it swung with every step, so that the shot often didn't come.
python3 tools/game/soldier/film/runaim.py : writes the clips AimRun and AimWalk into game/public/next/film_moves.bin (written anew each time it runs)"""
import json, struct, sys, numpy as np
P = 'game/public/next/'; SPINE = {2: 1, 3: 2, 4: 3}; UP = [0] + list(range(2, 15)) + [23, 24]
def read(f):
    d = open(P + f, 'rb').read(); n = struct.unpack('<I', d[:4])[0]; return json.loads(d[4:4 + n]), d, 4 + n
def rows(d, o, n): return np.frombuffer(d, '<f2', n * 25 * 12, o).reshape(n, 25, 3, 4).astype(float)
def quat(R):
    w, v = np.linalg.eigh(np.array([[R[0, 0] - R[1, 1] - R[2, 2], R[1, 0] + R[0, 1], R[2, 0] + R[0, 2], R[2, 1] - R[1, 2]], [R[1, 0] + R[0, 1], R[1, 1] - R[0, 0] - R[2, 2], R[2, 1] + R[1, 2], R[0, 2] - R[2, 0]], [R[2, 0] + R[0, 2], R[2, 1] + R[1, 2], R[2, 2] - R[0, 0] - R[1, 1], R[1, 0] - R[0, 1]], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3); return v[:, -1]
def mat(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def mix(A, B, k):
    a, b = quat(A), quat(B); b = b if a @ b > 0 else -b; c = min(1, a @ b); t = np.arccos(c); q = a if t < 1e-4 else (np.sin((1 - k) * t) * a + np.sin(k * t) * b) / np.sin(t); return mat(q / np.linalg.norm(q))
def joint(M, a, b): D = M[:, a] - M[:, b]; return np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]
H, D, O = read('film_moves.bin'); A, AD, AO = read('army.bin')
if 'AimRun' in H['clips']: keep = H['clips'].pop('AimRun')['at']; H['clips'].pop('AimWalk', None); H['rows'] = keep
F = rows(D, O, H['rows']); G = rows(AD, AO + A['pose'], A['rows']); J = {b: joint(F, b, p) for b, p in SPINE.items()}; print('joints', {b: j.round(3).tolist() for b, j in J.items()})
aim = F[H['clips']['AimA']['at'] + 25]; yaw = lambda R: np.degrees(np.arctan2(R[0, 2], R[2, 2])); print('aiming: hips', yaw(aim[1]).round(), 'waist', [yaw(aim[b]).round() for b in (2, 3, 4)], 'rifle', yaw(aim[23]).round())
new = []
for name, src, bob in (('AimRun', 'Jog', 0.55), ('AimWalk', 'Advance', 0.8)):
    c = A['clips'][src]; L = G[c['at']:c['at'] + c['n']]; out = L.copy(); print(name, c, 'hips', np.round([yaw(r[1]) for r in L[::4]]))
    top = []
    for r in L: # where his chest would be if the waist bent by itself from these hips to that aim
        hip = r[1]; M = {1: hip}
        for b, k in ((2, 0.34), (3, 0.67), (4, 1.0)): R = mix(hip[:, :3], aim[4][:, :3], k) if b < 4 else aim[4][:, :3]; p = M[SPINE[b]]; t = p[:, :3] @ J[b] + p[:, 3]; M[b] = np.c_[R, t - R @ J[b]]
        top.append(M)
    T = np.array([m[4][:, 3] - aim[4][:, 3] for m in top]); mean = T.mean(0); print('  chest goes up and down', (T[:, 1].max() - T[:, 1].min()).round(3), 'm, shift', mean.round(3))
    for i, m in enumerate(top):
        calm = (mean + (T[i] - mean) * bob) - T[i] # arms and eyes ride calmer than the hips: the waist takes the rest, a little in each of its parts
        for b, k in ((2, 0.34), (3, 0.67), (4, 1.0)): out[i, b] = m[b]; out[i, b][:, 3] += calm * k
        d = out[i, 4][:, 3] - aim[4][:, 3]
        for b in UP:
            if b in SPINE: continue
            out[i, b] = aim[b]
            if b: out[i, b][:, 3] = aim[b][:, 3] + d
    H['clips'][name] = {**c, 'at': H['rows'] + sum(len(n) for n in new)}; new.append(out)
F = np.concatenate([F, *new]); H['rows'] = len(F); w = np.array(F, '<f2')
j = json.dumps(H, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 8)
open(P + 'film_moves.bin', 'wb').write(struct.pack('<I', len(j)) + j + w.tobytes()); print('rows', H['rows'])
