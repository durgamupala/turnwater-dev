# python3 bakery_pack.py <folder of bakery.py's pictures> <game/public/town/bakery>: grade and save. s0..s5 = pieces back, sfull = the memory, sroom = the memory with its front open
import os, sys, numpy as np; from PIL import Image; from bakery_look import look
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
for n in ('0', '1', '2', '3', '4', '5', 'full', 'room'):
    im = Image.fromarray((look(f'{src}/s{n}', n in ('full', 'room')) * 255).astype(np.uint8)); im.save(f'{out}/{"memory" if n == "full" else n}.webp', quality=80, method=6)
    if n == '4': im.crop((620, 1000, 980, 1360)).resize((160, 160), Image.LANCZOS).save(out + '/card.webp', quality=82)
    if n == '5': im.crop((560, 760, 1060, 1260)).resize((160, 160), Image.LANCZOS).save(out + '/card5.webp', quality=82)
