# Pack flipbook frames into one game atlas + game-readiness gates.
#   python3 atlas.py FX_DIR [--cols 8] [--loop 12]
# Reads FX_DIR/flip/NNNN.png (premultiplied RGBA), writes FX_DIR/game/<id>_atlas.webp (+ _atlas.png lossless) and
# <id>.fx.json (what the engine needs: grid, fps, size in metres, pivot, blend, loop) and FX_DIR/atlas_gates.json.
# Gates (each says what a player would see if it failed):
#   edge_leak    the effect touches the cell border -> a hard square edge cuts the flame/smoke in game (sim domain too small);
#                for one-shot gas effects also fails when the sim's open boundary deleted more smoke than fx_meta.domain allows
#   loop_seam    after the loop crossfade, the jump from last to first frame is bigger than a normal frame step -> a pop every loop.
#                For frames that loop as made (fx_meta loop_exact / loop_check, e.g. folded particles, rain ripples) the maker's
#                own measurement (pops, count, light, world) must pass too: an image seam alone can't see a mid-loop pop
#   fill         the effect fills too little of its cell -> wasted texture memory and blurry fire
#   budget       atlas larger than 4096 px or file larger than the limit -> too heavy for phones
#   alive        frames barely change -> a frozen-looking effect
import sys, os, json, glob, io, numpy as np
from PIL import Image
D = os.path.abspath(sys.argv[1]); a = sys.argv[2:]
def opt(k, d): return type(d)(a[a.index(k) + 1]) if k in a else d
SPARSE = {'sparks', 'embers', 'rain', 'snow', 'splash', 'lightning', 'debris'}   # thin specks: low cell fill is their nature
ALIVE_MIN = {'smoke': 0.02, 'steam': 0.02, 'dust': 0.02}   # slow drifting media change little per frame (footage 'change' stat judges the rate)
COLS = opt('--cols', 8); LOOP = opt('--loop', 12); MAXPX = opt('--max', 4096); MAXMB = opt('--mb', 3.0)
meta = json.load(open(os.path.join(D, 'fx_meta.json'))); ID = meta['id']
F = [np.asarray(Image.open(f).convert('RGBA'), np.float32) / 255 for f in sorted(glob.glob(os.path.join(D, 'flip', '*.png')))]
n = len(F); H, W = F[0].shape[:2]
# loop: crossfade the last LOOP frames into the first LOOP (frame i of the tail blends toward frame i of the head), then
# drop the head: the clip plays tail->body seamlessly (standard flipbook loop; premultiplied so a plain mix is right)
loop = meta.get('loop', True) and n > 3 * LOOP
if loop:
  body = F[LOOP:]; tail = body[-LOOP:]
  for i in range(LOOP):
    w = (i + 1) / (LOOP + 1); body[len(body) - LOOP + i] = tail[i] * (1 - w) + F[i] * w
  F = body; n = len(F)
LC = meta.get('loop_check') or {}
claim = bool(meta.get('loop_exact') or meta.get('loop_check'))   # the maker says its frames already loop: the engine must cycle them
cyc = bool(loop or claim)
# auto-crop every frame to the union of where the effect ever shows (+4% margin): a small flame in a tall sim domain
# wasted 95% of the texture (fill gate). The bottom stays put for ground-rooted effects so the pivot is still the ground.
U = np.max([f[..., 3] for f in F], 0) > 0.02
if U.any() and not meta.get('tile_x'):
  ys, xs = np.nonzero(U); m = max(2, int(0.04 * max(H, W)))
  y0, y1 = max(0, ys.min() - m), (H if meta.get('ground_cut') else min(H, ys.max() + m + 1)); cxm = W / 2
  half = max(cxm - max(0, xs.min() - m), min(W, xs.max() + m + 1) - cxm)        # keep it centred on the pivot
  x0, x1 = int(max(0, cxm - half)), int(min(W, cxm + half))
  sm = meta.get('size_m') or [1, 1]
  meta['size_m'] = [sm[0] * (x1 - x0) / W, sm[1] * (y1 - y0) / H]; F = [f[y0:y1, x0:x1] for f in F]; H, W = F[0].shape[:2]
steps = [float(np.abs(F[i + 1] - F[i]).mean()) for i in range(n - 1)]
ALIVE = ALIVE_MIN.get(meta['kind'], 0.05)
REF = (lambda f: np.abs(f - np.array([0.5, 0.5, 1.0, 1.0], np.float32)).mean()) if meta.get('blend') == 'normal_map' else (lambda f: np.abs(f).mean())   # normal maps: change vs the flat surface
seam = float(np.abs(F[0] - F[-1]).mean()); med = float(np.median(steps))
border = max(2, H // 64)
if meta.get('tile_x'):
  # a tiling sheet (rain): left and right edges must continue into each other instead of staying empty
  # judged against neighbouring interior columns: across the seam the sheet must change no more than across any column
  def jump(f, i, j): return float(np.abs(f[:, i, 3] - f[:, j, 3]).mean())
  seam_d = np.mean([jump(f, -1, 0) for f in F]); inner = np.mean([jump(f, k, k + 1) for f in F for k in range(0, W - 1, max(1, W // 16))])
  edge = float(0.03 * seam_d / max(inner, 1e-6) / 1.5)   # 0.03 (the gate) when the seam jump is 1.5x a normal column step
else:
  edge = max(float(max(f[:border, :, 3].max() if not meta.get('top_cut') else 0, f[-border:, :, 3].max() if not meta.get('ground_cut') else 0, f[:, :border, 3].max(), f[:, -border:, 3].max())) for f in F)
# the bottom edge is allowed to touch for ground-rooted effects (fire, splash) when meta says ground_cut
cov = [f[..., 3] > 0.02 for f in F]
fill = float(np.mean([m.mean() for m in cov]))
rows = int(np.ceil(n / COLS)); A = np.zeros((rows * H, COLS * W, 4), np.float32)
for i, f in enumerate(F): r, c = divmod(i, COLS); A[r * H:(r + 1) * H, c * W:(c + 1) * W] = f
os.makedirs(os.path.join(D, 'game'), exist_ok=True)
im = Image.fromarray((np.clip(A, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')
im.save(os.path.join(D, 'game', ID + '_atlas.png'))
b = io.BytesIO(); im.save(b, 'WEBP', quality=90, method=6); open(os.path.join(D, 'game', ID + '_atlas.webp'), 'wb').write(b.getvalue())
mb = len(b.getvalue()) / 1e6
fx = {'id': ID, 'kind': meta['kind'], 'atlas': ID + '_atlas.webp', 'cols': COLS, 'rows': rows, 'frames': n, 'fps': meta['fps'],
      'cell_px': [W, H], 'size_m': [round(v, 3) for v in meta.get('size_m') or []], 'pivot': meta.get('pivot', 'bottom_centre'), 'blend': meta.get('blend'),
      'loop': cyc, 'loop_how': 'crossfade' if loop else ('exact' if claim else None), 'tile_x': bool(meta.get('tile_x')), 'premultiplied': True, 'light': meta.get('light'), 'smoke_albedo': meta.get('smoke_albedo'), 'source': 'tools/pipes/effects (own solver, real-light render)'}
json.dump(fx, open(os.path.join(D, 'game', ID + '.fx.json'), 'w'), indent=1)
# a gas effect's domain check (fx_meta.domain, bake_gas): smoke the sim's open boundary deleted. The border alpha alone
# can't see it, because the sponge and the soft window fade a cut-off cloud to nothing at the edge
DM = meta.get('domain') or {}; dj = bool(DM.get('judged'))
G = {'edge_leak': {'value': round(edge, 4), 'max': 0.03, 'domain_lost': DM.get('lost_share'), 'domain_max': DM.get('max'), 'domain_judged': dj,
                   'pass': bool(edge <= 0.03 and (not dj or DM.get('pass', True)))},
     # the jump back to frame 0 must look like an ordinary frame step: no bigger than the 95th-percentile step x 1.2
     'loop_seam': {'value': round(seam / max(float(np.percentile(steps, 95)), 1e-6), 2), 'max': 1.2, 'judged': cyc, 'maker_check': LC.get('pass'),
                   'pass': bool(not cyc or (seam <= 1.2 * float(np.percentile(steps, 95)) and LC.get('pass', True)))},
     'fill': {'value': round(fill, 3), 'min': meta.get('fill_min', 0.12), 'sparse_kind': meta['kind'] in SPARSE, 'pass': fill >= meta.get('fill_min', 0.12) or meta['kind'] in SPARSE},
     'budget': {'px': list(im.size), 'mb': round(mb, 2), 'pass': max(im.size) <= MAXPX and mb <= MAXMB},
     'alive': {'value': round(med / max(float(np.mean([REF(f) for f in F])), 1e-6), 3), 'min': ALIVE, 'pass': med / max(float(np.mean([REF(f) for f in F])), 1e-6) >= ALIVE}}
# a gas sim that blew up (low drag + vorticity: umax in the km/s while real plumes and fireballs stay under ~60 m/s)
# flushes all its smoke out of the domain in a frame or two and renders as nothing; the domain check is off for
# looping smoke, so catch it from the solver's own velocity record (fx_meta.stats, bake_gas)
ST = meta.get('stats') if isinstance(meta.get('stats'), dict) else {}
UM = float(ST.get('umax_max', ST.get('umax', 0.0)))
if 'umax' in ST: G['stable'] = {'value': round(UM, 1), 'max': 60.0, 'pass': UM <= 60.0}
G['pass'] = all(v['pass'] for v in G.values() if isinstance(v, dict))
json.dump(G, open(os.path.join(D, 'atlas_gates.json'), 'w'), indent=1)
print('ATLAS', ID, 'frames', n, 'px', im.size, '%.2f MB' % mb, 'PASS' if G['pass'] else 'FAIL', json.dumps({k: v for k, v in G.items() if k != 'pass'}))
