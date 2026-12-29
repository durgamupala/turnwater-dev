"""A baked piece for the game: python3 pack.py <name> <out folder> -> <name>.glb (one mesh, uv, uv1, _LAYER), <name>_light.ktx2 (rgb = sqrt(light / scale), a = how much sun arrives), <name>_tint.ktx2 (sRGB, own colour without the photo), <name>.json (scale)"""
import sys, os, json, struct, subprocess, numpy as np
from PIL import Image, ImageDraw
N, OUT = sys.argv[1:3]; WORK = os.environ.get('WORK', '/home/user/walk/'); TK = '/tmp/lab/out/proof/dl_ktx/x/bin/toktx'; d = np.load(WORK + N + '.npz'); S = d['light'].shape[0]
# how much sun: what arrived, over what would arrive on a wall that faces so (a piece that lies almost wholly in the shade has no full sun of its own to measure: 2.5 is a little under what the others find)
nl = np.zeros((S, S), 'f4'); im = Image.fromarray(nl); dr = ImageDraw.Draw(im); T = d['tri']; U = d['uv1'] * S - .5; flat_ = lambda q: abs((q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])) < 1e-5; TD = [t for t in T if not flat_(U[t])]; FD = [i for i, t in enumerate(T) if not flat_(U[t])]; ndl = np.clip(d['nor'] @ d['to'], 0, 1)
for t in TD: dr.polygon([tuple(p) for p in U[t]], fill=float(ndl[t[0]]), outline=float(ndl[t[0]]))
nl = np.asarray(im); mask = np.zeros((S, S), 'u1'); im = Image.fromarray(mask); dr = ImageDraw.Draw(im); [dr.polygon([tuple(p) for p in U[t]], fill=1, outline=1) for t in TD]; mask = np.asarray(im) > 0
raw = d['sun'][..., 0]; ok = nl > .06; full = max(np.percentile(raw[ok] / nl[ok], 97), 2.5); sun = np.where(ok, np.clip(raw / np.maximum(nl, .06) / full, 0, 1), 0)
# patches: triangles that share a corner in the light picture. Light is smoothed inside its own patch only, so nothing leaks from a sunny wall into the shade beside it
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
_, c = np.unique((d['uv1'] * 65535).round().astype('i8') @ np.array([1, 70000]), return_inverse=True); c = c.reshape(-1); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]]); _, lab = connected_components(coo_matrix((np.ones(len(e)), (c[e[:, 0]], c[e[:, 1]])), shape=(c.max() + 1,) * 2)); im = Image.fromarray(np.zeros((S, S), 'i4')); dr = ImageDraw.Draw(im); [dr.polygon([tuple(p) for p in U[t]], fill=int(lab[c[t[0]]]) + 1, outline=int(lab[c[t[0]]]) + 1) for t in TD]; ID = np.asarray(im)
def smooth(a, r, sig):
    s = np.zeros_like(a); w = np.zeros((S, S, 1), 'f4')
    for i in range(-r, r + 1):
        for j in range(-r, r + 1): k = np.exp(-(i * i + j * j) / (2 * sig * sig)); m = ((np.roll(ID, (i, j), (0, 1)) == ID) & (ID > 0))[..., None]; s += np.roll(a, (i, j), (0, 1)) * m * k; w += m * k
    return s / np.maximum(w, 1e-6)
def clean(a, on):  # the edges run on, so that no black comes in
    three = a.ndim == 3; r = np.where(on[..., None], a if three else a[..., None], np.nan).astype('f4'); import warnings; warnings.simplefilter('ignore')
    for _ in range(5):
        q = np.stack([np.roll(r, s, (0, 1)) for s in ((0, 1), (1, 0), (0, -1), (-1, 0))]); r = np.where(np.isnan(r), np.nanmean(q, 0), r)
    r = np.where(np.isnan(r), np.nanmean(r, (0, 1)), r); return r if three else r[..., 0]
# stones: greyer than their photo, and no two alike
W3 = d['pos'][T].mean(1); area = np.linalg.norm(np.cross(d['pos'][T[:, 1]] - d['pos'][T[:, 0]], d['pos'][T[:, 2]] - d['pos'][T[:, 0]]), axis=1); pt = lab[c[T[:, 0]]]; mid = np.stack([np.bincount(pt, W3[:, i] * area) / np.maximum(np.bincount(pt, area), 1e-9) for i in range(3)], 1); dice = lambda s: (np.sin(mid.round(2) @ np.array([12.9, 78.2, 37.7]) + s) * 43758.5) % 1; of = d['mats'][d['mat'][T[:, 0]]]; FT = np.ones((len(T), 3), 'f4')
for m, col, lo_, hi_ in (('slab', (.74, .80, .92), .62, 1.1), ('kerb', (.78, .83, .93), .75, 1.1), ('step', (.86, .88, .93), .85, 1.), ('trim', (.84, .87, .94), .82, 1.1), ('ashlar', (.90, .96, 1.06), .86, 1.08)):
    s = np.char.startswith(of, m); FT[s] = np.array(col) * (lo_ + (hi_ - lo_) * dice(1.)[pt[s]])[:, None] * (1 + .10 * (dice(2.)[pt[s]][:, None] - .5) * np.array([1, 0, -1.4]))
HOUSES = [m for m in json.load(open(WORK + 'deep_marks.json')) if m['piece'] == N] if os.path.exists(WORK + 'deep_marks.json') else []
PARTS = [m['z'] for m in HOUSES] or ([[z, z + 12] for z in range(-9, 87, 12)] if N == 'ground' and os.environ.get('DEEP') else [])  # what squeeze.mjs makes plainer versions of, one by one
if HOUSES: FT[np.char.startswith(of, 'roof')] = (.84, .95, .97)  # tiles a hand browner: red is the kite's alone
for mk in HOUSES:  # its own colours on shop front, door and shutters
    here = (-W3[:, 1] > mk['z'][0] - .02) & (-W3[:, 1] < mk['z'][1] + .02); FT[here & (of == mk['coat'][0])] = mk['coat'][1]
    for m, base, to in (('paint2', (.075, .115, .18), mk['paint']), ('paint0', (.075, .14, .115), mk['trim']), ('slat0', (.075, .14, .115), mk['trim']), ('frame', (.42, .38, .31), mk.get('frame', (.42, .38, .31)))): to = np.array(to); to = to * max(1, .085 / (to @ np.array([.3, .6, .1]))) if m == 'paint0' else to; FT[here & (of == m)] = (to * .72 + to @ np.array([.3, .6, .1]) * .28 * np.array([1.06, 1., .88])) / np.array(base)  # old paint has gone a little grey
def lay(ch): im = Image.fromarray(np.ones((S, S), 'f4')); dr = ImageDraw.Draw(im); [dr.polygon([tuple(p) for p in U[t]], fill=float(FT[i, ch]), outline=float(FT[i, ch])) for i, t in ((i, T[i]) for i in FD) if FT[i, 0] != 1]; return np.asarray(im)
d = dict(d); g_ = WORK + N + '_gone.npz'; d['light'] = np.maximum(d['light'][..., :3], .1 * np.load(g_)['light'][..., :3] if os.path.exists(g_) else 0); d['light'] = np.maximum(d['light'], np.array([.036, .036, .042]))  # walls that lean on a house made elsewhere are never quite black, where that house leaves an edge of them free
if HOUSES:  # one colour for each kind of wall and wood in a house, only its brightness changes: the photos' pink and green spots go
    im = Image.fromarray(np.zeros((S, S), 'i4')); dr = ImageDraw.Draw(im); hs = np.argmin(np.abs(-W3[:, 1][:, None] - np.array([sum(m['z']) / 2 for m in HOUSES])), axis=1); kinds, kd = np.unique(np.char.add(np.char.add(of, '@'), hs.astype(str)), return_inverse=True); [dr.polygon([tuple(p) for p in U[T[i]]], fill=int(kd[i]) + 1, outline=int(kd[i]) + 1) for i in FD]; I_ = np.asarray(im); C3 = d['tint'][..., :3]; g3 = C3 @ np.array([.3, .6, .1]); n_ = np.maximum(np.bincount(I_.ravel(), g3.ravel()), 1e-6); hue = np.stack([np.bincount(I_.ravel(), C3[..., c].ravel()) / n_ for c in range(3)], 1); hue[0] = 1; own_ = g3[..., None] * hue[I_]; d['tint'] = own_ + (C3 - own_) * .22
d['tint'] = d['tint'][..., :3] * np.dstack([lay(0), lay(1), lay(2)])
for mk in HOUSES:  # rain has carried soot and dust down from every sill, off the cornice and the brackets; the street splashes the foot of the wall
    im = Image.fromarray(np.zeros((S, S), 'i4')); dr = ImageDraw.Draw(im); [dr.polygon([tuple(p) for p in U[T[i]]], fill=i + 1, outline=i + 1) for i in FD]; I_ = np.asarray(im); mine = np.concatenate([[False], (-W3[:, 1] > mk['z'][0] - .3) & (-W3[:, 1] < mk['z'][1] + .3)]); y, x = np.nonzero(mine[I_]); t = T[I_[y, x] - 1]; a, b, c_ = (U[t[:, j]] for j in range(3)); p_ = np.stack([x, y], 1); cr = lambda u, v: u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]; det = cr(b - a, c_ - a); wb = np.clip(cr(p_ - a, c_ - a) / det, 0, 1)[:, None]; wc = np.clip(cr(b - a, p_ - a) / det, 0, 1)[:, None]
    at = lambda k: d[k][t[:, 0]] + (d[k][t[:, 1]] - d[k][t[:, 0]]) * wb + (d[k][t[:, 2]] - d[k][t[:, 0]]) * wc
    P_ = at('pos'); M = np.array(mk['to']); u, out_, v = (P_ @ M[:3, :3].T + M[:3, 3]).T; up = d['nor'][t[:, 0]] @ np.array([0, 0, 1.]); rng = np.random.RandomState(4)
    def wave(q, *f): r_ = 0 * q; [r_.__iadd__(np.interp(q * k, np.arange(-50, 900), rng.rand(950)) * g_) for k, g_ in f]; return r_ / sum(g_ for _, g_ in f)
    streak = np.clip(wave(u, (5., 1.), (14., 1.), (33., .7)) * 2.6 - .75, 0, 1); dark = np.zeros(len(u)); rust = np.zeros(len(u)); side = up < .5
    for s0, s1, h_ in mk['sills']:
        below = h_ - .15 - v; inside = np.clip((u - s0 + .28) / .12, 0, 1) * np.clip((s1 + .28 - u) / .12, 0, 1); ends = np.exp(-((u - s0 + .2) / .07) ** 2) + np.exp(-((u - s1 - .2) / .07) ** 2); dark += (below > 0) * np.exp(-np.maximum(below, 0) / (.35 + .9 * streak)) * inside * (.30 + .5 * streak + .5 * ends)
    for h_, reach in ((mk['top'] - .52, 1.1), (mk['G'] + mk['fh'], .5), (mk['G'], .35), *([(3.24, .25)] if mk['shop'] else [])): below = h_ - v; dark += (below > 0) * np.exp(-np.maximum(below, 0) / (reach * (.25 + streak))) * (.25 + .55 * streak)
    dark += np.exp(-((u - mk['pipe']) / .16) ** 2) * .35 * (v > .3); foot = np.clip(1 - v / (.35 + .35 * wave(u, (2., 1.), (7., 1.))), 0, 1); worn = np.exp(-((v - 1.05) / .25) ** 2) * (out_ < -.5) * .15
    k = np.ones((S, S, 3), 'f4'); f_ = np.exp(-.72 * np.clip(dark, 0, 1.4) * side)[:, None] * (1 - np.clip(foot, 0, 1)[:, None] * np.array([.42, .48, .58])) * np.array([1., 1., 1.]) ** 1; k[y, x] = f_ * (1 + worn[:, None]); d['tint'] = d['tint'] * k
light = clean(smooth(d['light'], 3, 1.6), mask); sun = clean(smooth(sun[..., None], 1, .5)[..., 0], mask); tint = clean(d['tint'][..., :3], mask); K = float(np.percentile(light[mask], 99.8))
def even(a):  # colour is spread over a hand's breadth, brightness stays sharp: the small files would show it as pink and green spots
    s = smooth(a.astype('f4'), 6, 3.5); w = np.array([.3, .6, .1]); on = ID > 0; q = s * ((a @ w) / np.maximum(s @ w, 1e-4))[..., None]; return np.where(on[..., None], q, a)
light, tint = even(light), even(tint)
# strips (window bars, edges of boards, sides of stones) are one or two dots wide in the pictures, where packing mixes them with their neighbours: they carry light and colour in their corners instead
lo = np.full((lab.max() + 1, 2), 1e9); hi = -lo; [(np.minimum.at(lo, lab[c], U), np.maximum.at(hi, lab[c], U))]; wide = hi - lo; thin = (wide.min(1) < 4.2) & (wide.max(1) < 110)
def corners(a, on):  # what the dots of its own patch say, the near ones most
    a = a.reshape(S * S, -1); order = np.argsort(ID.reshape(-1), kind='stable'); ids = ID.reshape(-1)[order]; b0, b1 = np.searchsorted(ids, np.arange(len(thin)) + 1), np.searchsorted(ids, np.arange(len(thin)) + 1, 'right'); mine = np.argsort(lab[c], kind='stable'); who = lab[c][mine]; m0, m1 = np.searchsorted(who, np.arange(len(thin))), np.searchsorted(who, np.arange(len(thin)), 'right'); r = np.zeros((len(U), a.shape[1]), 'f4')
    for k in np.flatnonzero(thin):
        v = mine[m0[k]:m1[k]]; px = order[b0[k]:b1[k]]
        if not len(v): continue
        if not len(px): q = np.clip(U[v].mean(0).round().astype(int), 0, S - 1); px = np.array([q[1] * S + q[0]])
        xy = np.stack([px % S, px // S], 1); g = max(2., wide[k].max() * .3); w = np.exp(-((U[v][:, None] - xy[None]) ** 2).sum(2) / (2 * g * g)) + 1e-9; good = on.reshape(-1)[px]; w = w * good if good.any() else w; r[v] = w @ a[px] / w.sum(1, keepdims=True)
    return r
def lit(d): r = np.where(ok, np.clip(d['sun'][..., 0] / np.maximum(nl, .06) / full, 0, 1), 0); return np.concatenate([np.sqrt(np.clip(corners(d['light'], mask) / K, 0, 1)), corners(r, mask)], 1)
flag = thin[lab[c]].astype('f4')[:, None]; VT = np.concatenate([np.clip(corners(d['tint'][..., :3], mask), 0, 1) ** (1 / 2.2), flag], 1); VL = [lit(d)]
kind_ = np.array([int(m[4:]) / 20 if m.startswith('ware') else 0 for m in map(str, d['mats'])]); g = d['layer'] == d['layer'].max() if 'glass' in d['mats'] else np.zeros(len(U), bool)  # panes: how wide and high, and a number of their own, for the room behind them
for k in np.unique(lab[c][g]): v = np.flatnonzero((lab[c] == k) & g); w = np.ptp(d['uv0'][v], 0); VT[v] = [min(w[0] / 3, 1), min(w[1] / 3, 1), (np.sin(d['pos'][v].mean(0) @ [12.9, 78.2, 37.7]) * 43758.5) % 1, kind_[d['mat'][v[0]]]]
if not N.endswith('_gone') and os.path.exists(WORK + N + '_gone.npz'): VL.append(lit(np.load(WORK + N + '_gone.npz')))
print(N, 'strips', int(thin.sum()), 'of', len(thin))
def tex(a, f, *how): p = WORK + f + '.png'; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p, compress_level=1); subprocess.run([TK, '--t2', '--genmipmap', *how, '--assign_primaries', 'none', f'{OUT}/{f}.ktx2', p], check=True); return os.path.getsize(f'{OUT}/{f}.ktx2')
FINE = ('--encode', 'uastc', '--uastc_quality', '2', '--zcmp', '10') if N.startswith('inch_') else None  # the small packing puts pink and green blocks on plain earth and painted doors
a = tex(np.dstack([np.sqrt(np.clip(light / K, 0, 1)), sun]), N + '_light', *(FINE or ('--encode', 'etc1s', '--clevel', '2', '--qlevel', '220')), '--assign_oetf', 'linear')
b = tex(np.clip(tint, 0, 1) ** (1 / 2.2), N + '_tint', *(FINE or ('--encode', 'etc1s', '--clevel', '2', '--qlevel', '255' if HOUSES else '200')), '--assign_oetf', 'linear')
json.dump(dict(light=K, note='light = K * rgb * rgb; what leaves the wall = tint * photo * light. sun = a. tint is stored as c^(1/2.2). piece stands at (S0, Y, WC)', sun=[float(d['to'][1]) * -1, float(d['to'][2]), -float(d['to'][0])], fine=float(d['fine'])), open(f'{OUT}/{N}.json', 'w'))
# the mesh: (x, -z, y) of Blender -> (z, y, -x) of the page
P = d['pos']; P = np.stack([-P[:, 1], P[:, 2], -P[:, 0]], 1); Q = d['nor']; Q = np.stack([-Q[:, 1], Q[:, 2], -Q[:, 0]], 1); L = d['layer'].astype('f4'); P = (P * 1024).round() / 1024; V = np.concatenate([P, Q.round(3), (d['uv0'] * 2048).round() / 2048, d['uv1'], L[:, None], (VT * 255).round(), *[(v * 255).round() for v in VL]], 1).astype('f4'); V, inv = np.unique(V, axis=0, return_inverse=True); I = inv.reshape(-1)[T].reshape(-1); big = len(V) > 65535; bufs = []; views = []; acc = []
def add(a, ct, ty, target, norm=False, mm=False):
    raw = a.tobytes(); off = sum(len(x) for x in bufs); bufs.append(raw + b'\0' * (-len(raw) % 4)); v = dict(buffer=0, byteOffset=off, byteLength=len(raw), target=target)
    if target == 34962: v['byteStride'] = a.dtype.itemsize * (a.shape[1] if a.ndim > 1 else 1)
    views.append(v); q = dict(bufferView=len(views) - 1, componentType=ct, count=len(a), type=ty)
    if norm: q['normalized'] = True
    if mm: q['min'] = a.min(0).tolist(); q['max'] = a.max(0).tolist()
    acc.append(q); return len(acc) - 1
n8 = np.zeros((len(V), 4), 'i1'); n8[:, :3] = (V[:, 3:6] * 127).round(); at = dict(POSITION=add(V[:, :3].astype('f4'), 5126, 'VEC3', 34962, mm=True), NORMAL=add(n8, 5120, 'VEC3', 34962, True), TEXCOORD_0=add(V[:, 6:8].astype('f4'), 5126, 'VEC2', 34962), TEXCOORD_1=add((V[:, 8:10] * 65535).round().astype('u2'), 5123, 'VEC2', 34962, True), _LAYER=add(V[:, 10].astype('f4'), 5126, 'SCALAR', 34962), _TINT=add(V[:, 11:15].astype('u1'), 5121, 'VEC4', 34962, True), **{k: add(V[:, 15 + 4 * i:19 + 4 * i].astype('u1'), 5121, 'VEC4', 34962, True) for i, k in enumerate(('_LIT', '_LITGONE')[:len(VL)])}); idx = add(I.astype('u4' if big else 'u2'), 5125 if big else 5123, 'SCALAR', 34963)
J = dict(asset=dict(version='2.0'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name=N, mesh=0)], meshes=[dict(name=N, **(dict(extras=dict(houses=PARTS)) if PARTS else {}), primitives=[dict(attributes=at, indices=idx, material=0)])], materials=[dict(name='baked')], bufferViews=views, accessors=acc, buffers=[dict(byteLength=sum(map(len, bufs)))]); j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); B = b''.join(bufs)
open(f'{OUT}/{N}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(B)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + B)
print(N, 'triangles', len(T), 'corners', len(V), 'glb', os.path.getsize(f'{OUT}/{N}.glb') // 1024, 'KB light', a // 1024, 'KB tint', b // 1024, 'KB scale', round(K, 3), 'full sun', round(float(full), 3))
