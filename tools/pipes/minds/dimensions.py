# Rules and visual language of other dimensions, computed from their constants (dimensions.json). Each output number
# says how it was derived so the effects, people, sky and buildings pipelines can use it as a target and a gate.
#   python3 dimensions.py [dimensions.json] [--json OUT.json] [--png SWATCH.png]
# Physics used (all standard): Froude walking limit v = sqrt(Fr g L) (Alexander 1989, Fr ~0.25 comfortable, 0.5 run
# limit); jump h = v0^2 / 2g; free fall t = sqrt(2h/g); Greenhill self-buckling height of a solid column
# h = (7.837 E r^2 / (4 rho g))^(1/3); deep-water wave speed sqrt(g lambda / 2 pi); raindrop terminal speed scales
# with sqrt(g / rho_air); Planck spectrum of the sun through CIE 1931 (Wyman, Sloan, Shirley 2013 fit) to sRGB;
# Rayleigh sky = sun spectrum x lambda^-4, column strength ~ air pressure / g; relativistic Doppler
# sqrt((1+b)/(1-b)) and aberration; field fall-off 1/r^(n-1) in n space dimensions; the arrow of time sets whether
# dissipative processes (burning, rusting, breaking, mixing) run forward or backward.
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def door_rule(src=None):
  """The one stated door rule (owner's choice, 12 Dec): field energy density an aperture needs to open (dimensions.json 'door')."""
  return json.load(open(src or os.path.join(HERE, 'dimensions.json')))['door']


def cie(wl):
  """CIE 1931 2-degree observer, multi-lobe Gaussian fit (Wyman, Sloan, Shirley 2013), wl in nm."""
  def g(x, mu, s1, s2): return np.exp(-0.5 * ((x - mu) / np.where(x < mu, s1, s2)) ** 2)
  x = 1.056 * g(wl, 599.8, 37.9, 31.0) + 0.362 * g(wl, 442.0, 16.0, 26.7) - 0.065 * g(wl, 501.1, 20.4, 26.2)
  y = 0.821 * g(wl, 568.8, 46.9, 40.5) + 0.286 * g(wl, 530.9, 16.3, 31.1)
  z = 1.217 * g(wl, 437.0, 11.8, 36.0) + 0.681 * g(wl, 459.0, 26.0, 13.8)
  return x, y, z


def spectrum_rgb(spec, wl):
  x, y, z = cie(wl); X, Y, Zc = (spec * x).sum(), (spec * y).sum(), (spec * z).sum()
  M = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
  rgb = M @ np.array([X, Y, Zc]); rgb = np.clip(rgb, 0, None); return rgb / max(rgb.max(), 1e-12)


def planck(wl_nm, T):
  l = wl_nm * 1e-9; h, c, k = 6.62607015e-34, 299792458.0, 1.380649e-23
  return 1 / (l ** 5 * (np.exp(h * c / (l * k * T)) - 1))


def derive(d, home):
  c = dict(home, **{k: v for k, v in d.items() if k in home}); g = c['g']; out = {'id': d.get('id', 'home'), 'why': d.get('why', '')}
  L = 0.9                                                         # leg length (m)
  out['walk_m_s'] = round(math.sqrt(0.25 * g * L), 2); out['run_max_m_s'] = round(math.sqrt(0.5 * g * L) * 2.2, 2)
  out['jump_m'] = round(2.6 ** 2 / (2 * g), 2)                    # same legs: take-off speed ~2.6 m/s
  out['fall_10m_s'] = round(math.sqrt(2 * 10 / g), 2)
  E, rho, r = 11e9, 750, 0.15                                     # an oak pole 0.3 m thick
  out['tallest_oak_pole_m'] = round((7.837 * E * r * r / (4 * rho * g)) ** (1 / 3), 1)
  out['wave_10m_speed_m_s'] = round(math.sqrt(g * 10 / (2 * math.pi)), 2)
  out['rain_speed_m_s'] = round(9.0 * math.sqrt((g / 9.81) / max(c['air_bar'], 0.05)), 1)
  wl = np.linspace(380, 780, 81); sun = planck(wl, c['sun_K'])
  out['sun_rgb'] = [round(float(v), 3) for v in spectrum_rgb(sun, wl)]
  col = c['air_bar'] * 9.81 / g                                   # air column mass vs home
  tau = 0.1 * col * (550 / wl) ** 4                               # Rayleigh optical depth (home ~0.1 at 550 nm)
  out['sky_rgb'] = [round(float(v), 3) for v in spectrum_rgb(sun * (1 - np.exp(-tau)), wl)]
  out['sunset_sun_rgb'] = [round(float(v), 3) for v in spectrum_rgb(sun * np.exp(-tau * 38), wl)]   # ~38 air masses at the horizon
  out['haze'] = round(float(1 - math.exp(-0.1 * col)), 3)
  # clean air near the ground dims what is far: Rayleigh extinction 0.0116 /km at 550 nm at 1 bar (Bucholtz 1995), in
  # proportion to the air's density; the farthest a dark thing still shows against the sky (2% contrast, Koschmieder)
  out['air_ext_550_per_km'] = round(0.0116 * c['air_bar'], 5)
  out['see_far_km'] = round(3.912 / out['air_ext_550_per_km'], 0)
  n = c['space_dims']
  out['lamp_reach_vs_home'] = round((1.0 / 1.0) ** 0 if n == 3 else 10 ** ((2 - (n - 1)) / (n - 1)), 3)   # same power, same threshold, r_home = 10 units
  out['field_falloff'] = '1/r^%d' % (n - 1)
  b = 5.0 / c['c_m_s']                                            # someone running at 5 m/s
  if b < 1:
    dop = math.sqrt((1 + b) / (1 - b)); out['running_colour_shift'] = round(dop, 4)
    out['running_light_ahead_nm_550_to'] = round(550 / dop, 1)
    out['running_view_squeeze_deg_at_90'] = round(math.degrees(math.acos((math.cos(math.pi / 2) + b) / (1 + b * math.cos(math.pi / 2)))), 1)
  else:
    out['running_colour_shift'] = 'faster than light: not possible to run here'
  out['time_rate'] = c['time_rate']; out['campfire_burns_min'] = round(60 / c['time_rate'], 1)
  out['arrow'] = 'forward' if c['arrow'] > 0 else 'backward: burning, rusting, breaking and mixing run in reverse'
  out['rules'] = rules(out, c)
  return out


def rules(o, c):
  """What the game, effects and asset pipelines must obey here (each line follows from the numbers above)."""
  r = []
  if c['g'] != 9.713:
    r.append('people walk at %.1f m/s and jump %.2f m; anything dropped from 10 m lands in %.1f s' % (o['walk_m_s'], o['jump_m'], o['fall_10m_s']))
    r.append('poles and towers can stand to %.0f m before they buckle under themselves: buildings follow that limit' % o['tallest_oak_pole_m'])
    r.append('waves of 10 m run at %.1f m/s; rain falls at %.0f m/s' % (o['wave_10m_speed_m_s'], o['rain_speed_m_s']))
  if c['sun_K'] != 5772 or c['air_bar'] != 1.0 or c['g'] != 9.713:
    r.append('sky colour %s, sun %s, sunset sun %s, haze %.2f (light pipeline targets)' % (o['sky_rgb'], o['sun_rgb'], o['sunset_sun_rgb'], o['haze']))
    r.append('clean air dims distant things by %.4f per km: far hills fade out at %.0f km (before any dust or mist)' % (o['air_ext_550_per_km'], o['see_far_km']))
  if c['c_m_s'] < 1e6:
    r.append('light arrives late: things are seen where they were %.2f s per metre ago; running ahead shifts colours by %s and squeezes the view' % (1 / c['c_m_s'], o['running_colour_shift']))
  if c['space_dims'] != 3:
    r.append('fields fall off as %s: a lamp that reaches 10 m at home reaches %.1f m; shouts and pull thin out the same way' % (o['field_falloff'], 10 * o['lamp_reach_vs_home']))
  if c['time_rate'] != 1.0:
    r.append('time runs %.0fx: a campfire burns out in %.1f min, plants and rust move visibly' % (c['time_rate'], o['campfire_burns_min']))
  if c['arrow'] < 0:
    r.append('effects pipeline plays every dissipative process backward: smoke gathers into wood, ash into logs, rust into iron, shards into cups; made things drift apart into their stuff (the Unturner\'s power), built things must be held together actively')
  return r


if __name__ == '__main__':
  a = sys.argv[1:]; src = a[0] if a and a[0].endswith('.json') and '--json' not in a[:1] else os.path.join(HERE, 'dimensions.json')
  D = json.load(open(src)); res = [derive({}, D['home'])] + [derive(d, D['home']) for d in D['dimensions']]
  for x in res:
    print('DIMENSION %-15s walk %.1f m/s jump %.2f m tallest pole %.0f m sun %s sky %s' % (x['id'], x['walk_m_s'], x['jump_m'], x['tallest_oak_pole_m'], x['sun_rgb'], x['sky_rgb']))
    for r_ in x['rules']: print('   -', r_)
  if '--json' in a: json.dump(res, open(a[a.index('--json') + 1], 'w'), indent=1)
  if '--png' in a:
    from PIL import Image, ImageDraw
    W = 220; im = Image.new('RGB', (W * len(res), 300), (20, 20, 20)); dr = ImageDraw.Draw(im)
    for i, x in enumerate(res):
      def s(c): return tuple(int(255 * (v ** (1 / 2.2))) for v in c)
      dr.rectangle([i * W, 0, i * W + W - 4, 170], fill=s(x['sky_rgb'])); dr.ellipse([i * W + 80, 50, i * W + 140, 110], fill=s(x['sun_rgb']))
      dr.rectangle([i * W, 170, i * W + W - 4, 240], fill=s(x['sunset_sun_rgb'])); dr.text((i * W + 6, 248), x['id'], fill=(230, 230, 230))
      dr.text((i * W + 6, 266), 'pole %.0f m  jump %.1f m' % (x['tallest_oak_pole_m'], x['jump_m']), fill=(200, 200, 200))
    im.save(a[a.index('--png') + 1])
