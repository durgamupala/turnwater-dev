# python3 lab/first/m20/branch.py twigs.png out.webp : one snowy fir branch laid together out of photographed sprigs
import sys, math, random
import numpy as np
from PIL import Image, ImageFilter
random.seed(5); np.random.seed(5)
s = Image.open(sys.argv[1]).convert('RGBA'); A = s.crop((0, 290, 262, 592)); B = s.crop((256, 330, 470, 634)); C = s.crop((268, 5, 490, 270))
W, H = 512, 768; out = Image.new('RGBA', (W, H), (52, 62, 40, 0)); snow = np.zeros((H, W), np.float32)
def paste(im, x, y, ang, size):
    k = size / im.height; q = im.resize((max(2, int(im.width * k)), max(2, int(im.height * k))), Image.LANCZOS)
    # the foot of the sprig (bottom middle) goes to x, y
    pad = Image.new('RGBA', (q.height * 2 + 4, q.height * 2 + 4), (52, 62, 40, 0)); pad.paste(q, (pad.width // 2 - q.width // 2, pad.height // 2 - q.height)); r = pad.rotate(-ang, Image.BICUBIC); out.alpha_composite(r, (0, 0)) if False else out.paste(Image.alpha_composite(out.crop((x - r.width // 2, y - r.height // 2, x + r.width - r.width // 2, y + r.height - r.height // 2)), r), (x - r.width // 2, y - r.height // 2))
    for i in range(14):
        t = random.random() * 0.9; w = (random.random() - 0.5) * 0.34 * (1 - t * 0.5); a = math.radians(ang + (w * 60)); px, py = x + math.sin(a) * t * size, y - math.cos(a) * t * size
        rad = size * (0.035 + random.random() * 0.055); x0, y0 = int(px), int(py); R = int(rad * 2)
        for yy in range(max(0, y0 - R), min(H, y0 + R)):
            xs = np.arange(max(0, x0 - R), min(W, x0 + R)); d = ((xs - px) ** 2 + (yy - py) ** 2) / rad ** 2; snow[yy, xs] = np.maximum(snow[yy, xs], np.exp(-d))
n = 15
for i in range(n):
    t = i / (n - 1); y = int(H - 30 - t * (H - 175)); L = (0.42 + 0.95 * math.sin(math.pi * min(1, 0.22 + t * 0.62))) * 165 * (1 - 0.35 * t)
    for e in (-1, 1): paste(random.choice([A, B, C]), W // 2, y, e * (62 - 22 * t + random.random() * 14), int(L * (0.85 + random.random() * 0.3)))
paste(A, W // 2, 150, 0, 145)
a = np.asarray(out).astype(np.float32); r = np.random.rand(H // 6, W // 6) * 255; N = np.asarray(Image.fromarray(r.astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
m = np.clip((snow * 0.95 + (N - 0.5) * 0.7 - 0.42) * 3.2, 0, 1); shade = 0.80 + 0.2 * N; col = np.stack([shade * 226, shade * 233, shade * 244], -1)
a[..., :3] = a[..., :3] * (1 - m[..., None]) + col * m[..., None]; a[..., 3] = np.maximum(a[..., 3], m * 255)
# colour runs on under the clear part, or edges turn dark
im = Image.fromarray(a.astype(np.uint8)); im.save(sys.argv[2], quality=84, method=6); b = Image.new('RGB', (W, H), (90, 120, 160)); b.paste(im, (0, 0), im); b.save('/tmp/s/branch.png')
