"""python3 under.py FOLK.bin [OUT.bin]: takes out the cloth that lies hidden under an apron.
Trousers and shirt under an apron bend by other bones than the apron itself: in the resting pose all is well, but when he moves they come through it in dark triangles, and he looks torn. The same goes for the apron's lining. Every triangle of another cloth whose three corners and middle have apron within 9 cm in front of them, or up to 4 cm behind, where it came through already (along its own normal), is made empty, in all three shapes. The file keeps its length and layout."""
import json, struct, sys, numpy as np
f = sys.argv[1]; out = sys.argv[2] if len(sys.argv) > 2 else f
b = bytearray(open(f, 'rb').read()); k = struct.unpack('<I', b[:4])[0]; J = json.loads(bytes(b[4:4 + k])); o = 4 + k
def arr(t, off, n): return np.frombuffer(bytes(b[o + off:o + off + n * np.dtype(t).itemsize]), t, n)
for l, L in enumerate(J):
    n = L['verts']; P = arr('<f4', L['P'], n * 3).reshape(-1, 3).astype(float); S = arr('u1', L['S'], n * 4).reshape(-1, 4)[:, 0]; F = arr('<u2', L['F'], L['index']).reshape(-1, 3).copy(); C = P[F]; N = np.cross(C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]); ar = np.linalg.norm(N, axis=1); N /= np.maximum(ar, 1e-12)[:, None]; sl = S[F[:, 0]]
    ap = np.where((sl == 9) & (ar > 1e-9))[0]; A = C[ap]; e1 = A[:, 1] - A[:, 0]; e2 = A[:, 2] - A[:, 0]
    def covered(p, d, near, far):
        h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-12; iv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = p - A[:, 0]; u = (s * h).sum(1) * iv; q = np.cross(s, e1); v = (q * d).sum(1) * iv; t = (e2 * q).sum(1) * iv; return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > near) & (t < far)).any())
    gone = 0
    for t in np.where(ar > 1e-9)[0]:
        c = C[t]; m = c.mean(0)
        if m[1] < A[..., 1].min() - 0.05 or m[1] > A[..., 1].max() or abs(m[0]) > np.abs(A[..., 0]).max(): continue
        pts = [m] + [m + (q - m) * (0.99 if sl[t] == 9 and m[1] > 1.0 else 0.9) for q in c]
        d = N[t] if N[t] @ np.array([m[0], 0, m[2] + 0.02]) >= 0 else -N[t]; own = sl[t] == 9 # the apron's own lining, seen from outside
        if all(covered(p, d, 0.0008 if own else -0.045, 0.03 if own else 0.09) for p in pts): F[t] = F[t, 0]; gone += 1
    b[o + L['F']:o + L['F'] + L['index'] * 2] = F.astype('<u2').tobytes(); print(f'shape {l}: {gone} of {len(F)} triangles lay under the apron')
open(out, 'wb').write(b)
