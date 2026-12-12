# Biome colour gate: does each climate zone of Veyra LOOK like the same zone on Earth? surface.py fills land with
# Earth satellite patches; the patch for a place must come from an Earth place with the same climate, so a desert
# reads tan and bright, a rainforest dark green, tundra grey-brown. Both planets' zones come from the SAME model
# (climate.py on each planet's own heights), and the colours are compared per zone:
#   luma  relative difference <= 20 %           green  (G - (R + B) / 2) within 0.02
#   order: on both planets the dry desert (BW) is brighter and less green than the tropics (A)
# Real-world anchor: Earth deserts' visible albedo ~0.25-0.35, rainforest ~0.05-0.08 (MODIS white-sky albedo).
import numpy as np
NAMES = {1: 'A', 2: 'BW', 3: 'BS', 4: 'C', 5: 'D'}   # E (tundra/ice) left out: Veyra's ice is its own field (planet_gates), not Earth patches
MIN_SHARE = 0.01

def zone_stats(img, K, lat):
  """per Koppen class (1..6): (area share of land, mean luma, mean green excess), area weighted by cos(lat)"""
  w = np.cos(np.radians(lat))[:, None] * np.ones((1, K.shape[1])); land = K > 0; tot = (w * land).sum()
  lum = img.mean(-1); grn = img[..., 1] - 0.5 * (img[..., 0] + img[..., 2]); out = {}
  for k, nm in NAMES.items():
    m = K == k; s = (w * m).sum()
    if s <= 0: continue
    out[nm] = (float(s / tot), float((w * m * lum).sum() / s), float((w * m * grn).sum() / s))
  return out

def judge(es, vs):
  issues = []; rows = {}
  for nm in NAMES.values():
    if nm not in es or nm not in vs or es[nm][0] < MIN_SHARE or vs[nm][0] < MIN_SHARE: continue
    dl = (vs[nm][1] - es[nm][1]) / max(es[nm][1], 1e-4); dg = vs[nm][2] - es[nm][2]
    rows[nm] = {'share': round(vs[nm][0], 3), 'luma_rel': round(dl, 3), 'green_diff': round(dg, 4)}
    if abs(dl) > 0.20: issues.append('%s land %+.0f%% brightness vs the same zone on Earth' % (nm, dl * 100))
    if abs(dg) > 0.02: issues.append('%s land green excess %+.3f vs Earth' % (nm, dg))
  if 'A' in vs and 'BW' in vs and min(vs['A'][0], vs['BW'][0]) >= MIN_SHARE:
    if not (vs['BW'][1] > vs['A'][1] and vs['BW'][2] < vs['A'][2]): issues.append('deserts not brighter and less green than the tropics')
  return {'zones': rows, 'issues': issues, 'verdict': 'PASS' if not issues else 'FIX'}
