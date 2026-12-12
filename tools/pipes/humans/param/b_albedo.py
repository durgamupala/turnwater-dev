# Skin albedo for a parametric body (B) on the MakeHuman UVs: tone from the ancestry mix, low mottling, warmer cheeks,
# nose and ears, lips, brows (B used to be one flat beige: the 'mannequin' on the 12 Dec gap sheet). skin_fill.py then
# adds the underclothes exactly as for D.  python3 b_albedo.py BODY_bl.glb OUT.png --african f --asian f --caucasian f
#   [--size 2048] [--brow 0.12,0.08,0.06] [--seed 5] [--age 30]
# --age: older skin = more uneven tone, age spots, paler lips, greyer brows, and OUT_height.png wrinkles (forehead lines,
# crow's feet, nasolabial folds, neck rings) that skin_detail.py --height turns into the normal map (12 Dec: elder75f
# looked 30 years old)
import argparse, json, struct
import numpy as np
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('out'); ap.add_argument('--size', type=int, default=2048)
for k in ('african', 'asian', 'caucasian'): ap.add_argument('--' + k, type=float, default=1 / 3)
ap.add_argument('--brow', default='0.12,0.08,0.06'); ap.add_argument('--age', type=float, default=30); ap.add_argument('--seed', type=int, default=5); a = ap.parse_args()
S = a.size; rng = np.random.default_rng(a.seed)
b = open(a.glb, 'rb').read(); nj = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + nj]); bb = b[20 + nj + 8:]
def acc(i, n):
  ac = j['accessors'][i]; bv = j['bufferViews'][ac['bufferView']]; dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[ac['componentType']]
  r = np.frombuffer(bb, dt, ac['count'] * n, bv.get('byteOffset', 0) + ac.get('byteOffset', 0)); return r.reshape(ac['count'], n) if n > 1 else r
prs = sorted(j['meshes'][0]['primitives'], key=lambda q: -j['accessors'][q['indices']]['count']); pr = prs[0]   # largest = skin, rest = helper eyes
V = acc(pr['attributes']['POSITION'], 3).astype(np.float64); T = acc(pr['attributes']['TEXCOORD_0'], 2).astype(np.float64); F = acc(pr['indices'], 1).reshape(-1, 3)
E = np.concatenate([acc(p['attributes']['POSITION'], 3) for p in prs[1:]]) if len(prs) > 1 else None   # helper eyes
# per-texel rest position (same raster as skin_fill.py --mesh)
tid = Image.new('I', (S, S), 0); d_ = ImageDraw.Draw(tid)
for k, f in enumerate(F): d_.polygon([(T[i, 0] * S, T[i, 1] * S) for i in f], fill=k + 1)
tid = np.asarray(tid).astype(np.int64) - 1; ys, xs = np.nonzero(tid >= 0); f = F[tid[ys, xs]]
q = np.stack([(xs + 0.5) / S, (ys + 0.5) / S], 1); A_, B_, C_ = T[f[:, 0]], T[f[:, 1]], T[f[:, 2]]
v0, v1, v2 = B_ - A_, C_ - A_, q - A_; den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; den[np.abs(den) < 1e-12] = 1e-12
l1 = ((v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den).clip(0, 1); l2 = ((v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den).clip(0, 1); l0 = (1 - l1 - l2).clip(0, 1); sw = l0 + l1 + l2; l0, l1, l2 = l0 / sw, l1 / sw, l2 / sw   # edge texels: renormalise (else up to 1.8x positions = specks)
X = l0[:, None] * V[f[:, 0]] + l1[:, None] * V[f[:, 1]] + l2[:, None] * V[f[:, 2]]   # glTF: +Y up, +X left, +Z front
x, y, z = X[:, 0], X[:, 1], X[:, 2]
# tone (sRGB) from the ancestry mix
REF = {'african': (0.36, 0.24, 0.18), 'asian': (0.78, 0.60, 0.47), 'caucasian': (0.86, 0.67, 0.58)}
w = np.array([a.african, a.asian, a.caucasian]); w = w / max(w.sum(), 1e-6)
tone = sum(wi * np.array(REF[k]) for wi, k in zip(w, ('african', 'asian', 'caucasian'))); L = tone.mean()
def blur_noise(n, s):
  g = np.fft.fftfreq(S); k = np.exp(-2 * (np.pi * s) ** 2 * (g[:, None] ** 2 + g[None, :] ** 2))
  r = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((S, S))) * k)); return r / (r.std() + 1e-9)
AG = float(np.clip((a.age - 30) / 45, 0, 1))   # 0 at 30, 1 at 75+
mott = (blur_noise(S, 12)[ys, xs] * 0.03 + blur_noise(S, 3)[ys, xs] * 0.015) * (1 + 1.2 * AG)
col = tone[None] * (1 + mott[:, None])
if AG > 0:   # a little greyer/yellower with age
  col = col * (1 - 0.07 * AG) + col.mean(1, keepdims=True) * 0.07 * AG
HGT = np.zeros(len(ys))   # wrinkle height (negative = groove), filled on the face below
# face landmarks from the helper eyes: eye height, centres, head scale
H = V[:, 1].max() - V[:, 1].min(); top = V[:, 1].max(); rep = {'tone': [round(c, 3) for c in tone]}
if E is not None and len(E):
  ey = float(E[:, 1].mean()); exL = float(E[E[:, 0] > 0][:, 0].mean()); exR = float(E[E[:, 0] < 0][:, 0].mean()); s = (top - ey) / 0.115
  head = y > ey - 0.16 * s; fz = np.where(head, z, -9)
  def front_at(yy, xx, tol=0.004):   # the face surface z near a height/side (most forward point in a thin slab)
    m = head & (np.abs(y - yy) < tol * s) & (np.abs(x - xx) < 0.01 * s); return z[m].max() if m.any() else -9
  zf = front_at(ey - 0.035 * s, 0)
  def mix(m, c, t):
    nonlocal_col = col; nonlocal_col[m] = nonlocal_col[m] * (1 - t[m, None] if np.ndim(t) else 1 - t) + np.asarray(c) * (t[m, None] if np.ndim(t) else t)
  # warm cheeks / nose / ears
  warm = tone * np.array([1.06, 0.9, 0.88])
  ch = head & (np.abs(np.abs(x) - 0.038 * s) < 0.02 * s) & (np.abs(y - (ey - 0.03 * s)) < 0.022 * s) & (z > zf - 0.05 * s)
  tch = np.zeros(len(x)); tch[ch] = 0.35 * np.exp(-((np.abs(x[ch]) - 0.038 * s) ** 2 + (y[ch] - ey + 0.03 * s) ** 2) / (2 * (0.012 * s) ** 2)); mix(ch, warm, tch)
  ns = head & (np.abs(x) < 0.012 * s) & (y < ey - 0.015 * s) & (y > ey - 0.055 * s) & (z > zf - 0.012 * s); mix(ns, warm, 0.25)
  ear = head & (np.abs(x) > 0.062 * s) & (y < ey + 0.01 * s) & (y > ey - 0.06 * s); mix(ear, warm, 0.3)
  # lips: the mouth line ~ 0.073 s below the eyes, on the front of the face
  my = ey - 0.073 * s; zl = front_at(my, 0, 0.006)
  lip_c = tone * (np.array([0.86, 0.64, 0.64]) if L > 0.45 else np.array([0.78, 0.66, 0.68]))
  lp = head & (np.abs(x) < 0.024 * s) & (np.abs(y - my) < 0.011 * s) & (z > zl - 0.012 * s)
  tl = np.zeros(len(x)); tl[lp] = 0.85 * np.clip(1 - (np.abs(x[lp]) / (0.024 * s)) ** 4, 0, 1) * np.clip(1 - (np.abs(y[lp] - my) / (0.011 * s)) ** 4, 0, 1); mix(lp, lip_c, tl)
  # brows: an arch above each eye, sparse strokes in the hair colour
  brow = np.array([float(c) for c in a.brow.split(',')]); hair_n = (blur_noise(S, 0.6)[ys, xs] > 0.2).astype(float)
  BRM = np.zeros(len(x), bool)
  for ex in (exL, exR):
    dx = (x - ex) * np.sign(ex); arch = ey + (0.018 - 0.006 * (dx / (0.024 * s)) ** 2) * s
    br = head & (np.abs(dx) < 0.024 * s) & (np.abs(y - arch) < 0.0045 * s * (1 - 0.4 * np.clip(dx / (0.024 * s), 0, 1))) & (z > zf - 0.03 * s)
    tb = np.zeros(len(x)); tb[br] = (0.55 + 0.4 * hair_n[br]) * np.clip(1 - np.abs(dx[br]) / (0.026 * s), 0, 1) ** 0.5; mix(br, brow, tb); BRM |= tb > 0
  if AG > 0:
    # age spots (solar lentigines): on the face, back of the hands, forearms, shoulders
    sun = (head & (z > zf - 0.05 * s)) | (np.abs(x) > 0.25 * H / 1.7) | ((y > top - 0.25 * H) & (y < top - 0.17 * H))
    nsp = int(150 * AG * (S / 1024) ** 2); idx = rng.choice(np.nonzero(sun)[0], min(nsp, int(sun.sum())), replace=False) if sun.any() else []
    spot = np.zeros((S, S)); spot[ys[idx], xs[idx]] = rng.uniform(0.5, 1.0, len(idx))
    g = np.fft.fftfreq(S); kk = np.exp(-2 * (np.pi * 1.6) ** 2 * (g[:, None] ** 2 + g[None, :] ** 2)); sp = np.real(np.fft.ifft2(np.fft.fft2(spot) * kk))
    sp = np.clip(sp / (sp.max() + 1e-9) * 2.2, 0, 1)[ys, xs]; col *= (1 - 0.14 * sp[:, None] * np.array([0.8, 1.0, 1.15]))
    lipm = np.zeros(len(x)); lipm[lp] = 1; col[lp] = col[lp] * (1 - 0.25 * AG) + col[lp].mean(1, keepdims=True) * 0.25 * AG   # paler lips
    def groove(d, w): return -np.exp(-(d / w) ** 2)
    fr = head & (z > zf - 0.03 * s)
    # forehead: 4-5 wavy horizontal lines between brows and hairline
    fh = fr & (y > ey + 0.03 * s) & (y < ey + 0.075 * s) & (np.abs(x) < 0.045 * s)
    yy_ = (y - ey - 0.03 * s + 0.002 * s * np.sin(x / (0.02 * s) * 3.1)) / (0.009 * s); HGT[fh] += 0.9 * groove(yy_[fh] - np.round(yy_[fh]), 0.12) * np.clip(1 - (np.abs(x[fh]) / (0.045 * s)) ** 2, 0, 1)
    for ex in (exL, exR):   # crow's feet: 4 rays from the outer eye corner
      cx_ = ex + np.sign(ex) * 0.016 * s; dx = (x - cx_) * np.sign(ex); dy = y - ey; r_ = np.hypot(dx, dy); th = np.arctan2(dy, dx)
      cf = fr & (dx > 0.002 * s) & (r_ < 0.022 * s)
      HGT[cf] += 0.8 * groove(np.sin((th[cf] + 0.5) * 6.5), 0.18) * np.clip(1 - r_[cf] / (0.022 * s), 0, 1)
      # nasolabial fold: nose wing -> mouth corner
      p0 = np.array([np.sign(ex) * 0.017 * s, ey - 0.047 * s]); p1 = np.array([np.sign(ex) * 0.03 * s, ey - 0.082 * s]); dv = p1 - p0; L2 = dv @ dv
      t_ = np.clip(((x - p0[0]) * dv[0] + (y - p0[1]) * dv[1]) / L2, 0, 1); dd = np.hypot(x - (p0[0] + t_ * dv[0]), y - (p0[1] + t_ * dv[1]))
      nl = fr & (dd < 0.006 * s); HGT[nl] += 1.4 * groove(dd[nl], 0.0022 * s) * np.sin(np.pi * t_[nl]) ** 0.5
    nk = (y < ey - 0.12 * s) & (y > ey - 0.2 * s) & (z > 0)   # neck rings
    yk = (y - ey) / (0.018 * s); HGT[nk] += 0.6 * groove(yk[nk] - np.round(yk[nk]), 0.1)
    HGT *= AG
    if AG > 0.6:   # grey brows
      col[BRM] = col[BRM] * 0.5 + np.array([0.55, 0.53, 0.5]) * 0.5
  rep.update({'eye_y': round(ey, 3), 'head_scale': round(s, 3), 'lips_px': int(lp.sum()), 'brow_px': int((tb > 0).sum())})
img = np.zeros((S, S, 3)); img[ys, xs] = np.clip(col, 0, 1)
Image.fromarray((img * 255).round().astype(np.uint8)).save(a.out)
if AG > 0:
  hm = np.full((S, S), 0.5); hm[ys, xs] = np.clip(0.5 + 0.5 * HGT, 0, 1)
  Image.fromarray((hm * 255).round().astype(np.uint8)).save(a.out.replace('.png', '_height.png')); rep['age_f'] = round(AG, 2)
print('B_ALBEDO', a.out, json.dumps(rep))
