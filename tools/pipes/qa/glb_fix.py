#!/usr/bin/env python3
"""Python twin of glb_fix.mjs for machines without node/gltf-transform (CPU boxes, Blender's python): the same rules
from qa/material_words.json, applied to the glb's JSON chunk only (buffers, meshopt and webp untouched).
  python3 qa/glb_fix.py IN.glb OUT.glb      (IN == OUT is fine)"""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import material_words as MW

def fix(src, dst):
  b = open(src, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); rest = b[20 + n:]; log = []
  for m in J.get('materials', []):
    nm = m.get('name') or '?'; p = m.setdefault('pbrMetallicRoughness', {}); ext = m.get('extensions', {})
    if p.get('metallicFactor', 1.0) >= 0.5 and not MW.METAL.search(nm): p['metallicFactor'] = 0.0; log.append('metal %s -> 0' % nm)
    if p.get('metallicFactor', 1.0) >= 0.5 or 'KHR_materials_transmission' in ext: continue
    c = MW.classify(nm); sp = ext.get('KHR_materials_specular')
    if c == 'dry' and sp is None:
      m.setdefault('extensions', {})['KHR_materials_specular'] = {'specularFactor': 0.3}; log.append('spec %s default -> 0.3' % nm)
    elif c == 'dry' and sp.get('specularFactor', 1.0) > 0.4:
      log.append('spec %s %.2f -> 0.3 (dry)' % (nm, sp.get('specularFactor', 1.0))); sp['specularFactor'] = 0.3
    elif c == 'semi' and sp is not None and sp.get('specularFactor', 1.0) > 0.5:
      log.append('spec %s %.2f -> 0.5' % (nm, sp.get('specularFactor', 1.0))); sp['specularFactor'] = 0.5
    sh = ext.get('KHR_materials_sheen')
    if sh and min(sh.get('sheenColorFactor', [0, 0, 0])) > 0.9 and not sh.get('sheenColorTexture'):
      sh['sheenColorFactor'] = list(p.get('baseColorFactor', [1, 1, 1, 1])[:3]); log.append('sheen %s white -> base' % nm)
  if any(l.startswith('spec') for l in log):
    u = J.setdefault('extensionsUsed', [])
    if 'KHR_materials_specular' not in u: u.append('KHR_materials_specular')
  js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
  open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, 20 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest)
  return log

if __name__ == '__main__':
  log = fix(sys.argv[1], sys.argv[2]); print('GLB_FIX', sys.argv[2], '; '.join(log) if log else 'nothing to fix')
