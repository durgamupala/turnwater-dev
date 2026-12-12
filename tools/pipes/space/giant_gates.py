# Physics and map gates for giant planets (run after giants.py). Pure numpy.
#   python3 giant_gates.py MAPS_DIR BODY [--json OUT]
# Checks:
#   bands    bright zones between +-60 deg (zonal-mean brightness maxima, smoothed at a fixed 3 deg of latitude)
#            match the Rhines-scale jet count: ~ 2 x 60/90 x jets_per_hemisphere / 2, within 0.5..1.6 x
#   zonal    the banded (zonal-mean) share of brightness variance: >= 0.25 (bands must dominate over noise; Jupiter
#            ~0.6, Neptune lower) and <= 0.92 (pure stripes with no storms/eddies are painted, not weather)
#   albedo   map mean normal albedo 0.3..0.65 (Jupiter 0.54, Saturn 0.50, Uranus 0.49, Neptune 0.44 geometric)
#   spin     flattening below 0.15 and q below 0.3 (a faster spin flings the equator off; Saturn f 0.098)
#   roche    rings end inside the Roche limit for icy particles, 2.44 R (rho_planet / 900)^(1/3), and start above
#            the cloud tops (Saturn's main rings end at 2.27 R)
#   seam, poles as for the moons
# The jet count and q are worked out here from the body's radius, mass, spin and eddy wind (the stats file carries the
# inputs), not taken from the numbers giants.py reported: a wrong report used to move the gate with it.
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage

G = 6.674e-11
def spin_law(st):
  """jets per hemisphere (Rhines scale) and q = Omega^2 R^3 / G M from the body's own inputs, as giants.params"""
  R = st['radius_km'] * 1000; Om = 2 * math.pi / (st['rotation_h'] * 3600); L = 2 * math.pi * math.sqrt(st['eddy_wind_ms'] / (2 * Om / R))
  return max(1, int(round((math.pi * R / 2) / L))), Om ** 2 * R ** 3 / (G * st['mass_kg'])

def run(D, name):
  st = json.load(open(os.path.join(D, name + '_stats.json'))); res = {}
  if all(k in st for k in ('radius_km', 'mass_kg', 'rotation_h', 'eddy_wind_ms')):
    st['jets_per_hemisphere'], st['q'] = spin_law(st); st['flattening'] = 0.68 * st['q']
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  a = np.asarray(Image.open(os.path.join(D, name + '_albedo.png')), np.float32)[..., :3] / 255.0
  lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4); y = lin @ np.array([0.2126, 0.7152, 0.0722]); H, W = y.shape
  lat = (0.5 - (np.arange(H) + 0.5) / H) * 180; sel = np.abs(lat) < 60; J = st['jets_per_hemisphere']
  # smoothing at a FIXED 3 deg (a quarter of the narrowest jet spacing here, ~13 deg at 7 jets): it used to be a quarter
  # of the EXPECTED spacing, so the count followed whatever spin was claimed and a map at the wrong spin passed
  prof = y.mean(1); sig = 3.0 / 180 * H
  p = ndimage.gaussian_filter1d(prof, sig)[sel]; zones = int(((p[1:-1] > p[:-2]) & (p[1:-1] > p[2:])).sum()); want = 2 * 60 / 90 * J / 2
  g('bands', 0.5 * want <= zones <= 1.6 * want, zones, '%.1f..%.1f (jets/hemisphere %d)' % (0.5 * want, 1.6 * want, J))
  # robust: isolated bright high clouds (methane ice, a few % of the disk) are weather above the bands, not eddies in them
  yc = np.clip(y, *np.percentile(y[sel], [2, 98])); pc_ = yc.mean(1)
  zr = float(pc_[sel].var() / max(yc[sel].var(), 1e-12)); g('zonal', 0.25 <= zr <= 0.92, round(zr, 3), '0.25..0.92')
  am = float(y.mean()); g('albedo', 0.3 <= am <= 0.65, round(am, 3), '0.30..0.65')
  g('spin', st['flattening'] < 0.15 and st['q'] < 0.3, round(st['flattening'], 4), 'f < 0.15, q < 0.3')
  if st.get('rings'):
    r = json.load(open(os.path.join(D, name + '_rings.json'))); rr = np.array(r['r']); tau = np.array(r['tau'])
    rho = st['mass_kg'] / (4 / 3 * math.pi * (st['radius_km'] * 1000) ** 3); lim = 2.44 * (rho / 900.0) ** (1 / 3)
    on = rr[tau > 0.01]; g('roche', on.min() > 1.0 + st['flattening'] and on.max() <= lim * 1.02, [round(float(on.min()), 3), round(float(on.max()), 3)], '> 1 R and <= %.2f R' % lim)
  step = np.abs(y[:, 0] - y[:, -1]); nb = np.abs(np.diff(y, axis=1))
  g('seam', float(np.percentile(step, 99)) <= 3 * float(np.percentile(nb, 99)) + 0.01, round(float(np.percentile(step, 99)), 4), '<= 3 x neighbour step')
  pole = max(float(y[0].std()), float(y[-1].std())); g('poles', pole <= 0.02, round(pole, 4), '<= 0.02')
  ok = all(v['verdict'] == 'PASS' for v in res.values())
  return {'body': name, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  print('GIANT_GATES', r['body'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
