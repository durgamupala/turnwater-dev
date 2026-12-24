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
    for n in ('br_full', 'br_broken'): save(grade(air(Image.open(R + n + '.png'), z, DAYAIR, 1150, .72), 1.10, 1.10, .02), n)
    d = lambda c: grade(c * (1 - .045) + np.array(DAYAIR) * .045, 1.10, 1.10, .02); cut('br_mid', 'br_mid', d); cut('tr2', 'train', lambda c: grade(c * 1.25 + .012, 1.05, 1.05, .02))
if want('way'):   # the way along the gorge and the second gun (gorge_way.sh)
    import json, shutil
    for n in ('w0', 'w1', 'w2', 'w3'): z = depth(n + '_z'); savez(z, n + '_z'); save(grade(air(Image.open(R + n + '.png'), z, DAYAIR, 1150, .72), 1.10, 1.10, .02), n, 84)
    z = depth('b2_z'); savez(z, 'b2_z'); d = lambda c: grade(c * (1 - .03) + np.array(DAYAIR) * .03, 1.10, 1.10, .02); cut('b2_mid', 'b2_mid', d); shutil.copy(R + 'way_ground.json', O + 'way.json')
    for n in ('b2_full', 'b2_broken'): save(grade(air(Image.open(R + n + '.png'), z, DAYAIR, 1150, .72), 1.10, 1.10, .02), n)
if want('tower'):
    z = depth('tw2_z'); savez(z, 'tw_z'); save(grade(air(Image.open(R + 'tw2.png'), z, (.10, .15, .26), 900, .35) * (1 + 2.4 * np.clip((np.linspace(0, 1, 1688)[:, None, None] - .66) / .24, 0, 1)), 1.05, 1.08, .012), 'tw')
    for a in ('ship70', 'ship110'): cut(a, a, lambda c: grade(c, 1.05, 1.05, 0))
if want('climb'):   # the way up the clock tower and the roof (tower_way.sh)
    for n in ('t0', 't1', 't2', 't3', 'd0', 's0', 's1', 's2', 's3', 'top'):
        if not os.path.exists(R + n + '_z.exr'): continue
        z = depth(n + '_z'); o = 'c_' + n
        if n[0] in 'sd':   # the wheels stand so close before the great clock that they may lie on it: nothing is torn at their edges while you climb. Eyes as in tower_way.sh
            ey, ez, p = {'d0': (-2.9, 2.23, 2), 's0': (.2, 1.75, 22), 's1': (2.4, 2.85, 20), 's2': (4.5, 6.2, 5), 's3': (5.9, 7.6, -7)}[n]; p = np.radians(p); v = (1 - 2 * (np.arange(z.shape[0]) + .5) / z.shape[0])[:, None] * np.tan(np.radians(31)); ry, rz = np.cos(p) - v * np.sin(p), np.sin(p) + v * np.cos(p); z = np.where((ey + z * ry > 7.55) & (ez + z * rz > 6.25), (8.66 - ey) / ry, z).astype('f4')
        savez(z, o + '_z'); im = Image.open(R + n + '.png')
        if n[0] in 'sd': a = np.asarray(im.convert('RGB')).astype('f4') / 255; l = a[..., 2:] ; a = grade(a * (1 - .42 * np.clip((l - .55) / .35, 0, 1)), 1.06, 1.08, .012)   # the milk glass is moonlight, not a lamp
        else:
            a = air(im, z, (.10, .15, .26), 900, .35)
            if n in ('t2', 't3'): l = a[..., 2:]; a = a * (1 - .42 * np.clip((l - .55) / .35, 0, 1))   # the same glass, seen through the door
            if n == 'top': k = np.asarray(Image.fromarray((z > 3900).astype('f4')).resize(im.size, Image.BILINEAR))[..., None]; y = np.linspace(0, 1, im.size[1])[:, None, None]; a = a * (1 - k) + k * (a * np.array((.42, .56, .78), 'f4') * (1 - .25 * np.clip((y - .1) / .4, 0, 1)))
            a = grade(a, 1.05, 1.08, .012)
        save(a, o, 86)
    for q in ('shf',):
        if os.path.exists(R + q + '.png'): cut(q, q, lambda c: grade(c, 1.05, 1.05, 0))
if want('map'):   # the valley from above: whole (m0), 4 x 6 sharp tiles (m1), close pictures of the places (m2)
    import json, random
    os.makedirs(O + 'map', exist_ok=True); g = lambda im: grade(np.asarray(im.convert('RGB')).astype('f4') / 255, 1.08, 1.06, .02); T = {}
    for j in range(6):
        for i in range(4):
            f = f'{R}m1_{i}_{j}_r.png'   # river.py: no trees in the water
            f = f if os.path.exists(f) else f'{R}m1_{i}_{j}.png'
            if os.path.exists(f): T[i, j] = Image.open(f).convert('RGB'); save(g(T[i, j]), f'map/m1_{i}_{j}', 80)
    full = Image.open(R + 't1.png').convert('RGB').resize((4440, 6360), Image.LANCZOS)
    for (i, j), im in T.items(): full.paste(im, (i * 1110, j * 1060))
    save(g(full.resize((2220, 3180), Image.LANCZOS)), 'map/m0', 80)
    C = dict(tower=(.16, .33, .35, .47), wall=(.22, .42, .165, .275), street=(.16, .33, .24, .35), bridge=(.67, .84, .65, .77), camp=(.78, .96, .40, .51), wreck=(.76, .92, .14, .23), toll=(.62, .80, .78, .88), wallw=(.03, .22, .165, .275)); crops = []
    for n, (a, b, c, d) in C.items():
        if os.path.exists(f'{R}m2_{n}.png'): save(g(Image.open(f'{R}m2_{n}_r.png' if os.path.exists(f'{R}m2_{n}_r.png') else f'{R}m2_{n}.png')), f'map/m2_{n}', 78); w, h = Image.open(f'{R}m2_{n}.png').size; crops.append(dict(n=n, x0=round(a * 8880) / 8880, x1=round(b * 8880) / 8880, y0=1 - round(d * 12720) / 12720, y1=1 - round(c * 12720) / 12720))
    if os.path.exists(f'{R}m2_broken.png'): save(g(Image.open(f'{R}m2_broken.png')), 'map/broken', 78)
    random.seed(4); L = [dict(u=round(random.uniform(.08, .37), 4), v=round(random.uniform(.545, .72), 4), s=round(random.uniform(.5, 1.1), 2)) for _ in range(34)] + [dict(u=round(.875 + random.uniform(-.05, .05), 4), v=round(.535 + random.uniform(-.015, .015), 4), s=1.3) for _ in range(9)]
    json.dump(dict(crops=crops, lights=L, fronts=[dict(u=.33, v=.855, w=.29, h=.045, k=1.0), dict(u=.30, v=.777, w=.27, h=.004, k=.6)], smoke=[dict(u=.52, v=.90, s=1.3), dict(u=.10, v=.87, s=1.1), dict(u=.885, v=.868, s=.9)],
        spots=dict(bridge=(.742, .292), wall=(.27, .775), tower=(.234, .585), street=(.228, .688), farms=(.468, .524)), extra=[dict(name="THE MARSHAL'S CAMP", note='opens on day 6', at=(.873, .535)), dict(name='TOLL HOUSE', note='opens on day 7', at=(.685, .185))],
        broken=dict(x0=.67, x1=.84, y0=1 - .77, y1=1 - .65),
        finds=[dict(id='kite', at=(.239, .913), name="THE MARSHAL'S RED KITE", note='He ties it to his gun before every battle. Nobody dares ask why.'), dict(id='wreck', at=(.886, .866), name='A FALLEN AIRSHIP', note='It came down last night. The engine is still warm.'),
            dict(id='post', at=(.638, .365), name='YOUR GUN OVER THE GORGE', note='Four men pulled it up there in the dark.'), dict(id='men', at=(.222, .745), name='SIXTY MEN ON THE ROAD', note='Farmers and bakers. They walk to the wall and sing.'), dict(id='camp', at=(.873, .552), name="THE MARSHAL'S CAMP", note='One hut keeps a lamp lit all night. A child\'s bed stands inside.')]), open(O + 'map/map.json', 'w'))
