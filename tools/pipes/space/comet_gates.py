# Physics gates for comets (comet.py stats), measured on the integrated sky images, not on the parameters.
#   python3 comet_gates.py DIR NAME [--json OUT]
#   coma   coma half-light radius 0.5..2 x the Haser reach v tau (gas speed x photo-dissociation time at this r_h)
#   ion    ion tail axis within 2 deg of the anti-sun line turned by the aberration atan(v_orbit / v_wind) (1..10 deg)
#   dust   dust tail bends back along the orbit: its centre line moves further off the sun line with distance
#          (y far > y near > 0) and opens 3..60 deg from the ion tail (Finson-Probstein syndynes)
import sys, os, json

def run(D, name):
  st = json.load(open(os.path.join(D, name + '_stats.json'))); res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  r = st['coma_half_km'] / st['Rc_km']; g('coma', 0.5 <= r <= 2.0, round(r, 2), '0.5..2 x v tau (%.0f km)' % st['Rc_km'])
  d_ = abs(st['ion_angle_deg'] - st['aberration_deg'])
  g('ion', d_ <= 2.0 and 1.0 <= abs(st['aberration_deg']) <= 10.0, round(d_, 2), '<= 2 deg off the aberrated anti-sun line (%.1f deg)' % st['aberration_deg'])
  opn = st['dust_angle_deg'] - st['ion_angle_deg']
  g('dust', st['dust_y_far'] > st['dust_y_near'] > 0 and 3.0 <= opn <= 60.0, [round(opn, 1), round(st['dust_y_near']), round(st['dust_y_far'])], 'opens 3..60 deg from the ion tail and bends back (y far > y near > 0)')
  ok = all(v['verdict'] == 'PASS' for v in res.values())
  return {'body': name, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
  print('COMET_GATES', r['body'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
  sys.exit(0 if r['verdict'] == 'PASS' else 1)
