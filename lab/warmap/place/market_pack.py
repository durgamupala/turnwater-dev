"""market.py's render -> the files Plate (src/next/gunplate.ts) reads: python market_pack.py /tmp/m <folder> <name>"""
import sys, os, json, math, numpy as np
from PIL import Image
src, dst, name = sys.argv[1:4]; os.makedirs(dst, exist_ok=True); J = json.load(open(src + '.json')); D = np.load(src + '.npz'); G = J.pop('gain', 1); c, z, k = D['c'] * G, D['z'], D['s'] * G; J['sunE'] *= G; J['env'] *= G; h, w = z.shape
Image.fromarray((np.sqrt(np.clip(c / 4, 0, 1)) * 255 + .5).astype('u1')).save(f'{dst}/{name}.webp', quality=int(os.environ.get('Q', 86)), method=6)
sky = z > 900; v = (np.clip(np.log(np.clip(z, 10, 999) / 10) / math.log(100), 0, 1) * 65535).astype('u4'); v = (v >> 4) << 4; v[sky] = 65535; Image.fromarray(np.stack([v >> 8, v & 255, v * 0], -1).astype('u1')).save(f'{dst}/{name}_z.webp', lossless=True, quality=100, method=6)
H, W = k.shape[:2]; f = np.asarray(Image.fromarray(np.clip(c.mean(-1), 0, 8).astype('f4')).resize((W, H), Image.BOX)); Image.fromarray((np.clip(k.mean(-1) / np.maximum(f, 1e-3), 0, 1) * 255).astype('u1')).save(f'{dst}/{name}_s.webp', quality=82, method=6)
# the sky's light in three.js directions, 64 x 32
b = open(J['hdr'], 'rb').read(); i = b.index(b'\n\n') + 2; e = b.index(b'\n', i); hh, ww = [int(x) for x in b[i:e].split()[1::2]]; p = e + 1; a = np.zeros((hh, ww, 4), 'u1')
for y in range(hh):
    p += 4
    for ch in range(4):
        x = 0
        while x < ww:
            n = b[p]
            if n > 128: a[y, x:x + n - 128, ch] = b[p + 1]; x += n - 128; p += 2
            else: a[y, x:x + n, ch] = np.frombuffer(b[p + 1:p + 1 + n], 'u1'); x += n; p += 1 + n
im = np.minimum(a[..., :3].astype('f4') * np.exp2(a[..., 3:].astype('f4') - 136), np.array([6, 5, 4], 'f4')); th = ((np.arange(64) + .5) / 64 - .5) * 2 * math.pi; ph = (.5 - (np.arange(32) + .5) / 32) * math.pi
X, Z, Y = np.cos(th)[None] * np.cos(ph)[:, None], np.sin(th)[None] * np.cos(ph)[:, None], np.repeat(np.sin(ph)[:, None], 64, 1); U = np.arctan2(-Z, -X) / (2 * math.pi) + .5; V = np.arcsin(Y) / math.pi + .5; q = ww // 64
sm = im[:hh // q * q, :ww // q * q].reshape(hh // q, q, ww // q, q, 3).mean((1, 3)); L = sm[np.clip(((1 - V) * sm.shape[0]).astype(int), 0, sm.shape[0] - 1), (U * sm.shape[1]).astype(int) % sm.shape[1]] * J['env']; t = np.clip(-Y * 6, 0, 1)[..., None]; L = L * (1 - t) + np.array([.34, .28, .20]) * t
J['sky'] = [round(float(x), 3) for x in L.reshape(-1)]; del J['hdr'], J['ex_'], J['env']
J.update(ex=.95, airD=.0022, airC=[.40, .44, .50], airW=[.5, .42, .3], cov=[], shade=[[-12.2, -6, 9.2, 29, 5.6, 2.6], [12.2, -5, 9.2, 30, 5.6, 2.6], [3.4, -33, 6.4, 6.4, 20, 0], [-3.7, -38, 10.5, 17, 12, 5]]); J.update(J.pop('own', {})); json.dump(J, open(f'{dst}/{name}.json', 'w'))
print({n: os.path.getsize(f'{dst}/{n}') // 1024 for n in sorted(os.listdir(dst)) if n.startswith(name)}, w, h)
