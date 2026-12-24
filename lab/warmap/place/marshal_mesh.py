"""The Marshal is the game's own townsman without his suitcase: python marshal_mesh.py game/public/next/m_heavy.bin game/public/war/marshal.bin [look]. The case is the loose part tied to one hand; its triangles are folded away, nothing moves in the file."""
import sys, struct, json, numpy as np
d = bytearray(open(sys.argv[1], 'rb').read()); n = struct.unpack('<I', d[:4])[0]; L = json.loads(d[4:4 + n])
for l in L:
    a = 4 + n; P = np.frombuffer(d, 'f4', l['verts'] * 3, a + l['P']).reshape(-1, 3); B = np.frombuffer(d, 'u1', l['verts'] * 4, a + l['B']).reshape(-1, 4); F = np.frombuffer(d, 'u2', l['index'], a + l['F']).reshape(-1, 3).copy(); _, w = np.unique(np.round(P * 2000).astype(int), axis=0, return_inverse=True); w = w.ravel(); p = np.arange(w.max() + 1)
    def f(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for t in w[F]: r = [f(x) for x in t]; p[r[1]] = r[0]; p[f(r[2])] = f(r[0])
    c = np.array([f(x) for x in w]); gone = []
    for k in np.unique(c):
        m = c == k; q = P[m]; bones = np.unique(B[m][:, :3]); kit = np.unique(B[m][:, 3]); s = q.max(0) - q.min(0)
        if 'look' in sys.argv: print(m.sum(), q.min(0).round(2), q.max(0).round(2), bones[:8], kit)
        if set(bones) <= {23, 255}: gone.append(k)
    bad = np.isin(c, gone)[F[:, 0]]; F[bad] = 0; d[a + l['F']:a + l['F'] + l['index'] * 2] = F.astype('u2').tobytes(); print(l['verts'], 'triangles gone', bad.sum())
open(sys.argv[2], 'wb').write(d)
