# Side-by-side verdict for the people approaches (after run.sh): rig gates (B, D), photo bar against the real-scan
# control C, paste gate; one sheet per character: C real scan | B parametric | D hybrid (+ A image-to-3D if given).
#   python3 compare.py RESULTS_DIR [A_FIELD_GLOB]
import json, sys, os, glob
from PIL import Image, ImageDraw
R = sys.argv[1]
def J(p):
  try: return json.load(open(p))
  except Exception: return {}
ph = J(R + '/photo/photo_ref.json'); pa = J(R + '/photo/paste.json'); out = {}
for d in sorted(glob.glob(R + '/*/')):
  i = os.path.basename(d.rstrip('/')); 
  if not os.path.exists(d + 'C'): continue
  row = {}
  for a in ('C', 'B', 'D', 'Dd'):
    f = d + 'field_%s.png' % a; r = {}
    rg = J(d + '%s/rig/rig.json' % a[0]); r['rig'] = rg.get('verdict')
    if rg.get('motion'): r['stretch'] = round(max(m['stretch_p995'] for m in rg['motion'].values()), 2)
    x = [y for y in (ph.get(i, {}).get('renders') or []) if os.path.basename(y['render']) == os.path.basename(f)]
    if x: r.update(photo=x[0]['verdict'], realness_z=x[0]['p_photo'], clip_sim=x[0]['clip_sim'], issues=x[0]['issues'][:3])
    p = [v for k, v in (pa.items() if isinstance(pa, dict) else []) if os.path.basename(k) == os.path.basename(f) or k == f]
    if p: r['paste'] = p[0].get('verdict') if isinstance(p[0], dict) else p[0]
    fj = J(d + 'D/fit/fit.json') if a == 'D' else {}
    if fj: r['fit_median_mm'] = round(fj.get('median_m', 0) * 1000, 1); r['baked_cover'] = round(fj.get('baked_cover', 0), 2)
    row[a] = r
  out[i] = row
  ims = [(a, d + 'field_%s.png' % a) for a in ('C', 'B', 'D', 'Dd') if os.path.exists(d + 'field_%s.png' % a)]
  if ims:
    ii = [Image.open(f).convert('RGB') for _, f in ims]; w, h = ii[0].size; s = Image.new('RGB', (w * len(ii), h + 28), (20, 20, 20))
    dr = ImageDraw.Draw(s)
    for k, ((a, _), im) in enumerate(zip(ims, ii)):
      s.paste(im, (k * w, 28)); lab = {'C': 'real scan (control)', 'B': 'parametric', 'D': 'hybrid', 'Dd': 'hybrid dressed'}[a]
      r = row.get(a, {}); dr.text((k * w + 6, 6), '%s %s  photo %s  realness %s' % (a, lab, r.get('photo', '-'), r.get('realness_z', '-')), fill=(255, 255, 255))
    s.save(R + '/compare_%s.jpg' % i, quality=88)
json.dump(out, open(R + '/compare.json', 'w'), indent=1)
for i, row in out.items():
  for a, r in row.items(): print('COMPARE', i, a, json.dumps(r))
