"""The right elbow of everybody who aims standing. In the recordings it lay before his chest: from behind he had no right arm, only a round shoulder (Raju, 2 Jan, his own man in mission 2).
Shoulder and wrist stay where they are; the elbow swings round the line between them, out to the side and a little down, as somebody holds a rifle who was taught to.
python3 tools/game/soldier/film/elbowout.py : changes AimA to AimD and FireA to FireD in game/public/next/film_moves.bin, once (marked in the header). Then run runaim.py"""
import json, struct, sys, numpy as np
P = 'game/public/next/film_moves.bin'; d = open(P, 'rb').read(); n = struct.unpack('<I', d[:4])[0]; H = json.loads(d[4:4 + n]); N = H['rows']
if H.get('elbow'): sys.exit('already done')
F = np.frombuffer(d, '<f2', N * 300, 4 + n).reshape(N, 25, 3, 4).astype(float)
def joint(M, a, b): D = M[:, a] - M[:, b]; return np.linalg.lstsq(D[:, :, :3].reshape(-1, 3), -D[:, :, 3].reshape(-1), rcond=None)[0]
S, E, W = joint(F, 10, 9), joint(F, 11, 10), joint(F, 12, 11); print('shoulder', S.round(3), 'elbow', E.round(3), 'wrist', W.round(3)); at = lambda M, j: M[:, :3] @ j + M[:, 3]
for k, c in H['clips'].items():
    if k not in ('AimA', 'AimB', 'AimC', 'AimD', 'FireA', 'FireB', 'FireC', 'FireD'): continue
    A = []
    for i in range(c['at'], c['at'] + c['n']):
        M = F[i]; s, e, w = at(M[10], S), at(M[10], E), at(M[12], W); ax = (w - s) / np.linalg.norm(w - s); z = M[23][:, 2]; z = z / np.linalg.norm(z); up = np.array([0, 1, 0.]); right = np.cross(z, up); right /= np.linalg.norm(right)
        per = lambda v: (lambda q: q / np.linalg.norm(q))(v - ax * (v @ ax)); a, b = per(e - s), per(right * np.cos(.7) - up * np.sin(.7)); t = np.arctan2(np.cross(a, b) @ ax, a @ b); A.append(np.degrees(t)); t = np.clip(t, -1.0, 1.0); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        for b_, f in ((10, 1.0), (11, 1.0)):
            R = np.eye(3) + np.sin(t * f) * K + (1 - np.cos(t * f)) * K @ K; M[b_][:, :3] = R @ M[b_][:, :3]; M[b_][:, 3] = R @ (M[b_][:, 3] - s) + s
    print(k, 'swung by', np.round(A[::6]))
H['elbow'] = 1; w = np.array(F, '<f2'); j = json.dumps(H, separators=(',', ':')).encode(); j += b' ' * (-(4 + len(j)) % 8); open(P, 'wb').write(struct.pack('<I', len(j)) + j + w.tobytes())
