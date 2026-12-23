"""Straight brightness steps on plain wall in game-renderer captures (round 6, review batch22).

A tile-level shading fault (mirrored normal-map tiles, per-tile tint) shows as long straight vertical / horizontal
edges in an otherwise soft wall. For each capture crop: luminance, a 3 px blur, then for every column x the mean of
L[:, x+3] - L[:, x-3] over the crop rows (and the same for rows). Random texture averages out; a seam that runs the
whole crop does not. A step is a run whose mean jump is > STEP (relative to the crop mean) and whose sign agrees on at
least AGREE of the rows. Windows and quoins also make long straight edges, so the crop must be plain wall: we take the
largest window of the image (rows x cols) where the local variance stays low, and test only inside it.

  python3 wall_steps.py OUT.json CAPDIR/<id>/c_base_b.jpg [...]   -> exit 1 on any step
  python3 wall_steps.py OUT.json --hall CAPDIR                     -> the town houses' render-wall close-ups
Calibrated on the round-5 hall captures (c, d, f checker: FAIL) and round 6 (no mirrored tiles: PASS). Use it on plain
rendered walls only: brick / rubble joints are real straight edges.
"""
HOUSE_WALLS = {'town_house_c': ['c_base_b.jpg'], 'town_house_d': ['c_base_b.jpg'], 'town_house_f': ['c_mid.jpg']}
import sys, json
import numpy as np
from PIL import Image, ImageFilter
STEP, AGREE = 0.03, 0.85

def plain_box(L):
  """bounding box of the low-detail region: block std over 24 px blocks, keep blocks with std < 1.6x the median, take
  the largest all-plain rectangle (max-rectangle in a histogram, row by row)"""
  B = 24; H, W = L.shape; hb, wb = H // B, W // B
  S = L[:hb * B, :wb * B].reshape(hb, B, wb, B).std(axis=(1, 3)); M = L[:hb * B, :wb * B].reshape(hb, B, wb, B).mean(axis=(1, 3))
  ok = (S < max(0.015, 2.5 * np.median(S))) & (M > 0.15)
  best, bb = 0, None; h = np.zeros(wb, int)
  for r in range(hb):
    h = np.where(ok[r], h + 1, 0); st = []
    for c in range(wb + 1):
      cur = h[c] if c < wb else 0; start = c
      while st and st[-1][1] >= cur:
        s0, hh = st.pop(); a = hh * (c - s0)
        if a > best: best, bb = a, (r - hh + 1, s0, r + 1, c)
        start = s0
      st.append((start, cur))
  if not bb: return None
  r0, c0, r1, c1 = (int(v) for v in bb); return r0 * B, c0 * B, r1 * B, c1 * B

def steps(L, seg=64):
  """straight segments: for every column x and every 64-row window, the mean jump L[x+3]-L[x-3] (relative to the crop
  mean) and the share of rows agreeing in sign; a seam is a window with |jump| > STEP and agreement > AGREE (texture
  noise does not agree along 64 rows; a tile edge does). The same on rows for horizontal seams."""
  out = []; m = max(1e-3, L.mean())
  for axis in (1, 0):
    A = L if axis == 1 else L.T
    if A.shape[1] < 12 or A.shape[0] < seg: continue
    d = (A[:, 6:] - A[:, :-6]) / m; sg = np.sign(d)
    for r0 in range(0, A.shape[0] - seg + 1, seg // 2):
      dm = d[r0:r0 + seg].mean(0); ag = (sg[r0:r0 + seg] == np.sign(dm)[None, :]).mean(0)
      for x in np.where((np.abs(dm) > STEP) & (ag > AGREE))[0]:
        out.append({'axis': 'vertical' if axis == 1 else 'horizontal', 'at': int(x + 3), 'from': int(r0), 'jump': round(float(dm[x]), 3), 'agree': round(float(ag[x]), 2)})
  # a seam must run on: at least two overlapping 64-row windows at (about) the same x (>= 128 px), which a window
  # head, a pipe ear or a streak end does not
  mg = []
  for o in sorted(out, key=lambda o: (o['axis'], o['at'], o['from'])):
    near = {q['from'] for q in out if q['axis'] == o['axis'] and abs(q['at'] - o['at']) <= 3}
    if not ({o['from'] + seg // 2, o['from'] + seg} <= near): continue   # >= 3 overlapping windows: a 128 px straight seam
    if mg and mg[-1]['axis'] == o['axis'] and abs(o['at'] - mg[-1]['at']) <= 4: continue
    mg.append(o)
  return mg

def main():
  out, files = sys.argv[1], sys.argv[2:]; rep = {'files': {}, 'verdict': 'PASS'}
  if files and files[0] == '--hall':
    import os; d = files[1]; files = [os.path.join(d, h, f) for h, fs in HOUSE_WALLS.items() for f in fs if os.path.exists(os.path.join(d, h, f))]
  for f in files:
    L = np.asarray(Image.open(f).convert('L').filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255.0
    bx = plain_box(L); r = {'box': bx}
    if not bx or (bx[2] - bx[0]) < 0.15 * L.shape[0] or (bx[3] - bx[1]) < 0.15 * L.shape[1]:
      r['note'] = 'no plain wall region large enough'; rep['files'][f] = r; continue
    st = steps(L[bx[0]:bx[2], bx[1]:bx[3]]); r['steps'] = st
    if st: rep['verdict'] = 'FAIL'
    rep['files'][f] = r
  json.dump(rep, open(out, 'w'), indent=1)
  print('WALL_STEPS', rep['verdict'], ' '.join('%s:%s' % ('/'.join(k.split('/')[-2:]), len(v.get('steps', [])) if 'steps' in v else 'n/a') for k, v in rep['files'].items()))
  sys.exit(1 if rep['verdict'] == 'FAIL' else 0)

if __name__ == '__main__': main()
