# Gates for the night sky (run after stars.py). Pure numpy; reads OUT/stars_stats.json and the photo views.
#   python3 star_gates.py OUT [--json FILE]
# Checks (each PASS/FAIL with the number it read):
#   naked_eye  stars brighter than m 6.5 over the whole sky: 7,000..11,500 (Yale Bright Star Catalogue ~9,100)
#   slope      cumulative count slope d log10 N / dm between m 2 and m 6.5: 0.40..0.56 (~0.48 for the real sky)
#   flatten    slope between m 9 and m 11: 0.30..0.48 and below the bright slope (the galaxy's edge thins the faint
#              counts; Bahcall and Soneira 1980)
#   plane      share of the faint stars (m 9..11) within 10 deg of the galactic plane >= 0.30 and above the naked-eye
#              share (a uniform sky gives 0.174: faint stars crowd to the disk), naked-eye share 0.12..0.40
#   views      every photo view the photo bar reads (stars_core/band/field/anticentre.png) exists and is neither black
#              nor blown out (mean 0.02..0.6, under 2 % of pixels at 255)
import sys, os, json, math
import numpy as np
from PIL import Image
VIEWS = ('core', 'band', 'field', 'anticentre')

def run(OUT):
  st = json.load(open(os.path.join(OUT, 'stars_stats.json'))); res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  c = {float(k): v for k, v in st['counts'].items()}; lg = lambda m: math.log10(max(c[m], 1))
  g('naked_eye', 7000 <= c[6.5] <= 11500, c[6.5], '7000..11500 brighter than m 6.5')
  sb = (lg(6.5) - lg(2)) / 4.5; sf = (lg(11) - lg(9)) / 2
  g('slope', 0.40 <= sb <= 0.56, round(sb, 3), '0.40..0.56 per magnitude, m 2..6.5')
  g('flatten', 0.30 <= sf <= 0.48 and sf < sb, round(sf, 3), '0.30..0.48 per magnitude, m 9..11, below %.3f' % sb)
  ps = st.get('plane_share', {}); ne, fa = ps.get('naked_eye', 0.0), ps.get('faint', 0.0)
  g('plane', fa >= 0.30 and fa > ne and 0.12 <= ne <= 0.40, [ne, fa], 'faint >= 0.30 and above naked-eye 0.12..0.40 (uniform 0.174)')
  bad = []
  for v in VIEWS:
    p = os.path.join(OUT, 'stars_%s.png' % v)
    if not os.path.exists(p): bad.append(v + ' missing'); continue
    a = np.asarray(Image.open(p).convert('L'), np.float32) / 255.0
    if not (0.02 <= a.mean() <= 0.6 and (a >= 1.0).mean() < 0.02): bad.append('%s mean %.3f, %.1f%% white' % (v, a.mean(), 100 * (a >= 1.0).mean()))
  g('views', not bad, bad or 'all %d' % len(VIEWS), 'stars_{%s}.png, not black or blown out' % ','.join(VIEWS))
  ok = all(v['verdict'] == 'PASS' for v in res.values())
  return {'body': 'stars', 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}

if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0])
  print('STAR_GATES', r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items()))
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
