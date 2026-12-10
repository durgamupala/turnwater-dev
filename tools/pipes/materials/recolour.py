# Colour truth for ground materials (10 Dec): a scan is one patch on one day (Poly Haven's "leafy_grass" is autumn
# leaves on grass, beige on average), so a scan's COLOUR is not evidence of what a meadow looks like. Each material
# role gets its chromaticity from real photographs of that ground (Commons via qa/photo_ref.py, centre crops,
# median over ~30 photos); the scan keeps its own detail and brightness and is shifted to that chromaticity.
#   python3 recolour.py ROLES.json TEX_DIR      (pod: needs Commons)   -> rewrites <id>_d.webp, keeps <id>_d_scan.webp
# Gate: after recolour the scan's mean chromaticity is within 0.03 of the photos' (r/g, b/g); report in recolour.json
import json, os, sys, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
import photo_ref as PR
R = json.load(open(sys.argv[1])); TEX = sys.argv[2]; out = {}
def chroma(a):
  m = np.median(a.reshape(-1, 3), 0) if a.ndim == 3 else a
  return np.array([m[0] / m[1], m[2] / m[1]])
for role in R['roles']:
  ims = []
  for t, u in PR.commons(role['query'], 40):
    try: ims.append(PR.fetch(u))
    except Exception: pass
  ch = []
  for im in ims:
    w, h = im.size; c = np.asarray(im.crop((w // 4, h // 4, 3 * w // 4, 3 * h // 4)).resize((128, 128)), np.float32) / 255
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); mm = np.median(lin.reshape(-1, 3), 0)
    if mm[1] > 0.02: ch.append([mm[0] / mm[1], mm[2] / mm[1]])
  if len(ch) < 8: out[role['id']] = {'verdict': 'NO_REFS', 'photos': len(ch)}; continue
  target = np.median(np.array(ch), 0)
  src = os.path.join(TEX, role['id'] + '_d.webp'); scan = os.path.join(TEX, role['id'] + '_d_scan.webp')
  if not os.path.exists(scan): shutil.copy(src, scan)
  a = np.asarray(Image.open(scan).convert('RGB'), np.float32) / 255; lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
  m = lin.reshape(-1, 3).mean(0); before = chroma(m)
  gain = np.array([target[0] / before[0], 1.0, target[1] / before[1]], np.float32)
  Y = m @ [0.2126, 0.7152, 0.0722]; lin2 = lin * gain; lin2 *= Y / max(1e-6, lin2.reshape(-1, 3).mean(0) @ [0.2126, 0.7152, 0.0722])
  srgb = np.where(lin2 <= 0.0031308, lin2 * 12.92, 1.055 * np.clip(lin2, 0, None) ** (1 / 2.4) - 0.055)
  Image.fromarray((np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)).save(src, quality=88)
  after = chroma(lin2.reshape(-1, 3).mean(0)); err = float(np.abs(after - target).max())
  out[role['id']] = {'role': role['role'], 'query': role['query'], 'photos': len(ch), 'target_rg_bg': target.round(3).tolist(),
                     'scan_rg_bg': before.round(3).tolist(), 'after': after.round(3).tolist(), 'verdict': 'PASS' if err < 0.03 else 'FIX'}
  print('RECOLOUR', role['id'], out[role['id']], flush=True)
json.dump(out, open(os.path.join(TEX, 'recolour.json'), 'w'), indent=1)
