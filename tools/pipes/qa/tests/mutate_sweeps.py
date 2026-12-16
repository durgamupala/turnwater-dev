#!/usr/bin/env python3
"""Mutation tests for the whole-class sweeps (Duet building-tests pattern: plant each fault, the gate must go red).
  python3 tools/pipes/qa/tests/mutate_sweeps.py      exit 1 if any planted fault is missed or a clean case fails"""
import io, json, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, Q)
import glb_audit as G
T = tempfile.mkdtemp(); bad = 0
def glb(mats, img_rgb=(0.15, 0.1, 0.05), img=None, path=None):
  b = io.BytesIO(); Image.fromarray(img if img is not None else (np.ones((16, 16, 3)) * np.array(img_rgb) * 255).astype('uint8')).save(b, 'PNG'); png = b.getvalue()
  png += b'\0' * (-len(png) % 4)
  J = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(png)}], 'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(png)}],
       'images': [{'bufferView': 0, 'mimeType': 'image/png'}], 'textures': [{'source': 0}], 'materials': mats}
  for m in mats: m.setdefault('pbrMetallicRoughness', {}).setdefault('baseColorTexture', {'index': 0})
  js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
  out = struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(png)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(png), 0x004E4942) + png
  p = path or os.path.join(T, 'm%d.glb' % len(os.listdir(T))); open(p, 'wb').write(out); return p
LOW = {'KHR_materials_specular': {'specularFactor': 0.3}}
cases = [  # (name, materials, albedo, expected rule or None for clean)
  ('clean wood', [{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.3, 0.2, 0.1), None),
  ('default spec', [{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}}], (0.3, 0.2, 0.1), 'spec'),
  ('oiled oak above the 0.5 sheen cap', [{'name': 'oak oiled', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.7}}}], (0.3, 0.2, 0.1), 'spec'),
  ('metal stone', [{'name': 'Material_0', 'pbrMetallicRoughness': {'metallicFactor': 1.0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.3, 0.2, 0.1), 'metal'),
  ('wet sheen', [{'name': 'clay', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.1}, 'extensions': LOW}], (0.3, 0.2, 0.1), 'rough'),
  ('white sheen', [{'name': 'suede', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': dict(LOW, KHR_materials_sheen={'sheenColorFactor': [1, 1, 1]})}], (0.3, 0.2, 0.1), 'sheen'),
  ('pale wood', [{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.85, 0.82, 0.8), 'albedo'),
  ('pale salt ok by name', [{'name': 'salt block', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.9, 0.9, 0.9), None),
  ('black bake', [{'name': 'baked', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.01, 0.01, 0.01), 'dark'),
  # shared word list (material_words.json): dielectric finishes keep a real dielectric's reflection, short words don't leak
  ('dulled screen glass', [{'name': 'phone display glass', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.06}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.3}}}], (0.02, 0.02, 0.02), 'dulled'),
  ('plastic at glTF default is clean', [{'name': 'console plastic', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.5}}], (0.2, 0.2, 0.2), None),
  ('juice is not ice', [{'name': 'juice carton board', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}}], (0.3, 0.2, 0.1), 'spec'),
  ('glass print is glass', [{'name': 'door glass graphite print', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.05}}], (0.2, 0.2, 0.2), None),
  ('rubber overmould is not hard plastic', [{'name': 'torch rubber plastic', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.8}}}], (0.05, 0.05, 0.05), 'spec'),
  ('water bottle label is paper', [{'name': 'water label print', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}}], (0.5, 0.5, 0.5), 'spec'),
  # white_ok class (material_words.json, 15 Dec): white paint, pale stone and chalk are pale on purpose; plastic needs the mark
  ('unmarked white plastic FAILs', [{'name': 'console plastic', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.5}}], (0.92, 0.92, 0.92), 'albedo'),
  ('marked white plastic passes', [{'name': 'console white plastic', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.5}}], (0.92, 0.92, 0.92), None),
  ('marked white paint passes', [{'name': 'asm_hull_white', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.45}, 'extensions': LOW}], (0.88, 0.88, 0.86), None),
  ('white thermal paint passes', [{'name': 'thermal paint', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.45}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.5}}}], (0.9, 0.9, 0.89), None),
  ('pale limestone passes', [{'name': 'limestone block', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.78, 0.76, 0.7), None),
  ('chalk passes', [{'name': 'chalk lump', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.9}, 'extensions': LOW}], (0.9, 0.9, 0.88), None),
  ('frost on a cryo tank passes', [{'name': 'asm_al_li_frost', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.85, 0.86, 0.87), None),
  ('blown white paint FAILs (WHITE_OK_MAX)', [{'name': 'asm_hull_white', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.45}, 'extensions': LOW}], (1.0, 1.0, 1.0), 'albedo'),
  ('snow may be that bright', [{'name': 'snow crust', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.98, 0.98, 0.98), None),
  ('see-through tank (transmission) is not judged', [{'name': 'water tank', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.04}, 'extensions': {'KHR_materials_transmission': {'transmissionFactor': 1.0}}}], (0.86, 0.9, 0.92), None),
  ('pale wood is still not white_ok', [{'name': 'oak plank', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.8, 0.75, 0.68), 'albedo'),
]
for name, mats, rgb, want in cases:
  v, out = G.audit(glb(mats, rgb)); rules = {o['rule'] for o in out}
  ok = (v == 'PASS') if want is None else (want in rules)
  bad += not ok; print('ok  ' if ok else 'MISS', 'glb_audit', name, v, sorted(rules))
# crafted atlas (one baked material) + craft.py's matid map beside it: white_ok source materials are left out, the rest
# is judged. Half the atlas white paint + half unmarked white plastic -> FAIL; white paint + dark wood -> PASS; no map -> FAIL.
def atlas_case(other_rgb, with_map=True, other='asm_plastic'):
  d = tempfile.mkdtemp(dir=T); os.makedirs(os.path.join(d, 'fit'))
  im = np.zeros((32, 32, 3), np.uint8); im[:, :16] = (225, 225, 220); im[:, 16:] = np.array(other_rgb) * 255
  p = glb([{'name': 'baked', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.6}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.3}}}], img=im, path=os.path.join(d, 'fit', 'x_bl.glb'))
  if with_map:
    mid = np.zeros((64, 64, 3), np.uint8); c1, c2 = (0, 0, 1 / 7), (0, 0, 2 / 7); mid[:, :32] = np.array(c1) * 255 + 0.5; mid[:, 32:] = np.array(c2) * 255 + 0.5
    Image.fromarray(mid).save(os.path.join(d, 'raw_5.matid.png')); json.dump({'asm_hull_white': c1, other: c2}, open(os.path.join(d, 'raw_5.matid.json'), 'w'))
  return p
for name, p, want in [('atlas: white paint + unmarked white plastic FAILs', atlas_case((0.88, 0.88, 0.88)), 'albedo'),
                      ('atlas: white paint + dark wood passes by the matid map', atlas_case((0.25, 0.16, 0.08), other='asm_wood'), None),
                      ('atlas: no matid map, same atlas FAILs as before', atlas_case((0.25, 0.16, 0.08), with_map=False, other='asm_wood'), 'albedo')]:
  v, out = G.audit(p); rules = {o['rule'] for o in out}
  ok = (v == 'PASS') if want is None else (want in rules)
  bad += not ok; print('ok  ' if ok else 'MISS', 'glb_audit', name, v, sorted(rules))
# atlas with bare-metal parts: 45% bright steel (MR blue 1), 10% white paint, 45% dark wood. Atlas metal mean 0.45 (< 0.5,
# judged), 55% bright. With the matid map the steel texels are left to the metal rules -> PASS; the same bright half as an
# unmarked non-metal plastic -> FAIL.
def metal_atlas(steel_metal):
  d = tempfile.mkdtemp(dir=T); os.makedirs(os.path.join(d, 'fit'))
  im = np.zeros((40, 40, 3), np.uint8); im[:, :18] = (215, 215, 212); im[:, 18:22] = (225, 225, 220); im[:, 22:] = (64, 41, 20)
  mr = np.zeros((40, 40, 3), np.uint8); mr[..., 1] = 140; mr[:, :18, 2] = 255 if steel_metal else 0
  b1, b2 = io.BytesIO(), io.BytesIO(); Image.fromarray(im).save(b1, 'PNG'); Image.fromarray(mr).save(b2, 'PNG')
  p1, p2 = b1.getvalue(), b2.getvalue(); p1 += b'\0' * (-len(p1) % 4); p2 += b'\0' * (-len(p2) % 4)
  J = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(p1) + len(p2)}],
       'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(p1)}, {'buffer': 0, 'byteOffset': len(p1), 'byteLength': len(p2)}],
       'images': [{'bufferView': 0, 'mimeType': 'image/png'}, {'bufferView': 1, 'mimeType': 'image/png'}], 'textures': [{'source': 0}, {'source': 1}],
       'materials': [{'name': 'baked', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 1}}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.3}}}]}
  js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4); bin_ = p1 + p2; p = os.path.join(d, 'fit', 'x_bl.glb')
  open(p, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bin_)
  mid = np.zeros((80, 80, 3), np.uint8); cs = [(0, 0, 1 / 7), (0, 0, 2 / 7), (0, 0, 3 / 7)]
  for (x0, x1), c in zip(((0, 36), (36, 44), (44, 80)), cs): mid[:, x0:x1] = np.array(c) * 255 + 0.5
  Image.fromarray(mid).save(os.path.join(d, 'raw_5.matid.png')); json.dump({'asm_steel' if steel_metal else 'asm_plastic': cs[0], 'asm_hull_white': cs[1], 'asm_wood': cs[2]}, open(os.path.join(d, 'raw_5.matid.json'), 'w'))
  return p
for name, p, want in [('atlas: bright bare steel left to the metal rules passes', metal_atlas(True), None),
                      ('atlas: same bright part as unmarked plastic (non-metal) FAILs', metal_atlas(False), 'albedo')]:
  v, out = G.audit(p); rules = {o['rule'] for o in out}
  ok = (v == 'PASS') if want is None else (want in rules)
  bad += not ok; print('ok  ' if ok else 'MISS', 'glb_audit', name, v, sorted(rules), [o['msg'][:70] for o in out][:1])
# UV set (15 Dec, clay pot): uvstretch/uvcollapse read the UV set the textures use (texCoord), not always TEXCOORD_0.
# A 1 m plane of 200 triangles: one UV set clean, the other with 10% of its triangles collapsed to a point.
def uv_glb(tex_coord, bad_set):
  n = 10; tris = []
  for i in range(n):
    for j in range(n):
      a, b, c, e = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1); tris += [(a, b, c), (a, c, e)]
  P = np.array([[x / n, 0.0, y / n] for t in tris for (x, y) in t], np.float32)
  good = np.array([[x / n, y / n] for t in tris for (x, y) in t], np.float32); col = good.copy(); col[:60] = 0.5   # 20 triangles on one texel
  uv = {0: col if bad_set == 0 else good, 1: col if bad_set == 1 else good}
  im = (np.ones((16, 16, 3)) * np.array((0.3, 0.2, 0.1)) * 255).astype('uint8'); b_ = io.BytesIO(); Image.fromarray(im).save(b_, 'PNG'); png = b_.getvalue(); png += b'\0' * (-len(png) % 4)
  blobs = [P.tobytes(), uv[0].tobytes(), uv[1].tobytes(), png]; views = []; o = 0
  for bl in blobs: views.append({'buffer': 0, 'byteOffset': o, 'byteLength': len(bl)}); o += len(bl)
  J = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': o}], 'bufferViews': views,
       'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(P), 'type': 'VEC3', 'min': [0, 0, 0], 'max': [1, 0, 1]},
                     {'bufferView': 1, 'componentType': 5126, 'count': len(P), 'type': 'VEC2'}, {'bufferView': 2, 'componentType': 5126, 'count': len(P), 'type': 'VEC2'}],
       'images': [{'bufferView': 3, 'mimeType': 'image/png'}], 'textures': [{'source': 0}],
       'materials': [{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8, 'baseColorTexture': {'index': 0, 'texCoord': tex_coord}}, 'extensions': LOW}],
       'meshes': [{'name': 'deck', 'primitives': [{'attributes': {'POSITION': 0, 'TEXCOORD_0': 1, 'TEXCOORD_1': 2}, 'material': 0}]}], 'nodes': [{'mesh': 0, 'name': 'deck'}]}
  bin_ = b''.join(blobs); js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
  p = os.path.join(T, 'uv%d.glb' % len(os.listdir(T)))
  open(p, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(bin_)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(bin_), 0x004E4942) + bin_); return p
for name, p, want in [('texture on TEXCOORD_1, that set collapsed: FAIL', uv_glb(1, 1), 'uvcollapse'),
                      ('texture on TEXCOORD_1, only the unused TEXCOORD_0 collapsed: clean', uv_glb(1, 0), None),
                      ('texture on TEXCOORD_0 collapsed (as before): FAIL', uv_glb(0, 0), 'uvcollapse')]:
  v, out = G.audit(p); rules = {o['rule'] for o in out}
  ok = (v == 'PASS') if want is None else (want in rules)
  bad += not ok; print('ok  ' if ok else 'MISS', 'glb_audit', name, v, sorted(rules))
# low_spec: dry names lowered, dielectric finishes and transmission untouched
import low_spec as LS
p = glb([{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0}}, {'name': 'console plastic', 'pbrMetallicRoughness': {'metallicFactor': 0}},
         {'name': 'watch crystal', 'pbrMetallicRoughness': {'metallicFactor': 0}, 'extensions': {'KHR_materials_transmission': {'transmissionFactor': 1}}},
         {'name': 'rice grains', 'pbrMetallicRoughness': {'metallicFactor': 0}}])
LS.fix(p); J, _ = G.load(p); sf = [m.get('extensions', {}).get('KHR_materials_specular', {}).get('specularFactor', 1.0) for m in J['materials']]
ok = sf == [0.3, 1.0, 1.0, 0.3]; bad += not ok; print('ok  ' if ok else 'MISS', 'low_spec oak/plastic/crystal/rice ->', sf)
# lint_pipes: plant each code fault
L = os.path.join(Q, 'lint_pipes.py')
lint = [('E1', 'x = 1   # note; y = 2\n', '.py'), ('E2', "python3 - <<'PY'\nprint(1)\nPY; echo done\n", '.sh'),
        ('E3', 'def f(:\n', '.py'), ('E4', 'blender -b -P a.py | grep MARK | cut -c1-80 || echo FAIL\n', '.sh'), (None, 'x = 1   # a note; not code\n', '.py')]
for code, src, ext in lint:
  p = os.path.join(T, 'l' + ext); open(p, 'w').write(src)
  r = subprocess.run([sys.executable, L, p], capture_output=True, text=True).stdout
  ok = (code in r) if code else ('0 errors' in r)
  bad += not ok; print('ok  ' if ok else 'MISS', 'lint_pipes', code or 'clean prose comment', r.strip().splitlines()[0][:90] if r.strip() else '')
print('mutate_sweeps:', 'PASS' if not bad else '%d MISSED' % bad); sys.exit(1 if bad else 0)
