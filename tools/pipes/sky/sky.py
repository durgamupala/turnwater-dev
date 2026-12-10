# Sky pipeline: real captured skies (Poly Haven "puresky" HDRIs, CC0) -> what the web game needs per time of day:
#   sky_<t>.webp   upper-hemisphere equirect backdrop (tonemapped, WIDTHx WIDTH/4: horizon at the bottom edge)
#   env_<t>.hdr    small 256x128 Radiance HDR for image-based lighting (three.js RGBELoader + PMREM)
#   sky.json       per time: sun direction (azimuth/elevation, from the brightest region), sun colour + strength,
#                  average sky/ground ambient, fog colour at the horizon -> the game matches its lights to the photo
#   python3 sky.py LIST.json OUT_DIR [WIDTH]      needs numpy + opencv-python-headless
import json, os, sys, urllib.request, math
import numpy as np, cv2
L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; WID = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
os.makedirs(OUT, exist_ok=True); CACHE = '/tmp/skycache'; os.makedirs(CACHE, exist_ok=True)
def get(u, p):
  if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tidewright-pipeline'}), timeout=300).read())
  return p
def aces(x):
  a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
  return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
out = {}
for s in L['skies']:
  t, hid = s['time'], s['id']
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + hid, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  res = '4k' if WID <= 4096 else '8k'
  p = get(f['hdri'][res]['hdr']['url'], '%s/%s_%s.hdr' % (CACHE, hid, res))
  im = cv2.imread(p, cv2.IMREAD_UNCHANGED)[:, :, ::-1].astype(np.float32)  # RGB linear
  H, W = im.shape[:2]
  lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
  # sun: brightest blurred spot (ignore a tiny hot pixel)
  bl = cv2.GaussianBlur(lum, (0, 0), W / 512)
  y, x = np.unravel_index(np.argmax(bl), bl.shape)
  az = (x / W) * 360.0 - 180.0; el = 90.0 - (y + 0.5) / H * 180.0
  r = max(2, W // 256); yy, xx = np.ogrid[:H, :W]; m = (yy - y) ** 2 + (xx - x) ** 2 <= r * r
  sun_rgb = im[m].mean(0); sun_peak = float(lum[m].max())
  # ambient: mean of upper and lower hemispheres weighted by solid angle
  w = np.cos((np.arange(H) + 0.5) / H * np.pi - np.pi / 2)[:, None]
  up = (im[: H // 2] * w[: H // 2, :, None]).sum((0, 1)) / (w[: H // 2].sum() * W)
  dn = (im[H // 2:] * w[H // 2:, :, None]).sum((0, 1)) / (w[H // 2:].sum() * W)
  hz = im[int(H * 0.47): int(H * 0.5)].mean((0, 1))
  # backdrop: exposure so the median sky sits at mid-grey, sun clamped, ACES tonemap, sRGB
  ex = s.get('exposure', 0.18 / max(1e-4, float(np.median(lum[: H // 2])))) * s.get('exposure_scale', 1.0)
  top = im[: H // 2] * ex
  ldr = aces(top) ** (1 / 2.2)
  ldr = cv2.resize(ldr, (WID, WID // 4), interpolation=cv2.INTER_AREA)
  cv2.imwrite('%s/sky_%s.webp' % (OUT, t), (ldr[:, :, ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 86])
  small = cv2.resize(im, (256, 128), interpolation=cv2.INTER_AREA)
  cv2.imwrite('%s/env_%s.hdr' % (OUT, t), small[:, :, ::-1].copy())
  n = lambda v: [round(float(c), 4) for c in v]
  out[t] = {'source': hid, 'sun_azimuth_deg': round(az, 2), 'sun_elevation_deg': round(el, 2), 'sun_rgb': n(sun_rgb / max(sun_rgb.max(), 1e-6)),
            'sun_strength': round(sun_peak, 2), 'sky_ambient': n(up), 'ground_ambient': n(dn), 'horizon_fog': n(hz), 'backdrop_exposure': round(ex, 4)}
  print('OK', t, hid, 'sun el %.1f az %.1f' % (el, az), flush=True)
json.dump({'license': 'CC0 1.0 (Poly Haven)', 'times': out}, open(OUT + '/sky.json', 'w'), indent=1)
