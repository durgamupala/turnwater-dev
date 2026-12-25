"""last touches on a painted man, straight after sbake.py: buttons and buckles dull instead of white; the young man's bright tan stocking tops grey-green like his trousers.   touch.py out_b [b]"""
import json, sys, numpy as np
from PIL import Image, ImageDraw
d = sys.argv[1]; f = json.load(open(d + '/film0.json'))['parts']['Human.male_casualsuit02']; P, U, F = (np.array(f[k]) for k in ('P', 'UV', 'F')); I = np.asarray(Image.open(d + '/film.png')).copy(); H, W = I.shape[:2]
def where(ok):
    m = Image.new('L', (W, H)); g = ImageDraw.Draw(m)
    for t in F:
        if ok(P[t][:, 1]): q = [tuple(U[i] * [W, H]) for i in t]; g.polygon(q, fill=255); g.line(q + q[:1], fill=255, width=5)
    return np.asarray(m) > 0
c = I[..., :3].astype(float); l = c.mean(2); ramp = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1)
k = ramp(105, 135, l) * ramp(1.7, 1.4, c[..., 0] / (c[..., 2] + 1)) * where(lambda y: y.min() > .75); print('metal', int((k > .5).sum())); c = c * (1 - k[..., None]) + (np.minimum(l, 150)[..., None] * np.array([.62, .56, .42])) * k[..., None]
if len(sys.argv) > 2: k = ramp(1.25, 1.5, c[..., 0] / (c[..., 2] + 1)) * ramp(62, 84, l) * where(lambda y: y.max() < .37 and y.min() > .20); print('stockings', int((k > .5).sum())); c = c * (1 - k[..., None]) + l[..., None] * np.array([.62, .64, .53]) * k[..., None]
I[..., :3] = c.clip(0, 255); Image.fromarray(I).save(d + '/film.png')
