"""The photo stack of the street with scanned stones in place of the drawn cobbles: python3 stack.py LAYERS OUT.ktx2
LAYERS holds L0c.png/L0a.png .. L20c.png/L20a.png (colour and height of the present stack, read back from the game) and pave_d.png of pave.py. TOKTX = path of toktx."""
import os, sys, subprocess, numpy as np
from PIL import Image
D, OUT = sys.argv[1] + '/', sys.argv[2]; files = []
for i in range(21):
    if i == 12:
        a = np.asarray(Image.open(D + 'pave_d.png').resize((1024, 1024), Image.LANCZOS), 'f4') / 255; c = a[..., :3] ** 2.2; l = c.mean(2, keepdims=True); c = l + (c - l) * .75; c /= c.mean((0, 1)); h = np.clip((a[..., 3] - .10) / .42, 0, 1); r = np.dstack([np.sqrt(np.clip(c / 4, 0, 1)), .06 + .86 * h ** .8])
    else: r = np.dstack([np.asarray(Image.open(f'{D}L{i}c.png').convert('RGB'), 'f4'), np.asarray(Image.open(f'{D}L{i}a.png').convert('L'), 'f4')]) / 255
    p = f'{D}s{i:02}.png'; Image.fromarray((r * 255 + .5).astype('u1'), 'RGBA').save(p, compress_level=1); files.append(p)
subprocess.run([os.environ.get('TOKTX', 'toktx'), '--t2', '--genmipmap', '--layers', '21', '--encode', 'etc1s', '--clevel', '2', '--max_endpoints', '16128', '--max_selectors', '16128', '--threads', '4', '--assign_oetf', 'linear', '--assign_primaries', 'none', OUT, *files], check=True); print(os.path.getsize(OUT) >> 10, 'KB')
