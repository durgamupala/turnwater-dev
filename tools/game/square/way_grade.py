# Haze, smoke, sky and grade for way.py's two pictures: python3 way_grade.py <base> <out base> [width]
import sys, json, numpy as np; from PIL import Image, ImageFilter
base, out = sys.argv[1:3]; J = json.load(open(base + '.json')); rnd = np.random.RandomState(5)
def load(n): im = np.asarray(Image.open(f'{base}_{n}.png'), np.float32) / 255; z = np.load(f'{base}_{n}.npy'); return im[..., :3], im[..., 3], z if z.ndim == 2 else z[..., 0]
near, na, nz = load('near'); far, fa, fz = load('far'); H, W = na.shape; Y, X = np.mgrid[0:H, 0:W].astype(np.float32); X /= W; Y /= H; gx, gy = J['gate']; asp = W / H
def fbm(sx, sy, o=5, seed=0):   # cloud: noise on noise, stretched sideways
    r = np.random.RandomState(seed); q = np.zeros((H, W), np.float32); a = 1; t = 0
    for i in range(o): n = r.rand(max(2, int(sy * 2 ** i)) + 2, max(2, int(sx * 2 ** i)) + 2).astype(np.float32); q += a * np.asarray(Image.fromarray(n).resize((W, H), Image.BICUBIC)); t += a; a *= .55
    return np.clip((q / t - .5) * 2.6 + .5, 0, 1)
mix = lambda a, b, k: a * (1 - k[..., None]) + np.asarray(b, np.float32) * k[..., None]; sm = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
glow = np.exp(-(((X - gx) * asp / .30) ** 2 + ((Y - gy) / .22) ** 2)); GOLD, DUST, DEEP = (.80, .60, .36), (.47, .39, .31), (.17, .165, .18)
# the sky: deep above, dusty gold low down over the city, torn cloud
sky = mix(np.broadcast_to(np.array(DEEP, np.float32), (H, W, 3)), DUST, sm(Y, .0, .5)); c = fbm(3, 7, 6, 1); sky = sky * (.72 + .56 * c[..., None]); sky = mix(sky, GOLD, glow * .55 * (.5 + .5 * c))
# the city: soft in its own smoke, darkest at the top so the outline stands
f = np.clip(.44 + .30 * sm(Y, .25, gy + .02) + .0006 * (fz - 330), 0, .86) * (.66 + .4 * fbm(4, 5, 5, 2)) * np.where(fz < 326, .45, 1); lit = np.clip((far[..., 0] - .55) / .25, 0, 1); city = far ** 1.15 * .8; city = mix(city, mix(np.broadcast_to(np.array(DUST, np.float32) * .92, (H, W, 3)), GOLD, glow * .7), np.clip(f, 0, .88) * (1 - .7 * lit))
sky = mix(sky, (.25, .20, .15), sm(Y, gy + .06, gy + .11)); city = mix(city, (.25, .20, .15), sm(Y, gy + .05, gy + .11)); im = sky * (1 - fa[..., None]) + city * fa[..., None]
for i, (cx, cy) in enumerate(J['chimneys']):   # smoke from the chimneys, drifting right
    h = np.clip((cy - Y) / .26, 0, 1); w = .004 + .035 * h; mid = cx + .10 * h ** 1.4 + .012 * np.sin(Y * 60 + i * 2) * h; k = np.exp(-((X - mid) / w) ** 2) * (Y < cy) * (1 - h) ** 1.2 * (.35 + .9 * fbm(9, 12, 4, 20 + i)); im = mix(im, (.24, .215, .20), np.clip(k * .62, 0, .8))
for x0, a, w in ((.30, -.30, .018), (.86, .34, .016)):   # two searchlights
    t = np.clip((.44 - Y) / .44, 0, 1); k = np.exp(-(((X - x0 - a * t * .55) / (w * (.35 + 2.2 * t))) ** 2)) * (Y < .44) * (1 - t) ** .8; im = mix(im, (.95, .86, .68), k * .17)
low = np.exp(-((Y - gy - .05) / .045) ** 2) * (.35 + .75 * fbm(4, 9, 5, 3)); im = mix(im, mix(np.broadcast_to(np.array(DUST, np.float32) * 1.15, (H, W, 3)), GOLD, glow), np.clip(low * .72, 0, .85))   # the smoke of the guns along the crest
bloom = np.clip(im - .72, 0, 1) + far * (lit * fa)[..., None] * .7; b = sum(np.asarray(Image.fromarray((np.clip(bloom, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BICUBIC), np.float32) / 255 * k for r, k in ((W / 1200, .5), (W / 260, .6), (W / 90, .7))); im = 1 - (1 - im.clip(0, 1)) * (1 - (b * np.array((1, .74, .42), np.float32)).clip(0, 1))
# town and hill: the hill hazed towards the gate light, the town lifted
n = 1 - (1 - near) ** 1.12; n = n * n * (3 - 2 * n) * .6 + n * .4; k = .74 * (1 - np.exp(-np.maximum(0, nz - 45) / 150)); hz = mix(np.broadcast_to(np.array((.33, .285, .24), np.float32), (H, W, 3)), GOLD, glow * .62); n = mix(n, hz, k * (.8 + .35 * fbm(5, 8, 5, 4))); n = n * np.array((.95, .93, .92), np.float32)
for x, r, a in ((.335 + .115, .012, .9), (.665, .016, 1), (.74, .009, .7), (.49, .008, .6)):   # guns firing along the crest
    y = gy + .052; q = ((X - x) * asp) ** 2 + (Y - y) ** 2; im = 1 - (1 - im) * (1 - (np.exp(-q / r ** 2)[..., None] * a + np.exp(-q / (r * 4) ** 2)[..., None] * a * .4) * np.array((1, .55, .2), np.float32))
to = lambda a: (np.clip(a, 0, 1) * 255 + rnd.rand(H, W, 1)).clip(0, 255).astype(np.uint8)
Image.fromarray(to(im)).save(out + '_far.webp', quality=74, method=6); Image.fromarray(np.dstack([to(n), (na * 255).astype(np.uint8)])).save(out + '_near.webp', quality=66, method=6); Image.fromarray(to(n * na[..., None] + im * (1 - na[..., None]))).save(out + '.jpg', quality=92)
