# The church is painted without hands (st.py nohands=1), because the square's clock turns. In a still picture they are drawn on: python3 hands.py <picture> <x> <y> <dial across, in pixels> <hour, 6.5 = half past six>
import sys, math; from PIL import Image, ImageDraw
f, x, y, d, h = sys.argv[1], *map(float, sys.argv[2:6]); im = Image.open(f); k = 4; r = int(d); a = (int(x - r), int(y - r)); big = Image.new('L', (2 * r * k, 2 * r * k), 0); dr = ImageDraw.Draw(big); c = ((x - a[0]) * k, (y - a[1]) * k)
for turn, l, w in ((h % 1, .42, .026), (h % 12 / 12, .32, .042)): t = turn * 2 * math.pi; dr.line((c[0] - math.sin(t) * d * .06 * k, c[1] + math.cos(t) * d * .06 * k, c[0] + math.sin(t) * l * d * k, c[1] - math.cos(t) * l * d * k), fill=235, width=max(3, round(w * d * k)))
m = big.resize((2 * r, 2 * r), Image.LANCZOS); al = im.getchannel('A') if im.mode == 'RGBA' else None; rgb = im.convert('RGB'); dark = tuple(int(v * .22) for v in rgb.getpixel((int(x), int(y)))); rgb.paste(Image.new('RGB', m.size, dark), a, m)
if al: rgb.putalpha(al)
rgb.save(f, quality=80, method=6)
