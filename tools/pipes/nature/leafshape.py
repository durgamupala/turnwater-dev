# Photo-textured sprays with a species' TRUE leaf outline, written as white-background "candidates" that
# broadleaf_photoatlas.py composes like the GPU ones. Why: all 16 plants20 GPU candidates for common alder came out
# lobed (currant / maple-like); a real Alnus glutinosa leaf is rounded-obovate, widest above the middle, wedge base,
# flat or notched tip, doubly toothed margin, dark glossy green, 4-9 cm. Masking the photo leaves in place failed
# (touching leaves merge into one blob, and the lobes are deep). Instead: take the terminal leaf of each photo
# (midrib vertical, base at the bottom: the real vein pattern and colour), fill its sinuses with its own colour bled in,
# and map it onto drawn obovate outlines along a drawn twig (alternate leaves, short petioles, a bit of fold shade).
#   python3 leafshape.py CANDS_DIR k1,k2,... OUT_DIR N [seed]   -> OUT_DIR/0.png .. N-1.png (1024, white paper)
import math, sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leafcut import cutout

def outline(rng, n=180):
  """alder: (s, w, notch) s 0 petiole .. 1 tip, w half width in blade lengths; rounded obovate, double teeth"""
  s = np.linspace(0, 1, n); u = s ** 1.4; w = 0.43 * np.sin(np.pi * np.clip(u * 0.9, 0, 1)) ** 0.6 * rng.uniform(0.9, 1.05)
  n1 = rng.uniform(11, 15); t1 = (1 - np.mod(s * n1, 1)) ** 1.6 * 0.024; t2 = (1 - np.mod(s * n1 * 3, 1)) ** 1.6 * 0.008
  return s, w + (t1 + t2) * (s > 0.15) * (s < 0.97), rng.uniform(0.03, 0.08)

def terminal_leaf(path):
  """crop of the photo's top (terminal) leaf, midrib vertical, base at the bottom, sinuses filled with bled colour"""
  rgb, al = cutout(path); m = al > 0.5; H, W = al.shape
  lab, n = ndi.label(m); m = lab == (1 + int(np.argmax(ndi.sum(m, lab, range(1, n + 1)))))   # the spray, not paper specks
  ys, xs = np.nonzero(m); y1 = ys.max(); cx = int(np.median(xs[ys > y1 - 30]))   # stem foot
  col = m[:, max(0, cx - 25):cx + 25].any(1); ytop = int(np.argmax(col)); span = y1 - ytop
  Lh = int(0.30 * span); x0, x1 = cx - int(0.5 * Lh), cx + int(0.5 * Lh)
  box = (max(0, x0), ytop, min(W, x1), ytop + Lh)
  r = rgb[box[1]:box[3], box[0]:box[2]]; a = (al[box[1]:box[3], box[0]:box[2]] > 0.6).astype(np.float32)
  a = ndi.binary_erosion(a > 0, iterations=3).astype(np.float32)   # drop the pale cut edge
  out = r.copy(); have = a.copy()
  for sig in (3, 6, 12, 24, 48):   # bleed inward at growing radii; keep grain where the photo leaf is
    wsum = ndi.gaussian_filter(have, sig)
    for ch in range(3):
      f = ndi.gaussian_filter(out[..., ch] * have, sig) / np.maximum(wsum, 1e-4); out[..., ch] = np.where(have > 0.5, out[..., ch], f)
    have = np.maximum(have, (wsum > 0.05).astype(np.float32))
  # grain for the filled parts: a high-pass of the real blade, tiled
  hp = r - np.stack([ndi.gaussian_filter(r[..., c], 4) for c in range(3)], -1); hp *= a[..., None]
  out = np.where(a[..., None] > 0.5, out, out + np.roll(hp, (Lh // 3, Lh // 4), (0, 1)) * 0.8)
  return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)), r[a > 0.5].mean(0)

def leaf(canvas, tex, base, ang, length, rng, shade=1.0):
  """paste tex (base at bottom centre, tip at top) onto canvas through an obovate mask; ang 0 = pointing up"""
  s, w, notch = outline(rng); ca, sa = math.cos(ang), math.sin(ang)
  ux, uy = sa, -ca; vx, vy = ca, sa   # blade axis (canvas), across axis
  def P(a, b): return (base[0] + (ux * a + vx * b) * length, base[1] + (uy * a + vy * b) * length)
  poly = [P(a, b) for a, b in zip(s, w)] + [P(1 - notch, 0)] + [P(a, -b) for a, b in zip(s[::-1], w[::-1])]
  SS = 2; Wc, Hc = canvas.size
  mk = Image.new('L', (Wc * SS, Hc * SS), 0); ImageDraw.Draw(mk).polygon([(x * SS, y * SS) for x, y in poly], fill=255); mk = mk.resize((Wc, Hc), Image.LANCZOS)
  half = Image.new('L', (Wc * SS, Hc * SS), 0); ImageDraw.Draw(half).polygon([(x * SS, y * SS) for x, y in [P(a, b) for a, b in zip(s, w)] + [P(a, 0) for a in s[::-1]]], fill=255); half = half.resize((Wc, Hc), Image.LANCZOS)
  tw, th = tex.size   # output pixel -> leaf coords (a along, b across, in blade lengths) -> texture pixel
  k = 1.0 / length; sx = tw / 1.0; sy = th / 1.0
  # tex x = tw/2 + b*tw*1.0 ; tex y = th - a*th ; a = ((x-bx)*ux + (y-by)*uy)/L ; b = ((x-bx)*vx + (y-by)*vy)/L
  bx, by = base
  A = (vx * k * sx, vy * k * sx, tw / 2 - (bx * vx + by * vy) * k * sx)
  B = (-ux * k * sy, -uy * k * sy, th + (bx * ux + by * uy) * k * sy)
  lay = tex.transform(canvas.size, Image.AFFINE, A + B, resample=Image.BICUBIC, fillcolor=tuple(int(c) for c in np.asarray(tex)[th // 2, tw // 2]))
  la = np.asarray(lay).astype(np.float32) * shade * float(rng.normal(1, 0.06))
  la *= (1 - 0.12 * np.asarray(half).astype(np.float32) / 255)[..., None]   # leaf folded a little on the midrib
  m = np.asarray(mk).astype(np.float32)[..., None] / 255; cv = np.asarray(canvas).astype(np.float32)
  canvas.paste(Image.fromarray(np.clip(cv * (1 - m) + la * m, 0, 255).astype(np.uint8)))

def spray(texs, rng, twig=(92, 76, 66), pet=(120, 128, 80)):
  W = 1024; im = Image.new('RGB', (W, W), (246, 247, 249)); dr = ImageDraw.Draw(im)
  # main shoot up from the bottom centre, gentle curve; alternate leaves on short petioles, upper ones larger-ish,
  # tip ends in a leaf; leaf length ~0.26 of the spray (photo sprays are ~0.28 m long -> 6-9 cm leaves)
  n = int(rng.integers(7, 10)); L = W * 0.62; pts = [(W / 2, W - 20)]; a = rng.normal(0, 0.05)
  for i in range(24): a += rng.normal(0, 0.03); pts.append((pts[-1][0] + math.sin(a) * L / 24, pts[-1][1] - math.cos(a) * L / 24))
  items = []
  for j in range(n):
    t = 0.22 + 0.66 * j / max(1, n - 1); i = int(t * 24); p = pts[i]; sg = 1 if j % 2 else -1
    la = a + sg * rng.uniform(0.55, 1.05); pl = W * rng.uniform(0.02, 0.035); q = (p[0] + math.sin(la) * pl, p[1] - math.cos(la) * pl)
    ln = W * rng.uniform(0.2, 0.27) * (0.8 + 0.25 * t); items.append((p, q, la, ln))
  tip = pts[-1]; items.append((pts[-3], tip, a + rng.normal(0, 0.1), W * rng.uniform(0.2, 0.26)))
  dr.line(pts, fill=twig, width=7)
  for p, q, la, ln in items: dr.line([p, q], fill=pet, width=4)
  rng.shuffle(items)
  for p, q, la, ln in items: leaf(im, texs[int(rng.integers(len(texs)))], q, la + rng.normal(0, 0.12), ln, rng, float(rng.uniform(0.85, 1.05)))
  return im

if __name__ == '__main__':
  CD, KS, OD, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); seed = int(sys.argv[5]) if len(sys.argv) > 5 else 3
  os.makedirs(OD, exist_ok=True); rng = np.random.default_rng(seed)
  texs = [terminal_leaf(os.path.join(CD, '%s.png' % k))[0] for k in KS.split(',')]
  for k, t in enumerate(texs): t.save(os.path.join(OD, 'tex%d.png' % k))
  for i in range(N): spray(texs, rng).save(os.path.join(OD, '%d.png' % i))
  print('LEAFSHAPE', len(texs), 'textures', N, 'sprays ->', OD)
