# python3 bakery_pack.py <folder of bakery.py's pictures> <game/public/town/bakery>: grade and save. s0..s5 = pieces back, sfull = the memory, sroom = the memory with its front open
import os, sys, numpy as np; from PIL import Image; from bakery_look import look
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
for n in ('0', '1', '2', '3', '4', '5', 'full', 'room'):
    if not os.path.exists(f'{src}/s{n}.png'): continue   # only what was drawn again
    im = Image.fromarray((look(f'{src}/s{n}', n in ('full', 'room')) * 255).astype(np.uint8)); im.save(f'{out}/{"memory" if n == "full" else n}.webp', quality=80, method=6)
    if n == '4': im.crop((620, 1000, 980, 1360)).resize((160, 160), Image.LANCZOS).save(out + '/card.webp', quality=82)
    if n == '5': im.crop((560, 760, 1060, 1260)).resize((160, 160), Image.LANCZOS).save(out + '/card5.webp', quality=82)
# inside, close to the shelves (sshelf, film/ and spots.json from bakery.py state=shelf fov=26 ax=-.9 az=1.75): the lamps keep it warm, and Bram's film goes on one sheet
if os.path.exists(f'{src}/sshelf.png'):
    import json
    def warm(a): a = a * np.array((1.1, .98, .84), np.float32) * 1.08; return (a * .6 + a * a * (3 - 2 * a) * .4).clip(0, 1)
    a = np.asarray(Image.open(f'{src}/sshelf.png').convert('RGB'), np.float32) / 255; Image.fromarray((warm(a) * 255).astype(np.uint8)).save(out + '/shelf.webp', quality=80, method=6)
    m = json.load(open(f'{src}/film/meta.json')); fr = []; x = y = h = 0; S = Image.new('RGBA', (4096, 8192))
    for i, x0, y0, w, hh in m['f']:
        f = Image.open(f'{src}/film/{i:03d}.png').convert('RGBA'); a = np.asarray(f, np.float32) / 255; f = Image.fromarray((np.dstack([warm(a[..., :3]), a[..., 3]]) * 255).astype(np.uint8)); f = f.resize((round(f.width * .62), round(f.height * .62)), Image.LANCZOS)
        if x + f.width > 4096: x = 0; y += h + 1; h = 0
        S.paste(f, (x, y)); fr.append([i, x, y, f.width, f.height, x0, y0, w, hh]); x += f.width + 1; h = max(h, f.height)
    S.crop((0, 0, 4096, y + h)).save(out + '/hands.webp', quality=78, method=6); json.dump({'film': {'fps': m['fps'], 'n': m['n'], 'f': fr}, 'jars': json.load(open(f'{src}/spots.json'))}, open(out + '/hands.json', 'w'), separators=(',', ':')); print('hands', y + h, os.path.getsize(out + '/hands.webp') // 1024, 'KB')
