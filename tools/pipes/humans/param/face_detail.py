# Real skin detail for the built (B) faces, blended from several scan bakes (13 Dec owner: "lot to improve on people";
# B faces read as CG next to the scan-based D faces). B and D share the MakeHuman UV layout, so every D bake (a real
# person's face on our UVs) lines up texel for texel with every B face. We take only DETAIL, never colour or shape:
#   fine = donor / blur(donor, 2.5 px)   pores, fine creases, skin grain
#   mid  = blur(donor, 2.5) / blur(donor, 22)   brow hair, lip edges, lid creases, nasolabial shading
# as the geometric mean over >= 2 donors (no single real face is copied; with one donor the mid band is halved), then
# B' = B x fine^kf x mid^km inside the head (feathered), keeping B's own tone, ancestry, age paint and its own shape.
# Donor hair/scalp (dark texels far below that donor's skin level) and bake holes are left out of the mid band.
#   python3 face_detail.py B_ALBEDO.png UVPARTS.npz OUT.png DONOR1.png [DONOR2.png ...] [--kf 1.0] [--km 0.7] [--json J]
#   --save-detail DIR / --detail DIR: the blended detail as two 8-bit PNGs (log ratio x 80 + 128; 0 = no detail), so pods
#   without donor bakes use the committed set (param/face_detail_maps, from 3 HSRD-100 D bakes, CC-BY 4.0 Digital Reality Lab)
import argparse, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument('b'); ap.add_argument('parts'); ap.add_argument('out'); ap.add_argument('donors', nargs='*')
ap.add_argument('--detail', help='load a saved detail pair (DIR/face_fine.png, face_mid.png) instead of donors'); ap.add_argument('--save-detail', help='save the blended detail to DIR')
ap.add_argument('--kf', type=float, default=1.0); ap.add_argument('--km', type=float, default=0.7); ap.add_argument('--json')
a = ap.parse_args()
def load(f, S=None):
  im = Image.open(f).convert('RGB')
  if S and im.size[0] != S: im = im.resize((S, S), Image.LANCZOS)
  return np.asarray(im).astype(np.float32) / 255
B = load(a.b); S = B.shape[0]
z = np.load(a.parts, allow_pickle=True); tri, lab = z['tri'], z['lab']
m = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(m)
for t, l in zip(tri, lab):
  if max(set(l), key=list(l).count) == 'Head': dr.polygon([(u * S, (1 - v) * S) for u, v in t], fill=255)
head = np.asarray(m).astype(np.float32) / 255
def box(x, k, ax):
  c = np.cumsum(np.pad(x, [(k + 1, k) if i == ax else (0, 0) for i in range(x.ndim)], mode='edge'), axis=ax)
  return (np.take(c, range(2 * k + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * k - 1), axis=ax)) / (2 * k + 1)
def blur(x, r):   # three box passes ~ gaussian of sigma r (PIL can't blur float images; no scipy on every pod)
  k = max(1, int(round(np.sqrt(12 * r * r / 3 + 1) - 1) // 2)); y = x.astype(np.float32)
  for _ in range(3): y = box(box(y, k, 0), k, 1)
  return y
def lum(x): return 0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]
ND = len(a.donors)
LF, LM, W = np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S)); rep = {'donors': len(a.donors)}
BAD = np.zeros((S, S), bool)   # texels that are hair/scalp/holes in ANY donor are left out for all (hairline streaks, 13 Dec)
for f in a.donors:
  D = load(f, S); L = lum(D) + 1e-3; l1 = blur(L.astype(np.float32), 2.5) + 1e-3; l2 = blur(L.astype(np.float32), 22) + 1e-3
  sk = np.median(l2[(head > 0.5) & (L > 0.03)]); ok = (head > 0.5) & (L > 0.03) & (l2 > 0.55 * sk) & (l2 < 1.8 * sk)   # skin level, not hair or holes
  BAD |= (head > 0.5) & ~((L > 0.03) & (l2 > 0.78 * sk) & (l2 < 1.8 * sk))
  okb = blur(ok.astype(np.float32), 3) > 0.95
  LF += np.where(okb, np.log(np.clip(L / l1, 0.6, 1.6)), 0); LM += np.where(okb, np.log(np.clip(l1 / l2, 0.45, 1.6)), 0); W += okb
W = np.where(blur(BAD.astype(np.float32), 6) > 0.02, 0, W)
fine = np.where(W > 0, LF / np.maximum(W, 1), 0); mid = np.where(W > 0, LM / np.maximum(W, 1), 0)
import os
if a.detail:
  def rd(f): q = load(os.path.join(a.detail, f), S)[..., 0] * 255; return q, (q - 128) / 80
  qf, fine = rd('face_fine.png'); qm, mid = rd('face_mid.png'); W = ((qf > 0.5) | (qm > 0.5)).astype(float); fine[W == 0] = 0; mid[W == 0] = 0
  ND = int(open(os.path.join(a.detail, 'donors.txt')).read().split()[0]) if os.path.exists(os.path.join(a.detail, 'donors.txt')) else 2
if a.save_detail:
  os.makedirs(a.save_detail, exist_ok=True)
  for nm, x in (('face_fine.png', fine), ('face_mid.png', mid)):
    q = np.where(W > 0, np.clip(np.round(x * 80 + 128), 1, 255), 0).astype(np.uint8); Image.fromarray(np.repeat(q[..., None], 3, -1)).save(os.path.join(a.save_detail, nm))
  open(os.path.join(a.save_detail, 'donors.txt'), 'w').write('%d %s\n' % (ND, ' '.join(os.path.basename(d) for d in a.donors)))
km = a.km * (1.0 if ND >= 2 else 0.5)
fe = blur((head * (W > 0)).astype(np.float32), 6)   # feathered edge
gain = np.exp((a.kf * fine + km * mid) * fe)
out = np.clip(B * gain[..., None], 0, 1)
Image.fromarray((out * 255).astype(np.uint8)).save(a.out)
rep.update({'head_px': int((head > 0.5).sum()), 'detail_px': int((W > 0).sum()), 'km_used': km, 'gain_p1_p99': [round(float(x), 3) for x in np.percentile(gain[head > 0.5], [1, 99])]})
if a.json: json.dump(rep, open(a.json, 'w'), indent=1)
print('FACE_DETAIL', a.out, json.dumps(rep))
