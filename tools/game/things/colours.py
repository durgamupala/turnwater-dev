"""What the baked pictures still need: python colours.py <folder> <out>
 the pale stretch line on the long loaf is closed from the crust beside it; browns that came out grey (the picture's own shine) get their brown back; holes are filled."""
import sys, json, numpy as np; from PIL import Image, ImageFilter
D, N = sys.argv[1:3]; J = json.load(open(f'{D}/{N}.json')); a = np.asarray(Image.open(f'{D}/{N}_col.png').convert('RGB')).astype(np.float32) / 255; S = a.shape[0]; B = np.zeros(a.shape[:2], bool)
def blur(x, r):  # by whole pixels, no colours lost
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2); k /= k.sum(); x = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 0, x); return np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 1, x)
for it in J['items']:
    x, y, w = it['cell']; X = slice(round(x * S), round((x + w) * S)); Y = slice(round((1 - y - w) * S), round((1 - y) * S)); c = a[Y, X].copy(); lum = c.mean(2); on = lum > .05
    def fill(bad, r=9):
        global c
        ok = (on & ~bad).astype(np.float32); W = blur(ok, r) + 1e-4; m = blur(bad.astype(np.float32), 1.5 if r > 5 else 1)[..., None].clip(0, 1); f = np.stack([blur(c[..., k] * ok, r) / W for k in range(3)], 2); c = np.where((on)[..., None], c * (1 - m) + f * m, c)
    if it['name'] == 'long':
        ok = on.astype(np.float32); W = blur(ok, 14) + 1e-4; far = blur(lum * ok, 14) / W; line = (lum - far > .13) & on & (c.min(2) > .60); Q = np.load(f'{D}/{N}_pos.npy')[Y, X]; line &= abs(Q[..., 0]) > .06; grow = blur(line.astype(np.float32), 3) > .12; print('line', grow.mean()); fill(grow & on, 12)
    if it['name'] == 'basket':  # daylight seen through the weave was painted on as white dots
        z = np.load(f'{D}/{N}_pos.npy')[Y, X][..., 2]; ok = on.astype(np.float32); near = blur(lum * ok, 16) / (blur(ok, 16) + 1e-4); dot = on & (z < .165) & ((lum > near * 1.55) | (lum > .55)); dot = blur(dot.astype(np.float32), 1.5) > .15; print('dots', round(float(dot.mean()), 4)); fill(dot, 7); lum = c.mean(2)
    if it.get('holes'):  # where the sculpt has a hole the picture is black: closed from the cloth round it
        Q = np.load(f'{D}/{N}_pos.npy')[Y, X]; set_in = np.zeros(on.shape, bool)  # the pieces set in have no colour of their own
        for x0, x1, z0, z1 in it.get('patch', []): box = (Q[..., 0] > x0) & (Q[..., 0] < x1) & (Q[..., 2] > z0) & (Q[..., 2] < z1) & on; set_in |= box & (Q[..., 1] > Q[..., 1][box].max() - .06)
        if set_in.any(): fill(blur(set_in.astype(np.float32), 3) > .1, 24); B[Y, X] |= set_in
        for r in (6, 14, 24): lum = c.mean(2); ok = on.astype(np.float32); W = blur(ok, 20) + 1e-4; bad = on & (lum < it['holes'] * blur(lum * ok, 20) / W); bad = blur(bad.astype(np.float32), 1.5) > .15; print(it['name'], 'holes', round(float(bad.mean()), 4)); fill(bad, r); B[Y, X] |= bad
        c *= np.array(it.get('tone', [1, 1, 1]))
    mx, mn = c.max(2), c.min(2); sat = (mx - mn) / (mx + 1e-4); lum = c.mean(2); tone = (1.62, .90, .42) if it['name'] == 'plait' else (1.42, .95, .60); want = np.stack([lum * k for k in tone], 2); dull = np.clip(((.62 if it['name'] == 'plait' else .45) - sat) / .3, 0, 1) * np.clip((.62 - lum) / .25, 0, 1) * {'plait': 1, 'tin': .8, 'long': .75, 'round': .5}.get(it['name'], 0 if it.get('holes') else .4); c = c * (1 - dull[..., None]) + want * dull[..., None]
    q = {'tin': .80, 'long': .86, 'round': .88, 'plait': .90, 'bun': .85}.get(it['name'], 1); l_ = c.mean(2, keepdims=True); c = l_ + (c - l_) * q  # the shop's own light is warm already
    if it['name'] == 'bun': c = np.where(c > .62, .62 + (c - .62) * .45, c)  # dusted, not painted white
    g = {'plait': .74, 'round': .92, 'tin': .90, 'long': 1.0}.get(it['name'], it.get('gamma', .9)); c = np.clip(c, 0, 1) ** g; a[Y, X] = np.where(on[..., None], c, a[Y, X])
Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8)).save(f'{D}/{N}_col.png')
if B.any():  # no pits left in the relief there: what stands out from the cloth round it is laid flat
    n = np.asarray(Image.open(f'{D}/{N}_nor.png').convert('RGB')).astype(np.float32) / 127.5 - 1; on = a.mean(2) > .05; keep = on.astype(np.float32)
    for r in (7, 7, 10): W = blur(keep, r) + 1e-3; m = np.stack([blur(n[..., k] * keep, r) / W for k in range(3)], 2); odd = blur(((abs(n - m).max(2) > .24) | B & (keep > 0)).astype(np.float32), 1.5) > .12; n = np.where((odd & on)[..., None], m, n); print('relief laid flat', round(float(odd[on].mean()), 3))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-6; Image.fromarray(((n + 1) * 127.5 + .5).clip(0, 255).astype(np.uint8)).save(f'{D}/{N}_nor.png')
