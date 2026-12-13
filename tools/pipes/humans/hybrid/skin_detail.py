# Skin micro-detail for MakeHuman-UV bodies (B and D): owner review 12 Dec "waxy skin" + flat Specular/Roughness 0.5 with
# no normal map. Writes a tangent-space normal map (fine relief + pores, denser on the face) and a glTF
# metallicRoughness map (G = roughness by region: oilier T-zone/face, drier hands/feet, cloth over the hips) on the
# MakeHuman UV layout, from skin_fill's part raster. Pure numpy/PIL, CPU, seconds.
#   python3 skin_detail.py PARTS.png OUT_PREFIX [--size 2048] [--strength 1.0] [--seed 7]  -> OUT_PREFIX_n.png, _r.png
# PARTS.png = skin_fill.py's *_parts.png (20 per part: head 0, neck 20, torso 40, hips 60, upperarm 80, forearm 100,
# hand 120, thigh 140, calf 160, foot 180; 255 off the body). Texel ~1.5 mm at 2k, so pores are 1-2 texel dimples.
import argparse, json
import numpy as np
from PIL import Image, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument('parts'); ap.add_argument('out'); ap.add_argument('--size', type=int, default=2048)
ap.add_argument('--under', help="skin_fill's *_under.png: underclothes get a fine weave and cloth roughness, no pores"); ap.add_argument('--strength', type=float, default=1.0); ap.add_argument('--albedo', help='the albedo: baked scan HAIR on the head (dark texels) gets hair roughness, no pores (12 Dec: it read as a glossy bald wedge below the card hairline)'); ap.add_argument('--height', help="b_albedo.py's *_height.png (0.5 = flat): wrinkles added to the relief"); ap.add_argument('--seed', type=int, default=7); a = ap.parse_args()
S = a.size; rng = np.random.default_rng(a.seed)
P = np.asarray(Image.open(a.parts).convert('L').resize((S, S), Image.NEAREST)).astype(np.int32)
# spread part ids a few texels past the islands so mip/bilinear lookups at seams read the right region
pim = Image.fromarray(np.where(P == 255, 0, P + 1).astype(np.uint8))
for _ in range(3): pim = Image.fromarray(np.maximum(np.asarray(pim), np.asarray(pim.filter(ImageFilter.MaxFilter(5)))))
G = np.asarray(pim).astype(np.int32) - 1; G = np.where(G < 0, 40, G) // 20   # off-body -> torso values
_f = np.fft.fftfreq(S)
def blur(x, s):   # gaussian by FFT (wraps at the edges: fine for noise; PIL cannot blur float images)
  g = np.exp(-2 * (np.pi * s) ** 2 * (_f[:, None] ** 2 + _f[None, :] ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(x) * g)).astype(np.float32)
def noise(s): n = blur(rng.standard_normal((S, S)), s); return n / (n.std() + 1e-8)
h = 0.55 * noise(0.8) + 0.35 * noise(2.0) + 0.25 * noise(5.0)          # fine relief, crease-like at the larger scale
dens = np.choose(np.clip(G, 0, 9), [0.06, 0.03, 0.025, 0.02, 0.02, 0.02, 0.015, 0.02, 0.02, 0.015])   # pores per texel
pores = (rng.random((S, S)) < dens).astype(np.float32); h -= 2.2 * blur(pores, 0.7) / (blur(pores, 0.7).max() + 1e-8)
amp = np.choose(np.clip(G, 0, 9), [0.8, 0.7, 0.55, 0.5, 0.75, 0.85, 1.3, 0.75, 0.85, 1.2]) * a.strength
h = h * amp
if a.height:   # wrinkles (age): grooves deeper than pores; blur 1 texel so they shade as soft folds, not cuts
  W_ = np.asarray(Image.open(a.height).convert('L').resize((S, S), Image.BILINEAR)).astype(np.float32) / 255 - 0.5
  h = h + 20.0 * blur(W_, 0.8)
U = None
if a.under:
  U = np.asarray(Image.open(a.under).convert('L').resize((S, S), Image.NEAREST)) > 127
  wv = 0.5 * (np.sin(np.arange(S) * 2.2)[None, :] + np.sin(np.arange(S) * 2.2)[:, None])   # knit/weave ridges
  h = np.where(U, 0.35 * wv + 0.2 * noise(1.0), h)
gy, gx = np.gradient(h); k = 0.07
n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(a.out + '_n.png')
base = np.choose(np.clip(G, 0, 9), [0.47, 0.58, 0.62, 0.74, 0.6, 0.6, 0.62, 0.6, 0.6, 0.64])   # hips = underclothes
v, u = np.mgrid[0:S, 0:S]
r = base + 0.04 * noise(6.0) - 0.06 * np.clip(-h, 0, 2) * 0   # (pores do not change gloss at this texel size)
r = np.clip(r, 0.3, 0.9)
if U is not None: r = np.where(U, 0.82, r)
if a.albedo:
  Al = np.asarray(Image.open(a.albedo).convert('L').resize((S, S), Image.BILINEAR)).astype(np.float32) / 255
  hd = (G == 0) & (P != 255); med = np.median(Al[hd]) if hd.any() else 0.5
  HR = hd & (Al < 0.55 * med); HRb = blur(HR.astype(np.float32), 1.5) > 0.3
  r = np.where(HRb, 0.85, r)
  print('SKIN_DETAIL hair_texels', int(HRb.sum()))
rm = np.zeros((S, S, 3), np.uint8); rm[..., 0] = 255; rm[..., 1] = (r * 255).round(); rm[..., 2] = 0   # R occlusion 1, G rough, B metal 0
Image.fromarray(rm).save(a.out + '_r.png')
rep = {'size': S, 'normal_tilt_deg_p95': round(float(np.degrees(np.arccos(np.percentile(n[..., 2], 5)))), 1),
       'rough_mean_face': round(float(r[G == 0].mean()), 3) if (G == 0).any() else None, 'rough_mean_all': round(float(r.mean()), 3)}
print('SKIN_DETAIL', a.out, json.dumps(rep))
