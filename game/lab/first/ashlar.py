# six dressed stones out of the photographed wall (public/foot/masonry.webp), each filling a cell of its own, evened out, with a relief worked out from their shade: python3 lab/first/ashlar.py
from PIL import Image, ImageFilter; import numpy as np
a = Image.open('public/foot/masonry.webp').convert('RGB'); k = 1024 / 600; R = [(219, 219, 446, 316), (345, 50, 470, 140), (284, 339, 386, 431), (240, 454, 436, 511), (99, 336, 266, 396), (134, 130, 268, 196)]; W, H = 512, 340
o = Image.new('RGB', (1024, 1024)); n = Image.new('RGB', (1024, 1024))
for i, r in enumerate(R):
    c = a.crop([round(v * k) for v in r]).resize((W, H), Image.LANCZOS); f = np.asarray(c, float) / 255; l = f.mean(2); lo = np.asarray(Image.fromarray((l * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(60)), float) / 255
    g = l / np.maximum(lo, .05); g = 1 + (g - 1) * .55; col = (f / np.maximum(l, .02)[..., None]); col = 1 + (col - 1) * .3; out = np.clip(.56 * g[..., None] * col * np.array([1.03, 1.0, .985]), 0, 1)
    o.paste(Image.fromarray((out * 255).astype('uint8')), (i % 2 * W, i // 2 * H))
    h = np.asarray(Image.fromarray((np.clip(g * .5, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(2.2)), float) / 255; h += .8 * np.asarray(Image.fromarray((np.clip(l, 0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(9)), float) / 255
    dy, dx = np.gradient(h); s = 9; v = np.stack([-dx * s, dy * s, np.ones_like(h)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True); n.paste(Image.fromarray(((v * .5 + .5) * 255).astype('uint8')), (i % 2 * W, i // 2 * H))
o.crop((0, 0, 1024, 1020)).resize((1024, 1024)).save('public/foot/ashlar.webp', quality=86, method=6); n.crop((0, 0, 1024, 1020)).resize((1024, 1024)).save('public/foot/ashlar_n.webp', quality=88, method=6)
