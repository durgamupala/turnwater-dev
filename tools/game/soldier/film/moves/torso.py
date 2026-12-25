"""how thick the three dressed men are, by height and by side: torso.npy (rest pose, 2 cm steps from 0.70 m, 36 sides). Again after every change of the bodies"""
import struct, json, os
import numpy as np
from fit import B
T = np.zeros((36, 36))
for m in 'abc':
    d = open(os.path.join(os.path.dirname(os.environ['ARMY']), f'film_{m}.bin'), 'rb').read(); n = struct.unpack('<I', d[:4])[0]; h = json.loads(d[4:4 + n])[0]; b = d[4 + n:]; v = h['verts']
    P = np.frombuffer(b, '<f4', v * 3, h['P']).reshape(-1, 3); Q = np.frombuffer(b, 'u1', v * 4, h['B']).reshape(-1, 4)
    k = (Q[:, 3] == 0) & np.isin(Q[:, 0], [B[q] for q in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'thigh_l', 'thigh_r')]) & (P[:, 1] > .7) & (P[:, 1] < 1.419); P = P[k]
    print(m, [(round(y, 2), round(float(P[abs(P[:, 1] - y) < .04][:, 2].max()), 3)) for y in np.arange(.75, 1.42, .1)])
    for x, y, z in P: i, j = int((y - .70) / .02), int((np.arctan2(x, z) + np.pi) / (2 * np.pi) * 36) % 36; T[i, j] = max(T[i, j], np.hypot(x, z))
for _ in range(3): T = np.array([[T[i, j] or max(T[max(i - 1, 0), j], T[min(i + 1, 35), j], T[i, j - 1], T[i, (j + 1) % 36]) for j in range(36)] for i in range(36)])
np.save('torso.npy', T); print((T[::3, 18] * 100).round())
