"""Step 3 of 3: python pack.py LITDIR LOWDIR RECIPE(bakery) OUTDIR [tile_px]
Writes OUTDIR/<name>.glb (raw), tiles_col/ and tiles_nr/ (one picture a layer), thing_col.png, thing_nr.png, light_<group>.png, dust.png, room.json."""
import importlib, json, math, os, struct, sys
import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
lit, low, name, out = sys.argv[1:5]; TP = int(sys.argv[5]) if len(sys.argv) > 5 else 1024
R = importlib.import_module(name); TABLE = R.TABLE; TEX = os.environ.get('TEX', '/tmp/w5/phtex'); os.makedirs(out + '/tiles_col', exist_ok=True); os.makedirs(out + '/tiles_nr', exist_ok=True)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, None) ** (1 / 2.4) - .055)
TN = int(os.environ.get('TN', 768)); im8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1'))
# marks that would repeat across a wall are healed: x, y, radius, and where the patch comes from
HEAL = {'grey_plaster_03': [(155, 238, 42, 200, 60), (845, 240, 40, -210, 80), (342, 978 - 20, 40, 200, -90), (75, 165, 40, 230, 40), (897, 82, 20, -120, 60)]}
GROUPS = [g for g in ('ground', 'upper', 'outside') if os.path.exists(f'{lit}/lit_{g}.blend')]; J = {}; used = []
def grab(g):
    bpy.ops.wm.open_mainfile(filepath=f'{lit}/lit_{g}.blend'); o = bpy.data.objects['all_' + g]; me = o.data; n = len(me.polygons); L = n * 3
    def ga(c, k, w, t='f4'): a = np.zeros(L * w, t); c.foreach_get(k, a); return a.reshape(-1, w) if w > 1 else a
    vi = ga(me.loops, 'vertex_index', 1, 'i4'); co = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    cn = np.zeros(L * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); pt = np.zeros(n, 'i4'); me.attributes['part'].data.foreach_get('value', pt); mi = np.zeros(n, 'i4'); me.polygons.foreach_get('material_index', mi)
    cn = cn.reshape(-1, 3)
    if 'soft' in me.attributes:          # a rounded edge: its strip leans from one face to the other, so light runs round it
        so = np.zeros(n, 'i4'); me.attributes['soft'].data.foreach_get('value', so); so = np.repeat(so, 3) > 0; ps = np.repeat(pt, 3); key = [(*a, b) for a, b in zip((co * 1e4).round().astype('i8').tolist(), ps.tolist())]; near = {}
        fn = np.cross(co[1::3] - co[::3], co[2::3] - co[::3]); fn = np.repeat(fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12), 3, 0)
        for i in np.where(~so & (ps != 1))[0]: near.setdefault(key[i], []).append(i)
        for i in np.where(so)[0]:
            c = near.get(key[i], [])
            if c: d = fn[c] @ fn[i]; d[d > .98] = 0; b = int(np.argmax(d)); cn[i] = fn[c[b]] if d[b] > .5 else cn[i]
    return dict(co=co, no=cn, uv={k: ga(me.uv_layers[k].data, 'uv', 2) for k in ('UVMap', 'atlas', 'light')}, part=np.repeat(pt, 3), mat=np.repeat(mi, 3), mats=[m.name for m in me.materials], parts=json.loads(o['parts']))
for g in GROUPS: J[g] = grab(g)
for g, (x0, x1, y0, y1, z0, z1), away in getattr(R, 'ONE_SIDE', ()):          # a cloth of two sheets that touch: the sheet that faces `away` from every eye goes, or it shows through as dark flecks
    q = J[g]; T = q['co'].reshape(-1, 3, 3); c = T.mean(1); no = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); no /= np.linalg.norm(no, axis=1, keepdims=True) + 1e-12; s = (q['part'][::3] == 1) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1) & (no @ np.array(away, float) > .15)
    T[s] = T[s][:, :1]; q['co'] = T.reshape(-1, 3); print('ONE_SIDE', int(s.sum()), 'triangles')
def borrow(q, thin, under):
    m = np.array(q['mats'])[q['mat']]; s = np.where(m == thin)[0]; t = np.where(np.isin(m[::3], [under] if isinstance(under, str) else list(under)))[0]; T = q['co'].reshape(-1, 3, 3)[t].astype('f8'); L = q['uv']['light']; U = L.reshape(-1, 3, 2)[t].astype('f8'); a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = np.cross(a, b); A = np.maximum((n * n).sum(1), 1e-16); left = 0
    for i in s:
        p = q['co'][i] - T[:, 0]; v = (np.cross(p, b) * n).sum(1) / A; w = (np.cross(a, p) * n).sum(1) / A; d = np.abs((p * n).sum(1)) / np.sqrt(A); out_ = np.maximum(np.maximum(-v, -w), v + w - 1).clip(0) + d * 9; k = int(np.argmin(out_)); left += out_[k] > .06; L[i] = U[k, 0] * (1 - v[k] - w[k]) + U[k, 1] * v[k] + U[k, 2] * w[k]
    print('LAYERS borrowed light', thin, len(s), 'corners, off the wood', int(left))
for g in GROUPS: [borrow(J[g], a_, b_) for a_, b_ in getattr(R, 'BORROW', {}).items() if a_ in J[g]['mats']]
for g in GROUPS:
    q = J[g]
    for i in np.unique(q['mat'][q['part'] != 1]): used.append(q['mats'][i]) if q['mats'][i] not in used else None
# ---- layers: one per photographed material; paint colours and metals ride on vertex colours
layers = []; info = {}; white = lambda s: s.get('turn')
for m in used:
    if m in ('glass', 'thing'): continue
    s = TABLE[m]; key = s.get('ph', '-flat')
    if 'as' in s: k = s['as']; extra = (s['shade'], -1, 0)          # the picture of another material under a coat of colour (fields)
    elif key == '-flat' or white(s): k = key; tint = s['rgb'] if key == '-flat' else s.get('tint', (1, 1, 1)); extra = (tint, s.get('rough', -1), s.get('metal', 0))
    else: k = m; extra = ((1, 1, 1), -1, 0)
    if k not in layers: layers.append(k)
    info[m] = (layers.index(k), *extra)
flat = {}
def pic(ph, key):
    p = f'{TEX}/{ph}/{key}_1k.jpg'
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGB')
    for x, y, r, dx, dy in HEAL.get(ph, ()):
        m = Image.new('L', (4 * r, 4 * r), 0); ImageDraw.Draw(m).ellipse((r, r, 3 * r, 3 * r), fill=255); m = m.filter(ImageFilter.GaussianBlur(r / 3)); im.paste(im.crop((x + dx - 2 * r, y + dy - 2 * r, x + dx + 2 * r, y + dy + 2 * r)), (x - 2 * r, y - 2 * r), m)
    return np.asarray(im.resize((TP, TP), Image.LANCZOS), 'f4') / 255

def height(nor):          # the relief behind a normal picture, in dots
    n_ = nor * 2 - 1; z = np.maximum(n_[..., 2], .2); gx, gy = -n_[..., 0] / z, n_[..., 1] / z; gx -= gx.mean(); gy -= gy.mean(); N = len(gx); fy, fx = np.fft.fftfreq(N)[:, None] * 2j * np.pi, np.fft.fftfreq(N)[None] * 2j * np.pi; q = np.abs(fx) ** 2 + np.abs(fy) ** 2; q[0, 0] = 1
    return np.fft.ifft2((np.conj(fx) * np.fft.fft2(gx) + np.conj(fy) * np.fft.fft2(gy)) / q).real.astype('f4')
from film import film
def filmed(col, nor, metres, kind, relief=None):          # the animated-film look: stains and strong colour calmed, joints darker, relief rounder
    h = height(nor); lo, hi = np.percentile(h, (.3, 99.7)); c, h2 = film(np.maximum(lin(col), 1e-4).astype('f4'), np.clip((h - lo) / (hi - lo), 0, 1), metres, kind); h2 = h2 * (relief * len(h) / metres if relief else (hi - lo) * 1.15)          # relief: metres from the lowest to the highest point
    x = (np.roll(h2, -1, 1) - np.roll(h2, 1, 1)) / 2; y = (np.roll(h2, -1, 0) - np.roll(h2, 1, 0)) / 2; m = np.dstack([-x, y, np.ones_like(x)]); return srgb(np.clip(c, 0, 1)), m / np.linalg.norm(m, axis=2, keepdims=True) * .5 + .5
def metres(s):
    if s.get('tile'): return s['tile']
    return (json.load(open(f"{TEX}/{s['ph']}/m.json"))['i'].get('dimensions') or [2000])[0] / 1000
for i, k in enumerate(layers):
    if k == '-flat': col = np.ones((TP, TP, 3), 'f4'); nr = np.zeros((TP, TP, 3), 'f4') + (.5, .5, .6)
    else:
        s = TABLE[k] if k in TABLE else dict(ph=k); col = pic(s['ph'], 'Diffuse')
        fk = s.get('film') or next((t['film'] for t in TABLE.values() if t.get('ph') == s['ph'] and t.get('film')), None); a = pic(s['ph'], 'nor_gl')
        if fk: col, a = filmed(col, a, metres(s), fk, s.get('relief'))
        if k in TABLE and s.get('even'):              # big cloudy patches repeat across a wall: keep the grain, calm the clouds
            c = lin(col); b = c.reshape(32, TP // 32, 32, TP // 32, 3).mean((1, 3))
            for ax in (0, 1, 0, 1): b = (np.roll(b, 1, ax) + 2 * b + np.roll(b, -1, ax)) / 4
            b = np.dstack([np.asarray(Image.fromarray(np.pad(b[..., i], 8, 'wrap').astype('f4')).resize((TP * 3 // 2,) * 2, Image.BICUBIC))[TP // 4:-(TP // 4), TP // 4:-(TP // 4)] for i in range(3)]); col = srgb(np.clip(c * (c.mean((0, 1)) / b) ** s['even'], 0, 1))
        if k in TABLE and 'soft' in s: c = lin(col); m_ = c.mean((0, 1)); col = srgb(np.clip(m_ * (np.maximum(c, 1e-4) / m_) ** s['soft'], 0, 1))
        if k in TABLE and 'mute' in s: c = lin(col); g = c @ np.array([.2126, .7152, .0722], 'f4'); col = srgb(c + (g[..., None] - c) * s['mute'])
        if k in TABLE and 'tint' in s: col = srgb(np.clip(lin(col) * np.array(s['tint'], 'f4'), 0, 1))
        if k in TABLE and 'cap' in s: c = lin(col); col = srgb(np.dstack([np.minimum(c[..., 0], s['cap'][0] * c[..., 1]), c[..., 1], np.minimum(c[..., 2], s['cap'][1] * c[..., 1])]))          # red and blue held to so much of green: no lilac
        b = pic(s['ph'], 'Rough'); nr = np.dstack([a[..., 0], a[..., 1], b[..., 0] if b is not None else np.full((TP, TP), .8)])
    im8(col).save(f'{out}/tiles_col/{i:02}.png'); im8(nr).resize((TN, TN), Image.LANCZOS).save(f'{out}/tiles_nr/{i:02}.png')
# ---- furniture pictures
def repaint(im, val):          # one thing gets another colour without baking its picture again
    n = im.shape[0]
    for g, (x, y, z), r, h, *v in getattr(R, 'REPAINT', ()):
        q = J[g]; c = q['co'].reshape(-1, 3, 3).mean(1); s = np.repeat((q['part'][::3] == 1) & (np.hypot(c[:, 0] - x, c[:, 1] - y) < r) & (c[:, 2] > z + .004) & (c[:, 2] < z + h), 3); m = Image.new('L', (n, n), 0); d = ImageDraw.Draw(m)
        for t in q['uv']['atlas'][s].reshape(-1, 3, 2): p = [(u * n - .5, (1 - w) * n - .5) for u, w in t]; d.polygon(p, fill=255); d.line(p + p[:1], fill=255, width=5)
        im[np.asarray(m) > 0] = v[val]; print('REPAINT', int(s.sum() // 3), 'triangles')
    return im
a = np.asarray(Image.open(low + '/thing_nor.png').convert('RGB'), 'f4') / 255; b = np.asarray(Image.open(low + '/thing_rough.png').convert('L'), 'f4') / 255; b = repaint(b.copy(), 1); n_ = im8(np.dstack([a[..., 0], a[..., 1], b])); TC2 = int(os.environ.get('TC', 3072)) // 2; (n_ if n_.width <= TC2 else n_.resize((TC2, TC2), Image.LANCZOS)).save(out + '/thing_nr.png'); TC = int(os.environ.get('TC', 3072)); c_ = Image.open(low + '/thing_col.png').convert('RGB'); t_ = np.asarray(c_, 'f4') / 255; t_ = repaint(lin(t_), 0); g_ = (t_ @ np.array([.3, .6, .1], 'f4'))[..., None]; c_ = im8(srgb((g_ + (t_ - g_) * getattr(R, 'CALM', (.8, .92))[0]) * getattr(R, 'CALM', (.8, .92))[1])); (c_ if c_.width <= TC else c_.resize((TC, TC), Image.LANCZOS)).save(out + '/thing_col.png', compress_level=1)
# ---- light maps: cube root, so that dim walls keep fine steps, scaled; the scale goes to room.json
room = dict(**({'foot': R.FOOT} if hasattr(R, 'FOOT') else {}), layers=layers, metal=[], light={}, groups=list(GROUPS))
def paint(g, sel):          # the light picture's dots under these corners, two dots wider
    n = np.load(f'{lit}/clean_{g}.npy', mmap_mode='r').shape[0]; im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im); uv = J[g]['uv']['light'][sel].reshape(-1, 3, 2)
    for t in uv: p = [(u * n - .5, (1 - v) * n - .5) for u, v in t]; d.polygon(p, fill=255); d.line(p + p[:1], fill=255, width=4)
    return np.asarray(im) > 0
def spot(g, m): q = J[g]; return paint(g, np.array([x == m for x in q['mats']])[q['mat']])
def face_out(g):          # doors to the open air name the way out in their extras: out = [x, y] in Blender's axes
    q = J[g]; s = np.zeros(len(q['part']), bool)
    for i, p in enumerate(q['parts']):
        o = json.loads(p['tw'] or '{}').get('out')
        if o: f = np.cross(q['co'][1::3] - q['co'][::3], q['co'][2::3] - q['co'][::3]); s |= (q['part'] == i + 2) & np.repeat(f[:, 0] * o[0] + f[:, 1] * o[1] > .5 * np.linalg.norm(f, axis=1), 3)
    return paint(g, s)
for g in GROUPS:
    a = np.load(f'{lit}/clean_{g}.npy').astype('f4')[::-1]; m = a[a.max(2) > 1e-4].mean(0); w = (float(m @ (.2126, .7152, .0722)) / m) ** (.4 if g == 'outside' else .35); w = w * np.array(getattr(R, 'OUT_TINT', (1, 1, 1))) if g == 'outside' else w; a = a * w.astype('f4'); kn = float(np.median(a.max(2)[a.max(2) > 1e-4])) * 3; mx = np.maximum(a.max(2, keepdims=True), 1e-6)
    if g != 'outside': a = np.where(face_out(g)[..., None], a / mx * (mx * .27) ** 1.25, np.where(mx > kn, a / mx * kn * (1 + np.log(mx / kn) * .2), a)); a = np.where(face_out(g)[..., None], a, a * 1.904 * getattr(R, 'GAIN', 1)); em = spot(g, 'ember') | spot(g, 'flame'); a[em] = (.3, .3, .3)          # a door's outer face is lit like the street; embers shine by themselves
    for i, p in enumerate(J[g]['parts']):          # a part lit elsewhere (tw `like`) gets the brightness and colour of the one it stands for
        like = json.loads(p['tw'] or '{}').get('like'); k = [q['name'] for q in J[g]['parts']].index(like) if like else -1
        if k >= 0: m0, m1 = (paint(g, J[g]['part'] == 2 + j) for j in (i, k)); f = a[m1].mean(0) / a[m0].mean(0); a[m0] *= f; print('LAYERS', p['name'], 'lit like', like, f.round(3))
    top = float(np.percentile(a.max(2)[a.max(2) > 1e-5], 99.7)); top = top if g != 'ground' else max(top, .45); room['light'][g] = round(top, 4); room['curve'] = 3; room['lift'] = .8
    im8(np.cbrt(np.clip(a / top, 0, 1))).save(f'{out}/light_{g}.png', compress_level=1)
# ---- weather: a recipe with stain(co, normal, material) paints one small picture that follows the light's own layout; it multiplies the colour, so sun and shade both show it
if hasattr(R, 'stain') and 'outside' in J:
    q = J['outside']; n = int(os.environ.get('SN', 1024)); A = np.ones((n, n, 3), 'f4'); W = np.full((n, n), -9., 'f4'); s = np.flatnonzero(q['part'][::3] == 0); T3, N3, U3 = (a.reshape(-1, 3, a.shape[1])[s].astype('f8') for a in (q['co'], q['no'], q['uv']['light'])); M3 = np.array(q['mats'])[q['mat'][::3][s]]; at, co_, no_, ma_, w_ = [], [], [], [], []
    for t, c, nn, m in zip(U3 * n - .5, T3, N3, M3):
        x0, y0 = np.maximum(0, np.floor(t.min(0) - 2)).astype(int); x1, y1 = np.minimum(n - 1, np.ceil(t.max(0) + 2)).astype(int); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = np.cross(t[1] - t[0], t[2] - t[0])
        if abs(d) < 1e-9: continue
        b = ((X - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (Y - t[0, 1])) / d; c2 = ((t[1, 0] - t[0, 0]) * (Y - t[0, 1]) - (X - t[0, 0]) * (t[1, 1] - t[0, 1])) / d; w = np.stack([1 - b - c2, b, c2], -1); e = np.array([np.linalg.norm(t[(j + 1) % 3] - t[(j + 2) % 3]) for j in range(3)]) / abs(d); inn = (w / e).min(-1); k = inn > -2.2          # how far inside, in dots
        at.append(np.stack([Y[k], X[k]], 1)); co_.append(w[k] @ c); no_.append(w[k] @ nn); ma_.append(np.full(int(k.sum()), m)); w_.append(np.minimum(inn[k], 0))
    at, co_, no_, ma_, w_ = (np.concatenate(a) for a in (at, co_, no_, ma_, w_)); o = np.argsort(w_, kind='stable'); at = at[o]; A[at[:, 0], at[:, 1]] = R.stain(co_, no_, ma_)[o]; room['stain'] = getattr(R, 'STAIN_TOP', 1.6); im8(A[::-1] / room['stain']).save(f'{out}/light_stain.png', compress_level=1); print('LAYERS weather', len(at), A.mean((0, 1)).round(3))
if os.path.exists(f'{lit}/sun_outside.npy'): room['sun'] = 1; im8(np.load(f'{lit}/sun_outside.npy').astype('f4')[::-1]).save(f'{out}/light_sun.png', compress_level=1)
# ---- geometry
class Glb:
    def __init__(self): self.b = b''; self.j = dict(asset=dict(version='2.0', generator='explore/pack.py'), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name='building', children=[])], meshes=[], accessors=[], bufferViews=[], materials=[], extensionsUsed=[])
    def acc(self, a, t, ct, target, norm=False):
        d = a.tobytes(); d += b'\0' * (-len(d) % 4); self.j['bufferViews'].append(dict(buffer=0, byteOffset=len(self.b), byteLength=len(a.tobytes()), target=target)); self.b += d; q = dict(bufferView=len(self.j['bufferViews']) - 1, componentType=ct, count=len(a), type=t)
        if norm: q['normalized'] = True
        if t == 'VEC3' and ct == 5126: q['min'] = a.min(0).tolist(); q['max'] = a.max(0).tolist()
        self.j['accessors'].append(q); return len(self.j['accessors']) - 1
    def mat(self, n):
        for i, m in enumerate(self.j['materials']):
            if m['name'] == n: return i
        self.j['materials'].append(dict(name=n, doubleSided=n.startswith('thing'), pbrMetallicRoughness=dict(metallicFactor=0))); return len(self.j['materials']) - 1
    def mesh(self, n, mat, co, no=None, uv=None, li=None, col=None):
        cols = [co.round(5)] + [x for x in (None if no is None else no.round(3), None if uv is None else uv.round(5), None if li is None else li.round(6), None if col is None else col.round(4)) if x is not None]
        _, ix, inv = np.unique(np.hstack(cols).astype('f4'), axis=0, return_index=True, return_inverse=True); at = dict(POSITION=self.acc(co[ix].astype('<f4'), 'VEC3', 5126, 34962))
        if no is not None: at['NORMAL'] = self.acc(no[ix].astype('<f4'), 'VEC3', 5126, 34962)
        if uv is not None: at['TEXCOORD_0'] = self.acc((uv[ix] * (1, -1) + (0, 1)).astype('<f4'), 'VEC2', 5126, 34962)
        if li is not None: at['TEXCOORD_1'] = self.acc((li[ix] * (1, -1) + (0, 1)).astype('<f4'), 'VEC2', 5126, 34962)
        if col is not None: at['COLOR_0'] = self.acc((np.clip(col[ix], 0, 1) * 255 + .5).astype('u1'), 'VEC4', 5121, 34962, True)
        inv = inv.ravel(); t = inv.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; self.j['meshes'].append(dict(name=n, primitives=[dict(attributes=at, indices=self.acc(t.ravel().astype('<u4'), 'SCALAR', 5125, 34963), material=self.mat(mat))])); print('MESH', n, len(t)); return len(self.j['meshes']) - 1
    def node(self, n, parent=0, **k): self.j['nodes'].append(dict(name=n, **k)); i = len(self.j['nodes']) - 1; self.j['nodes'][parent].setdefault('children', []).append(i); return i
    def save(self, p):
        self.j['buffers'] = [dict(byteLength=len(self.b))]; self.j.pop('extensionsUsed'); js = json.dumps(self.j).encode(); js += b' ' * (-len(js) % 4); open(p, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(self.b)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(self.b), 0x004E4942) + self.b)
yup = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); G = Glb(); tris = 0
def put(q, sel, n, g, parent=0, pivot=(0, 0, 0), kind='shell'):
    if not sel.any(): return
    co = yup(q['co'][sel] - np.array(pivot, 'f4')); no = yup(q['no'][sel]); li = q['uv']['light'][sel]
    if kind == 'glass': m = G.mesh(n, 'glass', co, no)
    elif kind == 'thing': m = G.mesh(n, 'thing_' + g, co, no, q['uv']['atlas'][sel], li)
    else:
        a = np.array([[*info[x][1], (info[x][0] + 64 * (info[x][3] > .9)) / 255] if x in info else [1, 1, 1, 0] for x in q['mats']], 'f4')[q['mat'][sel]]; a[:, :3] = srgb(a[:, :3]); m = G.mesh(n, 'shell_' + g, co, no, q['uv']['UVMap'][sel], li, a)
    G.node(n, parent, mesh=m)
for g in GROUPS:
    q = J[g]; gl = np.array([m == 'glass' for m in q['mats']])[q['mat']]; sh = q['part'] == 0
    put(q, sh & ~gl, 'shell_' + g, g); put(q, q['part'] == 1, 'thing_' + g, g, kind='thing'); put(q, sh & gl, 'glass_' + g, g, kind='glass')
    for i, p in enumerate(q['parts']):
        s = q['part'] == i + 2; pv = p['pivot']; h = json.loads(p['tw'] or '{}').get('shift', [0, 0, 0]); n = G.node(p['name'], 0, translation=[pv[0] + h[0], pv[2] + h[2], -pv[1] - h[1]], extras=dict(tw=p['tw'])); put(q, s & ~gl, p['name'] + '_leaf', g, n, pv, 'thing' if p.get('thing') else 'shell'); put(q, s & gl, p['name'] + '_glass', g, n, pv, 'glass')
bpy.ops.wm.open_mainfile(filepath=low + '/low.blend')
for o in bpy.data.objects:
    M = o.matrix_world
    if o.type == 'EMPTY' and o.name.startswith('use_'): t = M.translation; G.node(o.name, 0, translation=[t.x, t.z, -t.y], extras=dict(tw=o['tw']))
    elif o.type == 'MESH' and (o.name.startswith(('col_', 'glass_', 'flame_', 'water_')) or (o.data.materials and o.data.materials[0].name == 'flour_dust')):
        me = o.data; me.calc_loop_triangles(); P = np.array([M @ me.vertices[v].co for t in me.loop_triangles for v in t.vertices], 'f4'); col = o.name.startswith('col_'); fl = o.name.startswith(('flame_', 'water_')); d = not col and not fl and not o.name.startswith('glass_')
        uv = np.array([me.uv_layers[0].data[l].uv[:] for t in me.loop_triangles for l in t.loops], 'f4') if d or fl else None
        if fl: uv = uv * (1, -1) + (0, 1)          # the shaders of fire and water count upward, mesh() turns pictures over: undo it, or flames hang from the ceiling
        if d: uv = (uv - uv.min(0)) / (uv.max(0) - uv.min(0))
        m = G.mesh('dust' if d else o.name, 'col' if col else 'dust' if d else 'water' if o.name.startswith('water_') else 'flame' if fl else 'glass', yup(P), None if col else np.repeat(np.cross(yup(P)[1::3] - yup(P)[::3], yup(P)[2::3] - yup(P)[::3]) * 1e3, 3, 0) / np.maximum(1e-9, np.linalg.norm(np.repeat(np.cross(yup(P)[1::3] - yup(P)[::3], yup(P)[2::3] - yup(P)[::3]) * 1e3, 3, 0), axis=1, keepdims=True)), uv); G.node('dust' if d else o.name, 0, mesh=m, **({'extras': dict(tw=o['tw'])} if 'tw' in o else {}))
G.save(f'{out}/{name}.glb'); room['metal'] = [[*map(float, (0,))]]; json.dump(room, open(out + '/room.json', 'w'))
# flour on the table: noise, thinning to the edge
n = 512; rng = np.random.default_rng(4); a = np.zeros((n, n))
for k in range(2, 9): z = np.asarray(Image.fromarray(rng.random((2 ** k + 1, 2 ** k + 1)).astype('f4')).resize((n, n), Image.BICUBIC)); a += (z - .5) * .72 ** k * 3
y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; q1, q2, q3 = getattr(R, 'DUST_SOFT', (1.7, .85, .62)); a = np.clip((a * .8 + q3 - np.hypot(x, y) * .95) * q1, 0, q2) * np.clip((1 - np.maximum(abs(x), abs(y))) * 5, 0, 1); Image.fromarray(np.dstack([np.zeros((n, n, 3), 'u1') + np.array(getattr(R, 'DUST', (226, 226, 226)), 'u1'), (a * 255).astype('u1')])).save(out + '/dust.png'); print('LAYERS', layers, room)
