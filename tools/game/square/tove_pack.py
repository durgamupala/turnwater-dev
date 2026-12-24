# python3 tove_pack.py <folder with bg and the people's films> <game/public/town/tove>: grade the street, put every person's film on one sheet, and write where each frame goes
import sys, os, json, numpy as np; from PIL import Image
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); LOW, SKY = np.array((.96, .80, .66), np.float32), np.array((.55, .68, .84), np.float32)
def grade(im): im = 1 - (1 - im) ** 1.12; im = im * np.array((1.05, 1., .93), np.float32); return (im * .55 + im * im * (3 - 2 * im) * .45).clip(0, 1)
im = np.asarray(Image.open(src + '/bg.png').convert('RGB'), np.float32) / 255; z = np.load(src + '/bg.npy'); z = z if z.ndim == 2 else z[..., 0]; H, W = z.shape; v = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; sky = SKY * (1 - (v / .5).clip(0, 1)) + LOW * (v / .5).clip(0, 1)
f = (.62 * (1 - np.exp(-np.maximum(0, z - 16) / 60)))[..., None]; im = np.where((z > 9e3)[..., None], im * .25 + sky * .75, grade(im) * (1 - f) + LOW * f); Image.fromarray((im.clip(0, 1) * 255).astype(np.uint8)).save(out + '/street.webp', quality=80, method=6)
J = {}
for n in ('tove', 'post', 'sweep', 'crate', 'sister', 'duck', 'boy', 'wave', 'fenn', 'wick', 'inside'):
    m = json.load(open(f'{src}/{n}/meta.json')); fr = []; x = y = h = 0; S = Image.new('RGBA', (2048, 4096))
    for i, x0, y0, w, hh, fx, fy, *hand in m['f']:
        a = np.asarray(Image.open(f'{src}/{n}/{i:03d}.png').convert('RGBA'), np.float32) / 255; a = np.dstack([grade(a[..., :3]), a[..., 3]]); p = Image.fromarray((a * 255).astype(np.uint8))
        if x + p.width > 2048: x = 0; y += h + 1; h = 0
        S.paste(p, (x, y)); fr.append([i, x, y, p.width, p.height, x0, y0, w, hh, fx, fy, *hand]); x += p.width + 1; h = max(h, p.height)
    S.crop((0, 0, 2048, y + h)).save(f'{out}/{n}.webp', quality=78, method=6); J[n] = {'fps': m['fps'], 'n': m['n'], 'f': fr}; print(n, len(fr), y + h, os.path.getsize(f'{out}/{n}.webp') // 1024, 'KB')
J['door'] = json.load(open(src + '/door.json')); J.update(json.load(open(src + '/spots.json'))); json.dump(J, open(out + '/films.json', 'w'), separators=(',', ':'))
b = Image.open(out + '/street.webp').convert('RGBA').resize((620, 940)); q = J['tove']['f'][0]; b.alpha_composite(Image.open(out + '/tove.webp').convert('RGBA').crop((q[1], q[2], q[1] + q[3], q[2] + q[4])), (round(q[5] * 620), round(q[6] * 940))); x, y = round((q[5] + q[7] / 2) * 620), round(q[6] * 940); b.crop((x - 70, y - 26, x + 70, y + 114)).resize((160, 160), Image.LANCZOS).convert('RGB').save(out + '/card.webp', quality=82)
