"""The old man's shirt came through his jumper, more the further off he stood (Raju's contact rule).
Every piece of shirt that has jumper right over or under it goes: python3 -I tools/game/folk/shirt.py game/public/next/folk_senior.bin game/public/next/folk_senior.webp
Pieces are only taken out of the lists, nothing moves. Running it twice changes nothing."""
import json, struct, sys
import numpy as np
from PIL import Image
f, pic = sys.argv[1:3]; d = bytearray(open(f, 'rb').read()); k = struct.unpack('<I', d[:4])[0]; J = json.loads(bytes(d[4:4 + k])); b = 4 + k
im = np.asarray(Image.open(pic).convert('RGB')).astype(float) / 255; H, W = im.shape[:2]
def hit(o, n, T, far):
    a, e, g = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; p = np.cross(n, g); det = (e * p).sum(1); ok = abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = o - a; u = (s * p).sum(1) * inv; q = np.cross(s, e); v = (q @ n) * inv; t = (g * q).sum(1) * inv
    return bool((ok & (u >= -.02) & (v >= -.02) & (u + v <= 1.02) & (abs(t) < far)).any())
for i, L in enumerate(J):
    n = L['verts']; P = np.frombuffer(d, np.float32, n * 3, b + L['P']).reshape(-1, 3); B = np.frombuffer(d, np.uint8, n * 4, b + L['B']).reshape(-1, 4); U = np.frombuffer(d, np.uint16, n * 2, b + L['U']).reshape(-1, 2) / 65535; F = np.frombuffer(d, np.uint16, L['index'], b + L['F']).reshape(-1, 3).copy()
    T = P[F]; c = T.mean(1); uv = U[F].mean(1); col = im[np.clip((uv[:, 1] * H).astype(int), 0, H - 1), np.clip((uv[:, 0] * W).astype(int), 0, W - 1)]; mx, mn = col.max(1), col.min(1)
    body = np.isin(B[F[:, 0], 0], [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]) & (c[:, 1] > .8); shirt = body & (mx > .55) & ((mx - mn) < .33 * mx) & ~((abs(c[:, 0]) < .1) & (c[:, 1] > 1.40)) & ~((c[:, 2] > 0) & (c[:, 1] > 1.10) & (abs(c[:, 0]) < .015 + .11 * (c[:, 1] - 1.10) / .3)) # not the collar, not the neck of the jumper
    wool = body & (mx < .32)
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; keep = np.ones(len(F), bool); R = T[wool]; rc = c[wool]
    for q in np.where(shirt)[0]:
        near = R[np.linalg.norm(rc - c[q], axis=1) < .2]
        if len(near) and sum(hit(o, N[q], near, .05) for o in (c[q], *(T[q] * .8 + c[q] * .2))) >= 2: keep[q] = False
    print(f'step {i}: {len(F)} pieces, shirt {shirt.sum()}, jumper {wool.sum()}, taken out {(~keep).sum()}'); G = F[keep].astype(np.uint16).tobytes(); d[b + L['F']:b + L['F'] + len(G)] = G; L['index'] = int(keep.sum() * 3)
h = json.dumps(J).encode(); assert len(h) <= k; d[4:4 + k] = h.ljust(k); open(f, 'wb').write(d)
