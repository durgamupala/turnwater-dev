# Low sheen for dry natural materials, written INTO the glb (owner 11 Dec, "good check for all like this"): the glTF
# default specular (factor 1.0 = Blender IOR level 0.5) makes every upward face of dry wood, stone, hide, thatch and
# plaster mirror the sky, so tops go grey-white in shots and in the game. prop_shot's SPEC_MAX only hid it in shots.
# Rewrites the JSON chunk in place: non-metal materials whose name does not say glossy get KHR_materials_specular
# specularFactor = min(current, LOW_SPEC). Pairs with qa/colour_gate.py --sheen (limit 0.4).
# What counts as dry comes from qa/material_words.json (the same list glb_audit and glb_fix use): dielectric finishes
# (glass, glaze, enamel, lacquer, plastic, screens, lenses) and anything with transmission are never lowered (12 Dec:
# the old list missed plastic, screen, display, crystal, phenolic and halved glossy plastics and phone screens);
# natural sheen (wax, oil, skin, hair, leaf, paint) is left to its exporter; dry and unnamed materials get LOW_SPEC.
#   python3 low_spec.py a.glb [b.glb ...]
import sys, os, re, io, json, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import material_words as MW
GLOSSY = re.compile(os.environ['GLOSSY_OK'], re.I) if os.environ.get('GLOSSY_OK') else None   # extra per-run 'semi' names
LOW = float(os.environ.get('LOW_SPEC', '0.3'))

def fix(glb):
  b = open(glb, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); rest = b[20 + jl:]
  binc = rest[8:] if len(rest) >= 8 else b''; n = 0
  for m in j.get('materials', []):
    nm = m.get('name') or ''; pbr = m.get('pbrMetallicRoughness', {}); met = float(pbr.get('metallicFactor', 1.0))
    if 'metallicRoughnessTexture' in pbr and met > 0:
      try:
        from PIL import Image   # lazy: Blender's python may lack PIL (then metalness falls back to the factor)
        tx = j['textures'][pbr['metallicRoughnessTexture']['index']]; src = tx.get('source', tx.get('extensions', {}).get('EXT_texture_webp', {}).get('source'))
        bv = j['bufferViews'][j['images'][src]['bufferView']]; o = bv.get('byteOffset', 0)
        met *= float((np.asarray(Image.open(io.BytesIO(binc[o:o + bv['byteLength']])).convert('RGB'), np.float32)[..., 2] / 255).mean())
      except Exception: pass
    if met >= 0.5 or 'KHR_materials_transmission' in m.get('extensions', {}): continue
    c = MW.classify(nm)
    if c == 'dry' and GLOSSY and GLOSSY.search(nm): c = 'semi'
    if c != 'dry': continue   # dielectric and natural-sheen names keep their own value (glb_audit caps semi at 0.5)
    cap = LOW
    ex = m.setdefault('extensions', {}); sp = ex.setdefault('KHR_materials_specular', {})
    if float(sp.get('specularFactor', 1.0)) > cap: sp['specularFactor'] = cap; n += 1
  if n:
    used = j.setdefault('extensionsUsed', [])
    if 'KHR_materials_specular' not in used: used.append('KHR_materials_specular')
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest
    open(glb, 'wb').write(out)
  return n

if __name__ == '__main__':
  for g in sys.argv[1:]:
    try: print('LOW_SPEC', os.path.basename(g), fix(g), 'materials')
    except Exception as e: print('LOW_SPEC_FAIL', os.path.basename(g), repr(e)[:80])
