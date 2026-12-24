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
    return dict(co=co, no=cn.reshape(-1, 3), uv={k: ga(me.uv_layers[k].data, 'uv', 2) for k in ('UVMap', 'atlas', 'light')}, part=np.repeat(pt, 3), mat=np.repeat(mi, 3), mats=[m.name for m in me.materials], parts=json.loads(o['parts']))
for g in GROUPS: J[g] = grab(g)
for g in GROUPS:
    q = J[g]
    for i in np.unique(q['mat'][q['part'] != 1]): used.append(q['mats'][i]) if q['mats'][i] not in used else None
# ---- layers: one per photographed material; paint colours and metals ride on vertex colours
layers = []; info = {}; white = lambda s: s.get('turn')
for m in used:
    if m in ('glass', 'thing'): continue
    s = TABLE[m]; key = s.get('ph', '-flat')
    if key == '-flat' or white(s): k = key; tint = s['rgb'] if key == '-flat' else s.get('tint', (1, 1, 1)); extra = (tint, s.get('rough', -1), s.get('metal', 0))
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

for i, k in enumerate(layers):
    if k == '-flat': col = np.ones((TP, TP, 3), 'f4'); nr = np.zeros((TP, TP, 3), 'f4') + (.5, .5, .6)
    else:
        s = TABLE[k] if k in TABLE else dict(ph=k); col = pic(s['ph'], 'Diffuse')
        if k in TABLE and s.get('even'):              # big cloudy patches repeat across a wall: keep the grain, calm the clouds
            c = lin(col); b = c.reshape(32, TP // 32, 32, TP // 32, 3).mean((1, 3))
            for ax in (0, 1, 0, 1): b = (np.roll(b, 1, ax) + 2 * b + np.roll(b, -1, ax)) / 4
            b = np.dstack([np.asarray(Image.fromarray(np.pad(b[..., i], 8, 'wrap').astype('f4')).resize((TP * 3 // 2,) * 2, Image.BICUBIC))[TP // 4:-(TP // 4), TP // 4:-(TP // 4)] for i in range(3)]); col = srgb(np.clip(c * (c.mean((0, 1)) / b) ** s['even'], 0, 1))
        if k in TABLE and 'mute' in s: c = lin(col); g = c @ np.array([.2126, .7152, .0722], 'f4'); col = srgb(c + (g[..., None] - c) * s['mute'])
        if k in TABLE and 'tint' in s: col = srgb(np.clip(lin(col) * np.array(s['tint'], 'f4'), 0, 1))
        a, b = pic(s['ph'], 'nor_gl'), pic(s['ph'], 'Rough'); nr = np.dstack([a[..., 0], a[..., 1], b[..., 0] if b is not None else np.full((TP, TP), .8)])
    im8(col).save(f'{out}/tiles_col/{i:02}.png'); im8(nr).resize((TN, TN), Image.LANCZOS).save(f'{out}/tiles_nr/{i:02}.png')
# ---- furniture pictures
a = np.asarray(Image.open(low + '/thing_nor.png').convert('RGB'), 'f4') / 255; b = np.asarray(Image.open(low + '/thing_rough.png').convert('L'), 'f4') / 255; n_ = im8(np.dstack([a[..., 0], a[..., 1], b])); TC2 = int(os.environ.get('TC', 3072)) // 2; (n_ if n_.width <= TC2 else n_.resize((TC2, TC2), Image.LANCZOS)).save(out + '/thing_nr.png'); TC = int(os.environ.get('TC', 3072)); c_ = Image.open(low + '/thing_col.png').convert('RGB'); (c_ if c_.width <= TC else c_.resize((TC, TC), Image.LANCZOS)).save(out + '/thing_col.png', compress_level=1)
# ---- light maps: square root, scaled; the scale goes to room.json
room = dict(layers=layers, metal=[], light={}, groups=list(GROUPS))
for g in GROUPS:
    im = bpy.data.images.load(f'{os.path.abspath(lit)}/ld_{g}.exr'); w, h = im.size; a = np.zeros(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = np.nan_to_num(a.reshape(h, w, 4)[::-1, :, :3]); m = a[a.max(2) > 1e-4].mean(0); w = (float(m @ (.2126, .7152, .0722)) / m) ** (0 if g == 'outside' else .35); a = a * w.astype('f4'); top = float(np.percentile(a.max(2)[a.max(2) > 1e-5], 99.7)); room['light'][g] = round(top, 4)
    im8(np.sqrt(np.clip(a / top, 0, 1))).save(f'{out}/light_{g}.png', compress_level=1)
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
    elif o.type == 'MESH' and (o.name.startswith(('col_', 'glass_')) or (o.data.materials and o.data.materials[0].name == 'flour_dust')):
        me = o.data; me.calc_loop_triangles(); P = np.array([M @ me.vertices[v].co for t in me.loop_triangles for v in t.vertices], 'f4'); col = o.name.startswith('col_'); d = not col and not o.name.startswith('glass_')
        uv = np.array([me.uv_layers[0].data[l].uv[:] for t in me.loop_triangles for l in t.loops], 'f4') if d else None
        if d: uv = (uv - uv.min(0)) / (uv.max(0) - uv.min(0))
        m = G.mesh('dust' if d else o.name, 'col' if col else 'dust' if d else 'glass', yup(P), None if col else np.repeat(np.cross(yup(P)[1::3] - yup(P)[::3], yup(P)[2::3] - yup(P)[::3]) * 1e3, 3, 0) / np.maximum(1e-9, np.linalg.norm(np.repeat(np.cross(yup(P)[1::3] - yup(P)[::3], yup(P)[2::3] - yup(P)[::3]) * 1e3, 3, 0), axis=1, keepdims=True)), uv); G.node('dust' if d else o.name, 0, mesh=m, **({'extras': dict(tw=o['tw'])} if 'tw' in o else {}))
G.save(f'{out}/{name}.glb'); room['metal'] = [[*map(float, (0,))]]; json.dump(room, open(out + '/room.json', 'w'))
# flour on the table: noise, thinning to the edge
n = 512; rng = np.random.default_rng(4); a = np.zeros((n, n))
for k in range(2, 9): z = np.asarray(Image.fromarray(rng.random((2 ** k + 1, 2 ** k + 1)).astype('f4')).resize((n, n), Image.BICUBIC)); a += (z - .5) * .72 ** k * 3
y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]; a = np.clip((a * .8 + .62 - np.hypot(x, y) * .95) * 1.7, 0, .85) * np.clip((1 - np.maximum(abs(x), abs(y))) * 5, 0, 1); Image.fromarray(np.dstack([np.full((n, n, 3), 226, 'u1'), (a * 255).astype('u1')])).save(out + '/dust.png'); print('LAYERS', layers, room)
