#!/usr/bin/env python3
"""Planted-fault tests for the shared paste, patches and colour checks (Duet job 43, 12 Dec). CPU only, no network, no
Blender: numpy + PIL, with real Poly Haven textures from public/tex/pbr as the material of every planted case.
Each fault is planted in its own copy next to a clean twin, and must fail its check for the right reason (the expected
words must be in the reason). Then every real asset in the repo is run through the same checks and must not fail any
rule added here.
  python3 tools/pipes/qa/tests/paste_colour_faults.py [--quick]   exit 1 if a fault is missed or a clean case is flagged
  --quick skips the real-asset sweep over all 101 glbs (about a minute)."""
import glob, io, json, os, shutil, struct, sys, tempfile
import numpy as np
os.environ.setdefault('PASTE_EDGE_MIN', '0.2'); os.environ.setdefault('PASTE_FOCUS_DN', '1'); os.environ.setdefault('PASTE_SHIFT_D_GROUND', '0.05')   # planted faults judged at the synthetic bars; on real pod shots these three are report-only / looser (real-scan controls read like the faults)
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); Q = os.path.dirname(HERE); ROOT = os.path.abspath(os.path.join(Q, '..', '..', '..'))
sys.path.insert(0, Q); sys.path.insert(0, HERE)
import glb_audit as GA, tiling, patches, paste_gate as PG, colour_gate as CG, decal_gap as DG, field_shot as F
T = tempfile.mkdtemp(prefix='pcf_'); PBR = os.path.join(ROOT, 'public', 'tex', 'pbr')
QUICK = '--quick' in sys.argv
bad = 0; n_ok = 0

def report(name, ok, why):
  global bad, n_ok
  bad += not ok; n_ok += ok; print('ok  ' if ok else 'MISS', name, '|', why)

def expect_fail(name, reasons, words):
  """reasons: list of strings the check gave; the fault is caught when one of them holds all of `words`"""
  hit = [r for r in reasons if all(w.lower() in r.lower() for w in words)]
  report('fault: ' + name, bool(hit), hit[0] if hit else ('missed; got: ' + ('; '.join(reasons) or 'PASS')))

def expect_pass(name, reasons):
  report('clean: ' + name, not reasons, '; '.join(reasons) or 'PASS')

def tex(name, size=512): return np.asarray(Image.open(os.path.join(PBR, name)).convert('RGB').resize((size, size)), np.float32) / 255
def png(a):
  b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(b, 'PNG'); return b.getvalue()

# ---------------------------------------------------------------- tiny glb writer (POSITION, NORMAL, TEXCOORD_0, PNG maps)
def glb(path, prims, mats, nodes=None):
  """prims: [(P (n,3), UV (n,2) or None, T (m,3), material index, mesh name)]; mats: [dict(name, base, factor, metal, rough,
  mr, normal, spec)]; nodes: optional node list (default one node per mesh)"""
  blob = bytearray(); views = []; accs = []
  def view(data):
    while len(blob) % 4: blob.append(0)
    views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}); blob.extend(data); return len(views) - 1
  def acc(a, ctype, typ):
    a = np.ascontiguousarray(a, np.float32 if ctype == 5126 else np.uint32); d = {'bufferView': view(a.tobytes()), 'componentType': ctype, 'count': int(len(a)), 'type': typ}
    if typ == 'VEC3': d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
    accs.append(d); return len(accs) - 1
  images = []; textures = []
  def texref(img):
    images.append({'bufferView': view(png(img)), 'mimeType': 'image/png'}); textures.append({'source': len(images) - 1}); return {'index': len(textures) - 1}
  meshes = []
  for P, UV, Tr, mi, mname in prims:
    P = np.asarray(P, float); Tr = np.asarray(Tr)
    at = {'POSITION': acc(P, 5126, 'VEC3'), 'NORMAL': acc(DG.vertex_normals(P, Tr), 5126, 'VEC3')}
    if UV is not None: at['TEXCOORD_0'] = acc(UV, 5126, 'VEC2')
    meshes.append({'name': mname, 'primitives': [{'attributes': at, 'indices': acc(Tr.ravel(), 5125, 'SCALAR'), 'material': mi}]})
  materials = []
  for m in mats:
    pbr = {'metallicFactor': m.get('metal', 0.0), 'roughnessFactor': m.get('rough', 0.85)}
    if m.get('factor') is not None: pbr['baseColorFactor'] = list(m['factor'])
    if m.get('base') is not None: pbr['baseColorTexture'] = texref(m['base'])
    if m.get('mr') is not None: pbr['metallicRoughnessTexture'] = texref(m['mr'])
    d = {'name': m['name'], 'pbrMetallicRoughness': pbr}
    if m.get('normal') is not None: d['normalTexture'] = texref(m['normal'])
    if m.get('spec', 0.3) is not None: d['extensions'] = {'KHR_materials_specular': {'specularFactor': m.get('spec', 0.3)}}
    materials.append(d)
  if nodes is None: nodes = [{'name': meshes[i]['name'], 'mesh': i} for i in range(len(meshes))]
  roots = [i for i in range(len(nodes)) if not any(i in n.get('children', []) for n in nodes)]
  J = {'asset': {'version': '2.0'}, 'extensionsUsed': ['KHR_materials_specular'], 'scene': 0, 'scenes': [{'nodes': roots}], 'nodes': nodes,
       'meshes': meshes, 'materials': materials, 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
  if images: J['images'] = images; J['textures'] = textures
  while len(blob) % 4: blob.append(0)
  js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
  out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
  open(path, 'wb').write(out); return path

def grid(n=12, size=0.6):   # a gently domed stone slab, UVs 0..1
  u = np.linspace(0, 1, n + 1); U, V = np.meshgrid(u, u); x, y = (U - 0.5) * size, (V - 0.5) * size
  P = np.stack([x.ravel(), y.ravel(), (0.04 * np.cos(np.pi * (U - 0.5)) * np.cos(np.pi * (V - 0.5))).ravel()], 1)
  i = np.arange(n)[None, :] + (n + 1) * np.arange(n)[:, None]; i = i.ravel()
  Tr = np.concatenate([np.stack([i, i + 1, i + n + 2], 1), np.stack([i, i + n + 2, i + n + 1], 1)])
  return P, np.stack([U.ravel(), V.ravel()], 1), Tr

def cylinder(seg=32, rings=6, r=0.15, h=0.9, split_seam=True):
  """a post or log: UV u runs around it. split_seam False = the last strip shares the first column's vertices (u=0), so its
  faces run u 0.97 -> 0 and smear the whole texture across one strip (an unwrap that forgot its seam)."""
  cols = seg + 1 if split_seam else seg; P = []; UV = []
  for k in range(rings + 1):
    for j in range(cols):
      a = 2 * np.pi * j / seg; P.append((r * np.cos(a), r * np.sin(a), h * k / rings)); UV.append((j / seg, k / rings))
  Tr = []
  for k in range(rings):
    for j in range(seg):
      a, b = k * cols + j, k * cols + (j + 1) % cols; c, d = a + cols, b + cols; Tr += [(a, b, d), (a, d, c)]
  return np.array(P), np.array(UV), np.array(Tr)

def audit_rules(path, rules):
  v, out = GA.audit(path); return ['%s %s: %s' % (o['rule'], o['sev'], o['msg']) for o in out if o['rule'] in rules and o['sev'] == 'FAIL']

STONE = 'rock_face_03'
d_srgb = tex(STONE + '_d.webp', 256); n_map = tex(STONE + '_n.webp', 256)
def stone(**kw):
  m = dict(name='weathered_granite', base=d_srgb, normal=n_map, metal=0.0, rough=0.85, spec=0.3); m.update(kw); return m
def slab(path, **kw):
  P, UV, Tr = grid(); return glb(os.path.join(T, path), [(P, UV, Tr, 0, 'slab')], [stone(**kw)])

# ================================================================ 1. glb material checks (glb_audit)
RULES = ('albedo', 'dark', 'metal', 'nonmetal', 'normal', 'uvstretch', 'spec')
print('== glb material checks')
expect_pass('granite slab, real Poly Haven maps', audit_rules(slab('clean.glb'), RULES))
lin_d = GA.lin(d_srgb)
def to_srgb(l): return F.srgb(np.clip(l, 0, 1))
expect_fail('base colour too dark (a bake with its light off: linear x0.04)', audit_rules(slab('dark.glb', base=to_srgb(lin_d * 0.04)), RULES), ['dark', 'near black'])
expect_fail('base colour too bright (painted from an over-exposed photo: linear x3)', audit_rules(slab('bright.glb', base=to_srgb(lin_d * 3)), RULES), ['albedo', 'brighter than linear 0.3'])
expect_fail('base colour sRGB values stored twice (gamma applied twice: paler)', audit_rules(slab('twice.glb', base=F.srgb(F.srgb(lin_d))), RULES), ['albedo'])
expect_fail('metalness 1.0 on a stone (image-to-3D default)', audit_rules(slab('metal.glb', metal=1.0), RULES), ['metal', 'on a non-metal'])
mr = np.zeros((64, 64, 3)); mr[..., 1] = 0.85; mr[..., 2] = 1.0
expect_fail('metal map white on a stone (rough map reused as metalness)', audit_rules(slab('metal_tex.glb', metal=1.0, mr=mr, rough=1.0), RULES), ['metal', 'on a non-metal'])
expect_fail('iron blade marked non-metal (metalness 0)', audit_rules(slab('blade0.glb', name='iron_blade', base=None, normal=None, factor=(0.56, 0.57, 0.58, 1), metal=0.0), RULES), ['nonmetal', 'bare metal'])
expect_pass('iron blade marked metal', audit_rules(slab('blade1.glb', name='iron_blade', base=None, normal=None, factor=(0.56, 0.57, 0.58, 1), metal=1.0, rough=0.4), RULES))
expect_pass('rusted iron as a dielectric (rust is not bare metal)', audit_rules(slab('rust.glb', name='rusted_iron', base=None, normal=None, factor=(0.25, 0.1, 0.05, 1), metal=0.0), RULES))
nf = n_map.copy(); nf[..., 1] = 1 - nf[..., 1]
expect_fail('normal map green flipped (DirectX map in a glTF)', audit_rules(slab('flip.glb', normal=nf), RULES), ['normal', 'flipped'])
for nm in ('dry_riverbed_rock', 'bark_brown_01', 'brown_leather'):
  a = tex(nm + '_n.webp', 256); a[..., 1] = 1 - a[..., 1]
  expect_fail('%s normal map green flipped' % nm, audit_rules(slab('flip_%s.glb' % nm, normal=a), RULES), ['normal', 'flipped'])
P, UV, Tr = cylinder(split_seam=True); bark = tex('bark_brown_01_d.webp', 256)
post = dict(name='oak_post_bark', base=bark, normal=tex('bark_brown_01_n.webp', 256))
expect_pass('bark post, UV seam split', audit_rules(glb(os.path.join(T, 'post.glb'), [(P, UV, Tr, 0, 'post')], [post]), RULES))
P, UV, Tr = cylinder(split_seam=False)
expect_fail('bark post, UV seam not split (one strip smears the whole texture)', audit_rules(glb(os.path.join(T, 'post_seam.glb'), [(P, UV, Tr, 0, 'post')], [post]), RULES), ['uvstretch', 'across a UV seam'])

# sheen (colour_gate.sheen_check): dry wood at the glTF default specular mirrors the sky
expect_pass('weathered wood with low sheen', CG.sheen_check(slab('wood_ok.glb', name='weathered_wood', base=tex('rough_wood_d.webp', 256), normal=None))['issues'])
expect_fail('weathered wood at glTF default specular (sky sheen)', CG.sheen_check(slab('wood_sheen.glb', name='weathered_wood', base=tex('rough_wood_d.webp', 256), normal=None, spec=None))['issues'], ['sheen too high'])

# ================================================================ 2. texture checks (tiling.seam, tiling.score, patches)
print('== texture checks')
def L_(a): return a @ np.array([0.2126, 0.7152, 0.0722])
def seam_iss(a):
  v, h = tiling.seam(L_(a)); return [] if max(v, h) <= tiling.SEAM_MAX else ['seam shows where the texture tiles (left-right x%.2f, top-bottom x%.2f > %.1f)' % (v, h, tiling.SEAM_MAX)]
r3 = tex(STONE + '_d.webp')
expect_pass('rock_face_03 tiles without a seam', seam_iss(r3))
ramp = np.linspace(0.78, 1.0, 512)[None, :, None]
expect_fail('light falloff baked across the texture (edges no longer meet)', seam_iss(r3 * ramp), ['seam'])
big = tex('dry_riverbed_rock_d.webp', 1024)
expect_fail('a crop that was never made to tile', seam_iss(big[100:612, 333:845]), ['seam'])
def tile_iss(a, lim=0.3):
  s, lag = tiling.score(L_(a)); return [] if s <= lim else ['visible repeat (tiling score %.2f > %.2f, period %.0f px)' % (s, lim, lag)]
fg = tex('forest_ground_04_d.webp')
expect_pass('forest ground at one tile per frame', tile_iss(fg))
small = np.asarray(Image.fromarray((fg * 255).astype(np.uint8)).resize((128, 128)), np.float32) / 255
expect_fail('forest ground tiled 4 x 4 across the frame', tile_iss(np.tile(small, (4, 4, 1))), ['visible repeat'])
def patch_iss(a):
  b, p = patches.measure(patches.srgb2lin(a)); return [] if p <= patches.PATCH_MAX else ['white patch (%.1f%% of the surface in pale grey patches > %.1f%%)' % (p * 100, patches.PATCH_MAX * 100)]
expect_pass('rock_face_03 albedo', patch_iss(r3))
Y, X = np.mgrid[0:512, 0:512] / 512.
glare = np.exp(-(((X - 0.62) / 0.07) ** 2 + ((Y - 0.4) / 0.05) ** 2))[..., None]
expect_fail('baked glare on the albedo', patch_iss(r3 * (1 - glare) + 0.82 * glare), ['white patch'])
bleach = (np.exp(-(((X - 0.3) / 0.12) ** 2 + ((Y - 0.7) / 0.04) ** 2)) > 0.5)[..., None]
expect_fail('sun-bleached streak on wood', patch_iss(np.where(bleach, 0.25 * tex('rough_wood_d.webp') + 0.6, tex('rough_wood_d.webp'))), ['white patch'])
rng = np.random.default_rng(7); sp = np.zeros((512, 512, 1)); sp[rng.integers(0, 512, 400), rng.integers(0, 512, 400)] = 1
expect_pass('scattered pale specks (straw ends) are not a patch', patch_iss(np.where(sp > 0, 0.85, r3)))

# ================================================================ 3. colour against real objects (colour_gate.limits/judge)
print('== colour gate')
STONES = ['rock_face_03', 'rock_face', 'dry_riverbed_rock', 'aerial_rocks_02', 'river_small_rocks', 'rocky_terrain_02', 'mossy_rock', 'lichen_rock']
def studio(name, mode=None, size=256):
  """a studio shot: the texture on a lit dome on a grey sweep. mode: 'linear_as_srgb' (linear numbers stored in an sRGB
  texture, decoded once more) or 'srgb_twice' (sRGB numbers read as linear, never decoded)"""
  t = GA.lin(tex(name + '_d.webp', size))
  if mode == 'linear_as_srgb': t = GA.lin(t)
  if mode == 'srgb_twice': t = F.srgb(t)
  Yy, Xx = np.mgrid[0:size, 0:size] / size; u, v = (Xx - .5) / .36, (Yy - .52) / .3; r2 = u * u + v * v
  nz = np.sqrt(np.clip(1 - r2, 0, 1)); N = np.stack([u, v, nz * 1.3], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
  Ld = np.array([-.4, -.6, .7]); Ld /= np.linalg.norm(Ld); sh = np.clip(N @ Ld, 0, 1) * 1.6 + 0.5
  img = np.where((r2 < 1)[..., None], t * sh[..., None], 0.2); return Image.fromarray((F.srgb(img) * 255).astype(np.uint8))
NEW_COLOUR = ('darker', 'more saturated')
for s in STONES:   # each real stone judged against the other seven: the new rules must not fire on any of them
  lim = CG.limits([CG.obj_stats(studio(x)) for x in STONES if x != s])
  expect_pass('%s against the other real stones (new rules)' % s, [i for i in CG.judge(CG.obj_stats(studio(s)), lim) if any(w in i for w in NEW_COLOUR)])
for s in ('rock_face_03', 'dry_riverbed_rock', 'mossy_rock', 'aerial_rocks_02'):
  lim = CG.limits([CG.obj_stats(studio(x)) for x in STONES if x != s])
  expect_fail('%s base colour in the wrong colour space (linear saved as sRGB)' % s, CG.judge(CG.obj_stats(studio(s, 'linear_as_srgb')), lim), ['linear colour saved as sRGB'])
  expect_fail('%s base colour in the wrong colour space (sRGB never decoded)' % s, CG.judge(CG.obj_stats(studio(s, 'srgb_twice')), lim), ['paler'])
# sunlit tops vs sides (colour_gate.top_check) in a field shot
p = F.shot(os.path.join(T, 'tops.png'), subject='bark_brown_01_d.webp')
expect_pass('bark stump tops in sun', CG.top_check(p)['issues'])
a = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255; up = np.asarray(Image.open(p + '.up.png'))[..., 0] > 127
g = np.clip(L_(a) * 1.25 + 0.1, 0, 1)[..., None] * np.ones(3); a[up] = 0.25 * a[up] + 0.75 * g[up]
q = os.path.join(T, 'tops_white.png'); Image.fromarray((a * 255).astype(np.uint8)).save(q); shutil.copy(p + '.up.png', q + '.up.png')
expect_fail('bark stump tops bleached grey-white (sky reflection baked in)', CG.top_check(q)['issues'], ['lose their colour'])

# ================================================================ 4. pasted look in a field shot (paste_gate)
print('== paste gate')
for seed in (1, 3, 5):
  for warm in (False, True):
    expect_pass('stone in forest litter, seed %d%s' % (seed, ', golden hour' if warm else ''), PG.check(F.shot(os.path.join(T, 'f%d%d.png' % (seed, warm)), None, seed, warm))['issues'])
WANT = {'floating': ['no contact shadow'], 'sunk': ['clean line'], 'blot': ['too black', 'painted-on'], 'cutout': ['cut-out'],
        'clean_cg': ['cleaner than the photo', 'grain'], 'blue_shade': ['different light'], 'clean_line': ['clean line']}
for f_, words in WANT.items():
  r = PG.check(F.shot(os.path.join(T, f_ + '.png'), f_, warm=(f_ == 'blue_shade')))
  expect_fail({'floating': 'stone floating above the ground', 'sunk': 'stone sunk into the ground, cut by a straight line',
               'blot': 'black blot painted under the base', 'cutout': 'sharp stone over a soft ground photo',
               'clean_cg': 'grain-free CG stone over a grainy photo', 'blue_shade': 'midday-sky stone in a golden-hour plate',
               'clean_line': 'nothing on the ground breaks the base line'}[f_], r['issues'], words)

# ================================================================ 5. decal on its surface (decal_gap)
print('== decal gap')
def decal_case(name, gap, rot=False, reach_off=0.0):
  P, UV, Tr = grid(n=4, size=0.5); P[:, 2] = 0   # flat host
  h = 0.04; D = np.array([[-h, -h, 0], [h, -h, 0], [h, h, 0], [-h, h, 0]], float) + [reach_off, 0, gap]; DT = np.array([[0, 1, 2], [0, 2, 3]])
  mats = [dict(name='painted_plank', factor=(0.4, 0.3, 0.2, 1)), dict(name='maker_mark_decal', factor=(0.1, 0.1, 0.1, 1))]
  prims = [(P, UV, Tr, 0, 'plank'), (D, D[:, :2] + 0.5, DT, 1, 'decal_maker_mark')]
  nodes = None
  if rot:   # both under a parent rotated 90 degrees about X and scaled x2: the gap is judged in world space (doubled)
    nodes = [{'name': 'crate_side', 'rotation': [0.7071068, 0, 0, 0.7071068], 'scale': [2, 2, 2], 'children': [1, 2]}, {'name': 'plank', 'mesh': 0}, {'name': 'decal_maker_mark', 'mesh': 1}]
  r = DG.check(glb(os.path.join(T, name + '.glb'), prims, mats, nodes)); return r['issues'], r['warns']
iss, w = decal_case('decal_ok', 0.0005); expect_pass('maker mark 0.5 mm above the plank', iss + w)
expect_fail('maker mark floating 6 mm off the plank', decal_case('decal_float', 0.006)[0], ['floating'])
expect_fail('maker mark sunk 1 mm into the plank', decal_case('decal_sunk', -0.001)[0], ['sunk'])
expect_fail('maker mark in the plane of the plank (z-fight)', decal_case('decal_z', 0.0)[1], ['zfight'])
expect_fail('maker mark with no surface under it', decal_case('decal_air', 0.0005, reach_off=0.6)[0], ['nohost'])
iss, w = decal_case('decal_rot_ok', 0.0005, rot=True); expect_pass('maker mark 1 mm above a rotated, scaled crate side', iss + w)
expect_fail('maker mark 1.5 mm in a crate side scaled x2 (3 mm in the world)', decal_case('decal_rot_float', 0.0015, rot=True)[0], ['floating'])

# ================================================================ 6. every real asset still passes the new rules
print('== real assets')
for f in sorted(glob.glob(os.path.join(PBR, '*_d.webp')) + glob.glob(os.path.join(PBR, '*_d_scan.webp')) + glob.glob(os.path.join(ROOT, 'public', 'tex', '*_d.webp'))):
  expect_pass('seam ' + os.path.relpath(f, ROOT), seam_iss(np.asarray(Image.open(f).convert('RGB').resize((512, 512)), np.float32) / 255))
for f in sorted(glob.glob(os.path.join(PBR, '*_n.webp')) + glob.glob(os.path.join(ROOT, 'public', 'tex', '*_n.webp'))):
  fr, sig = GA.normal_flip(np.asarray(Image.open(f).convert('RGB').resize((256, 256)), np.float32) / 255)
  expect_pass('normal ' + os.path.relpath(f, ROOT), ['curl ratio %.2f > %.1f' % (fr, GA.E('NORMAL_FLIP_FAIL', '1.6'))] if sig >= 0.004 and fr > GA.E('NORMAL_FLIP_FAIL', '1.6') else [])
if not QUICK:
  glbs = sorted(glob.glob(os.path.join(ROOT, '**', '*.glb'), recursive=True)); glbs = [g_ for g_ in glbs if '/node_modules/' not in g_]
  NEW = ('normal', 'nonmetal', 'uvstretch')
  for g_ in glbs:
    v, out = GA.audit(g_); new = ['%s: %s' % (o['rule'], o['msg']) for o in out if o['sev'] == 'FAIL' and (o['rule'] in NEW or (o['rule'] in ('albedo', 'dark') and 'no texture' in o['msg']))]
    dg = DG.check(g_); expect_pass('glb ' + os.path.relpath(g_, ROOT), new + dg.get('issues', []))
shutil.rmtree(T, ignore_errors=True)
print('paste_colour_faults: %d ok, %s' % (n_ok, 'PASS' if not bad else '%d MISSED' % bad)); sys.exit(1 if bad else 0)
