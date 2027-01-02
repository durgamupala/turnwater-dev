"""Hair lies on the head and a collar on the neck: made apart, each followed the bones in its own way, and when the head bowed the bare nape came through the hair.
Skin and hair now follow the bones as the place itself does (the mean of both within 2 cm), and the skin under the hair lies 7 mm deeper. Collars stay as they are.
python3 -I tools/game/folk/nape.py FILE.bin...   (the picture FILE.webp tells hair from skin and collar). Run it once."""
import json, struct, sys, numpy as np
from scipy.spatial import cKDTree
from PIL import Image
for f in sys.argv[1:]:
    d = bytearray(open(f, 'rb').read()); k = struct.unpack('<I', d[:4])[0]; L = json.loads(bytes(d[4:4 + k])); b = 4 + k; say = []; im = np.asarray(Image.open(f[:-3] + 'webp').convert('RGB')).astype(int)
    for J in L:
        n = J['verts']; P = np.frombuffer(d, np.float32, n * 3, b + J['P']).reshape(n, 3).copy(); B = np.frombuffer(d, np.uint8, n * 4, b + J['B']).reshape(n, 4).copy()
        S = np.frombuffer(d, np.uint8, n * 4, b + J['S']).reshape(n, 4); U = np.frombuffer(d, np.uint16, n * 2, b + J['U']).reshape(n, 2) / 65535.; c = im[(U[:, 1] * (im.shape[0] - 1)).astype(int), (U[:, 0] * (im.shape[1] - 1)).astype(int)]; cream = (c.min(1) > 165) & (c[:, 0] - c[:, 2] > 14) & (c[:, 0] - c[:, 1] < 16) & (P[:, 1] < 1.56); dark = (c.max(1) < 75) & (P[:, 1] < 1.47); skin = (c[:, 0] > c[:, 2] * 1.22) & (c[:, 0] > 95) & ~cream
        W = np.zeros((n, 25)); i = np.arange(n); np.add.at(W, (i, B[:, 0]), B[:, 2] / 255.); np.add.at(W, (i, B[:, 1]), 1 - B[:, 2] / 255.)
        z = np.where((P[:, 1] > 1.38) & (np.abs(P[:, 0]) < 0.13) & np.isin(B[:, 0], [2, 3, 4, 13, 14]) & (S[:, 0] == 15) & ~cream & ~dark)[0]; u, inv = np.unique(np.round(P[z] * 400), axis=0, return_inverse=True); inv = inv.ravel(); C = np.zeros((len(u), 25)); np.add.at(C, inv, W[z]); C /= np.bincount(inv)[:, None]; X = np.zeros((len(u), 3)); np.add.at(X, inv, P[z]); X /= np.bincount(inv)[:, None]
        T = cKDTree(X); q = T.query_ball_point(P[z], 0.045); N = np.zeros((len(z), 25))
        for a, l in enumerate(q): g = np.exp(-((X[l] - P[z[a]]) ** 2).sum(1) / (2 * 0.02 ** 2)); N[a] = (C[l] * g[:, None]).sum(0) / g.sum()
        e = np.clip((P[z, 1] - 1.38) / 0.05, 0, 1)[:, None] * np.clip((0.13 - np.abs(P[z, 0:1])) / 0.03, 0, 1) * np.clip((0.0 - P[z, 2:3]) / 0.03, 0, 1) * np.clip((1.69 - P[z, 1:2]) / 0.03, 0, 1); N = W[z] * (1 - e) + N * e; say.append(round(float(np.abs(N[:, 14] - W[z][:, 14]).max()), 2)); o = np.argsort(-N, 1)[:, :2]; w0 = np.take_along_axis(N, o, 1); s = w0[:, 0] / w0.sum(1)
        h = z[~skin[z] & (P[z, 1] > 1.50)]; v = z[skin[z] & (P[z, 1] > 1.50) & (P[z, 2] < 0.0) & ((np.abs(P[z, 0]) < 0.07) | (P[z, 2] < -0.03))]
        if len(h) and len(v): far, near = cKDTree(P[h]).query(P[v], 6); v = v[(far < 0.03).sum(1) >= 5]; r = P[v] * [1, 0, 1] - [0, 0, 0.01]; P[v] -= (0.007 * r / np.linalg.norm(r, axis=1)[:, None]).astype(np.float32); d[b + J['P']:b + J['P'] + n * 12] = P.tobytes()
        B[z, 0] = o[:, 0]; B[z, 1] = o[:, 1]; B[z, 2] = np.round(s * 255); d[b + J['B']:b + J['B'] + n * 4] = B.tobytes()
    open(f, 'wb').write(d); print(f.split('/')[-1], 'largest change of the head\'s share', say)
