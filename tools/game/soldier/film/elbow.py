"""the sleeve at the elbow: elbow.py film_a.bin film_b.bin film_c.bin (in place, may be run again)
Upper arm and forearm met on one hard line; with the arm fully bent the cloth beside it was pulled out 12 cm into a flat wedge. Now the bend is shared over 16 cm of sleeve."""
import sys, json, struct, numpy as np
ELBOW, HALF = .393, .08
for f in sys.argv[1:]:
    d = bytearray(open(f, 'rb').read()); k = struct.unpack('<I', d[:4])[0]; n = 0
    for L in json.loads(bytes(d[4:4 + k])):
        a = 4 + k; v = L['verts']; P = np.frombuffer(d, '<f4', v * 3, a + L['P']).reshape(-1, 3); B = np.frombuffer(d, 'u1', v * 4, a + L['B']).reshape(-1, 4).copy()
        for g, u, w in ((1, 6, 7), (-1, 10, 11)):
            x = P[:, 0] * g; m = np.isin(B[:, 0], (u, w)) & np.isin(B[:, 1], (u, w)) & (np.abs(x - ELBOW) < HALF + .06); t = np.clip((x - ELBOW + HALF) / (2 * HALF), 0, 1); t = t * t * (3 - 2 * t); B[m, 0] = u; B[m, 1] = w; B[m, 2] = np.round(255 * (1 - t[m])); n += m.sum()
        d[a + L['B']:a + L['B'] + v * 4] = B.tobytes()
    open(f, 'wb').write(d); print(f, n, 'points')
