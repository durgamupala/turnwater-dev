"""python3 -I surfaces.py FOLDER_WITH_JPGS OUT : the photographed surfaces of mission 9 (Poly Haven, CC0) as small webp, colours calmed, large patches evened out"""
import sys, numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1:3]
L = {'broken_brick_wall': ('brick', 768, .35, (1.0, .97, .86), 1.05), 'broken_wall': ('rubblewall', 768, .8, (1, .96, .88), .95), 'brown_mud_rocks_01': ('earth', 1024, .75, (1, .97, .9), 1.15), 'burned_ground_01': ('burnt', 1024, .7, (1, .97, .92), .95), 'rock_face_03': ('cliff', 1024, .5, (1, .98, .93), .95), 'concrete_wall_008': ('concrete', 768, .7, (1, .98, .94), .8), 'concrete_floor_damaged_01': ('floor', 768, .7, (1, 1, .98), 1.2), 'green_metal_rust': ('gunpaint', 768, .45, (1.02, 1, .95), 1.15), 'corrugated_iron_02': ('corrugated', 512, .8, (1, .98, .94), 1.0), 'metal_plate': ('plate', 512, .6, (1, 1, 1), 1.3), 'rubble': ('rubble', 768, .7, (1, .96, .88), .85)}
for f, (n, w, sat, tint, k) in L.items():
    a = np.asarray(Image.open(f'{src}/{f}_d.jpg').convert('RGB').resize((w, w), Image.LANCZOS)).astype(np.float32) / 255
    b = np.tile(a, (3, 3, 1)); m = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).resize((w * 3 // 4,) * 2).filter(ImageFilter.GaussianBlur(w // 14)).resize((w * 3,) * 2)).astype(np.float32)[w:2 * w, w:2 * w] / 255
    mean = a.mean((0, 1)); a = a * (1 - .55 + .55 * mean / np.maximum(m, .02)); g = a @ np.array([.3, .59, .11]); a = (g[..., None] * (1 - sat) + a * sat) * np.array(tint) * k
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f'{out}/{n}_d.webp', quality=74, method=6); Image.open(f'{src}/{f}_n.jpg').convert('RGB').resize((w * 3 // 4,) * 2, Image.LANCZOS).save(f'{out}/{n}_n.webp', quality=70, method=6)
