"""Cloth made with few triangles shows its lining: pieces that lie outside but look inwards, drawn as dark holes in jumpers and coats. Each piece that is seen from behind more than from the front,
looked at from all around, is turned to look outwards. python3 -I tools/game/folk/outward.py FILE.bin...   Running it twice changes nothing."""
import json, struct, sys, numpy as np
from scipy.spatial import cKDTree
def seen(S, Z, F, W, H):
    zb = np.full((H, W), -1e9); who = np.full((H, W), -1)
    for i, (a, b, c) in enumerate(F):
        x0, y0 = S[a]; x1, y1 = S[b]; x2, y2 = S[c]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(D) < 1e-6: continue
        X0, X1, Y0, Y1 = max(0, int(min(x0, x1, x2))), min(W, int(max(x0, x1, x2)) + 2), max(0, int(min(y0, y1, y2))), min(H, int(max(y0, y1, y2)) + 2)
        if X1 <= X0 or Y1 <= Y0: continue
        y, x = np.mgrid[Y0:Y1, X0:X1]; v = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / D; w = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / D; z = (1 - v - w) * Z[a] + v * Z[b] + w * Z[c]
        m = (v > -1e-9) & (w > -1e-9) & (v + w < 1 + 1e-9) & (z > zb[Y0:Y1, X0:X1])
        if m.any(): zb[Y0:Y1, X0:X1][m] = z[m]; who[Y0:Y1, X0:X1][m] = i if D < 0 else i + len(F)
    n = np.bincount(who[who >= 0], minlength=2 * len(F)); return n[:len(F)], n[len(F):]
for f in sys.argv[1:]:
    d = open(f, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; L = json.loads(d[4:4 + k]); b = 4 + k; body = b''; out = []
    for J in L:
        n = J['verts']; get = lambda key, t, c: np.frombuffer(d, t, n * c, b + J[key]).reshape(n, c); P, N, B, S, U = get('P', np.float32, 3), get('N', np.int8, 4), get('B', np.uint8, 4), get('S', np.uint8, 4), get('U', np.uint16, 2); F = np.frombuffer(d, np.uint16, J['index'], b + J['F']).reshape(-1, 3).astype(int)
        front = np.zeros(len(F)); back = np.zeros(len(F)); px = 420
        for up in (-0.5, 0.15, 0.7):
            for a in np.arange(0, 6.283, 6.283 / 10):
                X = P[:, 0] * np.cos(a) + P[:, 2] * np.sin(a); z = -P[:, 0] * np.sin(a) + P[:, 2] * np.cos(a); y = P[:, 1] * np.cos(up) - z * np.sin(up); z = z * np.cos(up) + P[:, 1] * np.sin(up); q = seen(np.c_[420 + X * px, 860 - y * px], z, F, 840, 1000); front += q[0]; back += q[1]
        bad = np.where((back > 12) & (back > front * 1.5))[0]; head = P[F[bad]].mean(1)[:, 1] > 1.53; bad = bad[~head]; G = F.copy(); extra = []
        for i in bad:
            t = G[i][[0, 2, 1]]; nn = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]); new = []
            for v in t: extra.append((v, -1 if (N[v, :3].astype(float) @ nn) < 0 else 1)); new.append(n + len(extra) - 1)
            G[i] = new
        e = np.array([x[0] for x in extra], int); s = np.array([x[1] for x in extra], int); N2 = N[e].astype(int); N2[:, :3] *= s[:, None] if len(e) else 1; cat = lambda A, x: np.r_[A, x.astype(A.dtype)] if len(e) else A
        print(f.split('/')[-1], n, 'pieces', len(F), 'turned', len(bad), 'seen from behind before %.1f%%' % (100 * back.sum() / (back + front).sum())); m = {'verts': n + len(e), 'index': J['index']}
        # the light on them: as on the cloth around them. So too wherever a visible piece and its normals disagree
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]).astype(float); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12; ok = (front > 12) & (front > back); ok[bad] = False; low = P[F].mean(1)[:, 1] < 1.53; NV = N[:, :3] / 127.
        agree = np.einsum('ijk,ik->ij', NV[F], fn); good = np.unique(F[ok][agree[ok].min(1) > 0.5]); T = cKDTree(P[good]); PP = cat(P, P[e])
        def around(v, face):
            r, q = T.query(PP[v], 8); g = np.exp(-(r / 0.02) ** 2) + 1e-6; m = (NV[good[q]] * g[:, None]).sum(0); m /= np.linalg.norm(m) + 1e-9; m = m if m @ face > 0.2 else face; return np.round(m * 127)
        N3 = cat(N, N2.clip(-127, 127)).copy()
        for j in range(len(e)): N3[n + j, :3] = around(n + j, -fn[bad[j // 3]])
        odd = np.where(ok & low & (agree.min(1) < 0.1))[0]; done = set()
        for i in odd:
            for c in range(3):
                v = F[i, c]
                if agree[i, c] < 0.1 and v not in done: done.add(v); N3[v, :3] = around(v, fn[i])
        print('   normals put right', len(e), '+', len(done))
        for key, A in (('P', cat(P, P[e])), ('N', N3), ('B', cat(B, B[e])), ('S', cat(S, S[e])), ('U', cat(U, U[e])), ('F', G.astype(np.uint16))):
            m[key] = len(body); body += A.tobytes(); body += b'\0' * (-len(body) % 4)
        out.append(m)
    h = json.dumps(out, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(f, 'wb').write(struct.pack('<I', len(h)) + h + body)
