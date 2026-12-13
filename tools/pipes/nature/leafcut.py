# Shared cut-out + atlas packing for leafgen.py (GPU) and re-cutting old candidates on CPU:
#   python3 leafcut.py SPECIES.json ID CANDS_DIR "k1,k2,k3,k4" OUT_DIR    (cands/<k>.png from a pod's leafgen run)
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter
def cutout(png):
  a = np.asarray(Image.open(png).convert('RGB')).astype(np.float32) / 255
  paper = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)]), 0)
  sat = a.max(2) - a.min(2); lum = a.mean(2); pl = float(paper.mean())
  # 13 Dec (p62 crops): a cast shadow is the paper's own colour, darker (same chroma); the old key used plain distance
  # from paper, so every grey drop shadow became leaf (dark halos, wheat stand rendered at luma 0.09 vs real 0.22).
  # Key on chroma difference instead, plus anything far darker than a shadow on paper can be (dark bolls, seeds).
  chroma = a / np.maximum(lum[..., None], 1e-3) - paper / max(pl, 1e-3); cd = np.linalg.norm(chroma, axis=2) * np.clip(lum / 0.3, 0, 1)
  dark = np.clip((0.42 * pl - lum) / (0.12 * pl), 0, 1)
  al = np.maximum(np.clip((np.maximum(0.9 * cd, 1.6 * sat) - 0.06) / 0.12, 0, 1), dark)
  m = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
  al = np.asarray(m).astype(np.float32) / 255
  # decontaminate the edge: undo the white fringe (straight alpha, colour divided out of the paper mix)
  rgb = np.clip((a - (1 - al[..., None]) * paper) / np.maximum(al[..., None], 0.15), 0, 1)
  return rgb, al
def stem_down(im):
  """Rotate so the stem end is at the bottom. A stem end is one thin line; the other end (ear + awns, flower head,
  leaf tip cluster) is wider. Width of the last 4% at each end decides; leaf mass only breaks a near-tie
  (13 Dec: a wheat ear with two long leaves near its base was hung upside down by the mass rule)."""
  w, h = im.size
  if w > h: im = im.rotate(90, expand=True); w, h = h, w
  A = np.asarray(im)[..., 3] > 128; b = max(2, h // 25)
  def wid(rows):
    c = np.where(rows.any(0))[0]; return (c.max() - c.min() + 1) if len(c) else 0
  wt, wb = wid(A[:b]), wid(A[-b:])
  if max(wt, wb) > 1.3 * max(1, min(wt, wb)): flip = wt < wb
  else: flip = A[: h // 5].sum() < A[-h // 5:].sum()
  return im.rotate(180) if flip else im
def build_atlas(best, OUT, ID, kind=None):
  cells = []
  # colour: real broadleaf foliage in daylight sits around sRGB luma 0.25-0.40, saturation 0.25-0.45 (leaf albedo
  # 0.05-0.12 linear); generated leaves tend to be lusher. Grade toward the band without changing hue.
  for p in best:
    al = p['al']; rgb = p['rgb']; m = al > 0.5
    lum = (rgb[m] @ np.array([0.2126, 0.7152, 0.0722])).mean(); s = (rgb[m].max(1) - rgb[m].min(1)).mean()
    if kind == 'crop':   # ripe grain / flowering crop fields photograph brighter and more golden than foliage (13 Dec CPU pre-check: emmer luma z -1, colourfulness z -1.7)
      g = np.clip(0.44 / max(lum, 1e-3), 0.9, 1.35); ks = np.clip(0.42 / max(s, 1e-3), 1.0, 1.35)
    else: g = np.clip(0.32 / max(lum, 1e-3), 0.75, 1.15); ks = np.clip(0.38 / max(s, 1e-3), 0.7, 1.0)
    mean = rgb[m].mean(0); rgb = np.clip(((rgb - rgb.mean(2, keepdims=True)) * ks + rgb.mean(2, keepdims=True)) * g, 0, 1)
    ys, xs = np.where(m); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    im = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), 'RGBA').crop((x0, y0, x1 + 1, y1 + 1))
    im = stem_down(im); w, h = im.size
    sc_ = 1000 / max(w, h); im = im.resize((max(1, int(w * sc_)), max(1, int(h * sc_))), Image.LANCZOS)
    cell = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); cell.paste(im, ((1024 - im.size[0]) // 2, 1024 - im.size[1] - 8)); cells.append(cell)
  atlas = Image.new('RGBA', (2048, 2048), (0, 0, 0, 0))
  for i, c in enumerate(cells): atlas.paste(c, ((i % 2) * 1024, (1 - i // 2) * 1024))   # glTF v is flipped: cell 0 = bottom-left in UV
  # bleed colour into transparent texels (mip-mapped cut-outs otherwise grow dark/white halos)
  A = np.asarray(atlas).astype(np.float32); al = A[..., 3:] / 255; rgb = A[..., :3]
  blur = np.asarray(Image.fromarray(rgb.astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)
  wb = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)[..., None] / 255
  fill = blur / np.maximum(wb, 1e-3); rgb = np.where(al > 0.02, rgb, np.clip(fill, 0, 255))
  Image.fromarray(np.dstack([rgb, A[..., 3]]).astype(np.uint8), 'RGBA').save('%s/%s_atlas.png' % (OUT, ID))

  return cells
if __name__ == '__main__':
  SPEC, ID, CD, KS, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True); KIND = next(p for p in json.load(open(SPEC))['plants'] if p['id'] == ID).get('kind')
  best = []
  for k in KS.split(','):
    rgb, al = cutout(os.path.join(CD, k + '.png')); best.append({'k': int(k), 'rgb': rgb, 'al': al})
  build_atlas(best, OUT, ID, KIND); print('LEAFCUT', ID, KS, '->', OUT)
