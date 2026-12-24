# base + one see-through patch per building state, cut out by what changed against the empty square
import sys, json, glob, os, numpy as np; from PIL import Image, ImageFilter; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from haze import haze
SRC, OUT, Q = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 84; os.makedirs(OUT, exist_ok=True)
CROP = {'hurt': (.28, .61, .63, 1), 'gun': (.2, .85, .2, .65), 'folk': (.2, .85, .2, .65), 'tower': (0, .85, .15, .95), 'big': (.2, .85, .2, .65), 'gun2': (.05, 1, .2, .6), 'gun3': (.05, 1, .2, .6), 'home': (.25, .75, .35, .65), 'kitchen': (.38, 1, .15, .65), 'forge': (.25, 1, .25, .88), 'stall': (.3, .7, .4, .75)}; AT = json.load(open(SRC + '/anchors.json')); names = sorted({os.path.basename(f)[:-8] for f in glob.glob(SRC + '/*_eve.png')} - {'base'}); im = {}; box = {}; al = {}; body = {}; cut = {}; ORDER = ['hurt', 'forge', 'stall', 'tower', 'kitchen', 'home', 'gun2', 'gun3', 'folk', 'gun', 'big']; site = lambda n: n if n in ORDER else n.removesuffix('up').rstrip('0123456789').removesuffix('job')
for l in ('eve', 'dawn'):
    B = haze(f'{SRC}/base_{l}', l); h, w = B.shape[:2]; Image.fromarray((B.clip(0, 1) * 255).astype(np.uint8)).save(f'{OUT}/base_{l}.webp', quality=Q, method=6)
    for n in names:
        a = haze(f'{SRC}/{n}_{l}', l); x0, x1, y0, y1 = CROP[site(n)]; m = np.zeros((h, w), bool); m[int((1 - y1) * h) + 2:int((1 - y0) * h) - 2, int(x0 * w) + 2:int(x1 * w) - 2] = 1
        d = np.asarray(Image.fromarray((np.abs(a - B).max(2).clip(0, 1) * 255 * m).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)), np.float32) / 255; t = ((d - .035) / .06).clip(0, 1); t = t * t * (3 - 2 * t); big = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(6))) > 26; t = np.where(big, t, 0); zb, za = (np.load(f'{SRC}/{q}_{l}.npy') for q in ('base', n)); zd = (np.abs(zb - za) > .04) & m; body[n] = body.get(n, False) | zd; t = np.maximum(t, zd)
        t = np.where(zd, 1, np.where((a - B).max(2) > .03, t, 0))   # what stands there, and what got brighter: its own picture
        solid = np.asarray(Image.fromarray((t * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
        # a shadow on the ground is only a darkening, so it falls rightly on whatever stands there later
        dark = 1 - ((a + .02) / (B + .02)).min(2); dark = np.asarray(Image.fromarray((dark.clip(0, 1) * 255 * m).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255; dark = dark * ((dark - .04) / .06).clip(0, 1); fx_, fy_ = AT['at']['fire']; yy, xx = np.mgrid[:h, :w]; dark = dark * (1 if site(n) == 'kitchen' else ((np.hypot(xx - fx_ * w, (yy - fy_ * h) * 1.4) / (.035 * w)) - .7).clip(0, 1));  # no shadow lies on the cooking fire
        tone = ((a - (1 - dark[..., None]) * B) / np.maximum(dark, .05)[..., None]).clip(0, .5)
        A = solid + (1 - solid) * dark; C = (solid[..., None] * a.clip(0, 1) + ((1 - solid) * dark)[..., None] * tone) / np.maximum(A, 1e-3)[..., None]; al[n, l] = (A * 255).astype(np.uint8); im[n, l] = a; cut[n, l] = np.where(A[..., None] > .004, C, a)
for n in names:
    m = np.maximum(al[n, 'eve'], al[n, 'dawn']) > 12; ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]; x0, x1, y0, y1 = xs[0], xs[-1] + 1, ys[0], ys[-1] + 1; box[n] = [round(float(v), 5) for v in (x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h)]
    for l in ('eve', 'dawn'): Image.fromarray(np.dstack([(cut[n, l].clip(0, 1) * 255).astype(np.uint8), al[n, l]])[y0:y1, x0:x1]).save(f'{OUT}/{n}_{l}.webp', quality=Q, method=6, alpha_quality=90)
CARD = {'forge': (.33, .22, .80, .47), 'tower': (.10, .20, .48, .475), 'kitchen': (.42, .41, .90, .60)}
for k, (x0, y0, x1, y1) in CARD.items():
    for lv in '123':
        if (k + lv, 'eve') not in im: continue
        a = im[k + lv, 'eve'][int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]; c = Image.fromarray(((a.clip(0, 1) - .5) * 1.12 * 255 + 134).clip(0, 255).astype(np.uint8)); cw, ch = c.size; q = min(cw, ch * 240 / 176); c.crop(((cw - q) / 2, (ch - q * 176 / 240) / 2, (cw + q) / 2, (ch + q * 176 / 240) / 2)).resize((240, 176), Image.LANCZOS).save(f'{OUT}/card_{k}{lv}.webp', quality=88)
if ('big', 'eve') in im: Image.fromarray((im['big', 'eve'][int(.485 * h):int(.655 * h), int(.32 * w):int(.68 * w)].clip(0, 1) * 255).astype(np.uint8)).resize((320, 229), Image.LANCZOS).save(f'{OUT}/card_big.webp', quality=88)
json.dump({'size': [w, h], 'patch': box, **AT}, open(OUT + '/pack.json', 'w')); print(box); os.system(f'du -sh {OUT}')
