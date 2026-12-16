"""How big the subject sits in the frame, ours vs the real photos that judge it (16 Dec, owner review: many items read
plain or toy-like partly because they sit small in a wide, empty shot while real photos of the same thing fill the frame).

ref_fills(ims, keys)  -> per real photo, the bounding-box area fraction of its main subject (rembg u2net mask, the box
                         of mask pixels trimmed to the 2..98 % quantiles so a stray blob does not widen it). Cached by key
                         (photo title) in FRAMING_CACHE (default ~/.cache/tw_ref_fill.json).
check(cover, fills)   -> issue string or None. cover = prop_shot RENDER.frame.json 'frame_cover' (box of the subject's
                         points in the final camera, same measure). FAIL when cover < FRAME_FILL_K (0.6) x median real
                         fill, or above FRAME_FILL_HI (1.6) x median and over 0.9 (cropped tighter than any photo).
photo_ref.py runs it for every render that has a .frame.json (prop_shot shots); scenes without one are not judged.
FRAMING=0 turns it off. Needs rembg in the CLIP env (pods and /tmp/clipenv have it); without rembg it reports nothing.
CLI: python framing.py REF_DIR_OR_IMAGES... -> prints each fill and the median (calibration).
"""
import os, sys, json, hashlib
CACHE = os.environ.get('FRAMING_CACHE', os.path.expanduser('~/.cache/tw_ref_fill.json'))
_S = [None]

def _session():
  if _S[0] is None:
    from rembg import new_session
    _S[0] = new_session(os.environ.get('FRAMING_MODEL', 'u2net'))
  return _S[0]

def fill(im):
  import numpy as np
  from rembg import remove
  t = im.convert('RGB').copy(); t.thumbnail((512, 512))
  m = np.asarray(remove(t, session=_session(), only_mask=True), dtype=np.float32) / 255.0
  if m.ndim == 3: m = m[..., 0]
  ys, xs = np.nonzero(m > 0.5)
  if len(xs) < 50: return None
  x0, x1 = np.quantile(xs, [0.02, 0.98]); y0, y1 = np.quantile(ys, [0.02, 0.98])
  return float((x1 - x0 + 1) * (y1 - y0 + 1) / (m.shape[0] * m.shape[1]))

def ref_fills(ims, keys):
  try: C = json.load(open(CACHE))
  except Exception: C = {}
  out = []; dirty = False
  for im, k in zip(ims, keys):
    h = hashlib.sha1(str(k).encode()).hexdigest()[:16]
    if h not in C:
      try: C[h] = fill(im)
      except Exception as e: print('FRAMING_SKIP', repr(e)[:80]); return []
      dirty = True
    if C[h] is not None: out.append(C[h])
  if dirty:
    os.makedirs(os.path.dirname(CACHE), exist_ok=True); json.dump(C, open(CACHE, 'w'))
  return out

def check(cover, fills):
  if cover is None or len(fills) < 6: return None, None
  import numpy as np
  med = float(np.median(fills)); q25 = float(np.quantile(fills, 0.25))
  info = {'cover': round(cover, 3), 'real_median': round(med, 3), 'real_q25': round(q25, 3), 'n': len(fills)}
  K = float(os.environ.get('FRAME_FILL_K', '0.6')); HI = float(os.environ.get('FRAME_FILL_HI', '1.6'))
  if cover < K * med: return 'smaller in frame than real photos (box %.2f of frame vs real median %.2f)' % (cover, med), info
  if cover > 0.9 and cover > HI * med: return 'cropped tighter than real photos (box %.2f vs real median %.2f)' % (cover, med), info
  return None, info

if __name__ == '__main__':
  from PIL import Image
  import numpy as np
  fs = []
  for a in sys.argv[1:]:
    ps = [os.path.join(a, f) for f in sorted(os.listdir(a))] if os.path.isdir(a) else [a]
    for p in ps:
      if not p.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')): continue
      f = fill(Image.open(p)); print('%.3f' % (f or -1), p); fs += [f] if f else []
  if fs: print('MEDIAN %.3f Q25 %.3f N %d' % (np.median(fs), np.quantile(fs, 0.25), len(fs)))
