# "Pasted" gate, shared by every pipeline (owner 11 Dec: objects "look placed or pasted"). Judges a field shot against
# its own backplate, using prop_shot's UPMASK render (OUT.up.png: subject pixels red/green, rest black):
#   contact   : the ground in a thin band just under the subject's base must be darker than the ground a little further
#               out (contact shadow / occlusion). Real things on soil or litter always darken it where they touch.
#   focus     : the subject must not be much sharper than the ground right beside its base (same distance from the
#               lens, so same focus). A crisp object over a soft photo reads as a cut-out.
#   grain     : fine noise on the subject's flat areas vs on the backplate's (a clean CG surface over a grainy photo).
#   balance   : white balance: the subject's shaded side must carry the same colour cast as the ground in shade.
#   edge      : the base silhouette must not be a clean straight line against the ground (grass/litter/soil should break
#               it): share of base-edge columns where ground pixels reach above the lowest subject pixel.
# FAIL lists which of these read as pasted. Thresholds env-tunable (PASTE_*). First calibration 11 Dec: the sledge the
# owner called pasted and the real-scan ladder control in the same forest shot BOTH fail (focus x1.5-1.9, base 14%
# broken): the shot, not the asset, has to change. Any surface: ground, floor, table, sand, snow, water (base = the
# waterline), feet, and spans over a drop ('span': judged where the landings meet the rock).
#   python3 paste_gate.py FIELD.png [...]        (needs FIELD.png.up.png)   -> PASTE PASS/FIX lines, JSON with --json OUT
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
E = lambda k, d: float(os.environ.get(k, d))

def lum(a): return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)

def check(r, surface=None):
  surface = surface or os.environ.get('PASTE_SURFACE', 'ground')   # 'water': afloat, judged at the waterline
  if surface == 'air': return {'render': r, 'surface': 'air', 'issues': [], 'verdict': 'PASS', 'note': 'hangs from a rope (prop_shot HANG): no surface under it to judge contact on'}
  m_ = r + '.up.png'
  mj = r + '.meta.json'; META_ = json.load(open(mj)) if os.path.exists(mj) else {}; HARD = META_.get('surface') == 'hard'   # room_shot: floor/table
  if not (os.path.exists(r) and os.path.exists(m_)): return {'render': r, 'verdict': 'NO_MASK'}
  a = np.asarray(Image.open(r).convert('RGB'), np.float32) / 255; m = np.asarray(Image.open(m_).convert('RGB'), np.float32) / 255
  obj = (m[..., 0] > 0.5) | (m[..., 1] > 0.5); H, W = obj.shape
  if obj.sum() < 300: return {'render': r, 'verdict': 'NO_OBJECT'}
  L = lum(a); cols = np.where(obj.any(0))[0]
  if surface == 'span':   # bridges/skywalks over a drop (prop_shot GAP): only the ends rest on anything; judge contact,
    # focus and base edge where the landings meet the rock (outer PASTE_SPAN_END of the subject's width each side)
    e_ = max(3, int((cols.max() - cols.min()) * E('PASTE_SPAN_END', '0.14'))); cols = cols[(cols < cols.min() + e_) | (cols > cols.max() - e_)]
  # base line: lowest subject pixel per column
  base = np.full(W, -1);
  for x in cols: base[x] = np.where(obj[:, x])[0].max()
  ys, xs = np.where(obj); hgt = ys.max() - ys.min() + 1
  # touching columns only: a raised body (car between its tyres, a pot's overhanging belly, a table top) casts a real sun
  # shadow on the ground under it, not contact occlusion; judge contact where the base is near the local lowest point
  # (within PASTE_TOUCH of the deepest base inside +-PASTE_TOUCH_WIN of the subject height)
  if len(cols) > 10:
    w_ = max(3, int(hgt * E('PASTE_TOUCH_WIN', '0.6'))); t_ = max(2, int(hgt * E('PASTE_TOUCH', '0.06')))
    bc = base[cols]; keep = np.array([bc[i] >= bc[max(0, i - w_):i + w_ + 1].max() - t_ for i in range(len(cols))])
    if keep.sum() >= max(10, 0.1 * len(cols)): touch = cols[keep]
    else: touch = cols
  else: touch = cols
  b1 = max(2, int(hgt * E('PASTE_NEAR', '0.04'))); b2 = max(b1 + 3, int(hgt * E('PASTE_FAR', '0.16')))
  def contact(cs_):
    near, far = [], []
    for x in cs_:
      y = base[x]
      for yy in range(y + 1, min(H, y + 1 + b1)):
        if not obj[yy, x]: near.append(L[yy, x])
      for yy in range(y + 1 + b1 * 2, min(H, y + 1 + b2)):
        if not obj[yy, x]: far.append(L[yy, x])
    if len(near) > 50 and len(far) > 50: return 1 - float(np.median(near)) / max(float(np.median(far)), 1e-4)
  res = {'render': r}; iss = []
  # reference ground for interiors: beside the base at the same image rows (same surface, same depth). Below the base a
  # small thing on a table often reaches the table edge or the dark floor (radio -76%, telephone -24%). Brighter side wins
  # (the other side may hold the item's own cast shadow).
  ymn, ymx = int(base[cols].min()), int(base[cols].max())
  sides = []
  for x0, x1 in ((cols.min() - b2, cols.min() - b1), (cols.max() + b1, cols.max() + b2)):
    x0, x1 = max(0, int(x0)), min(W, int(x1)); band = L[max(0, ymx - b1):min(H, ymx + b1 + 1), x0:x1][~obj[max(0, ymx - b1):min(H, ymx + b1 + 1), x0:x1]] if x1 > x0 else np.zeros(0)
    if band.size > 30: sides.append(float(np.median(band)))
  fh = hgt / H; res['subject_frame_h'] = round(float(fh), 3)
  # flat = lying low: real height under 4 cm when the shot says it (meta size_m), else under 12% of the frame height
  flat = (META_['size_m'][2] < E('PASTE_FLAT_M', '0.04')) if META_.get('size_m') else fh < E('PASTE_FLAT_H', '0.12')   # flat/low things lying down (sticks, phones, tools)
  if HARD and sides:   # interiors: the ground beside the base is the reference (hard floors/tables)
    def contact(cs_):
      near = [L[yy, x] for x in cs_ for yy in range(base[x] + 1, min(H, base[x] + 1 + b1)) if not obj[yy, x]]
      if len(near) > 50: return 1 - float(np.median(near)) / max(max(sides), 1e-4)
    res['contact_ref'] = 'side'
  lo_ = E('PASTE_CONTACT_MIN', '0.0' if flat else '0.08'); hi_ = E('PASTE_CONTACT_MAX', '0.95' if flat else '0.85')
  # flat things: the occluded strip under a 25 mm shaft really is near black, and the 1-2 px band under a phone is
  # mostly its own anti-aliased edge (devices 11 Dec: spear 89%, phone -21%) -> judge only the black limit loosely
  c = contact(cols)
  if c is not None and not (lo_ <= c <= hi_) and len(touch) < len(cols):
    c2 = contact(touch)   # only if the whole footprint fails: retry on the touching columns (raised body shadow)
    if c2 is not None: res['contact_full'] = round(c, 3); res['touch_cols'] = round(len(touch) / len(cols), 2); c = c2
  if c is not None:
    res['contact_darkening'] = round(c, 3)
    if c > hi_: iss.append('contact shadow too black (ground %.0f%% darker under the base): a painted-on blot, not occlusion' % (c * 100))
    if c < lo_ and not flat: iss.append('no contact shadow under the base (ground %.0f%% darker, need >= %.0f%%)' % (c * 100, lo_ * 100))
  # focus: Laplacian energy inside the subject vs in the ground band beside/below the base (same depth)
  lap = np.abs(np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES), np.float32)) / 255
  er = np.asarray(Image.fromarray(obj.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(5)), np.float32) > 0   # subject interior
  ring = (np.asarray(Image.fromarray(obj.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(int(max(9, hgt * 0.25)) | 1)), np.float32) > 0) & ~obj
  ring[: int(ys.min() + hgt * 0.6)] = False   # ground beside the lower part only
  if surface == 'span': kc_ = np.zeros(W, bool); kc_[cols] = True; ring &= kc_[None, :]; er = er & kc_[None, :]
  if er.sum() > 100 and ring.sum() > 100:
<<<<<<< Updated upstream
    f = float(lap[er].mean()) / max(float(lap[ring].mean()), 1e-4); res['focus_ratio'] = round(f, 2)
    # span: the real-scan control (Poly Haven dead_tree_trunk laid over the same GAP cliffs, 11 Dec) reads x1.40 there
    # (12 Dec, after prop_shot's cliff scale/rotation fix; x2.24 before), so a span is held to the control x 1.4, as photo_ref holds items to theirs
    fmax_ = E('PASTE_SPAN_FOCUS_MAX', '2.0') if surface == 'span' else E('PASTE_FOCUS_MAX', '1.4')
    if surface != 'water' and f > fmax_: iss.append(   # calm water is smooth: a sharp hull over it is normal
      'subject far sharper than the ground beside it (x%.1f): reads as a cut-out' % f)
=======
    f0 = float(lap[er].mean()) / max(float(lap[ring].mean()), 1e-4); res['focus_energy_ratio'] = round(f0, 2)
    # contrast-normalised: a smooth clay floor or plain oak has little edge ENERGY even when perfectly sharp (11 Dec: 8k vs 2k
    # floor did not move a ladle's x3.9), so compare strong-edge steepness relative to each region's own contrast range
    def sharp(mk): v = L[mk]; return float(np.percentile(lap[mk], 95)) / (float(np.percentile(v, 95) - np.percentile(v, 5)) + 0.03)
    f = sharp(er) / max(sharp(ring), 1e-4); res['focus_ratio'] = round(f, 2)
    # span: the real-scan control (Poly Haven dead_tree_trunk laid over the same GAP cliffs, 11 Dec) reads x2.24 there
    # (sunlit scan rock vs a shadowed drop), so a span is held to the control x 1.4, as photo_ref holds items to theirs
    # small subjects are all edge (a watch is mostly outline at this size): allow more, growing as the subject shrinks
    fmax = E('PASTE_SPAN_FOCUS_MAX', '3.1') if surface == 'span' else E('PASTE_FOCUS_MAX', '1.4') * min(2.2, max(1.0, (0.3 / max(fh, 1e-3)) ** 0.5)); res['focus_max'] = round(fmax, 2)
    if surface != 'water' and f > fmax and f0 > fmax: iss.append('subject far sharper than the ground beside it (x%.1f, edge energy x%.1f): reads as a cut-out' % (f, f0))   # both measures must agree: energy alone blamed smooth floors, steepness alone is noisy
>>>>>>> Stashed changes
  # grain: residual noise (image minus 3x3 median) in the flattest subject vs backplate areas
  med = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), np.float32) / 255
  res_ = np.abs(L - med)
  bg = ~(np.asarray(Image.fromarray(obj.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(15)), np.float32) > 0)
  if er.sum() > 100:
    def flat_noise(mask):
      v = res_[mask & (lap < np.percentile(lap[mask], 40))]; return float(np.median(v)) if len(v) > 50 else None
    gs, gb = flat_noise(er), flat_noise(bg)
    if gs is not None and gb:
      g = gs / max(gb, 1e-4); res['grain_ratio'] = round(g, 2)
      if g < E('PASTE_GRAIN_MIN', '0.45'): iss.append('subject cleaner than the photo around it (grain x%.2f)' % g)
  # balance: colour cast of shaded subject pixels vs shaded ground pixels (chromaticity of the darkest third)
  def cast(mask, lit=False):
    px = a[mask]; l = lum(px)
    if len(px) < 100: return None
    sel = px[l > np.percentile(l, 67)] if lit else px[l < np.percentile(l, 33)]; s = sel.sum(1, keepdims=True) + 1e-4; return (sel / s).mean(0)
  gm = ring | (bg & (np.arange(H)[:, None] > ys.max() - hgt * 0.2))
  cs, cb = cast(er), cast(gm); ls_, lb = cast(er, True), cast(gm, True)
  if cs is not None and cb is not None:
    d = float(np.abs((cs - cb)[[0, 2]]).max()); res['shade_cast_diff'] = round(d, 3)
    # 11 Dec (people thread): the raw test failed the REAL scanned person in blue/grey clothes (+0.057): albedo, not light.
    # Judge the LIGHT: how much bluer shade is than the lit side, on the subject vs on the ground (albedo cancels).
    # Controls 11 Dec: real scans reach +0.138 (grey coast rock), people scans +0.044: limit 0.15. The raw test stays only when the subject has no usable lit side (lit and shade nearly the same brightness).
    if ls_ is not None and lb is not None and float(lum(a[er]).std()) > 0.03:
      shift_s = cs[2] / max(ls_[2], 1e-4); shift_b = cb[2] / max(lb[2], 1e-4); r_ = shift_s / max(shift_b, 1e-4) - 1
      res['shade_light_shift'] = round(float(r_), 3)
      # household/devices room controls (real WoodenChair in the room: ratio +0.34) fail the ratio alone: also require the
      # additive form to agree (shade-blue cast > PASTE_BLUE_MAX and lit->shade blue shift difference > PASTE_SHIFT_D)
      def sh_(q):
        lq = lum(q); lo_, hi_ = q[lq < np.percentile(lq, 33)], q[lq > np.percentile(lq, 67)]; c_ = lambda z: (z / (z.sum(1, keepdims=True) + 1e-4)).mean(0); return c_(lo_) - c_(hi_)
      bd = float(sh_(a[er])[2] - sh_(a[gm])[2]); ob = float(cs[2] - cb[2]); res['shade_blue_shift_diff'] = round(bd, 3); res['shade_blue'] = round(ob, 3)
      if r_ > E('PASTE_SHIFT_MAX', '0.15') and ob > E('PASTE_BLUE_MAX', '0.03') and bd > E('PASTE_SHIFT_D', '0.15'): iss.append('subject shade turns bluer than the scene shade does (light shift %+.3f, cast %+.3f, shift diff %+.3f): lit by a different light' % (r_, ob, bd))
    elif (cs[2] - cb[2]) > E('PASTE_BLUE_MAX', '0.03'): iss.append('subject shade is bluer than the scene shade (cast %+.3f): lit by a different light' % (cs[2] - cb[2]))
  # ground match: the near ground (bottom fifth of the frame, where any added ground patch is) vs the photo's own ground
  # further back (band at 20-30% of frame height, beyond any patch). 11 Dec: an in-focus ground patch graded pale grey
  # sat as a visible disc in brown forest litter (saturation 0.105 vs 0.147, the rest of the gate passed).
  def gst(mask):
    px = a[mask]; l_ = lum(px); s_ = (px.max(1) - px.min(1)) / np.maximum(px.max(1), 1e-4); return float(np.median(l_)), float(np.median(s_))
  nearm = np.zeros((H, W), bool); nearm[int(H * 0.8):] = True; nearm &= ~obj
  farm = np.zeros((H, W), bool); farm[int(H * 0.2):int(H * 0.3)] = True; farm &= ~obj
  if nearm.sum() > 500 and farm.sum() > 500:
    (ln, sn), (lf, sf) = gst(nearm), gst(farm); lr, sr = ln / max(lf, 1e-4), sn / max(sf, 1e-4)
    res['ground_luma_ratio'] = round(lr, 2); res['ground_sat_ratio'] = round(sr, 2)
    G_L, G_S = E('PASTE_GROUND_L', '1.3'), E('PASTE_GROUND_S', '1.25')
    # REPORTED ONLY: on ~500 real Commons photos the same ratios spread 0.3..2.7 (luma) and 0.1..4 (saturation), so as a
    # pass/fail rule it would fail real photos. A visible patch edge needs a better detector (open item).
    if os.environ.get('PASTE_GROUND_GATE') == '1' and (not (1 / G_L <= lr <= G_L) or not (1 / G_S <= sr <= G_S)):
      iss.append('near ground does not match the scene ground further back (luma x%.2f, saturation x%.2f): reads as a patch' % (lr, sr))
  # edge: base silhouette broken by ground cover?
  brk = 0; n = 0
  for x in cols[::2]:
    y = base[x]
    if y <= 0 or y >= H - 2: continue
    n += 1
    win = obj[max(0, y - 6):y + 1, max(0, x - 2):x + 3]
    if (~win).sum() > 2 and obj[y - 3:y, x].any(): brk += 1   # ground showing inside the base contour = cover overlaps it
  if n > 10:
    e = brk / n; res['base_broken'] = round(e, 2)
    # span: over a drop the lowest pixel of most columns is the free underside, not a contact (the real-scan log control
    # reads 16% like the bridge), so the base edge is reported, not judged; a waterline or contact on a table/polished floor is a clean line
    if surface not in ('water', 'span') and not HARD and e < E('PASTE_EDGE_MIN', '0.2'): iss.append(
      'base sits on the ground as a clean line (%.0f%% broken by grass/litter)' % (e * 100))
  res['issues'] = iss; res['verdict'] = 'FIX' if iss else 'PASS'
  return res

if __name__ == '__main__':
  args = sys.argv[1:]; out = None
  if '--json' in args: i = args.index('--json'); out = args[i + 1]; args = args[:i] + args[i + 2:]
  rep = []
  for r in args:
    x = check(r); rep.append(x)
    print('PASTE', x['verdict'], r, '; '.join(x.get('issues', [])), {k: v for k, v in x.items() if k not in ('render', 'issues', 'verdict')})
  if out: json.dump(rep, open(out, 'w'), indent=1)
