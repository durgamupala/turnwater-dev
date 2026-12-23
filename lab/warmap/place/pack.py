"""python3 pack.py <renders folder> : the renders become what the phone loads (game/public/war): air added by distance, a light grade, webp.
depth is written as 16 bits over two colours, log2 from half a metre to 4 km"""
import os, sys, numpy as np, OpenEXR
from PIL import Image
R = sys.argv[1] + '/'; O = os.path.dirname(os.path.abspath(__file__)) + '/../../../game/public/war/'; os.makedirs(O, exist_ok=True); only = sys.argv[2:]
want = lambda n: (not only or n in only)
def depth(n):
    with OpenEXR.File(R + n + '.exr') as f:
        c = [ch for p in f.parts for k, ch in p.channels.items() if k.endswith('Depth.Z')][0]; return np.minimum(np.nan_to_num(np.squeeze(c.pixels).astype('f4'), posinf=4000), 4000)
def air(im, z, col, dist, top):   # the farther, the more of the air's own colour
    k = (1 - np.exp(-np.maximum(z - 40, 0) / dist)) * top; k[z > 3900] = 0; k = np.asarray(Image.fromarray(k.astype('f4')).resize(im.size[::1], Image.BILINEAR))[..., None]
    a = np.asarray(im.convert('RGB')).astype('f4') / 255; return a * (1 - k) + np.array(col, 'f4') * k
def grade(a, con=1.0, sat=1.0, lift=0.0):
    l = (a * (.3, .59, .11)).sum(-1, keepdims=True); a = l + (a - l) * sat; return np.clip((a - .42) * con + .42 + lift, 0, 1)
def save(a, n, q=88): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(O + n + '.webp', quality=q, method=5); print(n, os.path.getsize(O + n + '.webp') // 1024, 'KB')
def savez(z, n): v = (np.clip(np.log2(np.maximum(z, .5) / .5) / 13, 0, 1) * 65535).astype('u4'); Image.fromarray(np.stack([v >> 8, v & 255, v * 0], -1).astype('u1')).save(O + n + '.webp', lossless=True, exact=True, method=5); print(n, os.path.getsize(O + n + '.webp') // 1024, 'KB')
def cut(n, out, g, q=86):   # a cut-out: colour already multiplied by its cover
    a = np.asarray(Image.open(R + n + '.png').convert('RGBA')).astype('f4') / 255; c = g(a[..., :3]); c = np.clip(c, 0, 1) * a[..., 3:]; Image.fromarray((np.concatenate([c, a[..., 3:]], -1) * 255 + .5).astype('u1')).save(O + out + '.webp', quality=q, method=5, exact=True); print(out, os.path.getsize(O + out + '.webp') // 1024, 'KB')
DAYAIR = (.60, .70, .82)
if want('bridge'):
    z = depth('br_z'); savez(z, 'br_z')
    for n in ('br_full', 'br_broken'): save(grade(air(Image.open(R + n + '.png'), z, DAYAIR, 1500, .62), 1.10, 1.10, .02), n)
    d = lambda c: grade(c * (1 - .045) + np.array(DAYAIR) * .045, 1.10, 1.10, .02); cut('br_mid', 'br_mid', d); cut('tr2', 'train', lambda c: grade(c * 1.25 + .012, 1.05, 1.05, .02))
if want('tower'):
    z = depth('tw2_z'); savez(z, 'tw_z'); save(grade(air(Image.open(R + 'tw2.png'), z, (.10, .15, .26), 900, .35), 1.05, 1.08, .01), 'tw')
    for a in ('ship70', 'ship110'): cut(a, a, lambda c: grade(c, 1.05, 1.05, 0))
