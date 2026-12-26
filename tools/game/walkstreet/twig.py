"""A twig of real leaves for the trees and bushes of the yard: python3 twig.py FOLDER OUT.webp . FOLDER holds leaves_diff and leaves_alpha (1k) of island_tree_01 (Poly Haven, CC0).
Every leaf is a photographed one, turned, foreshortened and curled a little its own way, each throwing its own small shadow on those behind. The picture carries light and dark and the leaf's own hue; how green a plant is comes from its corners (Leaves in game/src/foot/yard.ts)."""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
D, OUT = sys.argv[1:3]; N = 1024; r = random.Random(12)
rgb = Image.open(D + '/island_tree_01__leaves_diff.jpg').convert('RGB'); a = np.asarray(Image.open(D + '/island_tree_01__leaves_alpha.jpg').convert('L')); lab, n = ndimage.label(a > 128); leaves = []
for i, s in enumerate(ndimage.find_objects(lab)):
    if (lab[s] == i + 1).sum() < 5000: continue
    m = Image.fromarray(((lab[s] == i + 1) * a[s]).astype('u1')); c = rgb.crop((s[1].start, s[0].start, s[1].stop, s[0].stop)); q = np.asarray(m); w = np.nonzero((q > 128).sum(1) > 14)[0]; box = (0, 0, c.width, w[-1] + 1); c = c.crop(box); c.putalpha(m.crop(box)); leaves.append(c)
print(len(leaves), 'leaves')
im = Image.new('RGBA', (N, N), (60, 74, 34, 0))
def put(x, y, ang, L, wide, light):
    """a leaf whose stalk is at x, y and whose point lies `L` away toward ang (0 = up, clockwise)"""
    global im
    f = r.choice(leaves); f = f.transpose(Image.FLIP_LEFT_RIGHT) if r.random() < .5 else f; h = int(L); w = max(6, int(h * f.width / f.height * wide)); f = f.resize((w, h), Image.LANCZOS); q = np.asarray(f).astype('f4').copy()
    u = np.linspace(-1, 1, w)[None, :, None]; fold = 1 + .22 * np.sign(u) * (1 if r.random() < .5 else -1) * np.minimum(1, abs(u) * 8); q[..., :3] = np.clip(q[..., :3] * fold * light, 0, 255)  # folded along its rib: one half takes the light
    big = Image.new('RGBA', (2 * h + 40,) * 2, (60, 74, 34, 0)); big.paste(Image.fromarray(q.astype('u1')), (h + 20 - w // 2, 20)); big = big.rotate(-math.degrees(ang), Image.BICUBIC); at = (int(x - h - 20), int(y - h - 20)); lay = Image.new('RGBA', (N, N), (60, 74, 34, 0)); lay.paste(big, at)
    A = lay.getchannel('A'); sh = A.filter(ImageFilter.GaussianBlur(9)); sh = Image.fromarray((np.roll(np.asarray(sh), (12, 7), (0, 1)) * .55).astype('u1')); dark = Image.new('RGBA', (N, N), (10, 14, 5, 255)); dark.putalpha(sh); keep = im.getchannel('A'); im2 = Image.alpha_composite(im, dark); im2.putalpha(keep); im = Image.alpha_composite(im2, lay)
def stem(P, w):
    d = ImageDraw.Draw(im); m = 40; pt = lambda t: ((1 - t) ** 2 * P[0][0] + 2 * t * (1 - t) * P[1][0] + t * t * P[2][0], (1 - t) ** 2 * P[0][1] + 2 * t * (1 - t) * P[1][1] + t * t * P[2][1])
    for i in range(m): p, q = pt(i / m), pt((i + 1) / m); k = w * (1 - .7 * i / m); d.line([p, q], fill=(96, 78, 50, 255), width=max(3, int(k))); d.line([(p[0] - k * .2, p[1]), (q[0] - k * .2, q[1])], fill=(140, 120, 84, 255), width=max(1, int(k * .35)))
    return pt
def shoot(P, w, n, L):
    pt = stem(P, w)
    for layer in (0, 1):
        for i in range(n):
            t = .12 + .88 * (i + .5 * layer) / n; x, y = pt(min(1, t)); x1, y1 = pt(min(1, t + .02)); x0, y0 = pt(max(0, t - .02)); way = math.atan2(x1 - x0, -(y1 - y0)); e = 1 if (i + layer) % 2 else -1; put(x, y, way + e * (r.uniform(.55, 1.25) if t < .93 else .15), L * r.uniform(.72, 1.1) * (1 - .25 * t), r.uniform(.55, 1.05), (.72 if layer == 0 else 1.0) * r.uniform(.85, 1.15))
shoot([(490, 1015), (300, 820), (170, 560)], 14, 8, 225); shoot([(530, 1015), (720, 830), (860, 590)], 14, 8, 225); shoot([(500, 900), (380, 560), (260, 300)], 13, 7, 215); shoot([(525, 860), (680, 560), (760, 310)], 13, 7, 215); shoot([(510, 1020), (560, 600), (510, 190)], 18, 11, 230)
im = im.resize((512, 512), Image.LANCZOS); q = np.asarray(im).astype('f4').copy(); on = q[..., 3] > 128; mean = q[on][:, :3].mean(0); g = np.array([140, 168, 104.]) / mean; g = g * .35 + .65 * (g @ np.array([.3, .6, .1])); q[..., :3] = np.clip(q[..., :3] * g, 0, 255)  # as light as the drawn squares beside it
rgb = q[..., :3].copy(); i = ndimage.distance_transform_edt(~on, return_distances=False, return_indices=True); q[..., :3] = rgb[i[0], i[1]]; print('covers', on.mean().round(2), 'mean before', mean.round()); Image.fromarray(q.astype('u1')).save(OUT, quality=88, exact=True)
