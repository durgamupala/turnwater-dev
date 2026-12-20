# Filmed fire -> game flipbook (20 Dec, route 2 for fire: real footage instead of the solver, see fire_footage.py).
# Fire on a dark background is light added to the scene, so the key is luminance: alpha from how far a pixel rises above
# the clip's black level, RGB premultiplied (= the light the flame adds). Crops every frame to the flame's union box,
# bottom-anchored (the flame base sits on the fuel), pads to the effect's card aspect and writes FX_DIR/flip/NNNN.png +
# fx_meta.json in the solver's format, so atlas.py and judge.py treat it like any baked effect.
#   python fire_key.py FRAMES_DIR EFFECTS.json ID FX_DIR [cell_w]
import sys, os, json, glob, numpy as np
from PIL import Image
SRC, SPEC, ID, FD = sys.argv[1:5]; CW = int(sys.argv[5]) if len(sys.argv) > 5 else 256
E = next(e for e in json.load(open(SPEC))['effects'] if e['id'] == ID); K = E.get('footage_key', {})
fs = sorted(glob.glob(os.path.join(SRC, '*.jpg')) + glob.glob(os.path.join(SRC, '*.png')))
F = [np.asarray(Image.open(f).convert('RGB'), np.float32) / 255 for f in fs]
if 'roi' in K:   # [x0, y0, x1, y1] fractions: keep only the fire (20 Dec: CC0 daylight clips have a steel pipe and a person in frame)
  hh, ww = F[0].shape[:2]; r = K['roi']; F = [f[int(r[1] * hh):int(r[3] * hh), int(r[0] * ww):int(r[2] * ww)] for f in F]
mx = np.stack([f.max(-1) for f in F])
black = 0.0 if K.get('mode') == 'chroma' else float(np.percentile(mx, K.get('black_pct', 40))) + K.get('black_add', 0.04)   # the dark background's level (+ noise)
def key(f):
  if K.get('mode') == 'chroma':
    # 20 Dec: daylight clips (forest behind the fire) can't be luminance-keyed. Flame and glowing coals are the only pixels
    # far redder than blue AND at least as red as green: foliage (G > R), grey stone/steel (R ~ G ~ B) and dark wood fall out
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    a = np.clip((R - B - K.get('rb_lo', 0.25)) / K.get('rb_span', 0.3), 0, 1) * np.clip((R - G + 0.06) / 0.12, 0, 1) * np.clip((R - 0.4) / 0.3, 0, 1)
    a = np.maximum(a, np.clip((np.minimum(R, G) - 0.7) / 0.2, 0, 1) * np.clip((R - G + 0.1) / 0.1, 0, 1))   # white-yellow core (R ~ G ~ B, bright)
    a = a ** K.get('gamma', 0.8)
    fe = K.get('feather', 0.06)   # soft roi sides: a hard crop drew vertical cut lines through the flames
    if fe:
      xs_ = np.linspace(0, 1, a.shape[1]); a = a * np.clip(np.minimum(xs_, 1 - xs_) / fe, 0, 1)[None, :]
    if K.get('wb'):   # warm white balance instead of a ramp: keeps the flame's own inner detail (20 Dec: the ramp read flat)
      f = np.clip(f * np.array(K['wb'], np.float32), 0, 1)
    elif K.get('recolour'):
      # daylight white balance films flame pink (B high). Keep the real shape and brightness, take the colour from a
      # flame-temperature ramp (deep red -> orange -> yellow -> near white), as the solver's blackbody render does
      L = np.clip(0.45 * R + 0.45 * G + 0.1 * B, 0, 1)
      ramp = np.array(K['recolour'], np.float32)   # [[L, r, g, b], ...]
      f = np.stack([np.interp(L, ramp[:, 0], ramp[:, k]) for k in (1, 2, 3)], -1)
    return f, a * K.get('alpha', 0.6)
  m = f.max(-1); a = np.clip((m - black) / max(1e-3, 1 - black), 0, 1) ** K.get('gamma', 0.8)
  rgb = np.clip(f - black, 0, 1) / max(1e-3, 1 - black)          # light above the background
  return rgb, a * K.get('alpha', 0.6)                            # fire is mostly emission: partial coverage
KF = [key(f) for f in F]
union = np.max([a for _, a in KF], 0) > 0.05
ys, xs = np.where(union); m = K.get('margin', 0.08)
y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
h, w = y1 - y0, x1 - x0; y0 = max(0, int(y0 - m * h)); x0 = max(0, int(x0 - m * w)); x1 = min(union.shape[1], int(x1 + m * w))
y1 = min(union.shape[0], y1 + 2)                                  # bottom: flame base on the card's bottom edge
AR = E['sim']['domain_m'][2] / E['sim']['domain_m'][0]            # card height/width, same as the solver's card
os.makedirs(os.path.join(FD, 'flip'), exist_ok=True); os.makedirs(os.path.join(FD, 'shot'), exist_ok=True)
BG = np.array(E.get('render', {}).get('backplate_rgb', [0.02, 0.02, 0.02]), np.float32)   # shot: over the effect's dark backplate, as bake_gas (measure.py)
for i, (rgb, a) in enumerate(KF):
  c = np.dstack([rgb * a[..., None] / max(K.get('alpha', 0.6), 1e-3) * K.get('gain', 1.0), a])[y0:y1, x0:x1]   # premultiplied emissive
  # true scale: the filmed flame (crop height) is height_m tall in a card of the solver's size, its base base_m above
  # the card bottom (on the fuel, not the ground). 20 Dec: the crop stretched over the whole 1.8 m card floated a 1.6 m
  # flame high above the hearth
  ch, cw = c.shape[:2]; CH_m = E['sim']['domain_m'][2]; hm = K.get('height_m', 0.9); bm = K.get('base_m', 0.12)
  H_ = int(ch * CH_m / hm); W_ = int(H_ / AR)
  if cw > W_: c = c[:, (cw - W_) // 2:(cw - W_) // 2 + W_]; cw = W_
  yb = H_ - int(bm / CH_m * H_)
  can = np.zeros((H_, W_, 4), np.float32)
  # a campfire burns along several logs: the same filmed flame again at other offsets/sizes/times ('tongues'
  # [[x_m, scale, frame_shift], ...], drawn back to front, added as light, coverage combined)
  for xm, sc, sh in [[K.get('main_x', 0.0), 1.0, 0]] + K.get('tongues', []):
    if sh:
      rgb2, a2 = KF[(i + int(sh)) % len(KF)]; c2 = np.dstack([rgb2 * a2[..., None] / max(K.get('alpha', 0.6), 1e-3) * K.get('gain', 1.0), a2])[y0:y1, x0:x1]
    else: c2 = c
    if sc != 1.0: c2 = np.asarray(Image.fromarray((np.clip(c2, 0, 1) * 255).astype(np.uint8), 'RGBa').resize((max(1, int(c2.shape[1] * sc)), max(1, int(c2.shape[0] * sc))), Image.LANCZOS), np.float32) / 255
    h2, w2 = c2.shape[:2]; xc = W_ // 2 + int(xm / (CH_m / AR) * W_); xa = max(0, xc - w2 // 2); xb = min(W_, xa + w2)
    if xb <= xa: continue
    tile = can[yb - h2:yb, xa:xb]; c2 = c2[:, :xb - xa]
    tile[..., :3] = tile[..., :3] + c2[..., :3]; tile[..., 3] = 1 - (1 - tile[..., 3]) * (1 - c2[..., 3])
  im = Image.fromarray((np.clip(can, 0, 1) * 255).astype(np.uint8), 'RGBa').resize((CW, int(CW * AR)), Image.LANCZOS)
  # 20 Dec: 'RGBa' = Pillow's premultiplied mode. Resizing premultiplied data as 'RGBA' (straight) blew up RGB where
  # alpha is small: a bright halo round every flame edge (see backplate.py). Saved as the same premultiplied numbers
  im = Image.fromarray(np.asarray(im), 'RGBA')
  im.save(os.path.join(FD, 'flip', '%04d.png' % i))
  fa = np.asarray(im, np.float32) / 255; sh = fa[..., :3] + (1 - fa[..., 3:]) * BG
  Image.fromarray((np.clip(sh, 0, 1) * 255).astype(np.uint8)).save(os.path.join(FD, 'shot', '%04d.png' % i))
meta = {'id': ID, 'kind': E.get('kind', 'fire'), 'fps': 25, 'frames': len(KF), 'loop': True, 'fill_min': 0.08, 'pivot': 'bottom_centre',
        'ground_cut': True, 'size_m': [E['sim']['domain_m'][0], E['sim']['domain_m'][2]], 'device': 'cpu', 'blend': 'premultiplied_emissive',
        'smoke_albedo': 0.0, 'light': 'emissive rgb', 'source': 'filmed fire: ' + os.path.abspath(SRC), 'key': {'black': round(black, 3)} | K}
json.dump(meta, open(os.path.join(FD, 'fx_meta.json'), 'w'), indent=1)
print('FIRE_KEY', ID, len(KF), 'frames, black %.3f, crop %dx%d' % (black, x1 - x0, y1 - y0))
