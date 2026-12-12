# Albedo gate: reads a built .glb and checks every non-metal material's base-colour texture texel by texel.
# It FAILs when half or more of the texels are brighter than linear luma 0.3. Wood, clay, stone, rust, leather and
# cord all sit at 0.05-0.25 (granite 0.19, fired clay 0.16, rust 0.13). That catches a painted scan used as
# raw colour: rusty_metal_02 is white paint with rust specks, and the frame-level patches gate missed it on small parts.
# Bright stuff that really is white (lime, chalk, salt, snow, glass) is let through by name.
#   python3 albedo_gate.py item.glb      -> ALBEDO PASS|FAIL <worst material> ...
import io, json, struct, sys
import numpy as np
from PIL import Image
WHITE_OK = ('lime', 'chalk', 'salt', 'snow', 'glass', 'quicklime', 'soap', 'bone', 'shell', 'sand', 'wax', 'quartz', 'marble', 'straw', 'reed', 'thatch', 'rush')


def glb(path):
  b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); o = 20 + n
  bin_ = b[o + 8:o + 8 + struct.unpack_from('<I', b, o)[0]] if o < len(b) else b''
  return J, bin_


def check(path, white=0.3, share=0.5):
  J, B = glb(path); out = []
  for m in J.get('materials', []):
    pbr = m.get('pbrMetallicRoughness', {}); name = m.get('name', '?')
    if pbr.get('metallicFactor', 1.0) >= 0.5 or any(w in name.lower() for w in WHITE_OK): continue
    t = pbr.get('baseColorTexture')
    if t is None: continue
    tx = J['textures'][t['index']]; src = tx.get('source', next((e.get('source') for e in tx.get('extensions', {}).values()), None))
    img = J['images'][src]; bv = J['bufferViews'][img['bufferView']]
    im = np.asarray(Image.open(io.BytesIO(B[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB').reduce(4), np.float32) / 255
    lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4)
    f = np.asarray(pbr.get('baseColorFactor', [1, 1, 1, 1])[:3], np.float32)
    lum = (lin * f) @ np.array([0.2126, 0.7152, 0.0722], np.float32); s = float((lum > white).mean())
    out.append((s, name, float(lum.mean())))
  out.sort(reverse=True); bad = [o for o in out if o[0] > share]
  return ('FAIL' if bad else 'PASS'), out


if __name__ == '__main__':
  v, out = check(sys.argv[1])
  print('ALBEDO', v, '; '.join('%s %.0f%% white (mean %.2f)' % (n, 100 * s, m) for s, n, m in out[:4]))
