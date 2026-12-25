"""Looks through the soldiers' baked movements for stray frames: how far a bone turns or moves out and straight back
within one baked frame, and how big the step is where a loop closes. usage: soldier_jumps.py [film_moves.bin]"""
import json, struct, sys, numpy as np
f = sys.argv[1] if len(sys.argv) > 1 else 'public/next/film_moves.bin'
d = open(f, 'rb').read(); k = struct.unpack('<I', d[:4])[0]; h = json.loads(d[4:4 + k])
m = np.frombuffer(d, np.float16, h['rows'] * 300, 4 + k).astype(float).reshape(-1, 25, 3, 4)
P = np.array([[.25, 1.3, 0, 1], [-.25, 1.3, 0, 1], [.1, .3, 0, 1], [-.1, .3, 0, 1], [0, 1.6, .1, 1]])
x = np.einsum('fbij,pj->fbpi', m, P); q = lambda a, b: np.linalg.norm(x[a] - x[b], axis=-1).min(-1)   # the nearest of the five points: the bone's own neighbourhood
for n, c in h['clips'].items():
    a, N = c['at'], c['n']; dt = c['dur'] / max(1, N - 1); back = [(float((np.minimum(q(i - 1, i), q(i, i + 1)) - q(i - 1, i + 1)).max()) * 1000, i - a) for i in range(a + 1, a + N - 1)]
    step = [q(i, i + 1).max() * 1000 for i in range(a, a + N - 1)]; s = np.array(step); kink = max((s[i] / (np.median(s[max(0, i - 3):i + 4]) + 4), i) for i in range(len(s)))
    print(f"{n:10s} {N:3d} frames {dt*1000:4.0f} ms  back {max(back)[0]:6.1f} mm at {max(back)[1]:3d}   largest step {s.max():6.1f}  against its neighbours x{kink[0]:.1f} at {kink[1]:3d}" + (f"   loop gap {q(a, a + N - 1).max()*1000:.1f} mm" if c['loop'] else ''))
