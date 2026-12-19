# SHARED subject-colour gates for every pipeline (props, buildings, vehicles, inventions, people, materials; owner
# 11 Dec: "good check for all like this"). Three checks:
#   1) object colour vs the objects in real photos (below)
#   2) top_check: sunlit top surfaces vs the object's own sides in the field shot (needs prop_shot UPMASK=1)
#   3) sheen_check: dry/weathered natural materials must be low-sheen (glb KHR_materials_specular)
#   python3 colour_gate.py SUBJECTS.json OUT.json     SUBJECTS items may carry "tops": [field pngs], "glbs": [glb paths]
#   python3 colour_gate.py --sheen A.glb [B.glb ...]  (prints SHEEN PASS/FIX per file, exit 0)
# (1) Object colour gate (owner 11 Dec on the sledge: "why is it in white patches or white"). The photo bar judged the
# whole field shot (forest included), so a sledge whose wood came out pale grey-white still passed. This compares the
# OBJECT's own colour with the objects in the real photos:
#   object pixels = pixels that differ from the image border (cast shadows, which only darken the backdrop, left out) (our studio shot.png; real photos with a plain border,
#                   e.g. museum shots on white; busy-background photos are skipped)
#   measured per image: median luma, median saturation, warmth (median R-B) of the object pixels (sRGB 0..1)
#   FAIL if our object is brighter than 85% of the real objects + 0.06, or less saturated than 85% of them - 0.04
#        (wood that reads grey-white), or colder than 85% of them - 0.04.
#   12 Dec (planted-fault tests, duet job 43): a base colour written in the wrong colour space passed. Linear values
#        saved as sRGB render far darker AND more saturated (a stone's luma 0.51 -> 0.19, saturation 0.38 -> 0.63), and
#        only "paler / greyer / colder" were judged. Now also FAIL if darker than 0.55 x the 15th percentile of the real
#        ones (COLOUR_DARK_X; the mix-up takes mid tones to about 0.3-0.45 x, while a real dark lichen rock sits at 0.59 x
#        the other stones), or more saturated than 85% of them + 0.12 (COLOUR_SAT_M).
# Needs >= COLOUR_MIN_REFS (8) plain-background photos; otherwise the centre of >= 8 field photos stands in (mode 'centre'); else NO_REFS.
#   python3 colour_gate.py SUBJECTS.json OUT.json      SUBJECTS = [{"id","query","renders":[studio shot pngs]}]
# Reference photos come from qa/photo_ref.py's shared cache (fetching from Commons on a pod when missing).
import json, os, sys, types, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
for m in ('torch', 'open_clip'):   # photo_ref's Commons/cache helpers need neither; skip loading CLIP here
  if m not in sys.modules:
    try: __import__(m)
    except ImportError:
      s = types.ModuleType(m); s.no_grad = lambda: (lambda f: f); s.cuda = types.SimpleNamespace(is_available=lambda: False); sys.modules[m] = s
import photo_ref as pr

def limits(st):
  """st: N x 3 (luma, saturation, warmth) of the real objects -> the bounds our object must sit inside"""
  st = np.asarray(st, np.float64); E_ = lambda k, d: float(os.environ.get(k, d))
  return {'luma_max': float(np.percentile(st[:, 0], 85)) + 0.06, 'saturation_min': float(np.percentile(st[:, 1], 15)) - 0.04,
          'warmth_min': float(np.percentile(st[:, 2], 15)) - 0.04, 'luma_min': float(np.percentile(st[:, 0], 15)) * E_('COLOUR_DARK_X', '0.55'),
          'saturation_max': float(np.percentile(st[:, 1], 85)) + E_('COLOUR_SAT_M', '0.12')}

def judge(v, lim):
  """v: (luma, saturation, warmth) of our object (obj_stats) -> list of issues against limits(real)"""
  iss = []
  if v[0] > lim['luma_max']: iss.append('object paler than the real ones (luma %.2f > %.2f)' % (v[0], lim['luma_max']))
  if v[0] < lim['luma_min']: iss.append('object darker than the real ones (luma %.2f < %.2f): linear colour saved as sRGB, or a crushed grade' % (v[0], lim['luma_min']))
  if v[1] < lim['saturation_min']: iss.append('object greyer than the real ones (saturation %.2f < %.2f)' % (v[1], lim['saturation_min']))
  if v[1] > lim['saturation_max']: iss.append('object more saturated than the real ones (saturation %.2f > %.2f): linear colour saved as sRGB?' % (v[1], lim['saturation_max']))
  if v[2] < lim['warmth_min']: iss.append('object colder than the real ones (warmth %.2f < %.2f)' % (v[2], lim['warmth_min']))
  return iss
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

def _tops(r):
  m_ = r + '.up.png'
  if not (os.path.exists(r) and os.path.exists(m_)): return None
  f = np.asarray(Image.open(r).convert('RGB'), np.float32) / 255; m = np.asarray(Image.open(m_).convert('RGB'), np.float32) / 255
  up = m[..., 0] > 0.5; sd = (m[..., 1] > 0.5) & ~up
  mf = r + '.mat.png'
  if os.path.exists(mf) and os.environ.get('TOP_SAME_MAT', '1') != '0':   # devices 19 Dec: tops vs sides of the SAME finish only
    # (prop_shot UPMASK_MAT: one flat colour per material, self-lit black); a finish seen only from above or only from
    # the side (black glass bezel, painted label) says nothing about skylight on tops
    q = (np.asarray(Image.open(mf).convert('RGB'), np.int32) // 16); ids = q[..., 0] * 256 + q[..., 1] * 16 + q[..., 2]
    ids[q.sum(-1) == 0] = -1; keep = np.zeros(up.shape, bool); MINPX = int(os.environ.get('TOP_MAT_MINPX', '60'))
    for i_ in np.unique(ids[up | sd]):
      if i_ < 0: continue
      w_ = ids == i_; nu, ns = int((w_ & up).sum()), int((w_ & sd).sum())
      if nu >= MINPX and ns >= MINPX: keep |= w_
    if (keep & up).sum() >= 200 and (keep & sd).sum() >= 200: up &= keep; sd &= keep
  af = r + '.alb.png'
  if os.path.exists(af) and os.environ.get('TOP_ALBEDO', '1') != '0':   # highward 19 Dec: judge only COLOURED finishes (albedo
    # saturation >= TOP_ALB_SAT). A white/silver finish has no colour for sunlight to wash out: a real cabin's white roof
    # over a red skirt, baked into one material, read as 'tops lose their colour'. Tops with no coloured finish at all
    # fall to the achromatic rule (luma only) below.
    A = np.asarray(Image.open(af).convert('RGB'), np.float32) / 255
    asat = (A.max(-1) - A.min(-1)) / np.maximum(A.max(-1), 1e-4); col = asat >= float(os.environ.get('TOP_ALB_SAT', '0.2'))
    if (up & col).sum() >= 200 and (sd & col).sum() >= 200: up &= col; sd &= col
    elif (sd & col).sum() >= 200 and (up & ~col).sum() >= 200:   # coloured sides, white tops: compare white with white sides
      if (sd & ~col).sum() >= 200: up &= ~col; sd &= ~col
  if up.sum() < 200 or sd.sum() < 200: return 'few'
  if up.sum() < float(os.environ.get('TOP_MIN_SHARE', '0.03')) * (up.sum() + sd.sum()): return 'few'   # shot from below (hanging cabins, HANG): the 'tops' are a sky-lit sliver of silhouette edge (highward tram 1.2 %)
  def st(px):
    l = px @ np.array([0.2126, 0.7152, 0.0722]); s_ = (px.max(1) - px.min(1)) / np.maximum(px.max(1), 1e-4)
    return float(np.median(l)), float(np.median(s_)), float(np.median(px[:, 0] - px[:, 2]))
  return st(f[up]), st(f[sd])

def top_check(r, control=None):
  """sunlit tops vs the object's own sides in the field shot (owner 11 Dec: sledge deck top 'still white' while the
  sides were brown). Needs prop_shot's UPMASK render (r + '.up.png').
  With a control (a REAL scan's field shot, same light, also UPMASK): skylight really does cool and desaturate tops
  (forest_grove: boulder_01 tops sat 0.12 vs sides 0.47, dead_tree_trunk 0.22 vs 0.49), so the item's top/side ratios
  must be no worse than the control's minus a margin. Without one: absolute ratios (sat and warmth >= 0.45 x sides)."""
  t_ = _tops(r)
  if t_ is None: return None
  if t_ == 'few': return {'render': r, 'verdict': 'NO_TOPS'}
  t, d = t_; iss = []; sr = t[1] / max(d[1], 1e-4); wr = t[2] / d[2] if d[2] > 0.03 else None
  res = {'render': r, 'top': [round(x, 3) for x in t], 'sides': [round(x, 3) for x in d], 'sat_ratio': round(sr, 2)}
  c_ = _tops(control) if control else None
  if d[1] < float(os.environ.get('TOP_ACHRO', '0.12')):   # a white/grey/black object (jet paint, steel): saturation ratios are noise
    res['achromatic'] = True
    if t[0] > 2.6 * d[0]: iss.append('top surfaces far brighter than sides (luma %.2f vs %.2f)' % (t[0], d[0]))
  elif c_ not in (None, 'few'):
    ct, cd = c_; csr = ct[1] / max(cd[1], 1e-4); res['control_sat_ratio'] = round(csr, 2); M = float(os.environ.get('TOP_MARGIN', '0.1'))
    if sr < float(os.environ.get('TOP_SAT_FLOOR', '0.2')): iss.append('top surfaces read grey-white whatever the light (sat ratio %.2f < %.2f)' % (sr, float(os.environ.get('TOP_SAT_FLOOR', '0.2'))))
    if sr < csr - M: iss.append('top surfaces lose more colour than a real scan in the same light (sat ratio %.2f vs control %.2f)' % (sr, csr))
    # top/side luma depends on the shape as much as the surface (a dugout's long sides face away from a low sun; an open
    # ladder's do not): only a fault if the tops are ALSO brighter than the real scan's tops in the same light
    # (11 Dec, era I set: dugout tops 0.40 vs ladder tops 0.75, yet x2.5 vs x1.1 on the ratio)
    if t[0] / max(d[0], 1e-4) > (ct[0] / max(cd[0], 1e-4)) * float(os.environ.get('TOP_LUMA_X', '1.5')) and t[0] > ct[0] * float(os.environ.get('TOP_ABS_X', '1.0')): iss.append('top surfaces brighter vs sides than a real scan (x%.2f vs x%.2f)' % (t[0] / max(d[0], 1e-4), ct[0] / max(cd[0], 1e-4)))
  else:
    if sr < 0.45: iss.append('top surfaces lose their colour in sunlight (saturation %.2f vs sides %.2f)' % (t[1], d[1]))
    if wr is not None and wr < 0.45: iss.append('top surfaces go grey/white (warmth %.2f vs sides %.2f)' % (t[2], d[2]))
    if t[0] > 2.6 * d[0]: iss.append('top surfaces far brighter than sides (luma %.2f vs %.2f)' % (t[0], d[0]))
  res['issues'] = iss; res['verdict'] = 'FIX' if iss else 'PASS'; return res

import re, struct
GLOSSY = re.compile(os.environ.get('GLOSSY_OK', r'flint|chert|obsidian|wax|glaz|glass|wet|water|lacquer|polish|ice|metal|varnish|oil|enamel|gem|leaf|skin|eye|hair'), re.I)
try:
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import material_words as _MW
except Exception: _MW = None
SPEC_MAX = float(os.environ.get('SHEEN_SPEC_MAX', '0.4'))   # KHR specularFactor (glTF default 1.0 = Blender IOR level 0.5)
def sheen_check(glb):
  """dry weathered wood, stone, hide, cloth, earth and plaster have almost no mirror sheen; at the glTF default the sky
  reflecting off every upward face turned the sledge deck grey-white (owner 11 Dec). Dielectric materials whose name
  does not say they are glossy (GLOSSY_OK) must carry KHR_materials_specular specularFactor <= SPEC_MAX."""
  b = open(glb, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); iss = []
  for m in j.get('materials', []):
    nm = m.get('name') or '?'; pbr = m.get('pbrMetallicRoughness', {})
    met = float(pbr.get('metallicFactor', 1.0))
    if 'metallicRoughnessTexture' in pbr and met > 0:   # metalness lives in the texture's blue channel
      try:
        import io
        tx = j['textures'][pbr['metallicRoughnessTexture']['index']]; src = tx.get('source', tx.get('extensions', {}).get('EXT_texture_webp', {}).get('source'))
        bv = j['bufferViews'][j['images'][src]['bufferView']]; bin_ = b[20 + jl + 8:]
        a_ = np.asarray(Image.open(io.BytesIO(bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB'), np.float32) / 255
        met *= float(a_[..., 2].mean())
      except Exception: pass
    if met >= 0.5: continue   # metal: judged by its own rules
    if GLOSSY.search(nm) or 'KHR_materials_transmission' in m.get('extensions', {}): continue
    # one judgment with low_spec/glb_audit (qa/material_words.json, 12 Dec): glass, glaze, enamel, lacquer, plastic and
    # screens are real dielectrics (specular 1.0 = IOR 1.5, never lowered); natural sheen/soft goods cap 0.5; dry SPEC_MAX
    c = _MW.classify(nm) if _MW else 'dry'
    if c in ('dielectric', 'metal'): continue
    lim = 0.5 if c == 'semi' else SPEC_MAX
    ks = m.get('extensions', {}).get('KHR_materials_specular', {}); f = float(ks.get('specularFactor', 1.0))
    if 'specularTexture' in ks:   # craft's per-part sheen map (13 Dec): glTF specular = factor x texture ALPHA; the exporter
      try:                         # writes factor 1.0 beside the map, so a dry painted van (map 0.3) read as 1.0
        import io
        tx = j['textures'][ks['specularTexture']['index']]; src = tx.get('source', tx.get('extensions', {}).get('EXT_texture_webp', {}).get('source'))
        bv = j['bufferViews'][j['images'][src]['bufferView']]; bin_ = b[20 + jl + 8:]
        im_ = Image.open(io.BytesIO(bin_[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]))
        al = np.asarray(im_.convert('RGBA'), np.float32)[..., 3] / 255 if 'A' in im_.getbands() else np.ones((1,), np.float32)
        f *= float(np.percentile(al, 99))
      except Exception: pass
    if f > lim + 1e-3: iss.append('material %s: sheen too high for a %s surface (specularFactor %.2f > %.2f)' % (nm, 'soft/natural-sheen' if c == 'semi' else 'dry natural', f, lim))
  return {'glb': glb, 'issues': iss, 'verdict': 'FIX' if iss else 'PASS'}

if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == '--sheen':
  for g_ in sys.argv[2:]:
    r_ = sheen_check(g_); print('SHEEN', r_['verdict'], g_, '; '.join(r_['issues']))
  sys.exit(0)

if __name__ == '__main__':
  S = json.load(open(sys.argv[1])); rep = {}
  for s in S:
    # 16 Dec (devices: Openverse 401 on every pod, laptop colour FAIL on junk): the SAME reference set photo_ref judges
    # with (photo_ref.gather: all sources, title filters, eye-check drops, dedupe, relevance gate). COLOUR_OWN_REFS=1 = old path.
    if os.environ.get('COLOUR_OWN_REFS') == '1':
      try: ph = pr.commons(s['query'], s.get('n', 24))
      except Exception as e: ph = []; print('COMMONS_FAIL', s['id'], repr(e)[:80])
      ims_ = []
      for t, u in ph:
        try: ims_.append(pr.fetch(u))
        except Exception: pass
    else:
      pr._deadline[0] = pr._time.time() + pr.BUDGET
      try: ims_ = pr.gather(s).get('ims', [])
      except Exception as e: ims_ = []; print('GATHER_FAIL', s['id'], repr(e)[:80])
    st = []; cst = []
    for im in ims_:
      try: v = obj_stats(im); cst.append(centre_stats(im))
      except Exception: v = None
      if v is not None: st.append(v)
    mode = 'object'
    MINR = int(os.environ.get('COLOUR_MIN_REFS', '8'))   # 19 Dec (devices): smartphone judged on 5 usable photos (median luma 0.16) failed; the 15 eye-checked refs pass it. Same floor as photo_ref.
    if len(st) < MINR and len(cst) >= 8: st = cst; mode = 'centre'   # field photos only (towers, boats afloat): centre of frame
    if len(st) < MINR: rep[s['id']] = {'verdict': 'NO_REFS', 'usable_photos': len(st), 'sheen': [sheen_check(g_) for g_ in s.get('glbs', []) if os.path.exists(g_)], 'tops': [x for x in (top_check(r, s.get('top_control')) for r in s.get('tops', [])) if x]}; print('COLOUR NO_REFS', s['id'], len(st)); continue
    st = np.array(st); lim = limits(st)
    res = []
    ctl_path = s.get('colour_control') or s.get('control'); ctl_v = None
    if ctl_path and os.path.exists(ctl_path):
      ctl_path = os.path.abspath(ctl_path); ctl_v = (centre_stats if mode == 'centre' else lambda i_: obj_stats(i_, strict=False))(Image.open(ctl_path))
    for r in s['renders']:
      if not os.path.exists(r): continue
      # 19 Dec (devices laptop: NO_OBJECT on every room shot counted as a FAIL): refs judged by their frame centre
      # ('centre' mode, field photos) judge the render's frame centre too
      v = centre_stats(Image.open(r)) if mode == 'centre' else obj_stats(Image.open(r), strict=False)
      if v is None: res.append({'render': r, 'verdict': 'NO_OBJECT'}); continue
      iss = judge(v, lim)
      # 17 Dec (works): REAL Poly Haven scans in our studio shot fail 'darker' too (rim key leaves the camera side shaded;
      # ref photos are front-lit museum shots). With a control (a real scan rendered in the SAME shot: s['colour_control']
      # or photo_ref's s['control']), a check the control also fails is judged against the control instead: ours must
      # be within COLOUR_CTL_TOL (15 %) of it. COLOUR_CTL_RELATIVE=0 = old absolute bounds only.
      if ctl_v is not None and os.path.abspath(r) != ctl_path and os.environ.get('COLOUR_CTL_RELATIVE', '1') != '0':
        cfail = judge(ctl_v, lim); T_ = float(os.environ.get('COLOUR_CTL_TOL', '0.15')); keep = []
        for i_ in iss:
          w_ = i_.split(' (')[0]
          if not any(c_.split(' (')[0] == w_ for c_ in cfail): keep.append(i_); continue
          k_ = 0 if ('darker' in w_ or 'paler' in w_) else 1 if ('greyer' in w_ or 'saturated' in w_) else 2
          lo_ = 'darker' in w_ or 'greyer' in w_ or 'colder' in w_
          if (lo_ and v[k_] < ctl_v[k_] * (1 - T_)) or (not lo_ and v[k_] > ctl_v[k_] * (1 + T_)):
            keep.append('%s than the real photos and a real scan in the same shot (%.2f vs control %.2f)' % (w_.replace(' than the real ones', ''), v[k_], ctl_v[k_]))
        iss = keep
      res.append({'render': r, 'luma': round(float(v[0]), 3), 'saturation': round(float(v[1]), 3), 'warmth': round(float(v[2]), 3), 'issues': iss, 'verdict': 'FIX' if iss else 'PASS'})
      print('COLOUR', 'FIX' if iss else 'PASS', s['id'], os.path.basename(os.path.dirname(r)), '; '.join(iss))
    tops = [x for x in (top_check(r, s.get('top_control')) for r in s.get('tops', [])) if x]
    sheens = [sheen_check(g_) for g_ in s.get('glbs', []) if os.path.exists(g_)]
    for x in sheens: print('SHEEN', x['verdict'], s['id'], x['glb'], '; '.join(x['issues']))
    for x in tops: print('COLOUR_TOP', x['verdict'], s['id'], os.path.basename(os.path.dirname(x['render'])), '; '.join(x.get('issues', [])))
    rep[s['id']] = {'tops': tops, 'sheen': sheens, 'refs': len(st), 'mode': mode, 'ref_median': {k: round(float(x), 3) for k, x in zip(('luma', 'saturation', 'warmth'), np.median(st, 0))},
                    'limits': {k: round(x, 3) for k, x in lim.items()}, 'renders': res}
  json.dump(rep, open(sys.argv[2], 'w'), indent=1)
