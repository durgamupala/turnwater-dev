#!/usr/bin/env python3
"""Bake Blender's own view transform (the one every pipeline render uses: AgX, look "AgX - Medium High Contrast") into a
3D LUT the game applies instead of three.js's AgX approximation (which measured 15-25% brighter and ~20% flatter on
the same scene). Blender (pip `bpy`) runs its OCIO transform on a float image of known scene-linear values; the
result is stored linear (three re-encodes to sRGB on output).
  python3 tools/game/bake_view_lut.py game/public/look/agx_mhc.bin   -> N^3 RGB float16, N=33, input = log2 domain
Domain: each channel t = (log2(x) - LOG_MIN) / (LOG_MAX - LOG_MIN), x = scene linear Rec.709 after exposure."""
import sys, os, json, math
import numpy as np
import bpy
OUT = sys.argv[1]; N = int(os.environ.get('N', '33')); LOG_MIN, LOG_MAX = -12.0, 10.0
look = os.environ.get('LOOK', 'AgX - Medium High Contrast')
g = np.linspace(0, 1, N); ev = LOG_MIN + g * (LOG_MAX - LOG_MIN); v = np.power(2.0, ev)
R, G, B = np.meshgrid(v, v, v, indexing='ij')                     # index [r][g][b]
lin = np.stack([R, G, B], -1).reshape(-1, 3)
W = 256; H = int(math.ceil(len(lin) / W)); px = np.zeros((H * W, 4), np.float32); px[:len(lin), :3] = lin; px[:, 3] = 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = look; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1
sc.display_settings.display_device = 'sRGB'; sc.sequencer_colorspace_settings.name = 'sRGB'
img = bpy.data.images.new('ramp', W, H, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Linear Rec.709'
img.pixels.foreach_set(px.ravel())
sc.render.image_settings.file_format = 'TIFF'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.color_mode = 'RGB'
tmp = '/tmp/_view_lut.tif'; img.save_render(tmp, scene=sc)
import tifffile
raw = tifffile.imread(tmp); o = raw.astype(np.float64) / (65535.0 if raw.dtype == np.uint16 else 255.0)
o = o[::-1]   # Blender pixel rows start at the bottom; files store the top row first
o = o.reshape(-1, o.shape[-1])[:len(lin), :3]
srgb_to_lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
L = srgb_to_lin(o).astype(np.float16)
os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True); L.tofile(OUT)
json.dump({'n': N, 'log_min': LOG_MIN, 'log_max': LOG_MAX, 'look': look, 'blender': bpy.app.version_string, 'order': 'r-major [r][g][b], float16 linear sRGB'}, open(OUT.replace('.bin', '.json'), 'w'), indent=1)
mid = srgb_to_lin(o)[np.argmin(np.abs(ev - math.log2(0.18))) * (N * N + N + 1)]
print('LUT', OUT, N, 'mid grey 0.18 ->', o[np.argmin(np.abs(ev - math.log2(0.18))) * (N * N + N + 1)].round(3))
