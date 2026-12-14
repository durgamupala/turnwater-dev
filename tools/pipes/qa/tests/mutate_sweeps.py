#!/usr/bin/env python3
"""Mutation tests for the whole-class sweeps (Duet building-tests pattern: plant each fault, the gate must go red).
  python3 tools/pipes/qa/tests/mutate_sweeps.py      exit 1 if any planted fault is missed or a clean case fails"""
import io, json, os, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image
Q = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, Q)
import glb_audit as G
T = tempfile.mkdtemp(); bad = 0
def glb(mats, img_rgb=(0.15, 0.1, 0.05)):
  b = io.BytesIO(); Image.fromarray((np.ones((16, 16, 3)) * np.array(img_rgb) * 255).astype('uint8')).save(b, 'PNG'); png = b.getvalue()
  png += b'\0' * (-len(png) % 4)
  J = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(png)}], 'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(png)}],
       'images': [{'bufferView': 0, 'mimeType': 'image/png'}], 'textures': [{'source': 0}], 'materials': mats}
  for m in mats: m.setdefault('pbrMetallicRoughness', {}).setdefault('baseColorTexture', {'index': 0})
  js = json.dumps(J).encode(); js += b' ' * (-len(js) % 4)
  out = struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(png)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(png), 0x004E4942) + png
  p = os.path.join(T, 'm%d.glb' % len(os.listdir(T))); open(p, 'wb').write(out); return p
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
]
for name, mats, rgb, want in cases:
  v, out = G.audit(glb(mats, rgb)); rules = {o['rule'] for o in out}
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
