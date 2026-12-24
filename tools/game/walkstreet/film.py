"""The animated-film look for a tiled photo: calmer colour, softer grit, rounder stones. Everything still comes from the photo, so it stays real.
    from film import film ;  colour, height = film(colour, height, metres, kind)
or  python3 film.py colour.jpg height.png metres kind out_colour.jpg out_height.png [out_normal.png depth_in_metres]
colour = linear light, any scale, tiles without a seam; height = 0..1; metres = how wide one tile is; kind = a row of KIND."""
import sys, numpy as np, cv2
# grit: how much of the photo's finest detail stays; blot: how much of its big light and dark patches stays; flat: contrast between stones or boards; sat: colour; round_: how wide an edge is rounded, in metres; hollow: how much darker joints are
KIND = {
    'brick':   dict(fine=.006, grit=.70, blot=.25, flat=.62, sat=.62, round_=.008, hollow=.75),
    'stone':   dict(fine=.008, grit=.70, blot=.30, flat=.70, sat=.60, round_=.012, hollow=.60),
    'slab':    dict(fine=.012, grit=.60, blot=.30, flat=.50, sat=.45, round_=.010, hollow=.50),   # speckled natural stone and cement
    'paint':   dict(fine=.006, grit=.35, blot=.30, flat=.40, sat=.60, round_=.004, hollow=.25),
    'cobble':  dict(fine=.007, grit=.70, blot=.15, flat=.75, sat=.45, round_=.014, hollow=1.0),
    'plaster': dict(fine=.010, grit=.70, blot=.35, flat=.55, sat=.60, round_=.007, hollow=.45),
    'tiles':   dict(fine=.008, grit=.60, blot=.35, flat=.70, sat=.75, round_=.012, hollow=.60),
    'wood':    dict(fine=.004, grit=.60, blot=.40, flat=.65, sat=.70, round_=.005, hollow=.45),
    'metal':   dict(fine=.004, grit=.40, blot=.50, flat=.60, sat=.70, round_=.004, hollow=.25),
    'earth':   dict(fine=.012, grit=.70, blot=.30, flat=.65, sat=.70, round_=.012, hollow=.40),
}
def wide(a, s):  # a blur that comes round at the edge; wide ones at a quarter of the size
    if s > 12 and a.shape[0] >= 512: q = max(1, int(s // 6)); q = 2 ** int(np.log2(q)); return cv2.resize(wide(cv2.resize(a, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA), s / q), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
    p = min(int(s * 3) + 2, min(a.shape[:2]) - 1); return cv2.GaussianBlur(cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_WRAP), (0, 0), s)[p:-p, p:-p]
def calm(a, px, rounds=3):  # takes grit away and leaves edges standing: each round looks at its neighbours of the same brightness
    r = max(px, 1.); p = int(r * 3) + 3; b = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_WRAP)
    for _ in range(rounds): b = cv2.bilateralFilter(b, int(r * 2) * 2 + 1, .3, r)
    return b[p:-p, p:-p]
def film(c, h, metres, kind):
    k = KIND[kind]; N = c.shape[0]; dot = N / metres; m0 = c.mean((0, 1)); l = np.log(np.clip(c / m0, .02, 20)).astype('f4'); h = h.astype('f4')
    g = l.mean(2, keepdims=True); hue = l - g; soft = calm(l, k['fine'] * dot)                             # in stops, so light and dark are treated alike
    fine = np.clip(g - soft.mean(2, keepdims=True), -.5, .5); big = wide(soft.mean(2), .3 * dot)[..., None]; mid = soft.mean(2, keepdims=True) - big
    hue = wide(soft - soft.mean(2, keepdims=True), 1.2)
    hh = .45 * wide(h, max(.6, k['round_'] * .3 * dot)) + .55 * wide(h, k['round_'] * .8 * dot); hh = (hh - hh.min()) / max(np.ptp(hh), 1e-6); lo, hi = np.percentile(hh, (1, 99)); hh = np.clip((hh - lo) / (hi - lo + 1e-6), 0, 1)
    joint = hh - wide(hh, .07 * dot); o = k['blot'] * big + k['flat'] * mid + k['grit'] * fine + k['sat'] * hue + (np.clip(joint, -.5, .25) * 2 * k['hollow'])[..., None]
    o = np.exp(o); o = o / o.mean((0, 1)) * m0; return o.astype('f4'), (.12 * h + .88 * hh).astype('f4')
if __name__ == '__main__':
    from PIL import Image
    a, b, metres, kind, oc, oh = sys.argv[1:7]; c = (np.asarray(Image.open(a).convert('RGB'), 'f4') / 255) ** 2.2; h = np.asarray(Image.open(b).resize(c.shape[1::-1]), 'f4'); h = h[..., 0] if h.ndim == 3 else h; h = (h - h.min()) / np.ptp(h)
    c, h = film(c, h, float(metres), kind); Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255 + .5).astype('u1')).save(oc, quality=92); Image.fromarray((h * 255 + .5).astype('u1')).save(oh)
    if len(sys.argv) > 8:
        d = float(sys.argv[8]) * c.shape[0] / float(metres); x = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * d / 2; y = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * d / 2; n = np.dstack([-x, y, np.ones_like(x)]); n /= np.linalg.norm(n, axis=2, keepdims=True); Image.fromarray(((n * .5 + .5) * 255 + .5).astype('u1')).save(sys.argv[7])
