"""The photo stack of the street with scanned stones in place of the drawn cobbles: python3 stack.py LAYERS OUT.ktx2
LAYERS holds L0c.png/L0a.png .. L20c.png/L20a.png (colour and height of the present stack, read back from the game) and pave_d.png of pave.py. TOKTX = path of toktx."""
import os, sys, subprocess, numpy as np
from PIL import Image
def louvres(n=12, N=1024):
    """shutter slats as they are: each leans out at its foot and catches the sky; a thin dark gap under every one (row 0 = foot)"""
    g = np.random.default_rng(5); f = np.fft.fftfreq(N) * N; k = np.exp(-(f[:, None] / 90) ** 2 - (f[None] / 5) ** 2); w = np.fft.ifft2(np.fft.fft2(g.standard_normal((N, N))) * k).real; w /= w.std(); y = (np.arange(N) + .5) / N * n; t, row = y % 1, y.astype(int)
    gap = np.clip((.10 - t) / .03, 0, 1); lip = np.clip(1 - abs(t - .15) / .045, 0, 1); sh = np.clip((t - .55) / .45, 0, 1); tone = g.uniform(.92, 1.08, n)[row] * (1 - .50 * sh ** 1.4) * (1 + .12 * lip); tone = tone * (1 - gap) + .10 * gap
    h = np.where(t < .10, .12, .92 - .52 * (t - .10) / .90); h = np.convolve(np.r_[h[-3:], h, h[:3]], np.ones(7) / 7, 'valid'); c = tone[:, None] * (1 + .055 * w); c = np.clip(c / c.mean(), 0, 4); return np.dstack([np.sqrt(c / 4)] * 3 + [np.repeat(h[:, None], N, 1)])
D, OUT = sys.argv[1] + '/', sys.argv[2]; files = []
for i in range(21):
    if i == 12:
        a = np.asarray(Image.open(D + 'pave_d.png').resize((1024, 1024), Image.LANCZOS), 'f4') / 255; c = a[..., :3] ** 2.2; l = c.mean(2, keepdims=True); c = l + (c - l) * .75; c /= c.mean((0, 1)); h = np.clip((a[..., 3] - .10) / .42, 0, 1); r = np.dstack([np.sqrt(np.clip(c / 4, 0, 1)), .06 + .86 * h ** .8])
    elif i == 14:  # trodden yard: Poly Haven gravel_ground_01 (CC0), GRAVEL_Diffuse.jpg and _Displacement.jpg
        G = os.environ['GRAVEL']; c = np.asarray(Image.open(G + '_Diffuse.jpg').convert('RGB'), 'f4') / 255; c = c ** 2.2; c /= c.mean((0, 1)); l = c.mean(2, keepdims=True); c = np.clip(l + (c - l) * .45, .02, 4); h = np.asarray(Image.open(G + '_Displacement.jpg').convert('L'), 'f4'); lo, hi = np.percentile(h, (1, 99)); r = np.dstack([np.sqrt(np.clip(c / 4, 0, 1)), np.clip((h - lo) / (hi - lo), 0, 1)])
    elif i == 15: r = louvres()
    else: r = np.dstack([np.asarray(Image.open(f'{D}L{i}c.png').convert('RGB'), 'f4'), np.asarray(Image.open(f'{D}L{i}a.png').convert('L'), 'f4')]) / 255
    p = f'{D}s{i:02}.png'; Image.fromarray((r * 255 + .5).astype('u1'), 'RGBA').save(p, compress_level=1); files.append(p)
subprocess.run([os.environ.get('TOKTX', 'toktx'), '--t2', '--genmipmap', '--layers', '21', '--encode', 'etc1s', '--clevel', '2', '--max_endpoints', '16128', '--max_selectors', '16128', '--threads', '4', '--assign_oetf', 'linear', '--assign_primaries', 'none', OUT, *files], check=True); print(os.path.getsize(OUT) >> 10, 'KB')
