"""Filmed-fire flipbook for the camp fire (game/src/world/campfire.ts): night footage on black -> additive emitter atlas.

  python3 tools/game/fire_atlas.py CLIP.webm OUT_DIR --t0 3.0 --frames 48 --fps 24 --roi x0,y0,x1,y1 [--black 0.06]

Night-shot fire needs no matte: the flame is light on black, so it is drawn additively (premultiplied RGB, alpha 0) and
anything dark in the clip (logs, ground, sky) simply adds nothing. Steps: crop the flame (roi in source px), lift the
black floor (sensor noise / glow on smoke) to true zero with a soft knee, fade the bottom edge so the clip's own logs
blend into the game's 3D logs, fade the sides/top so no card edge shows, then make the loop seamless by cross-fading the
last `--xfade` frames into the first ones. Writes campfire_atlas.webp + campfire.fx.json (fx.ts Flipbook format).
"""
import argparse, json, os, subprocess, tempfile
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('clip'); ap.add_argument('out')
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--frames', type=int, default=48); ap.add_argument('--fps', type=float, default=24)
ap.add_argument('--roi', default=''); ap.add_argument('--gmax', type=float, default=0.86); ap.add_argument('--cell', default='256,320'); ap.add_argument('--black', type=float, default=0.06)
ap.add_argument('--xfade', type=int, default=12); ap.add_argument('--gain', type=float, default=1.0); ap.add_argument('--size_m', default='0.9,1.125')
ap.add_argument('--bottom_fade', type=float, default=0.10); ap.add_argument('--id', default='campfire'); ap.add_argument('--quality', type=int, default=88)
ap.add_argument('--hflip', action='store_true'); ap.add_argument('--side_fade', type=float, default=0.12); ap.add_argument('--top_fade', type=float, default=0.08)
a = ap.parse_args()
cw, ch = map(int, a.cell.split(',')); N = a.frames
tmp = tempfile.mkdtemp()
vf = []
if a.roi: x0, y0, x1, y1 = map(int, a.roi.split(',')); vf.append(f'crop={x1 - x0}:{y1 - y0}:{x0}:{y0}')
vf += [f'fps={a.fps}', f'scale={cw}:{ch}:flags=lanczos'] + (['hflip'] if a.hflip else [])
n_src = N + a.xfade
subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a.t0), '-i', a.clip, '-vf', ','.join(vf), '-frames:v', str(n_src), f'{tmp}/f%04d.png'], check=True)
fr = [np.asarray(Image.open(f'{tmp}/f{i + 1:04d}.png').convert('RGB')).astype(np.float32) / 255 for i in range(n_src)]
# seamless loop: frame i (i < xfade) = mix(clip[N + i], clip[i], (i+0.5)/xfade)
out = []
for i in range(N):
  f = fr[i]
  if i < a.xfade: w = (i + 0.5) / a.xfade; f = fr[N + i] * (1 - w) + f * w
  out.append(f)
yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32); u = (xx + 0.5) / cw; v = (yy + 0.5) / ch   # v: 0 top
edge = np.clip(np.minimum(u, 1 - u) / a.side_fade, 0, 1) * np.clip(v / a.top_fade, 0, 1) * np.clip((1 - v) / max(a.bottom_fade, 1e-3), 0, 1)
edge = edge * edge * (3 - 2 * edge)
# flame-shaped envelope instead of a straight card edge: half-width narrows from ~0.5 at the base to ~0.22 at the top,
# so no vertical column edge or flat top shows from a crouch
hw = 0.56 - 0.3 * (1 - v)
env = np.clip((hw - np.abs(u - 0.5)) / 0.3, 0, 1); env = env * env * (3 - 2 * env)
edge = edge * env
cols = int(np.ceil(np.sqrt(N * ch / cw))); rows = int(np.ceil(N / cols))
atlas = np.zeros((rows * ch, cols * cw, 4), np.uint8); atlas[..., 3] = 255   # opaque alpha: browsers premultiply on decode and would zero RGB under alpha 0 (drawn additively, alpha unused)
for i, f in enumerate(out):
  lin = np.power(f, 2.2)                                   # display -> linear, knee off the black floor in linear
  b = a.black ** 2.2; lin = np.maximum(lin - b, 0) / (1 - b)
  lin = lin * a.gain * edge[..., None]
  lin = 1.15 * lin / (1 + 0.15 * lin)   # soft shoulder on clipped highlights
  lin[..., 1] = np.minimum(lin[..., 1], lin[..., 0] * a.gmax)   # clipped red channel in the video leaves green-yellow fringes: hold green under red
  rgb = np.power(np.clip(lin, 0, 1), 1 / 2.2)             # back to display code values (fx.ts raises to 2.2)
  r, c = divmod(i, cols); atlas[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw, :3] = (rgb * 255 + 0.5).astype(np.uint8)
os.makedirs(a.out, exist_ok=True)
Image.fromarray(atlas, 'RGBA').save(f'{a.out}/{a.id}_atlas.webp', quality=a.quality, method=6, exact=True)
sz = list(map(float, a.size_m.split(',')))
meta = {'id': a.id, 'kind': 'fire', 'atlas': f'{a.id}_atlas.webp', 'cols': cols, 'rows': rows, 'frames': N, 'fps': a.fps, 'cell_px': [cw, ch], 'size_m': sz,
        'pivot': 'bottom_centre', 'blend': 'additive', 'loop': True, 'loop_how': f'crossfade {a.xfade}', 'premultiplied': True,
        'source': os.path.basename(a.clip) + f' t0={a.t0} roi={a.roi} (night footage, Wikimedia Commons; see credits)'}
json.dump(meta, open(f'{a.out}/{a.id}.fx.json', 'w'), indent=1)
print(json.dumps({k: meta[k] for k in ('cols', 'rows', 'frames')}), os.path.getsize(f'{a.out}/{a.id}_atlas.webp') // 1024, 'KB')
