"""The baked light on the sill of Bram's window, where the wooden box and the broken bowl stood: their dark places go, and the soft dark under the basket,
the plaited loaf and the two rolls comes in. python sill_light.py light_ground.webp (once after every new bake of the bakery)"""
import sys, numpy as np; from PIL import Image
f = sys.argv[1]; a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32); W = a.shape[1]; X = lambda s: (.6105 + (s - 10.0502) * .036853) * W; Y = lambda w: (.9764 + (7.4732 - w) * .036894) * W
def clear(s0, s1, w0, w1):
    x0, x1 = int(X(s0)), int(np.ceil(X(s1))); y0, y1 = int(Y(w1)), int(np.ceil(Y(w0))); k = np.linspace(0, 1, x1 - x0 + 1)[None, :, None]; L = a[y0:y1, x0 - 3:x0].mean(1, keepdims=True); R = a[y0:y1, x1 + 1:x1 + 4].mean(1, keepdims=True); a[y0:y1, x0:x1 + 1] = L * (1 - k) + R * k
def under(s, w, rs, rw, dark=.05, soft=.05):  # an ellipse that sees nothing, its edge as soft as the thing is high at its foot
    yy, xx = np.mgrid[int(Y(7.4732)):int(np.ceil(Y(7.007))), int(X(s - rs - .3)):int(X(s + rs + .3))]; S = 10.0502 + ((xx + .5) / W - .6105) / .036853; Z = 7.4732 - ((yy + .5) / W - .9764) / .036894; d = (np.hypot((S - s) / rs, (Z - w) / rw) - 1) * min(rs, rw); k = np.clip((d + .012) / soft, 0, 1); k = k * k * (3 - 2 * k); g = (dark + (1 - dark) * k) ** (1 / 3); a[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1] *= g[..., None]
clear(10.24, 10.79, 7.0, 7.49); clear(12.44, 12.86, 7.03, 7.45)
under(10.503, 7.23, .155, .205, soft=.09); under(12.655, 7.27, .165, .07, soft=.045); under(12.56, 7.115, .036, .034, soft=.03); under(12.67, 7.12, .036, .034, soft=.03)
Image.fromarray(a.round().clip(0, 255).astype(np.uint8)).save(f, quality=88, method=6)
