# Object colour gate (owner 11 Dec on the sledge: "why is it in white patches or white"). The photo bar judged the
# whole field shot (forest included), so a sledge whose wood came out pale grey-white still passed. This compares the
# OBJECT's own colour with the objects in the real photos:
#   object pixels = pixels that differ from the image border (cast shadows, which only darken the backdrop, left out) (our studio shot.png; real photos with a plain border,
#                   e.g. museum shots on white; busy-background photos are skipped)
#   measured per image: median luma, median saturation, warmth (median R-B) of the object pixels (sRGB 0..1)
#   FAIL if our object is brighter than 85% of the real objects + 0.06, or less saturated than 85% of them - 0.04
#        (wood that reads grey-white), or colder than 85% of them - 0.04.
# Needs >= 4 plain-background photos; otherwise the centre of >= 8 field photos stands in (mode 'centre'); else NO_REFS.
#   python3 colour_gate.py SUBJECTS.json OUT.json      SUBJECTS = [{"id","query","renders":[studio shot pngs]}]
# Reference photos come from qa/photo_ref.py's shared cache (fetching from Commons on a pod when missing).
import json, os, sys, types, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'qa'))
for m in ('torch', 'open_clip'):   # photo_ref's Commons/cache helpers need neither; skip loading CLIP here
  if m not in sys.modules:
    try: __import__(m)
    except ImportError:
      s = types.ModuleType(m); s.no_grad = lambda: (lambda f: f); s.cuda = types.SimpleNamespace(is_available=lambda: False); sys.modules[m] = s
import photo_ref as pr
EXTRA = os.environ.get('REFCACHE_GLOB')   # local runs: where pushed pod refcaches were unpacked
if EXTRA:
  _old = pr._shared
  def _shared(name):
    f = _old(name)
    if f: return f
    for d in sorted(glob.glob(EXTRA)):
      if os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
    return None
  pr._shared = _shared

def centre_stats(im):
  a = np.asarray(im.convert('RGB').resize((256, 256)), np.float32)[80:176, 80:176].reshape(-1, 3) / 255
  l = a @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = a.max(-1), a.min(-1); s = (mx - mn) / np.maximum(mx, 1e-4)
  return np.array([np.median(l), np.median(s), np.median(a[:, 0] - a[:, 2])])

def obj_stats(im, strict=True):
  a = np.asarray(im.convert('RGB').resize((320, max(8, int(320 * im.size[1] / im.size[0])))), np.float32) / 255
  b = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
  bg = np.median(b, 0)
  if strict and np.abs(b - bg).sum(-1).mean() > 0.10: return None          # busy background: can't cut the object out
  m = np.abs(a - bg).sum(-1) > 0.15
  # cast shadows on the backdrop differ from the border only in brightness: same colour direction as the backdrop
  cos = (a @ bg) / np.maximum(np.linalg.norm(a, axis=-1) * np.linalg.norm(bg), 1e-4)
  m &= cos < 0.9985
  fg = a[m]
  if not (0.04 * a.shape[0] * a.shape[1] < len(fg) < 0.75 * a.shape[0] * a.shape[1]): return None
  l = fg @ np.array([0.2126, 0.7152, 0.0722]); mx, mn = fg.max(-1), fg.min(-1); s = (mx - mn) / np.maximum(mx, 1e-4)
  return np.array([np.median(l), np.median(s), np.median(fg[:, 0] - fg[:, 2])])

def top_check(r):
  """sunlit tops vs the object's own sides in the field shot (owner 11 Dec: sledge deck top 'still white' while the
  sides were brown). Needs prop_shot's UPMASK render (r + '.up.png'). Tops may be brighter (more sky) but must keep the
  material's colour: saturation >= 0.45 x the sides', warmth (R-B) >= 0.45 x the sides', luma <= 2.6 x the sides'."""
  m_ = r + '.up.png'
  if not (os.path.exists(r) and os.path.exists(m_)): return None
  f = np.asarray(Image.open(r).convert('RGB'), np.float32) / 255; m = np.asarray(Image.open(m_).convert('RGB'), np.float32) / 255
  up = m[..., 0] > 0.5; sd = (m[..., 1] > 0.5) & ~up
  if up.sum() < 200 or sd.sum() < 200: return {'render': r, 'verdict': 'NO_TOPS', 'top_px': int(up.sum())}
  def st(px):
    l = px @ np.array([0.2126, 0.7152, 0.0722]); s_ = (px.max(1) - px.min(1)) / np.maximum(px.max(1), 1e-4)
    return float(np.median(l)), float(np.median(s_)), float(np.median(px[:, 0] - px[:, 2]))
  t, d = st(f[up]), st(f[sd]); iss = []
  if t[1] < 0.45 * d[1]: iss.append('top surfaces lose their colour in sunlight (saturation %.2f vs sides %.2f)' % (t[1], d[1]))
  if d[2] > 0.03 and t[2] < 0.45 * d[2]: iss.append('top surfaces go grey/white (warmth %.2f vs sides %.2f)' % (t[2], d[2]))
  if t[0] > 2.6 * d[0]: iss.append('top surfaces far brighter than sides (luma %.2f vs %.2f)' % (t[0], d[0]))
  return {'render': r, 'top': [round(x, 3) for x in t], 'sides': [round(x, 3) for x in d], 'issues': iss, 'verdict': 'FIX' if iss else 'PASS'}

if __name__ == '__main__':
  S = json.load(open(sys.argv[1])); rep = {}
  for s in S:
    try: ph = pr.commons(s['query'], s.get('n', 24))
    except Exception as e: ph = []; print('COMMONS_FAIL', s['id'], repr(e)[:80])
    st = []; cst = []
    for t, u in ph:
      try: im = pr.fetch(u); v = obj_stats(im); cst.append(centre_stats(im))
      except Exception: v = None
      if v is not None: st.append(v)
    mode = 'object'
    if len(st) < 4 and len(cst) >= 8: st = cst; mode = 'centre'   # field photos only (towers, boats afloat): centre of frame
    if len(st) < 4: rep[s['id']] = {'verdict': 'NO_REFS', 'usable_photos': len(st), 'tops': [x for x in (top_check(r) for r in s.get('tops', [])) if x]}; print('COLOUR NO_REFS', s['id'], len(st)); continue
    st = np.array(st); hi_l = float(np.percentile(st[:, 0], 85)) + 0.06; lo_s = float(np.percentile(st[:, 1], 15)) - 0.04; lo_w = float(np.percentile(st[:, 2], 15)) - 0.04
    res = []
    for r in s['renders']:
      if not os.path.exists(r): continue
      v = obj_stats(Image.open(r), strict=False)
      if v is None: res.append({'render': r, 'verdict': 'NO_OBJECT'}); continue
      iss = []
      if v[0] > hi_l: iss.append('object paler than the real ones (luma %.2f > %.2f)' % (v[0], hi_l))
      if v[1] < lo_s: iss.append('object greyer than the real ones (saturation %.2f < %.2f)' % (v[1], lo_s))
      if v[2] < lo_w: iss.append('object colder than the real ones (warmth %.2f < %.2f)' % (v[2], lo_w))
      res.append({'render': r, 'luma': round(float(v[0]), 3), 'saturation': round(float(v[1]), 3), 'warmth': round(float(v[2]), 3), 'issues': iss, 'verdict': 'FIX' if iss else 'PASS'})
      print('COLOUR', 'FIX' if iss else 'PASS', s['id'], os.path.basename(os.path.dirname(r)), '; '.join(iss))
    tops = [x for x in (top_check(r) for r in s.get('tops', [])) if x]
    for x in tops: print('COLOUR_TOP', x['verdict'], s['id'], os.path.basename(os.path.dirname(x['render'])), '; '.join(x.get('issues', [])))
    rep[s['id']] = {'tops': tops, 'refs': len(st), 'mode': mode, 'ref_median': {k: round(float(x), 3) for k, x in zip(('luma', 'saturation', 'warmth'), np.median(st, 0))},
                    'limits': {'luma_max': round(hi_l, 3), 'saturation_min': round(lo_s, 3), 'warmth_min': round(lo_w, 3)}, 'renders': res}
  json.dump(rep, open(sys.argv[2], 'w'), indent=1)
