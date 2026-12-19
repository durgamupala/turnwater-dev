# Real-photo backplates for judging effects IN CONTEXT. Real footage always shows fire/smoke/rain inside a scene; our
# isolated card on black read to CLIP as "a black image" -> rank 0 / realness z -4 even when the effect itself was fine.
# The game composites every effect over the world, so the fair test is the same: our flipbook over a real photo plate.
#   plate(hdri_id, yaw_deg, pitch_deg, fov_deg, W, H) -> float32 sRGB (H, W, 3) rectilinear crop of a Poly Haven
#     tonemapped equirect photo (CC0), cached under ~/.cache/tw_plates
#   composite(flip_rgba, plate, spec) -> sRGB frame: premultiplied emissive RGB + A * scene light * albedo + (1-A) * plate
import os, sys, json, math, urllib.request, numpy as np
from PIL import Image
CACHE = os.path.expanduser('~/.cache/tw_plates')

def _equirect(hid):
  os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, hid + '.jpg')
  if not os.path.exists(p):
    get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tw-pipes/1.0'}), timeout=120).read()
    info = json.loads(get('https://api.polyhaven.com/files/' + hid))
    open(p + '.part', 'wb').write(get(info['tonemapped']['url'])); os.replace(p + '.part', p)
  im = Image.open(p).convert('RGB')
  if im.size[0] > 4096: im = im.resize((4096, 2048), Image.LANCZOS)
  return np.asarray(im, np.float32) / 255

def plate(hid, yaw=0.0, pitch=0.0, fov=60.0, W=640, H=640):
  E = _equirect(hid); h, w = E.shape[:2]
  f = 0.5 * W / math.tan(math.radians(fov) / 2)
  xs, ys = np.meshgrid(np.arange(W) - W / 2 + 0.5, np.arange(H) - H / 2 + 0.5)
  d = np.stack([xs, np.full_like(xs, f), -ys], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
  cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
  y2 = d[..., 1] * cp - d[..., 2] * sp; z2 = d[..., 1] * sp + d[..., 2] * cp; x2 = d[..., 0]
  lon = np.arctan2(x2, y2) + math.radians(yaw); lat = np.arcsin(np.clip(z2, -1, 1))
  u = ((lon / (2 * math.pi) + 0.5) % 1) * (w - 1); v = (0.5 - lat / math.pi) * (h - 1)
  return E[v.astype(int), u.astype(int)]

def camera_solve(C, Hm):
  # the eye that sees a vertical card of height Hm (metres, through the fire) with its bottom at row bottom*H and its
  # top at (bottom - height)*H of a plate with horizontal fov and pitch: distance D and eye height h from
  #   h / D = tan(pitch_down + a_bottom),  (h - Hm) / D = tan(pitch_down + a_top)   (fire_bed.py renders with it)
  W, H = C.get('W', 640), C.get('H', 640); tv = math.tan(math.radians(C.get('fov', 60)) / 2) * H / W
  pd = math.radians(-C.get('pitch', 0))
  ab = pd + math.atan((C.get('bottom', 0.88) - 0.5) * 2 * tv); at = pd + math.atan((C.get('bottom', 0.88) - C.get('height', 0.55) - 0.5) * 2 * tv)
  D = Hm / (math.tan(ab) - math.tan(at)); return D, D * math.tan(ab), pd

def resize_premult(a, size):
  # premultiplied RGBA must be resized as plain channels: Pillow's 'RGBA' resize treats RGB as STRAIGHT colour
  # (premultiplies, filters, divides by alpha again), which on premultiplied data blows up RGB where alpha is small:
  # 12 Dec, every smoke/dust/steam card showed blocky bright specks and a hard ghost box in context (rank 0)
  return np.dstack([np.asarray(Image.fromarray(np.clip(a[..., c] * 255, 0, 255).astype(np.uint8), 'L').resize(size, Image.LANCZOS), np.float32) / 255 for c in range(a.shape[-1])])

def composite(fl, P, S):
  # fl: (h, w, 4) float 0..1 flipbook frame (RGB premultiplied emissive, A coverage); P: plate (H, W, 3)
  # S: {'height': card height as share of plate height, 'bottom': card bottom row as share, 'albedo': smoke albedo,
  #     'tile': True for sheets that cover the whole view (rain, snow)}
  H, W = P.shape[:2]; out = P.copy()
  if S.get('copies'):
    # a field of vents (fumaroles, hot springs): the same card again at other places/depths, far ones first so near
    # ones cover them. copies [[x_centre, bottom, height, frame_shift], ...] as shares of the plate (19 Dec: every
    # real fumarole photo is a steaming FIELD; one plume over a plain landscape scored rank 0 whatever the plate)
    fl_all = S.get('_frames'); i_ = S.get('_i', 0)
    for c_ in sorted(S['copies'], key=lambda c: c[2]):
      f_ = fl if fl_all is None else fl_all[(i_ + int(c_[3] if len(c_) > 3 else 0)) % len(fl_all)]
      out = composite(f_, out, dict(S, copies=None, x=c_[0], bottom=c_[1], height=c_[2]))
    S = dict(S, copies=None)
  amb = P.reshape(-1, 3).mean(0) * S.get('light_gain', 1.6)          # scene light reaching the effect ~ plate average
  if S.get('tile'):
    # a tiling sheet sits some metres away: tile_scale = card width as share of the view (2 m sheet, ~6 m view)
    # tile_layers [[scale, gain, blur_px], ...]: the same sheet at several depths (near = big, out of focus; far =
    # fine, faint), each shifted so they do not line up. One scale gave a uniform screen of equal streaks (fx26
    # rain_heavy: realness z -6.4; real rain clips show depth: a few soft near streaks over a fine far haze)
    layers = S.get('tile_layers') or [[S.get('tile_scale', 0.33), 1.0, 0]]
    from scipy.ndimage import gaussian_filter
    acc = np.zeros((H, W, 4), np.float32)
    for li, (sc_, g_, bl_) in enumerate(layers):
      tw = max(8, int(W * sc_)); th = max(8, int(H * sc_ / layers[0][0])) if li else H
      L_ = resize_premult(fl, (tw, th))      # sheets tile sideways only (tile_x); deeper layers tile down too
      L_ = np.tile(L_, (int(math.ceil(H / th)), int(math.ceil(W / tw)) + 1, 1)); L_ = np.roll(L_, (li * 37) % tw, 1)[:H, :W] * S.get('gain', 1.0) * g_
      if bl_: L_ = np.stack([gaussian_filter(L_[..., c], bl_) for c in range(4)], -1)
      acc[..., :3] += L_[..., :3]; acc[..., 3] = 1 - (1 - acc[..., 3]) * (1 - np.clip(L_[..., 3], 0, 1))
    im = acc; y0, x0 = 0, 0
  else:
    ch = int(H * S.get('height', 0.55)); cw = max(1, int(fl.shape[1] * ch / fl.shape[0]))
    if cw > W: cw = W; ch = int(fl.shape[0] * W / fl.shape[1])
    im = resize_premult(fl, (cw, ch))
    y0 = int(H * S.get('bottom', 0.88)) - ch; x0 = int(W * S.get('x', 0.5) - cw / 2)
    yc0, xc0 = max(0, -y0), max(0, -x0); y0, x0 = max(0, y0), max(0, x0); im = im[yc0:yc0 + H - y0, xc0:xc0 + W - x0]
  hh, ww = im.shape[:2]; a = im[..., 3:4]
  if S.get('cast_light', 0) and not S.get('tile'):
    # an emissive effect lights its surroundings: plate x (1 + flux / (r^2 + r0^2)) around the base, flux from the card
    flux = im[..., :3].reshape(-1, 3).mean(0) * S['cast_light']; yy, xx = np.mgrid[0:H, 0:W]
    r2 = ((xx - (x0 + ww / 2)) / ww) ** 2 + ((yy - (y0 + hh * 0.9)) / ww) ** 2
    out = np.clip(out * (1 + flux[None, None] / (r2[..., None] + 0.08)), 0, 1)
  if S.get('sky_flash', 0):
    # a lightning stroke lights the whole sky and land at once (light scattered by the rain-filled air and the cloud
    # base): every real strike clip shows the scene flash with the bolt (fx35: our bolt over an unlit scene, rank 0.12)
    fl_ = float(im[..., :3].mean()) * S['sky_flash']; out = np.clip(out * (1 + fl_ * np.array(S.get('flash_rgb', [0.85, 0.88, 1.0]), np.float32)), 0, 1)
  reg = out[y0:y0 + hh, x0:x0 + ww]
  ambm = amb[None, None]
  if S.get('_lit_by') is not None:
    # smoke riding on a fire is lit by it: the fire's light, falling off with distance from the flame, is scattered
    # by the smoke (real night campfire smoke glows orange low down and fades to dark above). Without it smoke over
    # the flame only darkened it and read as a grey-green patch (14 Dec)
    rgb, cx, cy, r0 = S['_lit_by']; yy, xx = np.mgrid[y0:y0 + hh, x0:x0 + ww]
    ambm = ambm + np.asarray(rgb, np.float32)[None, None] * (r0 ** 2 / ((xx - cx) ** 2 + (yy - cy) ** 2 + r0 ** 2))[..., None]
  out[y0:y0 + hh, x0:x0 + ww] = np.clip(im[..., :3] + a * ambm * S.get('albedo', 0.35) + (1 - a) * reg, 0, 1)
  return out

def context_plate(S):
  # the scene the card is composited over, without the effect (also what visible_share compares against)
  P = plate(S['hdri'], S.get('yaw', 0), S.get('pitch', 0), S.get('fov', 60), S.get('W', 640), S.get('H', 640))
  if S.get('ev'):   # plates are tonemapped photos: darken in linear (night plates are long exposures, footage is not)
    P = np.clip(((P ** 2.2) * 2 ** S['ev']) ** (1 / 2.2), 0, 1)
  if S.get('wet'):
    # rain wets the ground: below the horizon (row from pitch and fov) wet surfaces are darker (water fills the pores,
    # albedo drops ~30-50 %) and more saturated, with a faint mirror of the sky. A dry park under a rain sheet is what
    # no real rain clip shows (13 Dec rain_heavy: rank 0, realness z -5.4)
    Wd = S['wet']; Hh, Ww = P.shape[:2]; f = 0.5 * Ww / math.tan(math.radians(S.get('fov', 60)) / 2)
    hz = int(np.clip(Hh / 2 + f * math.tan(math.radians(S.get('pitch', 0))), 0, Hh))
    g = P[hz:]; lum = g.mean(-1, keepdims=True); g = lum + (g - lum) * Wd.get('sat', 1.2); g = g * Wd.get('darken', 0.7)
    sky = P[max(0, 2 * hz - Hh):hz][::-1]
    if len(sky) == len(g): g = g + Wd.get('mirror', 0.08) * sky
    ramp = np.clip((np.arange(len(g)) / max(1, Wd.get('blend_px', 12))), 0, 1)[:, None, None]
    P = P.copy(); P[hz:] = P[hz:] * (1 - ramp) + np.clip(g, 0, 1) * ramp
  if S.get('bed_png'):
    # the fuel under a fire (fire_bed.py: stone ring + log scans, same camera as the card), alpha-over the plate
    b = os.path.join(os.path.dirname(os.path.abspath(__file__)), S['bed_png'])
    b = np.asarray(Image.open(b).convert('RGBA').resize((P.shape[1], P.shape[0]), Image.LANCZOS), np.float32) / 255
    P = b[..., :3] * b[..., 3:] + P * (1 - b[..., 3:])
  return P

def visible_share(flips, S, thr=0.15):
  # share of the context view the effect itself covers (card pixels with coverage or glow above thr, scaled by the
  # card's size in the view, as composite() places it), averaged over the frames (a one-frame flash followed by
  # nothing is not a framed event: real clips keep the smoke in view). Light cast on the plate does not
  # count. fx26 (12 Dec): explosion_small PASSED with a fireball ~15 px across in a 640 px field view: CLIP judged
  # the real photo plate, not the effect
  W, H = S.get('W', 640), S.get('H', 640); sh = []
  for f in flips:
    a = np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255
    if S.get('tile'): card = 1.0
    else:
      ch = H * S.get('height', 0.55); cw = a.shape[1] * ch / a.shape[0]
      if cw > W: cw = W; ch = a.shape[0] * W / a.shape[1]
      card = min(1.0, cw * min(ch, H * S.get('bottom', 0.88)) / (W * H))
    sh.append(card * float(((a[..., 3] > thr) | (a[..., :3].max(-1) > thr)).mean()))
  return float(np.mean(sh)) if sh else 0.0

def visible_extent(flips, S, thr=0.15):
  # for SPARSE effects (sparks, embers, chips, a bolt): share of the view inside the bounding box of every pixel the
  # effect ever covers or lights, over all frames. Their coverage is tiny by nature (points, a thin channel), so the
  # coverage share would fail a real spark shower; what must hold is that the event spans enough of the view.
  W, H = S.get('W', 640), S.get('H', 640); U = None
  for f in flips:
    a = np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255; m = (a[..., 3] > thr) | (a[..., :3].max(-1) > thr)
    U = m if U is None else (U | m)
  if U is None or not U.any(): return 0.0
  if S.get('tile'): return 1.0
  ys, xs = np.nonzero(U); h_, w_ = U.shape
  ch = H * S.get('height', 0.55); cw = w_ * ch / h_
  if cw > W: cw = W; ch = h_ * W / w_
  card = min(1.0, cw * min(ch, H * S.get('bottom', 0.88)) / (W * H))
  return card * float((ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1)) / (h_ * w_)

def bed_front(S, shape):
  # fire_bed.py's front pass (<bed>_front.png): the logs nearer the camera than the flame, laid OVER the card so they
  # hide its flat base (without it the flame stood on a cut line and read as a glowing box, 13 Dec)
  if not S.get('bed_png'): return None
  b = os.path.join(os.path.dirname(os.path.abspath(__file__)), S['bed_png'])[:-4] + '_front.png'
  if not os.path.exists(b): return None
  return np.asarray(Image.open(b).convert('RGBA').resize((shape[1], shape[0]), Image.LANCZOS), np.float32) / 255

def context_frames(flip_dir, out_dir, S, every=1, base=None):
  # base = (flip_dir, S) of an effect this one rides on (embers over the campfire, 13 Dec: real photos of rising
  # sparks always show the fire they come from; embers alone over a dark field were 'less typical than 100%')
  import glob
  os.makedirs(out_dir, exist_ok=True)
  P = context_plate(base[1] if base else S); F = bed_front(base[1] if base else S, P.shape)
  bfl = sorted(glob.glob(os.path.join(base[0], '*.png'))) if base else []
  outs = []; FL = sorted(glob.glob(os.path.join(flip_dir, '*.png')))
  if S.get('copies'): S = dict(S, _frames=[np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255 for f in FL])   # copies play shifted in time
  for i, f in enumerate(FL[::every]):
    fl = np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255
    Si = dict(S, _i=i * every) if S.get('copies') else S
    if bfl:
      bf = np.asarray(Image.open(bfl[i % len(bfl)]).convert('RGBA'), np.float32) / 255; Pi = composite(bf, P, base[1])
      if S.get('base_light', 0):
        # the base effect's light for this frame: its mean emission, from a point ~a third up its card
        Hh, Ww = P.shape[:2]; bh = Hh * base[1].get('height', 0.55)
        Si = dict(S, _lit_by=(bf[..., :3].reshape(-1, 3).mean(0) * S['base_light'], Ww / 2, Hh * base[1].get('bottom', 0.88) - 0.3 * bh, 0.25 * bh))
    else: Pi = P
    c = composite(fl, Pi, Si)
    if F is not None: c = F[..., :3] * F[..., 3:] + c * (1 - F[..., 3:])
    o = os.path.join(out_dir, '%04d.jpg' % i); Image.fromarray((c * 255).astype(np.uint8)).save(o, quality=92); outs.append(o)
  return outs

if __name__ == '__main__':
  spec = json.load(open(sys.argv[1])); fid, fd = sys.argv[2], sys.argv[3]
  E = next(e for e in spec['effects'] if e['id'] == fid)
  print(len(context_frames(os.path.join(fd, 'flip'), os.path.join(fd, 'ctx'), E['judge']['context'])), 'context frames')
