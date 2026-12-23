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
  'curtain': ('gen', None,                   1536, 1024, 256, 192, 8, 1.0, None),
  'brass':   ('gen', None,                   1536, 1216, 256, 64, 8, 1.0, None),   # polished-and-tarnished brass, metallic (round 6)
  'iron':    ('gen', 'rusty_metal_02',       1792, 1024, 256, 256, 8, 1.0, None),
  'lead':    ('gen', 'rusty_metal_02',       1536, 1280, 256, 256, 8, 1.0, None),
  'pot':     ('gen', 'rusty_metal_02',       1792, 1280, 256, 256, 8, 1.0, None),
  'canvas':  ('gen', None,                   512, 1536, 512, 256, 12, 1.0, None),
  'paintworn': ('gen', 'painted_plaster_wall', 512, 1792, 512, 256, 12, 0.6, None),   # door paint: chips to the wood, grime (round 7)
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

# LOD1 facade cards, drawn from the LOD0 joinery (round 5: the LOD1 must not change the facade at the switch).
# winfar: four window columns (lu 0-.25 6/6 sash, .25-.5 2/2, .5-.75 1/1, .75-1 casement) over lv 0-.84, and two
# overlights over lv .86-1 (lu 0-.5 rectangular 3-light transom, .5-1 radial fanlight). Frames are near-white paint
# (tinted per house by COLOR_0 to its sash colour); the glass shows the LOD0 look: a dim warm room in the top sash, the
# net / curtain in the lower one, never a blue sky mirror.
WIN_COL = {'6/6': 0, '2/2': 1, '1/1': 2, 'casement': 3}
WIN_V = 0.84; FAN_V = 0.86
FR = (236, 233, 226); ROOM = ((34, 30, 27), (58, 51, 44)); NET = (112, 110, 104)   # round 6: LOD0 reflectance (the glass darkens the room and nets)
def _sash(d, x0, y0, x1, y1, nx, ny, fr, net):
  """one sash: glass + glazing bars, frame drawn by the caller"""
  for yy in range(y0, y1):
    t = (yy - y0) / max(1, y1 - y0)
    c = NET if net else tuple(int(ROOM[0][k] + (ROOM[1][k] - ROOM[0][k]) * t) for k in range(3))
    d.line([(x0, yy), (x1, yy)], fill=c)
  if net:   # net folds
    for k in range(1, 12): x = x0 + (x1 - x0) * k / 12; d.line([(x, y0), (x, y1)], fill=(96, 94, 89), width=2)
  for k in range(1, nx): x = x0 + (x1 - x0) * k / nx; d.rectangle([x - fr // 2, y0, x + fr // 2, y1], fill=FR)
  for k in range(1, ny): y = y0 + (y1 - y0) * k / ny; d.rectangle([x0, y - fr // 2, x1, y + fr // 2], fill=FR)

def draw_window(w, h):
  S = 4; W_, H_ = w * S, h * S; im = Image.new('RGB', (W_, H_), FR); d = ImageDraw.Draw(im)
  wy0 = int(H_ * (1 - WIN_V)); cw = W_ / 4
  for kind, ci in WIN_COL.items():
    x0 = int(ci * cw); x1 = int((ci + 1) * cw); ww = x1 - x0; f = int(ww * 0.08); bar = max(3, int(ww * 0.025))
    X0, X1, Y0, Y1 = x0 + f, x1 - f, wy0 + f, H_ - f; ym = (Y0 + Y1) // 2
    if kind == 'casement':   # two side-hung leaves under a fixed top light
      yt = Y0 + int((Y1 - Y0) * 0.26); xm = (X0 + X1) // 2
      _sash(d, X0, Y0, X1, yt - f // 2, 1, 1, bar, False)
      _sash(d, X0, yt + f // 2, xm - f // 3, Y1, 1, 1, bar, True); _sash(d, xm + f // 3, yt + f // 2, X1, Y1, 1, 1, bar, True)
    else:
      nx, ny = {'6/6': (3, 2), '2/2': (2, 1), '1/1': (1, 1)}[kind]
      _sash(d, X0, Y0, X1, ym - f // 3, nx, ny, bar, False); _sash(d, X0, ym + f // 3, X1, Y1, nx, ny, bar, True)
      d.rectangle([X0, ym - f // 3, X1, ym + f // 3], fill=FR)   # meeting rails
    d.rectangle([x0, H_ - f // 2, x1, H_], fill=(205, 202, 195))   # sill shadow line
  # overlights
  ty1 = int(H_ * (1 - FAN_V)); f = int(ty1 * 0.12)
  _sash(d, f, f, W_ // 2 - f, ty1 - f, 3, 1, max(3, f // 2), False)
  cx, cy = W_ * 3 // 4, ty1 - f; R_ = min((W_ // 4 - 2 * f) / 1.9, ty1 - 2 * f)   # stays inside its half
  d.rectangle([W_ // 2 + f, f, W_ - f, ty1 - f], fill=FR)
  d.pieslice([cx - R_ * 1.9, cy - R_, cx + R_ * 1.9, cy + R_], 180, 360, fill=ROOM[0])
  for k in range(1, 8):
    an = math.pi * (1 + k / 8); d.line([(cx, cy), (cx + 1.9 * R_ * math.cos(an), cy + R_ * math.sin(an))], fill=FR, width=max(3, f // 3))
  return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0

# doorfar: lu 0-.5 a ledged board door, .5-1 a four-panel door; leaf only (the overlight comes from winfar), light base
# tinted per house by COLOR_0 to its door colour
DOOR_COL = {'ledged': 0, 'panel': 1}
def draw_door(w, h):
  S = 4; W_, H_ = w * S, h * S; im = Image.new('RGB', (W_, H_), (205, 201, 194)); d = ImageDraw.Draw(im); hw = W_ // 2
  g = noise2(H_ // 4, hw // 4, 40, 71)
  for k in range(6):   # boards + V joints, faint grain
    x0 = int(hw * k / 6); d.line([(x0, 0), (x0, H_)], fill=(120, 116, 110), width=4)
  for yy in (int(H_ * 0.16), int(H_ * 0.52), int(H_ * 0.86)): d.rectangle([0, yy - 3, hw, yy + 3], fill=(178, 174, 167))
  d.rectangle([int(hw * 0.8), int(H_ * 0.48), int(hw * 0.86), int(H_ * 0.56)], fill=(40, 38, 36))   # latch
  bw = int(hw * 0.13)
  for (y0, y1) in ((bw, int(H_ * 0.46)), (int(H_ * 0.46) + bw, H_ - bw)):
    for (x0, x1) in ((hw + bw, hw + hw // 2 - bw // 2), (hw + hw // 2 + bw // 2, W_ - bw)):
      d.rectangle([x0, y0, x1, y1], fill=(170, 166, 160)); d.rectangle([x0 + 10, y0 + 10, x1 - 10, y1 - 10], fill=(196, 192, 185))
  d.ellipse([int(hw + hw * 0.78), int(H_ * 0.52), int(hw + hw * 0.86), int(H_ * 0.56)], fill=(90, 72, 36))
  a = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
  gg = np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w // 2, h))).astype(np.float32) / 255.0
  a[:, :w // 2] *= (0.92 + 0.12 * gg[..., None])
  return a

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
        # high-passed (round 5): the scan's broad pale patches and crack veins made every tile edge a tone step (a hard-edged
        # checker) and read as marble at 12 m; the broad variation now comes from the continuous world-space vertex mask
        Y = (L_ * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True)[..., 0]
        lo = np.asarray(Image.fromarray(np.clip(Y * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32) / 255.0
        hp = np.clip(Y - lo, -0.06, 0.02)   # round 7: radius 5 - the scan's trowel arcs (10-30 px) repeated every tile   # keep fine trowel / grit, cut the pale vein highlights
        L_ = np.repeat((0.62 + hp * 1.1)[..., None], 3, 2)
        # the normal map, recentred and high-passed the same way: a mean tilt (or a broad slope) in the tile shades every
        # repeat of it as one brighter / darker rectangle under a low sun (round 6)
        for k in (0, 1):
          ch = n[..., k]; lo_ = np.asarray(Image.fromarray(np.clip(ch * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18))).astype(np.float32) / 255.0
          n[..., k] = 0.5 + (ch - lo_) * 0.7
        n[..., 2] = np.maximum(n[..., 2], 0.85)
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
      elif name == 'paintworn':   # an old painted door: light paint (tinted by COLOR_0), small chips down to grey primer / wood,
        # fine crazing, a grimy patina in streaks; strong enough to read at 2 m
        s_ = fetch(src, asset); d0 = resize(s_['d'], iw, ih); Y = lin(d0).mean(2)
        g = noise2(ih, iw, 7, 91); g2 = noise2(ih, iw, 26, 92); g3 = noise2(ih, iw, 60, 93)
        chips = np.clip((g2 - 0.72) / 0.06, 0, 1) * np.clip((g - 0.45) / 0.1, 0, 1)
        base = 0.68 + (Y - Y.mean()) * 0.25 - 0.08 * np.clip((g3 - 0.5) / 0.3, 0, 1)
        v = base * (1 - chips) + 0.2 * chips
        d = srgb(np.repeat(v[..., None], 3, 2) * np.where(chips[..., None] > 0.5, np.array([1.0, 0.85, 0.65]), np.array([1.0, 1.0, 1.0]))); r[:] = 0.6 + 0.25 * chips
        n = 0.5 + (n - 0.5) * 0.2; n[..., 0] += (g2 - 0.5) * 0.05 * 0; n[..., 2] = np.maximum(n[..., 2], 0.85)
      elif name == 'canvas':   # shop awning: faded broad stripes, cream and a dye (darker stripe tinted with the cream by COLOR_0)
        xx = np.arange(iw)[None, :] / iw; g = noise2(ih, iw, 20, 51); g2 = noise2(ih, iw, 90, 52)
        st = (np.floor(xx * 8) % 2 == 0).astype(np.float32); st = np.broadcast_to(st, (ih, iw))
        base = np.where(st[..., None] > 0.5, np.array([0.5, 0.47, 0.4]), np.array([0.14, 0.2, 0.17]))
        d = srgb(base * (0.88 + 0.14 * g[..., None]) * (0.95 + 0.08 * g2[..., None])); r[:] = 0.9
        n[..., 0] = 0.5 + (g2 - 0.5) * 0.08
      elif name == 'brass':
        g = noise2(ih, iw, 10, 81); d = srgb(np.array([0.62, 0.45, 0.2]) * (0.75 + 0.35 * g[..., None])); r[:] = 0.35 + 0.15 * g; metal = 1.0
      elif name == 'winfar': d = draw_window(iw, ih); r[:] = 0.85   # matte: a glossy card mirrors the sky and washes out the bake
      elif name == 'doorfar': d = draw_door(iw, ih); r[:] = 0.8
      elif name == 'shopfar': d = draw_shop(iw, ih); r[:] = 0.5
      elif name == 'soot':     # room boxes behind upper glass: the ashlar scan, very dark
        s = fetch(src, asset); d = srgb(lin(resize(s['d'], iw, ih)) * 0.18); r[:] = 0.9
      elif name == 'moss':     # moss/algae patch (not used as a surface yet; the base colour of the tower recipe's tufts)
        s = fetch(src, asset); L = lin(resize(s['d'], iw, ih)); g = noise2(ih, iw, 12, 61)
        d = srgb(np.array([0.05, 0.07, 0.03]) * (0.6 + 0.8 * g[..., None]) * (0.6 + L.mean(2, keepdims=True))); r[:] = 0.95
    if d.ndim == 2: d = np.repeat(d[..., None], 3, 2)
    D[y:y + h, x:x + w] = P(d, pad); N[y:y + h, x:x + w] = P(n, pad)
    MR[y:y + h, x:x + w, 1] = P(np.clip(r, 0.45 if name not in ('iron', 'lead', 'winfar', 'brass') else 0.3, 1.0), pad)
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
