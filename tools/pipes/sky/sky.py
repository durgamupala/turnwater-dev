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
def horizon(im):
  """gate stats: glow = brightest 10-degree azimuth sector of the 0.5-8 degree band / median sky above 30 degrees
  (a city or lamp shows up as one hot sector); warm = R/B of that band (sodium light pollution is orange)."""
  H, W = im.shape[:2]; lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32); el = 90 - (np.arange(H) + 0.5) / H * 180
  zen = float(np.median(lum[el > 30])); band = (el >= 0.5) & (el < 8); bl = lum[band]
  sec = np.array([c.mean() for c in np.array_split(bl, 36, axis=1)]); hb = im[band].reshape(-1, 3).mean(0)
  return {'glow': round(float(sec.max() / max(zen, 1e-6)), 2), 'warm': round(float(hb[0] / max(hb[2], 1e-6)), 2)}
def fetch(hid, res):
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + hid, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  p = get(f['hdri'][res]['hdr']['url'], '%s/%s_%s.hdr' % (CACHE, hid, res))
  return cv2.imread(p, cv2.IMREAD_UNCHANGED)[:, :, ::-1].astype(np.float32)  # RGB linear
# where the sun should stand at each time on a northern-temperate day (compass az: 90 east, 180 south, 270 west).
# Captured skies keep the photographer's heading (all qwantani suns sit near the same az), so the game rotates each
# sky by yaw_deg: morning light then comes from the east and evening light from the west.
SUN_AZ = {'dawn': 75, 'sunrise': 80, 'morning': 110, 'noon': 180, 'afternoon': 225, 'late_afternoon': 250, 'sunset': 280, 'dusk': 285}
def compass(az_eq): return (90 - az_eq) % 360     # equirect az (x/W*360-180, Blender convention) -> compass bearing
out = {}; fails = []
for s in L['skies']:
  t = s['time']; G = s.get('gate'); tried = []
  # era-aware choice: walk the candidates, keep the first whose horizon passes the era's gate
  # (era I has no towns: a night sky with a city glow or a lamp is rejected before it reaches the game)
  for hid in s.get('candidates', [s.get('id')]):
    st = horizon(fetch(hid, '1k')); tried.append({'id': hid, **st})
    if not G or (st['glow'] <= G['glow_max'] and st['warm'] <= G['warm_max']): break
  else:
    fails.append(t); print('GATE FAIL', t, tried, flush=True)
  res = '4k' if WID <= 4096 else '8k'
  im = fetch(hid, res)
  if s.get('grade') == 'storm_green':   # 19 Dec: green-black storm with rain, graded from a real capture (storm_grade.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import storm_grade
    im = storm_grade.grade(im, **{k: (tuple(map(tuple, v)) if k == 'paint' else v) for k, v in s.get('grade_args', {}).items()})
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
  # physical light split (v2): the sun is cut out of the probe and handed to a sun lamp with the SAME energy it had in
  # the capture, so direct:diffuse matches the real sky. (Before, a smeared sun in a tiny probe plus a guessed lamp
  # made light flat: every check render was lower-contrast than real photos.)
  rows = (np.arange(H) + 0.5) / H * np.pi; dom = (np.pi / H) * (2 * np.pi / W) * np.sin(rows)[:, None]       # solid angle per pixel
  disc = (yy - y) ** 2 + (xx - x) ** 2 <= (max(3, W // 360)) ** 2                                          # ~1 degree round the sun
  sunE = (im * disc[..., None] * dom[..., None]).sum((0, 1)) if sun_peak > 1000 else np.zeros(3, np.float32)
  clean = im.copy()
  if sun_peak > 1000: clean[disc] = np.median(im[np.clip(y - 40, 0, H - 1):y + 40, max(0, x - 40):x + 40].reshape(-1, 3), 0)
  zen = np.cos(rows)[:, None]                                                                               # irradiance on flat ground
  skyE = (clean[: H // 2] * (dom * zen)[: H // 2, :, None]).sum((0, 1))
  sun_dir_up = max(0.0, math.sin(math.radians(el)))
  small = cv2.resize(clean, (256, 128), interpolation=cv2.INTER_AREA)
  cv2.imwrite('%s/env_%s.hdr' % (OUT, t), small[:, :, ::-1].copy())
  n = lambda v: [round(float(c), 4) for c in v]
  out[t] = {'source': hid, 'sun_azimuth_deg': round(az, 2), 'sun_elevation_deg': round(el, 2), 'sun_rgb': n(sun_rgb / max(sun_rgb.max(), 1e-6)),
            'sun_strength': round(sun_peak, 2), 'sky_ambient': n(up), 'ground_ambient': n(dn), 'horizon_fog': n(hz), 'backdrop_exposure': round(ex, 4),
            'sun_irradiance_rgb': [round(float(c), 3) for c in sunE], 'sky_irradiance_rgb': [round(float(c), 3) for c in skyE],
            'direct_to_diffuse': round(float(sunE.mean() * sun_dir_up / max(skyE.mean(), 1e-6)), 2),
            'probe_sun_removed': bool(sun_peak > 1000),
            'yaw_deg': round(((90 - SUN_AZ[t]) - az + 180) % 360 - 180, 2) if t in SUN_AZ else 0.0,
            'horizon': horizon(im), 'gate': G, 'tried': tried, 'verdict': 'FIX' if t in fails else 'PASS'}
  print('OK', t, hid, out[t]['horizon'], 'sun el %.1f az %.1f' % (el, az), flush=True)
# gate: the day must turn: sun bearings (after yaw) must spread across the sky, not sit in one place
bear = {t: compass(out[t]['sun_azimuth_deg'] + out[t]['yaw_deg']) for t in SUN_AZ if t in out}
spread = max(bear.values()) - min(bear.values()) if bear else 0
for t in bear: out[t]['sun_bearing_game'] = round(bear[t], 1)
day_gate = {'sun_bearing_spread_deg': round(spread, 1), 'min': 150, 'verdict': 'PASS' if spread >= 150 else 'FIX'}
print('DAY GATE', day_gate, 'night fails', fails)
json.dump({'license': 'CC0 1.0 (Poly Haven)', 'era': L.get('era'), 'day_gate': day_gate, 'times': out}, open(OUT + '/sky.json', 'w'), indent=1)
