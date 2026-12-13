# Coat colour + fur grain for image-to-3D animals (owner gap sheet 12 Dec, red deer: "coat too pale and smooth").
# Image-to-3D textures come out pale, yellow-grey and smeared (red deer albedo mean ~ sRGB 150,125,90 where a real
# summer stag is a rich red-brown). Two fixes, both on the base-colour texture:
#  1. colour: the coat's mean colour moves to the species' real coat colour (species.json body.coat.srgb, from field
#     guides) in Lab, keeping the texture's own variation (mane, rump patch, darker legs). Only the coat moves: texels
#     far from the dominant colour cluster (antlers, horns, hooves, eyes) keep theirs.
#  2. fur grain: short hair strokes (random-orientation line-integral noise, ~2-4 texels wide at 2k) darken the albedo
#     between hairs and go into the normal map, so the coat reads as hair instead of suede under a low sun.
# Gate: coat_check() measures the coat mean against the target (dE) and the grain contrast; quad_rig records both.
import numpy as np

def srgb2lin(c): c = np.asarray(c, np.float64); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]); _W = np.array([0.95047, 1.0, 1.08883])
def srgb2lab(s):
  x = srgb2lin(s) @ _M.T / _W; f = np.where(x > 216 / 24389, np.cbrt(x), (24389 / 27 * x + 16) / 116)
  return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def lab2srgb(L):
  fy = (L[..., 0] + 16) / 116; fx = fy + L[..., 1] / 500; fz = fy - L[..., 2] / 200; f = np.stack([fx, fy, fz], -1)
  x = np.where(f ** 3 > 216 / 24389, f ** 3, (116 * f - 16) / (24389 / 27)) * _W
  return lin2srgb(x @ np.linalg.inv(_M).T)

def coat_mask(lab, rng):
  """Soft weight per texel: how much it belongs to the dominant coat colour cluster (k-means k=3 on Lab)."""
  X = lab.reshape(-1, 3); S = X[rng.choice(len(X), min(len(X), 60000), replace=False)]
  C = S[rng.choice(len(S), 3, replace=False)].copy()
  for _ in range(15):
    d = ((S[:, None] - C[None]) ** 2).sum(-1); lab_ = d.argmin(1)
    for k in range(3):
      if (lab_ == k).any(): C[k] = S[lab_ == k].mean(0)
  cnt = np.bincount(lab_, minlength=3); k0 = int(cnt.argmax()); spread = float(np.sqrt(((S[lab_ == k0] - C[k0]) ** 2).sum(1)).mean())
  d0 = np.sqrt(((X - C[k0]) ** 2).sum(1)); w = np.clip(1.5 - d0 / spread, 0, 1)   # full weight inside half a spread, none past 1.5 (pale patches and antlers turned pink at 3)
  return w.reshape(lab.shape[:-1]), C[k0], float(cnt[k0] / cnt.sum())

def grain(h, w, rng, width=3.0, length=9, contrast=0.16):
  """Hair-stroke noise in [-1, 1]: white noise smeared along a random direction per 48-texel cell."""
  n = rng.standard_normal((h, w)).astype(np.float32)
  try:
    from scipy.ndimage import gaussian_filter; n = gaussian_filter(n, width / 3.0)
  except Exception:   # pod Blender has no scipy (13 Dec): separable gaussian in numpy, same sigma
    sg = width / 3.0; r = max(1, int(3 * sg)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sg) ** 2); k /= k.sum()
    for ax in (0, 1): n = sum(k[i] * np.roll(n, i - r, axis=ax) for i in range(2 * r + 1))
    n = n.astype(np.float32)
  cs = 48; th = rng.uniform(0, np.pi, ((h + cs - 1) // cs, (w + cs - 1) // cs)); th = np.kron(th, np.ones((cs, cs)))[:h, :w]
  dx, dy = np.cos(th), np.sin(th); yy, xx = np.mgrid[0:h, 0:w]; acc = np.zeros_like(n)
  for t in range(-length, length + 1):
    acc += n[np.clip((yy + t * dy).astype(int), 0, h - 1), np.clip((xx + t * dx).astype(int), 0, w - 1)]
  acc /= acc.std() + 1e-6; return np.clip(acc / 2.5, -1, 1) * contrast

def recolour_mask(rgb, mask, target_srgb, seed=7, grain_c=0.16, l_keep=0.6, l_cap=None):
  """Coat texels (mask: 0..1 per texel, from the mesh: not antlers, horns, hooves) take the real coat's hue and mean
  lightness; their own lightness variation is kept at l_keep (markings, shading baked by image-to-3D, pale smears
  shrink) and their chroma follows the target, scaled by sqrt of their own relative chroma."""
  rng = np.random.default_rng(seed); lab = srgb2lab(rgb); tgt = srgb2lab(np.array(target_srgb, np.float64) / 255.0)
  m = mask > 0.5; cen = lab[m].mean(0) if m.any() else lab.reshape(-1, 3).mean(0)
  C = np.hypot(lab[..., 1], lab[..., 2]); Cm = float(np.median(C[m])) if m.any() else float(C.mean()) + 1e-6
  tC = np.hypot(tgt[1], tgt[2]); th = np.arctan2(tgt[2], tgt[1])
  newC = tC * np.sqrt(np.clip(C / max(Cm, 1e-6), 0.25, 4.0)); newL = tgt[0] + (lab[..., 0] - cen[0]) * l_keep
  if l_cap is not None: newL = np.minimum(newL, tgt[0] + float(l_cap))   # pale smears (goat's white muzzle blob, 13 Dec) no lighter than coat + l_cap
  g = grain(*rgb.shape[:2], rng=rng, contrast=grain_c) if grain_c > 0 else np.zeros(rgb.shape[:2], np.float32)
  newL = newL * (1 + g)
  out = lab.copy(); w = mask
  out[..., 0] = lab[..., 0] * (1 - w) + newL * w; out[..., 1] = lab[..., 1] * (1 - w) + newC * np.cos(th) * w; out[..., 2] = lab[..., 2] * (1 - w) + newC * np.sin(th) * w
  new = lab2srgb(out); after = srgb2lab(new)[m].mean(0) if m.any() else tgt
  st = {'coat_share': round(float(m.mean()), 3), 'coat_lab_before': [round(float(x), 1) for x in cen], 'coat_lab_after': [round(float(x), 1) for x in after],
        'target_lab': [round(float(x), 1) for x in tgt], 'dE_before': round(float(np.linalg.norm(cen - tgt)), 1), 'dE_after': round(float(np.linalg.norm(after - tgt)), 1),
        'L_std_before': round(float(lab[..., 0][m].std()), 1) if m.any() else None, 'L_std_after': round(float(srgb2lab(new)[..., 0][m].std()), 1) if m.any() else None}
  return new.astype(np.float32), (g * w).astype(np.float32), st

def uv_mask(body, keep_face, size):
  """Rasterise the UV triangles of faces keep_face(face centre)->True into a size x size mask (1 = coat)."""
  try: from PIL import Image, ImageDraw
  except ImportError: return _uv_mask_np(body, keep_face, size)   # pods' Blender python has no PIL (12 Dec p49: every coat failed)
  me = body.data; uvl = me.uv_layers.active
  if uvl is None: return None
  uv = np.zeros(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
  ctr = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', ctr); ctr = ctr.reshape(-1, 3)
  ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
  keep = keep_face(ctr); W_, H_ = size
  out = []
  for val, sel in ((255, keep), (0, ~keep)):   # coat first, then the kept parts drawn over it (shared texels stay theirs)
    out.append((val, np.where(sel)[0]))
  im = Image.new('L', (W_, H_), 0); dr = ImageDraw.Draw(im)
  for val, idx in out:
    for f in idx:
      p = uv[ls[f]:ls[f] + lt[f]]; dr.polygon([(float(a) * W_, (1 - float(b)) * H_) for a, b in p], fill=val)
  from PIL import ImageFilter
  im = im.filter(ImageFilter.GaussianBlur(1.5))
  return np.asarray(im, np.float32)[::-1] / 255.0   # Blender pixel rows start at the bottom

def _uv_mask_np(body, keep_face, size):
  # numpy-only twin of uv_mask: barycentric fill of each UV triangle (fan of each face), then a 3x3 box blur twice
  me = body.data; uvl = me.uv_layers.active
  if uvl is None: return None
  uv = np.zeros(len(me.loops) * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
  ctr = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', ctr); ctr = ctr.reshape(-1, 3)
  ls = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
  keep = keep_face(ctr); W_, H_ = size; M = np.zeros((H_, W_), np.float32)
  for val, sel in ((1.0, keep), (0.0, ~keep)):
    for f in np.where(sel)[0]:
      p = uv[ls[f]:ls[f] + lt[f]] * np.array([W_, H_]); p[:, 1] = H_ - p[:, 1]   # image rows from the top, like PIL
      for k in range(1, len(p) - 1):
        a, b, c = p[0], p[k], p[k + 1]
        x0, x1 = int(max(0, np.floor(min(a[0], b[0], c[0])))), int(min(W_ - 1, np.ceil(max(a[0], b[0], c[0]))))
        y0, y1 = int(max(0, np.floor(min(a[1], b[1], c[1])))), int(min(H_ - 1, np.ceil(max(a[1], b[1], c[1]))))
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d; l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
        # half a pixel of slack on each edge (PIL fills the outline too; sub-pixel atlas triangles would vanish)
        e1 = 0.71 * np.hypot(*(b - c)) / abs(d); e2 = 0.71 * np.hypot(*(c - a)) / abs(d); e3 = 0.71 * np.hypot(*(a - b)) / abs(d)
        ins = (l1 >= -e1) & (l2 >= -e2) & (1 - l1 - l2 >= -e3)
        M[y0:y1 + 1, x0:x1 + 1][ins] = val
  for _ in range(2):
    P = np.pad(M, 1, mode='edge'); M = sum(P[i:i + H_, j:j + W_] for i in range(3) for j in range(3)) / 9.0
  return M[::-1]   # Blender pixel rows start at the bottom

def recolour(rgb, target_srgb, seed=7, chroma_k=1.0, grain_c=0.16):
  """rgb: float sRGB HxWx3 in [0,1]. Returns new rgb, height field for the normal map, and stats."""
  rng = np.random.default_rng(seed); lab = srgb2lab(rgb); w, cen, share = coat_mask(lab, rng)
  tgt = srgb2lab(np.array(target_srgb, np.float64) / 255.0)
  # shift the coat cluster's mean to the target; scale chroma around the new mean so a pale smear gets real saturation
  out = lab.copy(); d = tgt - cen
  # texels much lighter or darker than the coat (rump patch, belly, mane, legs) take the hue shift in proportion
  wl = w * np.clip(1.0 - np.abs(lab[..., 0] - cen[0]) / 25.0, 0.2, 1.0)
  out[..., 0] += w * d[0]; out[..., 1:] += wl[..., None] * d[1:]
  c_old = np.hypot(cen[1], cen[2]) + 1e-6; c_new = np.hypot(tgt[1], tgt[2]); k = np.clip(c_new / c_old, 0.5, 2.5) * chroma_k
  ab = out[..., 1:] - tgt[1:]; out[..., 1:] = tgt[1:] + ab * (1 + w[..., None] * (k - 1))
  g = grain(*rgb.shape[:2], rng=rng, contrast=grain_c) if grain_c > 0 else np.zeros(rgb.shape[:2], np.float32)
  out[..., 0] = out[..., 0] * (1 + w * g)   # hair strokes: darker between hairs, lighter tips, only on the coat
  new = lab2srgb(out)
  after = srgb2lab(new)[w > 0.8].mean(0) if (w > 0.8).any() else tgt
  st = {'coat_share': round(share, 3), 'coat_lab_before': [round(float(x), 1) for x in cen], 'coat_lab_after': [round(float(x), 1) for x in after],
        'target_lab': [round(float(x), 1) for x in tgt], 'dE_before': round(float(np.linalg.norm(cen - tgt)), 1), 'dE_after': round(float(np.linalg.norm(after - tgt)), 1)}
  return new.astype(np.float32), (g * w).astype(np.float32), st

def add_normal(nrm, height, strength=2.0):
  """nrm: tangent-space normal map HxWx3 in [0,1]; adds the grain height's slopes."""
  gy, gx = np.gradient(height.astype(np.float32)); n = nrm * 2 - 1
  n[..., 0] -= strength * gx; n[..., 1] -= strength * gy; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
  return (n * 0.5 + 0.5).astype(np.float32)

def apply_blender(body, coat, notes, keep_face=None):
  """Recolour the body's base-colour image in place (and its normal map, if any). coat = species body.coat."""
  import bpy
  mats = [m for m in body.data.materials if m and m.use_nodes]
  for m in mats:
    bs = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not bs or not bs.inputs['Base Color'].is_linked: continue
    src = bs.inputs['Base Color'].links[0].from_node
    while src.type != 'TEX_IMAGE' and src.inputs and any(i.is_linked for i in src.inputs):
      src = next(i for i in src.inputs if i.is_linked).links[0].from_node
    if src.type != 'TEX_IMAGE' or not src.image: continue
    im = src.image; W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4)
    lin = im.colorspace_settings.name != 'sRGB'
    rgb = lin2srgb(px[..., :3]) if lin else px[..., :3]
    mk = uv_mask(body, keep_face, (W_, H_)) if keep_face is not None else None
    if mk is not None: new, hgt, st = recolour_mask(rgb, mk, coat['srgb'], grain_c=float(coat.get('grain', 0.16)), l_keep=float(coat.get('l_keep', 0.6)), l_cap=coat.get('l_cap'))
    else: new, hgt, st = recolour(rgb, coat['srgb'], grain_c=float(coat.get('grain', 0.16)))
    px[..., :3] = srgb2lin(new) if lin else new; im.pixels[:] = px.ravel(); im.pack() if im.packed_file else None
    nm = bs.inputs['Normal'].links[0].from_node if bs.inputs['Normal'].is_linked else None
    if nm is not None and nm.type == 'NORMAL_MAP' and nm.inputs['Color'].is_linked:
      ni = nm.inputs['Color'].links[0].from_node
      if ni.type == 'TEX_IMAGE' and ni.image and tuple(ni.image.size) == (W_, H_):
        q = np.array(ni.image.pixels[:], np.float32).reshape(H_, W_, 4); q[..., :3] = add_normal(q[..., :3], hgt * 8.0); ni.image.pixels[:] = q.ravel(); ni.image.pack() if ni.image.packed_file else None
        st['grain_normal'] = True
    notes['coat'] = st; return st
  notes['coat'] = {'skipped': 'no base-colour image'}; return None
