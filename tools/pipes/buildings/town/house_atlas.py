#!/usr/bin/env python3
"""Town HOUSE atlas (Deadstill town round, 22 Dec night): every surface of the six town houses (town_house_a..f) in ONE
texture set (base colour, OpenGL normal, glTF metal-roughness), shared by all of them and by their far (LOD1) versions,
so a street of houses is one material. Written at 2048 (LOD0, as the clock tower) and 1024 (LOD1 / the phone tier):
same layout, so either can be bound to any house.

Colour variety comes from COLOR_0 (linear multiplier <= 1: glTF stores it normalised, so the tintable cells are LIGHT and tints darken them): the render, paint, curtain and canvas cells are
near-neutral light scans, tinted per house and per part (muted ochre, grey-green, pink-buff render; white, green, oxblood
paint). Same cell kinds as town/atlas.py (tile = tileable scan cut on its world grid; crop = one dressed stone; gen = drawn).

Sources (Poly Haven CC0): rustic_stone_wall, medieval_red_brick, plaster_grey_04, roof_slates_03, clay_roof_tiles_02,
medieval_blocks_03, weathered_planks, painted_plaster_wall, rusty_metal_02.
  python3 house_atlas.py OUT [--src DIR]
"""
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from atlas import fetch, lin, srgb, wrap_pad, edge_pad, noise2, resize

A = 2048
# name: (kind, asset, x, y, w, h, pad, size_m (tile) / crop box (crop), rough range)
CELLS = {
  'rubble':  ('tile', 'stone_wall',          0,    0, 512, 512, 12, 2.0, None),    # random rubble, pale (town_house_a)
  'rubble2': ('tile', 'old_stone_wall',      0, 1536, 512, 512, 12, 2.0, None),    # darker random rubble in lime (town_house_f)
  'brick':   ('tile', 'medieval_red_brick',  512,  0, 512, 512, 12, 2.0, None),
  'render':  ('tile', 'plaster_grey_04',     1024, 0, 512, 512, 12, 1.5, (0.78, 0.95)),
  'slate':   ('tile', 'roof_slates_03',      1536, 0, 512, 512, 12, (3.0, 2.486), (0.6, 0.82)),
  'tiles':   ('tile', 'clay_roof_tiles_02',  0,  512, 512, 512, 12, 2.5, (0.62, 0.9)),
  'ashlar':  ('tile', 'medieval_blocks_03',  512, 512, 512, 512, 12, 2.0, None),
  'oak':     ('tile', 'weathered_planks',    1024, 512, 512, 512, 12, 2.0, None),
  'paint':   ('tile', 'painted_plaster_wall', 1536, 512, 512, 512, 12, 1.0, (0.5, 0.68)),
  'dressed0': ('crop', 'medieval_blocks_03', 0, 1024, 512, 256, 8, (300, 24, 948, 388), None),
  'dressed1': ('crop', 'medieval_blocks_03', 0, 1280, 512, 256, 8, (600, 436, 1332, 800), None),
  'dressed2': ('crop', 'medieval_blocks_03', 512, 1024, 512, 256, 8, (1200, 850, 2010, 1224), None),
  'dressed3': ('crop', 'medieval_blocks_03', 512, 1280, 512, 256, 8, (664, 1274, 1516, 1640), None),
  'room':    ('gen', 'painted_plaster_wall', 1024, 1024, 512, 512, 12, 2.0, None),
  'curtain': ('gen', None,                   1536, 1024, 256, 256, 8, 1.0, None),
  'iron':    ('gen', 'rusty_metal_02',       1792, 1024, 256, 256, 8, 1.0, None),
  'lead':    ('gen', 'rusty_metal_02',       1536, 1280, 256, 256, 8, 1.0, None),
  'pot':     ('gen', 'rusty_metal_02',       1792, 1280, 256, 256, 8, 1.0, None),
  'canvas':  ('gen', None,                   512, 1536, 512, 512, 12, 1.0, None),
  'winfar':  ('gen', None,                   1024, 1536, 256, 512, 8, None, None),
  'doorfar': ('gen', None,                   1280, 1536, 256, 512, 8, None, None),
  'soot':    ('gen', 'medieval_blocks_03',   1536, 1536, 256, 256, 8, 2.0, None),
  'shopfar': ('gen', None,                   1536, 1792, 512, 256, 8, None, None),
  'floor':   ('tile', 'weathered_planks',    1792, 1536, 256, 256, 8, 2.0, None),
}
SRC_BOX = {'slate': (0, 200, 2048, 1897)}
CROP_M = {'dressed0': (0.648, 0.364), 'dressed1': (0.732, 0.364), 'dressed2': (0.81, 0.374), 'dressed3': (0.852, 0.366)}

def grey(L_, k):
  Y = (L_ * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True); return L_ * (1 - k) + Y * k

def draw_window(w, h):
  """far sash window (LOD1): frame white-ish (tinted by COLOR_0), two sashes 2-over-2, dark glass with a sky sheen"""
  S = 4; W_, H_ = w * S, h * S; im = Image.new('RGB', (W_, H_), (190, 186, 176)); d = ImageDraw.Draw(im)
  f = int(W_ * 0.09); m = int(H_ * 0.5)
  for (y0, y1) in ((f, m - f // 3), (m + f // 3, H_ - f)):
    for (x0, x1) in ((f, W_ // 2 - f // 4), (W_ // 2 + f // 4, W_ - f)):
      for yy in range(y0, y1):
        t = (yy - y0) / max(1, y1 - y0); c = (int(62 + 38 * (1 - t)), int(68 + 40 * (1 - t)), int(76 + 42 * (1 - t)))   # the LOD0 glass + room average: sky sheen over a lit room, not black
        d.line([(x0, yy), (x1, yy)], fill=c)
    cw = int((W_ // 2 - f) * 0.28)   # drawn curtains at the outer edges of each pane pair
    d.rectangle([f, f, f + cw, H_ - f], fill=(112, 96, 78)); d.rectangle([W_ - f - cw, f, W_ - f, H_ - f], fill=(112, 96, 78))
  d.rectangle([0, 0, W_ - 1, f // 2], fill=(150, 146, 138)); d.rectangle([0, H_ - f // 2, W_ - 1, H_ - 1], fill=(120, 116, 108))
  a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
  return a

def draw_door(w, h):
  """far panelled door with a fanlight (LOD1): four panels; light paint base tinted by COLOR_0"""
  S = 4; W_, H_ = w * S, h * S; im = Image.new('RGB', (W_, H_), (150, 146, 140)); d = ImageDraw.Draw(im)
  fan = int(H_ * 0.18); d.rectangle([0, 0, W_, fan], fill=(70, 78, 86)); d.rectangle([0, fan - 6, W_, fan + 6], fill=(170, 166, 158))   # fanlight reads as glass at range
  for i in range(1, 6): d.line([(W_ // 2, fan), (int(W_ * i / 6), 0)], fill=(150, 146, 138), width=5)
  bw = int(W_ * 0.12)
  for (y0, y1) in ((fan + bw, fan + (H_ - fan) * 0.45), (fan + (H_ - fan) * 0.45 + bw, H_ - bw)):
    for (x0, x1) in ((bw, W_ // 2 - bw // 2), (W_ // 2 + bw // 2, W_ - bw)):
      d.rectangle([x0, y0, x1, y1], fill=(118, 114, 108)); d.rectangle([x0 + 8, y0 + 8, x1 - 8, y1 - 8], fill=(140, 136, 130))
  d.ellipse([int(W_ * 0.78), int(H_ * 0.58), int(W_ * 0.86), int(H_ * 0.62)], fill=(60, 50, 30))
  return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0

def draw_shop(w, h):
  """far shop front (LOD1): blank fascia, pilasters, a big display window over a stall riser, a recessed door"""
  S = 4; W_, H_ = w * S, h * S; im = Image.new('RGB', (W_, H_), (120, 112, 100)); d = ImageDraw.Draw(im)
  fas = int(H_ * 0.18); d.rectangle([0, 0, W_, fas], fill=(70, 66, 60)); d.rectangle([0, fas, W_, fas + 10], fill=(150, 144, 132))
  pil = int(W_ * 0.05); riser = int(H_ * 0.8)
  d.rectangle([pil, fas + 10, int(W_ * 0.68), riser], fill=(24, 26, 28))
  for yy in range(fas + 10, riser):
    t = (yy - fas) / (riser - fas); d.line([(pil + 4, yy), (int(W_ * 0.68) - 4, yy)], fill=(int(20 + 40 * (1 - t)), int(24 + 42 * (1 - t)), int(28 + 44 * (1 - t))))
  for k in range(1, 4): x = pil + (int(W_ * 0.68) - pil) * k // 4; d.rectangle([x - 4, fas + 10, x + 4, riser], fill=(110, 104, 94))
  d.rectangle([pil, riser, int(W_ * 0.68), H_ - 8], fill=(96, 90, 80))
  d.rectangle([int(W_ * 0.74), fas + 30, W_ - pil, H_], fill=(30, 28, 26)); d.rectangle([int(W_ * 0.76), fas + 50, W_ - pil - 20, int(H_ * 0.45)], fill=(34, 40, 44))
  return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0

def build(out, src):
  os.makedirs(out, exist_ok=True); os.makedirs(src, exist_ok=True)
  D = np.zeros((A, A, 3), np.float32) + 0.3; N = np.zeros((A, A, 3), np.float32); N[...] = (0.5, 0.5, 1.0)
  MR = np.zeros((A, A, 3), np.float32); MR[..., 0] = 1.0; MR[..., 1] = 0.85
  meta = {}
  for name, (kind, asset, x, y, w, h, pad, size, rr) in CELLS.items():
    iw, ih = w - 2 * pad, h - 2 * pad; metal = 0.0
    if kind == 'tile':
      s = fetch(src, asset); bx = SRC_BOX.get(name, (0, 0, 2048, 2048))
      d, n, r = (resize(s[k][bx[1]:bx[3], bx[0]:bx[2]], iw, ih) for k in ('d', 'n', 'r'))
      if rr: r = rr[0] + (rr[1] - rr[0]) * (r - r.min()) / max(1e-6, r.max() - r.min())
      L_ = lin(d)
      if name == 'rubble': L_ = grey(L_, 0.35) * 0.92
      if name == 'rubble2': L_ = grey(L_, 0.25) * np.array([0.8, 0.8, 0.82])
      if name == 'ashlar': L_ = grey(L_, 0.15)
      if name == 'brick': L_ = grey(L_, 0.12) * np.array([0.95, 0.92, 0.9])            # soft, sooty old red brick
      if name == 'render':   # lime render: neutral pale base (tinted by COLOR_0), the scan's patches kept as soft mottle
        Y = (L_ * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True); L_ = np.repeat(0.62 + (Y - Y.mean()) * 1.2, 3, 2)
        n = 0.5 + (n - 0.5) * 0.7
      if name == 'slate': L_ = L_ * np.array([0.78, 0.84, 0.92])
      if name == 'tiles': L_ = grey(L_, 0.55) * np.array([0.8, 0.8, 0.82])   # weathered plain tiles (the game grade warms them again), not new orange             # weathered plain tiles, not new orange
      if name == 'oak': L_ = L_ * np.array([0.95, 0.82, 0.7]) * 1.05
      if name == 'floor': L_ = L_ * np.array([0.62, 0.5, 0.4])                          # waxed indoor boards
      if name == 'paint':    # painted joinery: smooth light paint (tinted by COLOR_0), faint brush mottle, no pattern
        Y = (L_ * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True); L_ = np.repeat(0.70 + (Y - Y.mean()) * 0.3, 3, 2)
        n = 0.5 + (n - 0.5) * 0.25; n[..., 2] = np.maximum(n[..., 2], 0.8)
      d = srgb(L_); P = wrap_pad
    elif kind == 'crop':
      s = fetch(src, asset); x0, y0, x1, y1 = size
      d, n, r = (resize(s[k][y0:y1, x0:x1], iw, ih) for k in ('d', 'n', 'r')); P = edge_pad
      L_ = grey(lin(d), 0.15)
      bl = lin(np.asarray(Image.fromarray((srgb(L_) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255.0)
      d = srgb((L_ * 0.8 + bl * 0.2) * 0.85); n = 0.5 + (n - 0.5) * 0.7   # crisp tooling, not a soft (melted) blur; n[..., 2] = np.maximum(n[..., 2], 0.5)
    else:
      P = edge_pad; n = np.zeros((ih, iw, 3), np.float32) + (0.5, 0.5, 1.0); r = np.full((ih, iw), 0.8, np.float32)
      if name == 'room':     # inside walls: faded wallpaper, a faint stripe, darker toward the floor (tinted by COLOR_0)
        s = fetch(src, asset); d0 = resize(s['d'], iw, ih); Y = lin(d0).mean(2)
        xx = np.arange(iw)[None, :] / iw; stripe = 0.5 + 0.5 * np.cos(xx * 2 * math.pi * 10)
        v = 0.2 + 0.04 * stripe + (Y - Y.mean()) * 0.1; d = srgb(np.repeat(v[..., None], 3, 2) * np.array([1.0, 0.92, 0.8])); r[:] = 0.85
      elif name == 'curtain':   # heavy cloth in vertical folds (light base, tinted)
        xx = np.arange(iw)[None, :] / iw; g = noise2(ih, iw, 30, 41)
        fold = 0.55 + 0.45 * np.sin(xx * 2 * math.pi * 3.5 + 0.8 * np.sin(xx * 9)) ** 2
        v = 0.36 * fold * (0.92 + 0.12 * g); d = srgb(np.repeat(np.broadcast_to(v, (ih, iw))[..., None], 3, 2))
        nx = np.cos(xx * 2 * math.pi * 3.5) * 0.25; n = np.zeros((ih, iw, 3), np.float32); n[..., 0] = 0.5 + np.broadcast_to(nx, (ih, iw)) * 0.5; n[..., 1] = 0.5; n[..., 2] = 0.95; r[:] = 0.92
      elif name in ('iron', 'lead', 'pot'):
        s = fetch(src, asset); d0, n, r0 = (resize(s[k], iw, ih) for k in ('d', 'n', 'r')); L = lin(d0)
        rust = np.clip(((L[..., 0] - L[..., 2]) * 3.0 - 0.55) * 2.2, 0, 1) * np.clip((noise2(ih, iw, 7, 21) - 0.62) * 3.5, 0, 1)
        if name == 'iron':     # black painted cast iron (gutters, downpipes, scraper, railings)
          base = np.array([0.034, 0.033, 0.032]) * (0.85 + 0.3 * noise2(ih, iw, 24, 11)[..., None])
          d = srgb(base * (1 - rust[..., None]) + np.array([0.13, 0.055, 0.025]) * rust[..., None]); r = 0.62 + 0.2 * rust
          n = 0.5 + (n - 0.5) * 0.5; n[..., 2] = 1.0
        elif name == 'lead':   # flashing, bay roofs
          g = noise2(ih, iw, 20, 15); d = srgb(np.array([0.105, 0.11, 0.115]) * (0.85 + 0.3 * g[..., None]) + 0.05 * np.clip(L.mean(2) - 0.35, 0, 1)[..., None])
          r = np.full((ih, iw), 0.72, np.float32); n = 0.5 + (n - 0.5) * 0.4; n[..., 2] = 1.0
        else:                  # terracotta chimney pots, sooty at the top of the cell (v up = the rim)
          g = noise2(ih, iw, 14, 17); yy = np.linspace(1, 0, ih)[:, None]
          base = np.array([0.30, 0.165, 0.11]) * (0.8 + 0.35 * g[..., None])   # weathered terracotta, ~15 % less saturated than new
          soot = np.clip((0.6 - yy) * 2.0, 0, 1)[..., None] * 0.0 + np.clip((yy - 0.55) * 2.2, 0, 1)[..., None] * 0.0
          top = np.clip((np.linspace(0, 1, ih)[:, None] - 0.0), 0, 1)
          sootT = np.clip(1.0 - np.linspace(0, 1, ih)[:, None] * 2.0, 0, 1)[..., None] ** 0.7 * 0.9 * (0.8 + 0.3 * g[..., None])   # image top rows = cell v 1 = rim: soot runs half way down
          d = srgb(base * (1 - sootT) + np.array([0.03, 0.028, 0.026]) * sootT); r = np.full((ih, iw), 0.88, np.float32)
          n = 0.5 + (n - 0.5) * 0.35; n[..., 2] = 1.0
      elif name == 'canvas':   # shop awning: faded broad stripes, cream and a dye (darker stripe tinted with the cream by COLOR_0)
        xx = np.arange(iw)[None, :] / iw; g = noise2(ih, iw, 20, 51); g2 = noise2(ih, iw, 90, 52)
        st = (np.floor(xx * 8) % 2 == 0).astype(np.float32); st = np.broadcast_to(st, (ih, iw))
        base = np.where(st[..., None] > 0.5, np.array([0.5, 0.47, 0.4]), np.array([0.14, 0.2, 0.17]))
        d = srgb(base * (0.88 + 0.14 * g[..., None]) * (0.95 + 0.08 * g2[..., None])); r[:] = 0.9
        n[..., 0] = 0.5 + (g2 - 0.5) * 0.08
      elif name == 'winfar': d = draw_window(iw, ih); r[:] = 0.4
      elif name == 'doorfar': d = draw_door(iw, ih); r[:] = 0.6
      elif name == 'shopfar': d = draw_shop(iw, ih); r[:] = 0.5
      elif name == 'soot':     # room boxes behind upper glass: the ashlar scan, very dark
        s = fetch(src, asset); d = srgb(lin(resize(s['d'], iw, ih)) * 0.18); r[:] = 0.9
      elif name == 'moss':     # moss/algae patch (not used as a surface yet; the base colour of the tower recipe's tufts)
        s = fetch(src, asset); L = lin(resize(s['d'], iw, ih)); g = noise2(ih, iw, 12, 61)
        d = srgb(np.array([0.05, 0.07, 0.03]) * (0.6 + 0.8 * g[..., None]) * (0.6 + L.mean(2, keepdims=True))); r[:] = 0.95
    if d.ndim == 2: d = np.repeat(d[..., None], 3, 2)
    D[y:y + h, x:x + w] = P(d, pad); N[y:y + h, x:x + w] = P(n, pad)
    MR[y:y + h, x:x + w, 1] = P(np.clip(r, 0.45 if name not in ('iron', 'lead', 'winfar') else 0.3, 1.0), pad)
    MR[y:y + h, x:x + w, 2] = metal
    meta[name] = {'kind': kind, 'asset': asset, 'uv': [(x + pad) / A, (y + pad) / A, (x + w - pad) / A, (y + h - pad) / A],
                  'size_m': size if kind == 'tile' else None, 'px': [x, y, w, h], 'pad': pad}
  for S in (2048, 1024):
    for k, a in (('d', D), ('n', N), ('mr', MR)):
      im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
      if S != A: im = im.resize((S, S), Image.LANCZOS)
      im.save(os.path.join(out, 'house_atlas_%d_%s.png' % (S, k)))
  json.dump({'size': A, 'cells': meta, 'crop_m': CROP_M, 'source': 'Poly Haven CC0 scans + generated (town/house_atlas.py)'}, open(os.path.join(out, 'cells.json'), 'w'), indent=1)
  print('HOUSE_ATLAS_DONE', out, len(meta), 'cells')

if __name__ == '__main__':
  a = sys.argv[1:]; src = a[a.index('--src') + 1] if '--src' in a else os.path.join(a[0], 'src')
  build(a[0], src)
