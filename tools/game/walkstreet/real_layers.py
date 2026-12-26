"""The street's photo stack from real photographs, sharp: python3 real_layers.py OUT.ktx2
Until 26 Dec every photo went through film.py (its fine grain and colour taken out for the animated-film look) and was squeezed hard; the walls looked painted.
Here walls, stones, roofs and boards are the photos themselves. Only broad stains are evened out, or a tile would show that it repeats. rgb = sqrt(colour / its average / 4), a = height.
Needs WORK (l00.png .. l18.png of layers.py, for the layers that stay), TX (its photos), NEW (Poly Haven, CC0, 2k: NAME_diff.jpg, NAME_disp.jpg) and TOKTX."""
import os, sys, glob, subprocess, numpy as np, cv2
WORK, TX, NEW = os.environ.get('WORK', '/home/user/walk/'), os.environ.get('TX', '/home/user/bk/tx/'), os.environ.get('NEW', '/tmp/w5/ph/k2/'); TK = os.environ.get('TOKTX', 'toktx'); N = 1024
# number in the stack: photo, how much of its broad light and dark stays, contrast, how much of its own colour changes stay
PHOTOS = {1: ('medieval_blocks_03', .55, 1.15, .8), 2: ('white_stucco_02', .6, 1.5, .6), 3: ('painted_plaster_wall', .75, 1.6, .6), 4: ('plastered_wall_03', .6, 1.25, .5), 5: ('brick_wall_006', .5, 1., .85), 6: ('clay_roof_tiles_02', .6, .9, .7), 7: ('roof_tiles_14', .6, .95, .7), 8: ('clay_roof_tiles_03', .6, .9, .7),
          9: ('roof_slates_02', .6, 1., .7), 10: ('weathered_planks', .7, 1., .8), 11: ('brown_planks_09', .7, 1., .8), 17: ('worn_rock_natural_01', .5, 1.3, .5), 18: ('scuffed_cement', .5, 1.6, .5), 19: ('yellow_brick', .5, .9, .8), 20: ('sandstone_blocks_04', .35, 1.5, .5)}
def wide(a, s): q = 8; p = 24; b = cv2.resize(a, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); b = cv2.copyMakeBorder(b, *[64] * 4, cv2.BORDER_WRAP); return cv2.resize(cv2.GaussianBlur(b, (0, 0), s / q)[64:-64, 64:-64], a.shape[1::-1], interpolation=cv2.INTER_LINEAR)
def read(p, flag): a = cv2.imread(p, flag); assert a is not None, p; return cv2.resize(a, (N, N), interpolation=cv2.INTER_AREA)
def layer(name, blot, punch, hue):
    d, h = (f'{NEW}{name}_diff.jpg', f'{NEW}{name}_disp.jpg') if os.path.exists(f'{NEW}{name}_diff.jpg') else (glob.glob(f'{TX}{name}_Diffuse_2k.*')[0], glob.glob(f'{TX}{name}_Displacement_2k.*')[0])
    c = (read(d, cv2.IMREAD_COLOR)[..., ::-1].astype('f4') / 255) ** 2.2; c /= c.mean((0, 1)); l = np.log(np.clip(c, .02, 20)); g = l.mean(2); broad = wide(g, N * .11); g2 = blot * broad + punch * (g - broad); o = np.exp(g2[..., None] + hue * (l - g[..., None])); o /= o.mean((0, 1))
    h = read(h, cv2.IMREAD_GRAYSCALE).astype('f4'); h -= wide(h, N * .15) * .8; lo, hi = np.percentile(h, (.5, 99.5)); return o, np.clip((h - lo) / max(hi - lo, 1e-3), 0, 1)
files = []
for i in range(21):
    if i not in PHOTOS: files.append(f'{WORK}l{i:02}.png'); continue
    c, h = layer(*PHOTOS[i]); a = np.dstack([np.sqrt(np.clip(c / 4, 0, 1))[..., ::-1], h]); p = f'{os.path.dirname(sys.argv[1]) or "."}/r{i:02}.png'; cv2.imwrite(p, (np.clip(a[::-1], 0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); files.append(p)
subprocess.run([TK, '--t2', '--genmipmap', '--layers', str(len(files)), '--encode', 'etc1s', '--clevel', '2', '--max_endpoints', '16128', '--max_selectors', '16128', '--threads', '4', '--assign_oetf', 'linear', '--assign_primaries', 'none', sys.argv[1], *files], check=True); print(len(files), 'layers', os.path.getsize(sys.argv[1]) // 1024, 'KB')  # uastc is three times as large and looks the same
