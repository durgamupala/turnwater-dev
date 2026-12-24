# python3 house8_pack.py <folder with house, gone, spots.json and people/> <game/public/town/house>: grade both pictures alike, put the people on one sheet, write the plan
import glob, json, os, sys, numpy as np; from PIL import Image; from bakery_look import look
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
for n in ('house', 'gone'): Image.fromarray((look(f'{src}/{n}', near=20) * 255).astype(np.uint8)).save(f'{out}/{n}.webp', quality=82, method=6)
def warm(a): a = a * np.array((1.12, 1., .86), np.float32) * 1.45; a = a / (1 + a * .28); return (a * .6 + a * a * (3 - 2 * a) * .4).clip(0, 1)
J = json.load(open(src + '/spots.json')); J['people'] = {}; S = Image.new('RGBA', (2048, 2048)); x = y = h = 0
for f in sorted(glob.glob(src + '/people/*.json')):
    n = os.path.basename(f)[:-5]; J['people'][n] = []
    for i, (ox, oy, pw, ph) in enumerate(json.load(open(f))):
        a = np.asarray(Image.open(f'{src}/people/{n}_{i:02d}.png').convert('RGBA'), np.float32) / 255; p = Image.fromarray((np.dstack([warm(a[..., :3]), a[..., 3]]) * 255).astype(np.uint8))
        if x + p.width > 2048: x = 0; y += h + 1; h = 0
        S.paste(p, (x, y)); J['people'][n].append(dict(x=x, y=y, w=p.width, h=p.height, ox=ox, oy=oy, pw=pw, ph=ph)); x += p.width + 1; h = max(h, p.height)
S.crop((0, 0, 2048, y + h)).save(out + '/people.webp', quality=84, method=6); json.dump(J, open(out + '/plan.json', 'w'), separators=(',', ':'))
im = Image.open(out + '/house.webp'); W, H = im.size; im.crop((round(W * .16), round(H * .09), round(W * .84), round(H * .09) + round(W * .68))).resize((160, 160), Image.LANCZOS).save(out + '/card.webp', quality=82)
for f in sorted(os.listdir(out)): print(f, os.path.getsize(f'{out}/{f}') // 1024, 'KB')
