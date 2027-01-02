"""Mends the tiger of mission 57 (public/first/m57/tiger.glb), once, from the file as it was in commit ab0bd740.
Her belly and the undersides of her chest were orange with a hard dark line all round where the two halves of her coat met, which looked like an open tear
where a front leg came forward; and the middle of her belly hung on the leg bones. Now: white underneath, orange runs on down over shoulder and thigh, no line;
belly and breast move with the trunk, and the weights run over softly.   python3 tools/game/folk/tiger_mend.py OLD.glb NEW.glb   then lab/first/m57/tiger.cjs"""
import sys, json, struct, io, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = bytearray(b[28 + n:])
T = {5126: np.float32, 5121: np.uint8, 5123: np.uint16}; C = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def acc(i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; c = C[a['type']]; return np.frombuffer(B, T[a['componentType']], a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
p = j['meshes'][2]['primitives'][0]; P, N, U, J, W = [acc(p['attributes'][k]).copy() for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')]; I = acc(p['indices']).reshape(-1, 3).astype(int)
names = [j['nodes'][k]['name'] for k in j['skins'][0]['joints']]; ix = {k: i for i, k in enumerate(names)}; st = lambda x, a, c: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (c - a), 0, 1))
# --- weights
F = np.zeros((len(P), len(names))); [np.add.at(F, (np.arange(len(P)), J[:, k]), W[:, k]) for k in range(4)]
legs = [i for i, k in enumerate(names) if k.startswith(('arm', 'fore', 'paw', 'thigh', 'shank', 'hock', 'toe'))]; ax = np.abs(P[:, 0]); y = P[:, 1]; zz = P[:, 2]
keep = np.maximum(st(ax, 0.025, 0.095), st(0.36 - y, 0, 0.04)); gone = F[:, legs].sum(1) * (1 - keep); F[:, legs] *= keep[:, None]; f = st(zz, -0.45, 0.35)
for k, w in (('hips', 1 - st(f, 0, .5)), ('spine2', st(f, 0, .5) * (1 - st(f, .5, 1))), ('chest', st(f, .5, 1))): F[:, ix[k]] += gone * w
q = np.round(P * 2e4).astype(int); _, weld = np.unique(q, axis=0, return_inverse=True); weld = weld.ravel(); K = weld.max() + 1; cnt = np.bincount(weld, minlength=K)[:, None]; G = np.zeros((K, len(names))); np.add.at(G, weld, F); G /= cnt
PP = np.zeros((K, 3)); np.add.at(PP, weld, P); PP /= cnt; E = np.unique(np.sort(np.concatenate([weld[I[:, [0, 1]]], weld[I[:, [1, 2]]], weld[I[:, [2, 0]]]]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=K)[:, None]
soft = (st(PP[:, 1], 0.36, 0.44) * (1 - st(PP[:, 2], 0.50, 0.62) * st(PP[:, 1], 0.74, 0.84)) * st(-np.abs(PP[:, 2]) , -0.95, -0.75))[:, None]
for _ in range(30): A = np.zeros_like(G); np.add.at(A, E[:, 0], G[E[:, 1]]); np.add.at(A, E[:, 1], G[E[:, 0]]); G = G * (1 - .6 * soft) + A / np.maximum(deg, 1) * .6 * soft
F = G[weld]; o = np.argsort(-F, 1)[:, :4]; w = np.take_along_axis(F, o, 1); w /= w.sum(1, keepdims=True); J2 = np.where(w > 1e-4, o, 0).astype(np.uint8); W2 = w.astype(np.float32)
# --- coat
im = j['images'][2]; v = j['bufferViews'][im['bufferView']]; tex = np.asarray(Image.open(io.BytesIO(bytes(B[v.get('byteOffset', 0):][:v['byteLength']]))).convert('RGB')).astype(np.float32); S = len(tex); pos = np.full((S, S, 3), np.nan, np.float32); nor = np.zeros((S, S, 3), np.float32)
for t in I:
    uv = U[t] * S - .5; x0, y0 = np.maximum(np.floor(uv.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(uv.max(0)).astype(int) + 2, S)
    if x1 <= x0 or y1 <= y0: continue
    X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); a, e, c = uv; d = (e[1] - c[1]) * (a[0] - c[0]) + (c[0] - e[0]) * (a[1] - c[1])
    if abs(d) < 1e-9: continue
    l0 = ((e[1] - c[1]) * (X - c[0]) + (c[0] - e[0]) * (Y - c[1])) / d; l1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d; l2 = 1 - l0 - l1; tol = 1 / max(np.sqrt(abs(d)), 1); m = (l0 >= -tol) & (l1 >= -tol) & (l2 >= -tol); L = np.stack([l0, l1, l2], -1)[m]; pos[Y[m], X[m]] = L @ P[t]; nor[Y[m], X[m]] = L @ N[t]
ok = ~np.isnan(pos[..., 0]); pos[~ok] = 9; x = np.abs(pos[..., 0]); y = pos[..., 1]; z = pos[..., 2]; nx = np.sign(pos[..., 0]) * nor[..., 0]; ny = nor[..., 1]
CREAM, ORANGE = np.array([237, 230, 219.]), np.array([207, 142, 76.]); lum = tex.mean(-1); mx = tex.max(-1); chroma = (mx - tex.min(-1)) / np.maximum(mx, 1); was = np.clip((chroma - .10) / .42, 0, 1); dark = 1 - st(lum, 75, 135)
fur = np.random.default_rng(5).normal(0, 1, (S, S)); fur = gaussian_filter(fur, (5, .8)); fur = 1 + fur / fur.std() * .035
trunk = st(z, -.78, -.70) * (1 - st(z, .66, .74)); inside = np.maximum(1 - st(x, .10, .145), st(-ny, .35, .75)) * st(y, .37, .42); edge = 1 - st(y, .47, .60); outer = st(nx, .15, .55) * (1 - edge) + edge * st(x, .125, .165)
sh = outer * st(z, .16, .27) * (1 - st(z, .44, .58)) * st(y, .36, .41) * (1 - st(y, .74, .84)); th = outer * st(z, -.66, -.52) * (1 - st(z, -.34, -.22)) * st(y, .36, .41) * (1 - st(y, .66, .76))
leg = np.maximum(sh, th); under = inside * (1 - leg) * trunk * (1 - st(y, .52, .60)); goal = np.clip(was * (1 - under) * (1 - leg) + leg, 0, 1)
mix = lambda k: CREAM * (1 - k[..., None]) + ORANGE * k[..., None]; hit = np.clip(under + leg, 0, 1)[..., None]
new = tex * (1 - hit) + hit * (tex * (mix(goal) / mix(was)) * (1 - dark[..., None]) + tex * dark[..., None])
# the line where the halves met, and the specks under her belly; the broad stripe round the thigh is a real one
line = st(y, .425, .44) * (1 - st(y, .487, .505)) * trunk * (1 - st(-z, .26, .32) * st(nx, .0, .3)); specks = under * st(-ny, .5, .8); near = np.clip(np.maximum(line, specks), 0, 1) * np.maximum(1 - st(lum, 150, 215), .0) ; near = np.clip(gaussian_filter(near, 2.2) * 1.9, 0, 1) * np.clip(np.maximum(line, specks) * 2, 0, 1); g2 = np.clip(np.maximum(leg, np.where(outer > .5, st(z, .2, .28) * (1 - st(z, .40, .5)), 0)), 0, 1)
new = new * (1 - near[..., None]) + mix(g2) * fur[..., None] * near[..., None]; new = np.where(ok[..., None], new, tex); i = distance_transform_edt(~ok, return_indices=True)[1]; new = new[i[0], i[1]]; f = io.BytesIO(); Image.fromarray(new.clip(0, 255).astype(np.uint8)).save(f, 'WEBP', quality=88, method=6)
if len(sys.argv) > 3: np.savez(sys.argv[3], new=new)
# --- back into the file
put = {j['accessors'][p['attributes']['JOINTS_0']]['bufferView']: J2.tobytes(), j['accessors'][p['attributes']['WEIGHTS_0']]['bufferView']: W2.tobytes(), im['bufferView']: f.getvalue()}; out = bytearray()
for k, v in enumerate(j['bufferViews']): d = put.get(k) or bytes(B[v.get('byteOffset', 0):][:v['byteLength']]); out += b'\0' * (-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
out += b'\0' * (-len(out) % 4); j['buffers'][0]['byteLength'] = len(out); h = json.dumps(j, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(sys.argv[2], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(h) + len(out)) + struct.pack('<II', len(h), 0x4E4F534A) + h + struct.pack('<II', len(out), 0x004E4942) + out); print('triangles', len(I), 'bytes', 28 + len(h) + len(out))
