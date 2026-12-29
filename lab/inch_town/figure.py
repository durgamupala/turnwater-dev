# Second half of figure.cjs: a thinned shape gets a new unwrapping, and the pictures and folds of the full figure are painted onto it from the nearest place of the old surface.
import json, os, struct, sys, numpy as np, xatlas, open3d as o3d
from PIL import Image
D, OUT = sys.argv[1:3]; J = json.load(open(D + '/parts.json')); W, H, HAIR = 2048, 1024, 512; BIG = bool(os.environ.get('BIG')); GR = 2048 if BIG else 1024
if BIG: W, H, HAIR = 2560, 2048, 0 # the fine figure's clothes: no hair beside them
rd = lambda f, t: np.fromfile(f'{D}/{f}', t)
P0 = []
for k, p in enumerate(J['parts']):
    q = dict(p, k=k, P=rd(f'{k}_P.f32', 'f4').reshape(-1, 3), N=rd(f'{k}_N.f32', 'f4').reshape(-1, 3), L=rd(f'{k}_L.f32', 'f4').reshape(-1, 3), U=rd(f'{k}_U.f32', 'f4').reshape(-1, 2), J=rd(f'{k}_J.u8', 'u1').reshape(-1, 4), K=rd(f'{k}_K.f32', 'f4').reshape(-1, 4), lo=rd(f'{k}_low.u32', 'u4').reshape(-1, 3), hi=rd(f'{k}_hi.u32', 'u4').reshape(-1, 3)); q['m'] = {m: rd(f'{k}_m_{m}.f32', 'f4').reshape(-1, 3) for m in p['morph']}
    q['cp'] = rd(f'{k}_col.u8', 'u1').reshape(GR, GR, 4) if p['col'] else None; q['np'] = rd(f'{k}_nor.u8', 'u1').reshape(GR, GR, 4) if p['nor'] else None; P0.append(q)
bones = [b['n'] for b in J['bones']]; hand = np.array([any(w in n for w in ('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for n in bones])
solid = [q for q in P0 if q['kind'] != 3]; solid += [dict(q, lo=rd(f"{q['k']}_{w}.u32", 'u4').reshape(-1, 3), far=n) for n, w in ((1, 'far'), (2, 'speck')) for q in solid]; at = xatlas.Atlas()
for q in solid:
    use, inv = np.unique(q['lo'], return_inverse=True); q['use'] = use; f = inv.reshape(-1, 3).astype('u4'); q['f'] = f; v = q['P'][use].copy()
    # the face gets three times the points of a coat, hands twice: they are looked at. xatlas gives points by area, so each piece is unwrapped at its own size
    at.add_mesh(v * (2.0 if q['kind'] == 0 else 1.0) * (1, .4, .25)[q.get('far', 0)], f, q['L'][use])
co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 4; po = xatlas.PackOptions(); po.padding = 4; po.bilinear = True; po.bruteForce = False
RW, RH = W - HAIR, H
lo, hi = 100., 900.
at.generate(co, po)
def pack(tpu):
    po.texels_per_unit = tpu; at.generate(co, po); return at.width, at.height
# as many points as fit into the room beside the hair, whatever the shape xatlas likes: the packed square is turned into the room
best = None
for tpu in ((820, 740, 660, 600, 560) if BIG else ()) + (520, 470, 430, 390, 360, 330, 300, 270, 240):
    po.texels_per_unit = tpu; po.resolution = 0; po.max_chart_size = 2000 if BIG else 1000; w, h = pack(tpu)
    if w * h <= RW * RH * 1.02 or (w <= RW and h <= RH): best = (tpu, w, h); break
tpu, w, h = best or (tpu, w, h); sx, sy = RW / w, RH / h
col = np.zeros((H, W, 4), 'f4'); nor = np.zeros((H, W, 3), 'f4'); nor[..., 2] = 1; done = np.zeros((H, W), bool)
def bil(img, uv, wrap=True):
    x = uv[:, 0] * img.shape[1] - .5; y = uv[:, 1] * img.shape[0] - .5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]; g = lambda a, b: img[b % img.shape[0], a % img.shape[1]].astype('f4'); return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy
V = {k: [] for k in ('P', 'N', 'U', 'J', 'K', 'T')}; V['M'] = {m: [] for m in ('blink', 'brow', 'open', 'smile', 'worry')}; I = []; I2 = []; I3 = []; n0 = 0
nrm = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)
def push(P, N, U, Jo, K, T, M, idx, far=0):
    global n0
    V['P'].append(P); V['N'].append(N); V['U'].append(U); V['J'].append(Jo); V['K'].append(K); V['T'].append(T); [V['M'][m].append(M.get(m, np.zeros_like(P))) for m in V['M']]; (I, I2, I3)[far].append(idx + n0); n0 += len(P)
for i, q in enumerate(solid):
    vm, f, uv = at.get_mesh(i); src = q['use'][vm]; P, N = q['P'][src], q['L'][src]; uvp = uv * [RW, RH] if uv.max() <= 1.001 else uv * [sx, sy]
    sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(q['P']), o3d.core.Tensor(q['hi'].astype('u4')))
    # all points of the new picture that belong to this piece
    X, Tn, Bc = [], [], []
    for t in range(len(f)):
        a, b, c = uvp[f[t]]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c) - 1).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c) + 1).astype(int); gx, gy = np.meshgrid(np.arange(max(0, x0), min(RW, x1)), np.arange(max(0, y0), min(RH, y1))); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        px, py = gx + .5, gy + .5; w1 = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / d; w2 = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / d; o = (w1 > -.002) & (w2 > -.002) & (w1 + w2 < 1.002)
        if o.any(): X.append(np.stack([gx[o], gy[o]], 1)); Tn.append(np.full(o.sum(), t)); Bc.append(np.stack([1 - w1[o] - w2[o], w1[o], w2[o]], 1))
    X, Tn, Bc = np.concatenate(X), np.concatenate(Tn), np.concatenate(Bc).astype('f4'); tri = f[Tn]; p = (P[tri] * Bc[..., None]).sum(1); nn = nrm((N[tri] * Bc[..., None]).sum(1)); Tx = N * 0
    if q.get('far') and q['kind'] != 0: # on the trunk out is out: the lining of a shirt may look inwards, seen it is from outside all the same
        o = p - np.array([0, 0, .03], 'f4'); o[:, 1] = 0; h_ = P0[0]['P'][:, 1].max(); flip = (np.abs(p[:, 0]) < .11 * h_) & (p[:, 1] > .2 * h_) & ((o * nn).sum(1) < 0); nn[flip] *= -1
    # the old surface under it: along the normal first (a coat has two sides), else the nearest
    def along(sgn, off):
        r = np.concatenate([p - sgn * nn * off, sgn * nn], 1).astype('f4'); a = sc.cast_rays(o3d.core.Tensor(r)); return a['t_hit'].numpy() - off, a['primitive_ids'].numpy(), a['primitive_uvs'].numpy()
    cl = sc.compute_closest_points(o3d.core.Tensor(p.astype('f4'))); pid = cl['primitive_ids'].numpy(); puv = cl['primitive_uvs'].numpy(); fl = nrm(np.cross(q['P'][q['hi'][:, 1]] - q['P'][q['hi'][:, 0]], q['P'][q['hi'][:, 2]] - q['P'][q['hi'][:, 0]]))
    # what lies outermost is what is seen: a jacket over a shirt, even where the thinned jacket sinks into the shirt
    bad = np.ones(len(p), bool)
    reach = .08 if q.get('far') else .014 # the far-off shape lies up to 3 cm beside the old one: look much further, or the shirt shows through the jacket
    for sgn, off in ((-1, reach - .001), (1, reach - .002)):
        tt, pi, pu = along(sgn, off); pi0 = np.where(pi == 0xffffffff, 0, pi); ok = bad & (np.abs(tt) < reach) & (pi != 0xffffffff) & ((fl[pi0] * nn).sum(1) > (-.3 if q.get('far') else .25)); pid[ok] = pi[ok]; puv[ok] = pu[ok]; bad &= ~ok
    ht = q['hi'][pid]; b3 = np.stack([1 - puv[:, 0] - puv[:, 1], puv[:, 0], puv[:, 1]], 1).astype('f4'); u = (q['U'][ht] * b3[..., None]).sum(1); hn = nrm((q['N'][ht] * b3[..., None]).sum(1)); hn = np.where(((hn * nn).sum(1) < .1)[:, None], nn, hn)
    c = bil(q['cp'], u) if q['cp'] is not None else np.full((len(u), 4), 128., 'f4'); tint = np.array(q['tint']); s2l = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); l2s = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055); c[:, :3] = l2s(np.clip(s2l(c[:, :3] / 255) * tint, 0, 1)) * 255; c[:, 3] = 255
    def frame(Pp, Uu, tr, n):
        e1, e2 = Pp[tr[:, 1]] - Pp[tr[:, 0]], Pp[tr[:, 2]] - Pp[tr[:, 0]]; d1, d2 = Uu[tr[:, 1]] - Uu[tr[:, 0]], Uu[tr[:, 2]] - Uu[tr[:, 0]]; de = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; s = np.sign(np.where(de == 0, 1, de))[:, None]; T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * s; B = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * s; T = nrm(T - n * (T * n).sum(1, keepdims=True)); B = nrm(B - n * (B * n).sum(1, keepdims=True)); return T, B
    if q['np'] is not None:
        m = bil(q['np'], u)[:, :3] / 127.5 - 1; m[:, :2] *= (q['ns'] or [1, 1]); T, B = frame(q['P'], q['U'], ht, hn); hn = nrm(T * m[:, :1] + B * m[:, 1:2] + hn * m[:, 2:3])
    uvn = uvp / [W, H]; T, B = frame(P, uvn, tri, nn); z = np.maximum((hn * nn).sum(1), .2); tn = nrm(np.stack([(hn * T).sum(1), (hn * B).sum(1), z], 1)); col[X[:, 1], X[:, 0]] = c; nor[X[:, 1], X[:, 0]] = tn; done[X[:, 1], X[:, 0]] = True
    # what each corner is: skin, upper cloth, lower cloth (by its bone and its colour)
    dom = q['J'][src, 0]; T = np.full(len(src), 0 if q['kind'] == 0 else 1); 
    if q['kind'] in (1, 4):
        cc = bil(q['cp'], q['U'][src])[:, :3] if q['cp'] is not None else np.zeros((len(src), 3)); r_, g_, b_ = cc.T; warm = (r_ > 85) & (r_ > g_ * 1.12) & (g_ > b_ * 1.05) & (r_ < b_ * 2.4); nm = np.array(bones)[dom]
        for j, x in enumerate(nm):
            if hand[dom[j]] or (J['name'] != 'young' and warm[j] and any(w in x for w in (('lowerarm', 'neck', 'Head') if J['name'] in ('bram3', 'rosa') else ('lowerarm', 'neck', 'Head', 'spine_03', 'clavicle')))): T[j] = 0
            elif any(w in x for w in ('thigh', 'calf', 'foot', 'ball', 'pelvis', 'hem')): T[j] = 2
        if q['kind'] == 4: T[:] = 4
    push(P, N, uvn.astype('f4'), q['J'][src], q['K'][src], T, {m: a[src] for m, a in q['m'].items()}, f.astype('i8'), q.get('far', 0)); q['V'] = (P, N, src, f)
# colour runs out over the edges of each piece, so that small copies of the picture do not catch black
for _ in range(10):
    n = np.zeros((H, W), 'f4'); s = np.zeros_like(col); t = np.zeros_like(nor)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): r = np.roll(done, (dy, dx), (0, 1)); n += r; s += np.roll(col, (dy, dx), (0, 1)) * r[..., None]; t += np.roll(nor, (dy, dx), (0, 1)) * r[..., None]
    g = ~done & (n > 0); col[g] = s[g] / n[g][:, None]; nor[g] = t[g] / n[g][:, None]; done |= g
mean = col[done].mean(0); col[~done] = mean; col[..., 3] = 255
hairs = [q for q in P0 if q['kind'] == 3]; pic = next((q for q in hairs if q['cp'] is not None), None)
if pic is not None:
    im = Image.fromarray(pic['cp'], 'RGBA'); a = np.asarray(im).astype('f4'); k = a[..., 3:] / 255; rgb = a[..., :3] * k; 
    # bald places of the picture take the colour of the nearest hair, or strands get dark rims
    small = np.asarray(Image.fromarray(np.concatenate([rgb, k * 255], 2).clip(0, 255).astype('u1'), 'RGBA').resize((HAIR, H), Image.BOX)).astype('f4'); al = small[..., 3:] / 255; c = np.where(al > .02, small[..., :3] / np.maximum(al, .02), 0); m = (al > .02)[..., 0]; avg = c[m].mean(0) if m.any() else np.array([60, 50, 45]); c[~m] = avg; col[:, RW:, :3] = c.clip(0, 255); col[:, RW:, 3] = np.clip(small[..., 3] * 1.25, 0, 255)
for q in hairs:
    use, inv = np.unique(q['lo'], return_inverse=True); U = q['U'][use].copy(); own = q['cp'] is not None; U = np.stack([(RW + U[:, 0] * HAIR) / W, U[:, 1]], 1) if own else np.full((len(use), 2), -1.); push(q['P'][use], q['N'][use], U.astype('f4'), q['J'][use], q['K'][use], np.full(len(use), 3), {m: a[use] for m, a in q['m'].items()}, inv.reshape(-1, 3)); I2.append(I[-1])
# further than about 16 m nobody sees a strand: the skull goes out to where the hair ends and takes its colour
if hairs:
    for q in solid:
        if q.get('far') != 2 or q['kind'] != 0: continue
        P, N, src, f = q['V']; P = P.copy(); N = nrm(N); out = np.zeros(len(P)); seen = []
        for h_ in hairs:
            sc = o3d.t.geometry.RaycastingScene(); sc.add_triangles(o3d.core.Tensor(h_['P']), o3d.core.Tensor(h_['hi'].astype('u4'))); a = sc.list_intersections(o3d.core.Tensor(np.concatenate([P - N * .006, N], 1).astype('f4'))); ri, pi, pu, th = (a[k].numpy() for k in ('ray_ids', 'primitive_ids', 'primitive_uvs', 't_hit')); t3 = h_['hi'][pi]; w3 = np.stack([1 - pu.sum(1), pu[:, 0], pu[:, 1]], 1); cc = bil(h_['cp'], (h_['U'][t3] * w3[..., None]).sum(1).astype('f4')) if h_['cp'] is not None else np.full((len(pi), 4), 255.); al = cc[:, 3]; seen.append(cc[(al > 200) & (th > .008) & (th < .09)] if h_['cp'] is not None else cc[:0]); ok = (al > 90) & (th < .09); np.maximum.at(out, ri[ok], th[ok])
        # the colour the hair has on top, taken from the place of the picture that shows it
        seen = np.concatenate(seen); mc = np.median(seen[:, :3], 0) if len(seen) else np.array([45., 32, 24]); hx = col[:, RW:]; y_, x_ = np.unravel_index(np.argmin(np.where(hx[..., 3] > 250, ((hx[..., :3] - mc) ** 2).sum(-1), 1e9)), hx.shape[:2]); spot = np.array([(RW + x_ + .5) / W, (y_ + .5) / H], 'f4')
        # corners that lie in one place move as one
        _, same = np.unique((P * 1e4).round().astype(int), axis=0, return_inverse=True); same = same.ravel(); top = np.zeros(same.max() + 1); np.maximum.at(top, same, out); out = top[same]; P += N * np.maximum(out - .006, 0)[:, None]; hairy = (out[f] > 0).sum(1) >= 2; g = f[hairy].ravel(); at0 = n0 - 0
        C0 = [i for i, a in enumerate(V['P']) if len(a) == len(P) and np.allclose(a, q['V'][0])][-1]; V['P'][C0] = P; base = sum(len(a) for a in V['P'][:C0]); k3 = next(i for i, a in enumerate(I3) if len(a) == len(f) and a.min() >= base and a.max() < base + len(P)); I3[k3] = I3[k3][~hairy]
        push(P[g], N[g], np.tile(spot, (len(g), 1)), q['J'][src][g], q['K'][src][g], np.full(len(g), 3), {}, np.arange(len(g)).reshape(-1, 3), 2); print('hairy', hairy.sum(), 'of', len(f))
Image.fromarray(col.clip(0, 255).round().astype('u1'), 'RGBA').save(D + '/col.png'); nn = nor / np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-6); Image.fromarray(((nn * .5 + .5) * 255).round().clip(0, 255).astype('u1'), 'RGB').resize((1280, 1024) if BIG else (1024, 512), Image.BOX).save(D + '/nor.png')
C = {k: np.concatenate(V[k]) for k in ('P', 'N', 'U', 'J', 'K', 'T')}; I = np.concatenate(I).ravel(); I2 = np.concatenate(I2).ravel(); arr, blob = [], b''
def add(k, a, f):
    global blob
    blob += b'\0' * (-len(blob) % 4); arr.append([k, f, len(blob), a.size]); blob += a.tobytes()
assert len(C['P']) < 65536; add('index', I.astype('u2'), 'Uint16'); add('position', C['P'].astype('f4'), 'Float32'); add('normal', (np.clip(nrm(C['N']), -1, 1) * 127).round().astype('i1'), 'Int8'); add('uv', C['U'].astype('f4'), 'Float32'); add('skinIndex', C['J'], 'Uint8'); w8 = (C['K'] * 255).round().astype(int); w8[:, 0] = 255 - w8[:, 1:].sum(1); add('skinWeight', w8.clip(0, 255).astype('u1'), 'Uint8'); add('part', C['T'].astype('u1'), 'Uint8')
looks = []
for m, a in V['M'].items():
    a = np.concatenate(a)
    if np.abs(a).max() > 1e-5: looks.append(m); add('m_' + m, (a * 1e5).round().clip(-32767, 32767).astype('i2'), 'Int16')
add('coarse', I2.astype('u2'), 'Uint16'); I3 = np.concatenate(I3).ravel(); add('speck', I3.astype('u2'), 'Uint16'); h = json.dumps(dict(name=J['name'], n=len(C['P']), tris=len(I) // 3, height=round(float(C['P'][:, 1].max()), 3), looks=looks, bones=J['bones'], arrays=arr, tile=None), separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); open(f"{OUT}/{J['name']}.fig", 'wb').write(struct.pack('<I', len(h)) + h + blob)
print('triangles', len(I) // 3, 'far', len(I2) // 3, 'speck', len(I3) // 3, 'corners', len(C['P']), 'tall', C['P'][:, 1].max().round(2), 'points a metre', tpu)
