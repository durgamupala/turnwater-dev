#!/usr/bin/env python3
"""Reads a finished animal glb (numpy + PIL, no Blender) and checks its roughness where qa/gloss_fixture.py put each
feature:  python3 qa/gloss_check.py ANIMAL.glb SAMPLES.json [FLOOR]
  eyes     <= 0.15  (cornea: the catchlight that makes an animal read as alive)
  nose     <= 0.45  (wet nose leather)
  flank    >= floor (the baked wet-look sheen the floor exists for is still floored)
  markings >= floor (dark coat markings away from the head stay dry fur: darkness alone is not an eye)
  glossy texels (< 0.3) <= 3% of the texture (blotch_audit allows 5%)
Prints GLOSS_CHECK PASS|FAIL with every value; exit 1 on FAIL."""
import io, json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_audit import load

GLB, SAMP = sys.argv[1], sys.argv[2]; FLOOR = float(sys.argv[3]) if len(sys.argv) > 3 else 0.85
J, B = load(GLB); S = json.load(open(SAMP))['samples']
mat = J['materials'][0]; pbr = mat.get('pbrMetallicRoughness', {}); k = float(pbr.get('roughnessFactor', 1.0))
def image(ref):
  t = J['textures'][ref['index']]; img = J['images'][t['source']]; bv = J['bufferViews'][img['bufferView']]; o = bv.get('byteOffset', 0)
  return np.asarray(Image.open(io.BytesIO(B[o:o + bv['byteLength']])).convert('RGBA'), np.float32) / 255
if 'metallicRoughnessTexture' in pbr:
  R = image(pbr['metallicRoughnessTexture'])[..., 1] * k
else:
  R = np.full((64, 64), k, np.float32)
h, w = R.shape
def at(uv, rad=2):
  # Blender UV (v up) -> glTF image row from the top: row = (1 - v) * h
  j = int(np.clip(uv[0] * w, 0, w - 1)); i = int(np.clip((1 - uv[1]) * h, 0, h - 1))
  return float(np.median(R[max(i - rad, 0):i + rad + 1, max(j - rad, 0):j + rad + 1]))
res = {}; fails = []
def rule(name, keys, test, desc):
  vals = [round(at(S[k]['uv']), 3) for k in keys]; ok = all(test(v) for v in vals); res[name] = {'values': vals, 'rule': desc, 'ok': ok}
  ok or fails.append(name)
rule('eyes', [k for k in S if k.startswith('eye')], lambda v: v <= 0.15, '<= 0.15')
rule('nose', [k for k in S if k.startswith('nose')], lambda v: v <= 0.45, '<= 0.45')
rule('flank_sheen', [k for k in S if k.startswith('flank')], lambda v: v >= FLOOR - 0.02, '>= floor')
rule('markings', [k for k in S if 'marking' in k], lambda v: v >= FLOOR - 0.02, '>= floor')
gs = float((R < 0.3).mean()); res['glossy_share'] = {'value': round(gs, 4), 'rule': '<= 0.03', 'ok': gs <= 0.03}
gs <= 0.03 or fails.append('glossy_share')
print(json.dumps(res)); print('GLOSS_CHECK', 'PASS' if not fails else 'FAIL', fails)
sys.exit(1 if fails else 0)
