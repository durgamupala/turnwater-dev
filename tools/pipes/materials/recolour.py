# Colour truth for ground materials (10 Dec, v2): a scan is one patch on one day (Poly Haven's "leafy_grass" is
# autumn leaves on grass, beige on average), so a scan's COLOUR is not evidence of what that ground looks like.
# Each role gets its mean albedo from measured surface reflectance in the blue/green/red bands (Landsat/Sentinel-2
# style broad-band values for the cover type, see ROLES.json "reflectance" and "source"). Broad-band reflectance
# ~= linear sRGB albedo. The scan keeps its own detail; its mean is moved to the measured albedo.
# (v1 took the median colour of web photos: white balance, exposure and mixed content made targets grey. Dropped.)
#   python3 recolour.py ROLES.json TEX_DIR   -> rewrites <id>_d.webp (keeps <id>_d_scan.webp), writes recolour.json
# Gate: mean linear albedo of the result within 10% of the measured value per channel.
import json, os, sys, shutil
import numpy as np
from PIL import Image
R = json.load(open(sys.argv[1])); TEX = sys.argv[2]; out = {}
to_lin = lambda a: np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
to_srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
for role in R['roles']:
  src = os.path.join(TEX, role['id'] + '_d.webp'); scan = os.path.join(TEX, role['id'] + '_d_scan.webp')
  if not os.path.exists(scan): shutil.copy(src, scan)
  lin = to_lin(np.asarray(Image.open(scan).convert('RGB'), np.float32) / 255)
  target = np.array(role['reflectance'][::-1], np.float32)            # given as [blue, green, red] -> RGB
  m = lin.reshape(-1, 3).mean(0); keep = role.get('keep_variation', 1.0)
  # per-channel gain moves the mean; detail (ratio to the local mean) is kept, optionally softened
  g = target / np.maximum(m, 1e-5)
  if g.max() / g.min() > 3:
    # a channel the scan barely has (e.g. blue in dry straw) would be amplified into coloured noise: take the
    # detail from luminance only and half of the scan's own hue variation
    Y = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32); hue = lin / np.maximum(Y[..., None], 1e-5); hm = hue.reshape(-1, 3).mean(0)
    res = target * (Y / max(1e-5, float(Y.mean())))[..., None] * (1 + role.get('hue_keep', 0.5) * (hue / np.maximum(hm, 1e-5) - 1))
    res *= target / np.maximum(res.reshape(-1, 3).mean(0), 1e-5)
  else:
    res = lin * g
  if keep != 1.0: res = target + (res - target) * keep
  after = res.reshape(-1, 3).mean(0); err = float(np.max(np.abs(after - target) / target))
  Image.fromarray((np.clip(to_srgb(res), 0, 1) * 255 + 0.5).astype(np.uint8)).save(src, quality=88)
  out[role['id']] = {'role': role['role'], 'scan_mean_lin_rgb': m.round(4).tolist(), 'target_lin_rgb': target.round(4).tolist(),
                     'after_lin_rgb': after.round(4).tolist(), 'source': R.get('source'), 'verdict': 'PASS' if err < 0.1 else 'FIX'}
  print('RECOLOUR', role['id'], out[role['id']]['verdict'], m.round(3), '->', after.round(3), flush=True)
json.dump(out, open(os.path.join(TEX, 'recolour.json'), 'w'), indent=1)
