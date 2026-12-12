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
  ('spec above dielectric', [{'name': 'oak oiled', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': {'KHR_materials_specular': {'specularFactor': 0.7}}}], (0.3, 0.2, 0.1), 'spec'),
  ('metal stone', [{'name': 'Material_0', 'pbrMetallicRoughness': {'metallicFactor': 1.0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.3, 0.2, 0.1), 'metal'),
  ('wet sheen', [{'name': 'clay', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.1}, 'extensions': LOW}], (0.3, 0.2, 0.1), 'rough'),
  ('white sheen', [{'name': 'suede', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': dict(LOW, KHR_materials_sheen={'sheenColorFactor': [1, 1, 1]})}], (0.3, 0.2, 0.1), 'sheen'),
  ('pale wood', [{'name': 'oak', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.85, 0.82, 0.8), 'albedo'),
  ('pale salt ok by name', [{'name': 'salt block', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.9, 0.9, 0.9), None),
  ('black bake', [{'name': 'baked', 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': 0.8}, 'extensions': LOW}], (0.01, 0.01, 0.01), 'dark'),
]
for name, mats, rgb, want in cases:
  v, out = G.audit(glb(mats, rgb)); rules = {o['rule'] for o in out}
  ok = (v == 'PASS') if want is None else (want in rules)
  bad += not ok; print('ok  ' if ok else 'MISS', 'glb_audit', name, v, sorted(rules))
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
