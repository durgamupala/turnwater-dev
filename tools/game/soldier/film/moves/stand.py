"""they stand on the street, not in it: stand.py IN.bin OUT.bin
Every recording stood 2 to 6 cm too low and the fallen lay up to 8 cm in the stones. Each picture is lifted until the lowest point of man a's skin is on the ground, softly over the movement; a rifle that lies on the ground by itself."""
import sys, json, struct, numpy as np; IN, OUT = sys.argv[1:3]; import view; from view import BN, H, wt
C, R = view.load(IN); D = np.where(BN[..., 2] > 127, BN[..., 0], BN[..., 1]); GUN, IN_ = D == 23, .003
def low(r, me): M = R[r]; return min((np.einsum('vj,vj->v', M[BN[me, 0], 1], H[me]) * wt[me, 0] + np.einsum('vj,vj->v', M[BN[me, 1], 1], H[me]) * (1 - wt[me, 0])))
def soft(y, loop):   # never under the need, and no jerks: the highest of the neighbours, then rounded
    p = lambda x, k: np.pad(x, k, 'wrap' if loop else 'edge'); n = len(y); y = np.array([p(y, 2)[i:i + 5].max() for i in range(n)]); g = np.hanning(7)[1:-1]; return np.convolve(p(y, 2), g / g.sum(), 'valid')
T = R.copy()
for n, c in C.items():
    if n == 'Hat': continue
    r = np.arange(c['at'], c['at'] + c['n']); need = np.array([-IN_ - low(i, ~GUN) for i in r]); need = np.maximum(need, 0); up = soft(need, c['loop']) if not n.startswith('Run') else np.full(len(r), np.percentile(need, 85)); T[r, 1:, 1, 3] += up[:, None]
    g = soft(np.maximum(0, np.array([-IN_ - low(i, GUN) for i in r]) - up), c['loop']); T[r, 23, 1, 3] += g; print('%-10s lifted %.1f to %.1f cm, rifle %.1f more' % (n, up.min() * 100, up.max() * 100, g.max() * 100))
b = open(IN, 'rb').read(); k = 4 + struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:k]); k += h.get('pose', 0); open(OUT, 'wb').write(b[:k] + T.astype('<f2').tobytes() + b[k + h['rows'] * 600:])
