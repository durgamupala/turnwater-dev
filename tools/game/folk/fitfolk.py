"""fitfolk.py army.bin WORK NAME OUT_DIR : onto the crowd's bones and into its own format (fit.py in ../soldier), three details, with colour and folds as webp"""
import json, os, struct, subprocess, sys, numpy as np
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'soldier')); _, army, W, n, OUT = sys.argv; sys.argv = [_, army]
from fit import B, J, BACK, rot, swing, mat, chain, shade
FIST = {'01': .42, '02': .50, '03': .34}   # fingers a little bent, as they hang
d = json.load(open(f'{W}/{n}.json')); names = d['names']; up = dict(zip(names, d['parent'])); at = {k: np.array(m).reshape(4, 4).T[:3, 3] for k, m in zip(names, d['jw'])}
tall = J['thigh_l'][1] / at['thigh_l'][1]; at = {k: v * tall for k, v in at.items()}; T = {}
for s, m in ('_l', 1), ('_r', -1):
    for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'):
        d0, d1 = at[c + s] - at[p + s], J[c + s] - J[p + s]; R = swing(d0, d1); k = np.linalg.norm(d1) / np.linalg.norm(d0); u = d0 / np.linalg.norm(d0); R = R @ (np.eye(3) + (k - 1) * np.outer(u, u)); T[p + s] = mat(R if p != 'foot' else np.eye(3), at[p + s], J[p + s])
    T['hand' + s] = mat(T['lowerarm' + s][:3, :3] @ np.linalg.inv(np.diag([1, 1, 1])) if False else np.eye(3) * .97, at['hand' + s], J['hand' + s]); T['ball' + s] = T['foot' + s]
hip = lambda a: (a['thigh_l'] + a['thigh_r']) / 2
sh = lambda a: (a['upperarm_l'] + a['upperarm_r']) / 2
lift = sh(J) - sh(at); low = hip(J) - hip(at); lift[0] = low[0] = 0; wide = J['upperarm_l'][0] / at['upperarm_l'][0]
for k in names:
    if k in T: continue
    q = k
    while q and q not in ('hand_l', 'hand_r', 'root'): q = up.get(q)
    if q and q.startswith('hand'):
        m = -1 if k.endswith('_l') else 1; M = np.eye(4); c = k
        while c != q:
            part = c.split('_')[1]
            if part in FIST and c.split('_')[0] in ('index', 'middle', 'ring', 'pinky') and not c.startswith('thumb'): M = mat(rot((0, 0, 1), m * FIST[part]), at[c], at[c]) @ M
            c = up[c]
        T[k] = T[q] @ M
    else: T[k] = None   # the trunk: slides between hips and shoulders
def bone(k): return next((B[q] for q in chain(k, up) if q in B), B['Head'] if k.startswith(('head', 'neck_02')) else B['pelvis'])
crowd = np.array([B['Head'] if k.lower().startswith('head') else bone(k) for k in names]); crowd[crowd == B['root']] = B['pelvis']
pic = np.fromfile(f'{W}/{n}_c.raw', 'u1').reshape(2048, 2048, 4)[::-1].copy(); nor = np.fromfile(f'{W}/{n}_n.raw', 'u1').reshape(2048, 2048, 4)[::-1].copy()
# the paint runs a little over every edge, or small copies of the sheet show black seams
for a, blank in (pic, None), (nor, None):
    have = a[..., 3] > 0; al = a[..., 3].copy()
    for _ in range(12):
        s_, c_ = np.zeros(a.shape[:2] + (4,)), np.zeros(a.shape[:2])
        for ax, r in ((0, 1), (0, -1), (1, 1), (1, -1)): h = np.roll(have, r, ax); s_ += np.roll(a, r, ax).astype(float) * h[..., None]; c_ += h
        new = ~have & (c_ > 0); a[new] = (s_[new] / c_[new][:, None]).round(); have |= new
    a[~have] = (90, 80, 70, 255) if a is pic else (128, 128, 255, 255)
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
def load(k): return json.load(open(f'{W}/{n}_{k}.json'))
L0 = load(0); size = 2048
# cloth that is dyed in the game: grey with the same middle for everybody (0.127, what the shader calls plain)
mask = np.zeros((size, size), 'u1')
from PIL import ImageDraw
im = Image.new('L', (size, size)); dr = ImageDraw.Draw(im)
for q in L0:
    if q['slot'] == 15: continue
    U = np.array(q['UV2']).reshape(-1, 2) * size; G = np.array(q['I']).reshape(-1, 3)
    for t in G: dr.polygon([tuple(x) for x in U[t]], fill=q['slot'], outline=q['slot'])
im = im.filter(__import__('PIL.ImageFilter', fromlist=['x']).MaxFilter(9)); mask = np.asarray(im)
rgb = lin(pic[..., :3] / 255.); rgb = np.where(rgb > .5, .5 + (rgb - .5) * .45, rgb)   # white hair and linen are never as bright as paper
for s in (8, 9):
    m = mask == s
    if m.any(): g = rgb[m].mean(1); g = np.clip(g / np.median(g), .25, 2.2) * .127; rgb[m] = g[:, None]
own = mask == 0; r = rgb[own]; red = np.clip((r[:, 0] / np.maximum(r[:, 1:].mean(1), 1e-3) - 3.2) / 1.5, 0, 1)[:, None]; dark = r.mean(1, keepdims=True); rgb[own] = r * (1 - red) + dark * np.array([1.25, .98, .74]) * red   # nothing red but the kite
if n == 'victor':   # less yellow
    im = Image.new('L', (size, size)); dr = ImageDraw.Draw(im)
    for q in L0:
        if q['kind'] in ('head', 'hand'):
            U = np.array(q['UV2']).reshape(-1, 2) * size
            for t in np.array(q['I']).reshape(-1, 3): dr.polygon([tuple(x) for x in U[t]], fill=255, outline=255)
    m = np.asarray(im) > 0; rgb[m] *= [1.02, .93, 1.06]
pic[..., :3] = (srgb(rgb) * 255).round().clip(0, 255)
Image.fromarray(pic).resize((1024, 1024), Image.LANCZOS).save(f'{OUT}/folk_{n}.webp', quality=88, exact=True, alpha_quality=80); Image.fromarray(nor[..., :3]).resize((512, 512), Image.LANCZOS).save(f'{OUT}/folk_{n}_n.webp', quality=84)
blob = bytearray(); H = []
def put(a, t): blob.extend(b'\0' * (-len(blob) % 4)); o = len(blob); blob.extend(np.ascontiguousarray(a, dtype=t).tobytes()); return o
def body(parts):
    o = {k: [] for k in 'PNUBWSF'}; k0 = 0
    for q in parts:
        P = np.array(q['P']).reshape(-1, 3) * tall; N = np.array(q['N']).reshape(-1, 3); I = np.array(q['J']).reshape(-1, 4).astype(int); w = np.array(q['W'], float).reshape(-1, 4); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        t = np.clip((P[:, 1] - hip(at)[1]) / (sh(at) - hip(at))[1], -.2, 1)[:, None]; tr = P + low + (lift - low) * t; near = np.clip((P[:, 1] - hip(at)[1]) / (sh(at) - hip(at))[1], 0, 1) * (P[:, 1] < sh(at)[1] + .04); tr[:, 0] *= 1 + (wide - 1) * .3 * near
        X = np.zeros_like(P); Y = np.zeros_like(N); full = np.zeros((len(P), 25))
        for c in range(4):
            for b in np.unique(I[:, c]):
                m = (I[:, c] == b) & (w[:, c] > 0)
                if not m.any(): continue
                M = T[names[b]]; v = w[m, c:c + 1]; X[m] += v * ((np.c_[P[m], np.ones(m.sum())] @ M.T)[:, :3] if M is not None else tr[m]); Y[m] += v * (N[m] @ np.linalg.inv(M[:3, :3]) if M is not None else N[m]); full[m, crowd[b]] += w[m, c]
        if q['kind'] in ('head', 'hair', 'eyes', 'bits'): X = tr * (tr[:, 1:2] > 0) if q['kind'] != 'head' else X
        if q['kind'] in ('hair', 'eyes', 'bits'): full[:] = 0; full[:, B['Head']] = 1
        b2 = np.argsort(-full, 1)[:, :2]; w2 = np.take_along_axis(full, b2, 1); w2 = w2[:, 0] / np.maximum(w2.sum(1), 1e-9)
        o['P'].append(X); o['N'].append(Y / np.maximum(np.linalg.norm(Y, axis=1, keepdims=True), 1e-9)); o['U'].append(np.array(q['UV2']).reshape(-1, 2)); o['B'].append(b2); o['W'].append(w2); o['S'].append(np.full(len(X), q['slot'])); o['F'].append(np.array(q['I']).reshape(-1, 3) + k0); k0 += len(X)
    return {k: np.concatenate(v) for k, v in o.items()}
L = [L0]
for k, part in ((1, .36), (2, .20)) if n == 'rosa' else ((1, .30), (2, .14)):
    r = subprocess.run(['node', f'{here}/lighter.mjs', f'{W}/{n}_0.json', f'{W}/{n}_{k}.json', str(part)], check=True, capture_output=True, text=True); print('\n'.join(x for x in r.stdout.split('\n') if x.startswith('LOST'))); L.append(load(k))
for i, q in enumerate(L):   # with fewer triangles the lids would close over the eyes
    for o in q:
        if i and o['kind'] == 'eyes': P = np.array(o['P']).reshape(-1, 3); P[:, 2] += (0, .0025, .005)[i]; o['P'] = P.ravel().tolist()
L = [body(q) for q in L]; C = L[2]   # what casts the shade: the lightest body is enough
for A in L:
    ao = .34 + .66 * shade(A['P'], A['N'], C['P'], C['F']); Z = 0 * ao; assert len(ao) < 65536
    H.append(dict(verts=len(ao), index=A['F'].size, P=put(A['P'], '<f4'), N=put(np.c_[np.round(A['N'] * 127), Z], 'i1'), B=put(np.c_[A['B'], np.round(A['W'] * 255), Z], 'u1'), S=put(np.c_[A['S'], np.round(ao * 255), Z + 128, Z + 128], 'u1'), U=put(np.round(np.clip(A['U'], 0, 1) * 65535), '<u2'), F=put(A['F'].ravel(), '<u2')))
j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(f'{OUT}/folk_{n}.bin', 'wb').write(struct.pack('<I', len(j)) + j + blob)
print(n, 'size', round(1 / tall, 3), 'wide', round(wide, 2), [len(A['F']) for A in L], [len(A['P']) for A in L], L[0]['P'].min(0).round(2), L[0]['P'].max(0).round(2), len(blob) // 1000, 'kB')
