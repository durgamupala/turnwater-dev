# Base-layer skin from a scan bake (approach D): keep the person's real skin, face and hair; replace their modern
# clothes with their OWN skin (patches cut from their bare skin, tone matched per body part), then fitted plain
# underclothes over the hips. The clothing pipeline dresses the body on top.
#   python3 skin_fill.py ALBEDO.png UVPARTS.npz OUT.png [--under-rgb 74,58,44] [--json OUT.json] [--mesh REST.glb]
# --mesh: the rest body (same UVs); the underclothes are then cut in 3D (waist line + leg openings) instead of
# following the pelvis triangles (humans2: a saw-tooth edge)
import sys, os, json, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument('albedo'); ap.add_argument('parts'); ap.add_argument('out')
ap.add_argument('--under-rgb', default='74,58,44'); ap.add_argument('--json'); ap.add_argument('--seed', type=int, default=7)
ap.add_argument('--mesh'); ap.add_argument('--top', action='store_true', help='fitted top band (women, girls 10+): needs --mesh')
a = ap.parse_args(); rng = np.random.default_rng(a.seed)
im = np.asarray(Image.open(a.albedo).convert('RGB')).astype(np.float32) / 255; S = im.shape[0]
z = np.load(a.parts, allow_pickle=True); tri, lab = z['tri'], z['lab']
GROUP = {'head': ['Head'], 'neck': ['neck_01'], 'torso': ['spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'],
         'hips': ['pelvis', 'root'], 'upperarm': ['upperarm_l', 'upperarm_r'], 'forearm': ['lowerarm_l', 'lowerarm_r'],
         'hand': ['hand_'], 'thigh': ['thigh_l', 'thigh_r'], 'calf': ['calf_l', 'calf_r'], 'foot': ['foot_', 'ball_']}
FINGER = ('index', 'middle', 'ring', 'pinky', 'thumb')
def group(b):
  if any(f in b for f in FINGER): return 'hand'
  for g, bs in GROUP.items():
    if any(b == x or (x.endswith('_') and b.startswith(x)) for x in bs): return g
  return 'torso'
GN = list(GROUP); part = Image.new('L', (S, S), 255); dr = ImageDraw.Draw(part)
for t, l in zip(tri, lab):
  g = GN.index(group(max(set(l), key=list(l).count)))
  dr.polygon([(u * S, (1 - v) * S) for u, v in t], fill=g)
P = np.asarray(part)
def lab_(x):   # luma + chromaticity (illumination-free): enough to separate skin from cloth and hair
  L = 0.3 * x[..., 0] + 0.59 * x[..., 1] + 0.11 * x[..., 2]; s = x.sum(-1, keepdims=True) + 1e-4
  return np.concatenate([L[..., None], x[..., :2] / s], -1)
X = lab_(im); onbody = P != 255; baked = im.sum(-1) > 0.03; covered = onbody
# skin reference: only skin-plausible chromaticity (r share 0.36-0.55, g share 0.27-0.36: every human skin tone, not
# hair, cloth dyes or caps) from the parts that are usually bare; humans1: Ama's head island was all hair and the old
# reference became black hair
cand = baked & np.isin(P, [GN.index(g) for g in ('forearm', 'hand', 'head', 'calf', 'upperarm')]) & (X[..., 1] > 0.36) & (X[..., 1] < 0.55) & (X[..., 2] > 0.27) & (X[..., 2] < 0.36) & (X[..., 0] > 0.03)
if cand.sum() < 2000: cand = baked & (X[..., 1] > 0.36) & (X[..., 1] < 0.55) & (X[..., 2] > 0.27) & (X[..., 2] < 0.36) & (X[..., 0] > 0.03)
ref_px = X[cand]
c = np.median(ref_px[:, 1:], 0)
for _ in range(5):
  d = np.linalg.norm(ref_px[:, 1:] - c, axis=1); sel = ref_px[d < np.percentile(d, 60)]; c = np.median(sel[:, 1:], 0)
Lm = np.median(sel[:, 0]); d = np.linalg.norm(sel[:, 1:] - c, axis=1); cs = 1.4826 * np.median(d) + 0.004
dist = np.linalg.norm(X[..., 1:] - c, axis=-1) / cs
box = (X[..., 1] > 0.36) & (X[..., 1] < 0.55) & (X[..., 2] > 0.27) & (X[..., 2] < 0.36)
skin = baked & box & (dist < 4.0) & (X[..., 0] > 0.35 * Lm) & (X[..., 0] < 2.2 * Lm)
rep = {'skin_chroma': c.tolist(), 'skin_L': float(Lm)}
out = im.copy()
# patches of real skin from where this person's skin shows most (forearms, calves, neck)
donor = skin & np.isin(P, [GN.index(g) for g in ('forearm', 'calf', 'thigh', 'upperarm', 'head')])
k = 24; ys, xs = np.nonzero(donor[k:-k, k:-k]); ys += k; xs += k
good = [(y, x) for y, x in zip(ys[::97], xs[::97]) if donor[y - k // 2:y + k // 2, x - k // 2:x + k // 2].mean() > 0.97]
rep['donor_patches'] = len(good)
fillp = onbody & ~skin & ~(baked & np.isin(P, [GN.index('head')]))   # baked head keeps hair/brows/eyes; unbaked texels anywhere get skin
# parts a scanned (clothed) person almost never shows bare: any 'skin' baked there is another limb lying on them
# (humans2: the elder's hand and cup on his chest and thigh, shirt collar on the neck) -> their own synthetic skin
fillp |= onbody & np.isin(P, [GN.index(g) for g in ('torso', 'hips', 'thigh', 'upperarm')])
# feet: a base-layer body is barefoot; when the scanned feet are mostly not skin (shoes), the whole foot gets skin
fo = onbody & (P == GN.index('foot'))
if fo.any() and (skin & fo).sum() < 0.6 * fo.sum(): fillp |= fo; rep['shoes_removed'] = True
rep['filled_share'] = float(fillp.sum() / max(1, covered.sum()))
if good and fillp.any():
  # synthetic skin = this person's skin TONE per part (smooth) x fine DETAIL cut from their bare skin (high-pass, so no
  # blotches: humans1 patches carried shading and read as leopard spots)
  def blur(x, r): return np.asarray(Image.fromarray((x.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255
  lo = blur(im, 6); det = np.where(skin[..., None], im / np.maximum(lo, 0.02) - 1, 0).clip(-0.35, 0.35)
  # body hair, scan speckle and lit/shadow pairs on the donor patches came out as rows of dark dashes ('scratches') on
  # every filled chest and back (elder/walker D, 14 Dec): take only the calmest patches and drop thin strokes
  MED = int(os.environ.get('FILL_MEDIAN', '0'))
  if MED:
    dl = det.mean(-1); dlm = np.asarray(Image.fromarray(((dl + 0.5).clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(MED))).astype(np.float32) / 255 - 0.5
    det = det - dl[..., None] + dlm[..., None]
  det = det.clip(-0.2, 0.2)
  if len(good) > 20:
    sd = np.array([det[y - k // 2:y + k // 2, x - k // 2:x + k // 2].std() for y, x in good])
    good = [g_ for g_, v in zip(good, sd) if v <= np.percentile(sd, 40)]; rep['calm_patches'] = len(good)
  acc = np.zeros_like(im); wsum = np.zeros(im.shape[:2]); win = np.outer(np.hanning(k), np.hanning(k)) + 1e-3
  st = k // 3; gy, gx = np.mgrid[k:S - k:st, k:S - k:st]; gy, gx = gy.ravel(), gx.ravel()
  near = np.asarray(Image.fromarray((fillp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k // 2 * 2 + 1))) > 0
  for y, x in zip(gy[near[gy, gx]], gx[near[gy, gx]]):   # a patch on a k/3 grid over every pixel to fill
    sy, sx = good[rng.integers(len(good))]
    acc[y - k // 2:y + k // 2, x - k // 2:x + k // 2] += det[sy - k // 2:sy + k // 2, sx - k // 2:sx + k // 2] * win[..., None]
    wsum[y - k // 2:y + k // 2, x - k // 2:x + k // 2] += win
  dsyn = acc / np.maximum(wsum, 1e-6)[..., None]
  gtone = np.median(im[skin & donor], 0) if (skin & donor).sum() > 500 else np.median(im[skin], 0)
  tone = np.zeros_like(im)
  for gi, g in enumerate(GN):
    m = fillp & (P == gi)
    if not m.any(): continue
    real = skin & (P == gi); t = np.median(im[real], 0) if real.sum() > max(2000, 0.6 * (onbody & (P == gi)).sum()) else gtone   # a mostly-covered part takes the body's tone
    tone[m] = 0.5 * t + 0.5 * gtone
  fw = blur(fillp[..., None].repeat(3, -1).astype(np.float32), 12)
  tone = np.where(fw > 0.05, blur(tone, 12) / np.maximum(fw, 0.05), 0)   # defined a little past the fill too (feather below)
  syn = tone * (1 + 0.9 * dsyn)
  rep['tone'] = [round(float(x), 3) for x in gtone]
  out[fillp] = syn[fillp]
  # feather the real skin into the synthetic over ~FEATHER texels: the part border follows triangle rows, and a tone step
  # there drew a jagged line round the neck base and shoulders of every D body (walker/elder, 14 Dec)
  import os; FR = max(1.0, float(os.environ.get('FEATHER_PX', '10')) * S / 2048); fa = blur(fillp.astype(np.float32), FR)
  ring = ~fillp & covered & baked & (P != GN.index('head')) & (fw[..., 0] > 0.05)
  al = np.clip(2 * fa, 0, 1)[..., None]
  out[ring] = (al * syn + (1 - al) * out)[ring]; rep['feather_texels'] = int((ring & (al[..., 0] > 0.05)).sum())
  # soften the seam between real and synthetic skin
  blur = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255
  edge = np.asarray(Image.fromarray((fillp * 255).astype(np.uint8)).filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))) > 0
  out[edge & covered] = blur[edge & covered]
# fitted underclothes over the hips (plain woven fibre, darker than skin, with weave noise)
ur = np.array([int(x) for x in a.under_rgb.split(',')]) / 255.0
# underclothes must read as cloth, not skin: if their brightness is within 0.15 of the skin's, use undyed linen on
# dark skin and a dark weave on light skin (humans3 walker: brown briefs on dark skin read as bare)
lum = lambda c: float(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]); sk_t = np.median(out[skin], 0) if skin.sum() > 500 else np.median(out[onbody], 0)
if abs(lum(ur) - lum(sk_t)) < 0.15: ur = np.array([0.78, 0.74, 0.66]) if lum(sk_t) < 0.45 else np.array([0.2, 0.17, 0.15]); rep['under_rgb_auto'] = [round(float(x), 2) for x in ur]
hips = covered & (P == GN.index('hips'))
if a.mesh:
  import struct
  b = open(a.mesh, 'rb').read(); nj = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + nj]); bb = b[20 + nj + 8:]
  pr = max(j['meshes'][0]['primitives'], key=lambda q: j['accessors'][q['indices']]['count'])   # the skin: eye faces are their own primitive since 12 Dec (humans3f: [0] was the eyes)
  def acc(i, n):
    ac = j['accessors'][i]; bv = j['bufferViews'][ac['bufferView']]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[ac['componentType']]
    return np.frombuffer(bb, dt, ac['count'] * n, bv.get('byteOffset', 0) + ac.get('byteOffset', 0)).reshape(ac['count'], n) if n > 1 else np.frombuffer(bb, dt, ac['count'], bv.get('byteOffset', 0) + ac.get('byteOffset', 0))
  V = acc(pr['attributes']['POSITION'], 3).astype(np.float64); T = acc(pr['attributes']['TEXCOORD_0'], 2).astype(np.float64)
  F = acc(pr['indices'], 1).reshape(-1, 3)
  # per-texel rest position: triangle id raster + barycentric weights (glTF UV v points down, as the texture rows)
  tid = Image.new('I', (S, S), 0); dt_ = ImageDraw.Draw(tid)
  for k, f in enumerate(F): dt_.polygon([(T[i, 0] * S, T[i, 1] * S) for i in f], fill=k + 1)
  tid = np.asarray(tid).astype(np.int64) - 1; ys, xs = np.nonzero(tid >= 0); f = F[tid[ys, xs]]
  q = np.stack([(xs + 0.5) / S, (ys + 0.5) / S], 1); A_, B_, C_ = T[f[:, 0]], T[f[:, 1]], T[f[:, 2]]
  v0, v1, v2 = B_ - A_, C_ - A_, q - A_; den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]; den[np.abs(den) < 1e-12] = 1e-12
  l1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den; l2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
  l1, l2 = l1.clip(0, 1), l2.clip(0, 1); l0 = (1 - l1 - l2).clip(0, 1); sw = l0 + l1 + l2; l0, l1, l2 = l0 / sw, l1 / sw, l2 / sw   # texels just outside a triangle (edge raster): renormalise, else 1.8x positions (specks of skin in the cloth)
  X3 = np.full((S, S, 3), np.nan); X3[ys, xs] = l0[:, None] * V[f[:, 0]] + l1[:, None] * V[f[:, 1]] + l2[:, None] * V[f[:, 2]]
  # (12 Dec: gusset starts 1% H below the crotch; the old +1.2% left a skin gap between the legs)
  # glTF: +Y up, +X the body's left, -Z its back. Briefs: waist line level, leg openings rise from the crotch to the
  # hip side, the back sits a little lower than the front
  H = V[:, 1].max() - V[:, 1].min(); y0 = V[:, 1].min()
  pv = (P == GN.index('hips')) & ~np.isnan(X3[..., 0]); cr = np.percentile(X3[pv][:, 1], 1)   # crotch height
  hw = np.percentile(np.abs(X3[pv][:, 0]), 98)   # hip half width
  top = cr + 0.085 * H; side = top - 0.035 * H
  ax = np.abs(np.nan_to_num(X3[..., 0])); yy = np.nan_to_num(X3[..., 1], nan=-9); back = np.nan_to_num(X3[..., 2]) < np.median(X3[pv][:, 2])
  leg = cr - 0.01 * H + (side - cr + 0.01 * H) * (ax / hw).clip(0, 1) ** 1.3 - np.where(back, 0.012 * H, 0)
  trunkish = np.isin(P, [GN.index(g) for g in ('hips', 'thigh', 'torso')])
  hips = covered & trunkish & (yy < top) & (yy > leg) & (ax < 1.15 * hw)
  if a.top:   # fitted top band for women and girls (base layer: no bare chest), bust band from under-bust to the armpit line
    ty0, ty1 = y0 + 0.655 * H, y0 + 0.765 * H
    band = covered & np.isin(P, [GN.index('torso')]) & (yy > ty0) & (yy < ty1) & (ax < 1.25 * hw)
    hips = hips | band; rep['top_band_m'] = [round(0.655 * H, 3), round(0.765 * H, 3)]
  m8 = Image.fromarray((hips * 255).astype(np.uint8))   # tidy the cut edge (one-texel teeth where triangle rows meet the line)
  hips = (np.asarray(m8.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))) > 0) & onbody
  rep['under_cut'] = '3d'; rep['under_top_m'] = round(float(top - y0), 3); rep['crotch_m'] = round(float(cr - y0), 3)
n = rng.normal(0, 0.035, im.shape[:2]); n = np.asarray(Image.fromarray(((n + 0.5) * 255).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32) / 255 - 0.5
out[hips] = (ur[None] * (1 + 1.6 * n[hips][:, None])).clip(0, 1)
if a.mesh:   # scan hair baked on the scalp: one even dark hair tone (12 Dec: the scan's grey highlight streaks showed through
  # gaps in the hair cards as a bright bald wedge). Head texels high on the skull that are not skin.
  hdm = (P == GN.index('head')) & ~np.isnan(X3[..., 0]); ytop = np.nanmax(X3[hdm][:, 1]) if hdm.any() else 9
  scalp = hdm & (yy > ytop - 0.09 * H / 1.75) & ~skin & baked
  if scalp.sum() > 500:
    hc = np.percentile(out[scalp], 30, axis=0)
    # 13 Dec: a per-texel ~skin test left a toothed hairline (triangle teeth read as a jagged fringe on the forehead):
    # close + open the mask, then blend the hair tone in over a soft ~3 texel edge
    m8 = Image.fromarray((scalp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))
    al = np.asarray(m8.filter(ImageFilter.GaussianBlur(2.0))).astype(np.float32)[..., None] / 255 * (hdm & baked)[..., None]
    out = out * (1 - al) + (hc[None, None] * (1 + 0.8 * n[..., None])).clip(0, 1) * al; rep['scalp_hair_px'] = int(scalp.sum())
rep['hips_share'] = float(hips.sum() / max(1, covered.sum()))
Image.fromarray((hips * 255).astype(np.uint8)).save(a.out.replace('.png', '_under.png'))   # cloth mask for skin_detail.py (no pores on cloth)
# bleed the body colours past the UV island edges (the bake margin kept old clothing colours there; mip levels and
# seams would show them as coloured outlines)
# (humans2: the 3 texels at every island edge came out ~10% lighter than the skin inside, a pale outline at seams;
# so the bleed starts 3 texels INSIDE the edge and overwrites the edge ring too)
inner = np.asarray(Image.fromarray((onbody * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))) > 0
mk = inner.astype(np.float32)[..., None]; cur = out * mk
for _ in range(14):
  pad = np.pad(cur, ((1, 1), (1, 1), (0, 0))); pm = np.pad(mk, ((1, 1), (1, 1), (0, 0)))
  acc = sum(pad[1 + dy:1 + dy + S, 1 + dx:1 + dx + S] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
  cnt = sum(pm[1 + dy:1 + dy + S, 1 + dx:1 + dx + S] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
  grow = (mk[..., 0] == 0) & (cnt[..., 0] > 0)
  cur[grow] = acc[grow] / cnt[grow]; mk[grow] = 1
out = np.where(inner[..., None], out, cur)
Image.fromarray((out.clip(0, 1) * 255).astype(np.uint8)).save(a.out)
Image.fromarray(np.where(P == 255, 255, P * 20).astype(np.uint8)).save(a.out.replace('.png', '_parts.png'))   # 20 per part, 255 = not on the body
if a.json: json.dump(rep, open(a.json, 'w'), indent=1)
print('SKIN_FILL', a.out, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rep.items() if k != 'skin_chroma'}))
# where the scan shows CLOTH (baked, not skin, not head/hands): hybrid/scan_wear.py cuts the person's own clothes from
# the scan as a garment layer over the filled body (15 Dec)
_cl = baked & onbody & ~skin & ~np.isin(P, [GN.index('head'), GN.index('hand')])
_hairy = _cl & (X[..., 0] < 0.6 * Lm) & (np.abs(X[..., 1] - 1 / 3) + np.abs(X[..., 2] - 1 / 3) < 0.08)   # dark + grey-ish: hair lying on the clothes = unknown (128)
# dark grey CLOTHES (walker's black sweater + jeans, 16 Dec) also pass the hair test: when 'hair on cloth' would cover
# most of the clothes it is the garment's own colour -> cloth. Texels the scan never saw (hidden under crossed hands or
# arms) are unknown (128) too, not skin: they used to cut holes in the garment where the hands were.
if _hairy.sum() > 0.5 * max(1, _cl.sum()): rep['hairy_is_cloth'] = True; _hairy = np.zeros_like(_hairy)
_unseen = onbody & ~baked & ~np.isin(P, [GN.index(g) for g in ('head', 'hand', 'foot', 'forearm')])
Image.fromarray(np.where(_hairy | _unseen, 128, _cl * 255).astype(np.uint8)).save(a.out.replace('.png', '_cloth.png'))
