"""The street and the land-ship's pieces -> what src/war/ship_look.ts reads. python land_pack.py <folder with land_0.npz land_14 land_28 land_40 (landstreet.py p=), gun.npz (gun=1), hull.npz ...> <out folder>
   Paints the evening over the street (clouds lit from below by fires in the hills, haze up the street), then market_pack.py writes the plate; the pieces become see-through pictures."""
import sys, os, json, math, subprocess, numpy as np
from PIL import Image
src, dst = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(dst, exist_ok=True); rs = np.random.RandomState(int(os.environ.get('SEED', 3)))
def noise(x, y, oct=6):
    out = np.zeros_like(x); amp = .5
    for o in range(oct):
        g = rs.rand(256, 256).astype('f4'); a, b = x * 2 ** o, y * 2 ** o; i, j = np.floor(a).astype(int), np.floor(b).astype(int); u, v = a - i, b - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v); G = lambda p, q: g[p % 256, q % 256]; out += amp * ((G(i, j) * (1 - u) + G(i + 1, j) * u) * (1 - v) + (G(i, j + 1) * (1 - u) + G(i + 1, j + 1) * u) * v); amp *= .5
    return out
for ST in [n[:-4] for n in sorted(os.listdir(src)) if n.startswith('land_') and n.endswith('.npz')]:
    D = dict(np.load(f'{src}/{ST}.npz')); J = json.load(open(f'{src}/{ST}.json')); c, z = D['c'], D['z']; h, w = z.shape; t = math.tan(math.radians(J['fov'] / 2)); up = math.atan((J['ly'] - J['ey']) / -J['lz']); X, Y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); X = X * t * J['asp']; Y = Y * t
    fy, fz = math.cos(up) - Y * math.sin(up), math.sin(up) + Y * math.cos(up); L = np.sqrt(X ** 2 + fy ** 2 + fz ** 2); dx, dy, dz = X / L, fy / L, fz / L; el = np.degrees(np.arcsin(dz)).clip(0, 60); az = np.degrees(np.arctan2(dx, dy))
    def lerp(a, b, k): return np.asarray(a, 'f4') * (1 - k[..., None]) + np.asarray(b, 'f4') * k[..., None]
    S = lambda a, b, v: (lambda q: q * q * (3 - 2 * q))(np.clip((v - a) / (b - a), 0, 1))
    sky = lerp((1.55, .62, .20), (.62, .33, .27), S(2, 13, el)); sky = lerp(sky, (.17, .19, .26), S(9, 27, el)); sky = lerp(sky, (.075, .10, .16), S(24, 44, el)); sun = np.exp(-(((az - 5) / 17) ** 2 + ((el - 5) / 9) ** 2)); sky = sky + sun[..., None] * np.array([1.5, .66, .20])
    q = 1 / (dz + .17); rs = np.random.RandomState(int(os.environ.get("SEED", 5))); n = noise(dx * q * 1.1 + 9, dy * q * 1.9 + 4, 7); rs = np.random.RandomState(int(os.environ.get("SEED", 5))); n2 = noise(dx * q * 1.1 + 9.05, dy * q * 1.9 + 4.2, 7); k = S(.43, .60, n) * S(1, 7, el) * (1 - .55 * S(16, 30, el)); lit = np.clip((n - n2) * 9 + .35, 0, 1); cloud = lerp((.050, .052, .070), (1.05, .43, .17), lit * (1 - S(8, 36, el)) ** 1.1 * .9 + .0); cloud = cloud + (np.exp(-((az - 5) / 24) ** 2) * (1 - S(4, 22, el)))[..., None] * np.array([.30, .11, .03]); sky = sky * (1 - .93 * k[..., None]) + cloud * .93 * k[..., None]
    m = z > 900; far = np.clip(z, 0, 400); haze = (1 - np.exp(-np.clip(far - 24, 0, None) / 125))[..., None] * .82; hz = lerp((1.0, .47, .20), (.42, .30, .28), S(0, 24, np.abs(az - 4))); 
    edge = m[..., None].astype('f4'); c = np.where(edge > .5, sky, c * (1 - haze) + hz * haze * .55); D['c'] = c.astype('f4'); D['z'] = z; np.savez(src + '/pack_.npz', **D)
    J['own'] = {'airD': .0009, 'airC': [.42, .33, .30], 'airW': [.8, .45, .22], 'shade': [[-13.6, -40, 8, 90, 6, 3], [13.6, -40, 8, 90, 6, 3]]}; json.dump(J, open(src + '/pack_.json', 'w')); subprocess.check_call([sys.executable, HERE + '/market_pack.py', src + '/pack_', dst, ST])
info = {}; F = float(os.environ.get('EVEN', 1))
for p in ('back', 'hull', 'open', 'wreck', 'foot', 'arm', 'fore', 'claw', 'heart', 'gun', 'block'):
    if not os.path.exists(f'{src}/{p}.npz'): continue
    v = np.load(f'{src}/{p}.npz')['c']; a = v[..., 3:].clip(0, 1); rgb = v[..., :3] / np.maximum(a, 1e-4); solid = a[..., 0] > .02
    for _ in range(3):   # colour runs a little past the edge, so no dark seam shows
        s = np.pad(rgb * solid[..., None], ((1, 1), (1, 1), (0, 0))); q = np.pad(solid.astype('f4'), 1); S_ = sum(np.roll(s, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))[1:-1, 1:-1]; Q = sum(np.roll(q, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1))[1:-1, 1:-1]; new = (~solid) & (Q > 0); rgb[new] = (S_ / np.maximum(Q, 1)[..., None])[new]; solid |= new
    im = np.concatenate([np.sqrt(np.clip(rgb / 4, 0, 1)), a], -1); im[~solid] = 0; Image.fromarray((im * 255 + .5).astype('u1'), 'RGBA').save(f'{dst}/ship_{p}.webp', quality=88, method=6, exact=True); info[p] = json.load(open(f'{src}/{p}.json'))['box']
json.dump(info, open(dst + '/ship.json', 'w')); print({n: os.path.getsize(f'{dst}/{n}') // 1024 for n in sorted(os.listdir(dst)) if n.startswith('ship')})
