# Judge the time-power looks on REAL footage (ref_footage.py looks_motion clips). For every clip and look:
#   grounded  : still reads as footage, not CGI: CLIP realness z of the looked frame no more than DROP below the
#               untouched frame's (same prompts as qa/photo_ref.py, scored against all real frames)
#   striking  : clearly different from the plain frame (CLIP distance and pixel change above a floor): a power the
#               player can't miss
#   original  : no closer to the stock looks every game uses (cyan sci-fi freeze, bullet time, hologram, glitch, energy
#               shield, VHS rewind) than the plain frame is, plus a margin
#   legible   : the world stays readable (structure correlation of luma >= floor): the player still sees where to go
#   python3 judge_looks.py EFFECTS.json REAL_DIR OUT_DIR
import sys, os, json, glob, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import timelook as tl
SPEC, RD, OD = sys.argv[1:4]; os.makedirs(OD, exist_ok=True)
L = json.load(open(SPEC)).get('looks', {})
import torch, open_clip
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
model, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device=dev); model.eval(); tok = open_clip.get_tokenizer('ViT-L-14-quickgelu')
def emb(ims):
  with torch.no_grad():
    x = torch.stack([pre(Image.fromarray((np.clip(i, 0, 1) * 255).astype(np.uint8))) for i in ims]).to(dev); e = model.encode_image(x).float(); return (e / e.norm(dim=-1, keepdim=True)).cpu().numpy()
def temb(ts):
  with torch.no_grad():
    t = model.encode_text(tok(ts).to(dev)).float(); return (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()
REAL = temb(['a video frame filmed with a real camera', 'a 3D render', 'a CGI visual effect', 'a video game screenshot', 'a digital painting'])
CLICHE = temb(['a blue glowing sci-fi time freeze effect', 'a bullet time effect from an action movie', 'a glowing cyan hologram', 'a digital glitch effect',
               'a VHS rewind effect with scan lines', 'a glowing energy shield', 'a purple magic spell effect'])
def realness(e): return e @ REAL[0] - (e @ REAL[1:].T).mean(-1)
def struct(a, b):
  la, lb = tl.luma(a), tl.luma(b); la = la - tl.blur(la, 6); lb = lb - tl.blur(lb, 6)
  return float((la * lb).sum() / (np.sqrt((la * la).sum() * (lb * lb).sum()) + 1e-9))
ft = json.load(open(os.path.join(RD, 'looks_motion', 'footage.json'))); clips = ft['clips']
LOOKS = {'freeze': lambda F, t: tl.freeze(F, t, L.get('freeze', {})), 'rewind': lambda F, t: tl.rewind(F, t, L.get('rewind', {})),
         'echo': lambda F, t: tl.echo(F, max(0, t - 18), {**L.get('echo', {}), 'dir': 1})}
G = L.get('gates', {}); DROP = G.get('real_drop', 1.0); DIST = G.get('clip_dist', 0.04); PIX = G.get('pix', 0.03); MARG = G.get('cliche_margin', 0.01); LEG = G.get('legible', 0.55)
res = {k: [] for k in LOOKS}; rows = []
allf = []
for c in clips:
  fr = sorted(glob.glob(os.path.join(RD, 'looks_motion', 'frames', c['tag'] + '_*.jpg')))
  F = [np.asarray(Image.open(f).convert('RGB'), np.float32) / 255 for f in fr]; allf.append(F)
# realness is a z-score against every real frame we have (all clips), as the photo bar does
pool = emb([F[i] for F in allf for i in range(0, len(F), max(1, len(F) // 4))]); pr = realness(pool); rm, rs = float(pr.mean()), float(pr.std() + 1e-4)
for c, F in zip(clips, allf):
  t = len(F) // 2 + 9 if len(F) > 30 else len(F) - 1; src = F[t]; es = emb([src])[0]; zs = (realness(es) - rm) / rs; cs = float((CLICHE @ es).max())
  row = [('source', src)]
  for k, fn in LOOKS.items():
    o = fn(F, t); e = emb([o])[0]; z = (realness(e) - rm) / rs; d = 1 - float(e @ es); px = float(np.abs(o - src).mean()); cl = float((CLICHE @ e).max()); lg = struct(src, o)
    iss = []
    if z < zs - DROP: iss.append('reads as CGI (z %+.1f vs plain %+.1f)' % (z, zs))
    if d < DIST and px < PIX: iss.append('too subtle (clip %.3f px %.3f)' % (d, px))
    if cl > cs + MARG: iss.append('closer to stock game looks (%.3f vs %.3f)' % (cl, cs))
    if lg < LEG: iss.append('world unreadable (struct %.2f)' % lg)
    res[k].append({'clip': c['title'], 'real_z': round(float(z), 2), 'plain_z': round(float(zs), 2), 'clip_dist': round(d, 3), 'pix': round(px, 3), 'cliche': round(cl, 3), 'plain_cliche': round(cs, 3), 'legible': round(lg, 2), 'issues': iss})
    row.append((k + (' OK' if not iss else ' X'), o))
  rows.append((c['title'][5:50], row))
# Unmaking: judged on real photogrammetry scans rendered into real photographed places (unmake_render.py -> unmake_objects/),
# at three points of the front. Same four questions, plus 'stands': what is left must still reach the ground (the front
# runs top-down; a half-object hanging in the air is the first thing a player would call fake). Its shadow fades with it.
UM = os.path.join(HERE, 'unmake_objects')
if os.path.isfile(os.path.join(UM, 'objects.json')):
  res['unmaking'] = []
  for mid in json.load(open(os.path.join(UM, 'objects.json'))):
    A = np.asarray(Image.open(os.path.join(UM, mid + '.png')).convert('RGBA'), np.float32) / 255; B = np.asarray(Image.open(os.path.join(UM, mid + '_plate.png')).convert('RGB'), np.float32) / 255
    Sh = np.asarray(Image.open(os.path.join(UM, mid + '_shadow.png')), np.float32)[..., None] / 255; m0 = A[..., 3] > 0.5; bot0 = int(np.nonzero(m0.any(1))[0].max())
    src = A[..., :3] * A[..., 3:] + B * Sh * (1 - A[..., 3:]); es = emb([src])[0]; zs = (realness(es) - rm) / rs; cs = float((CLICHE @ es).max()); row = [('source', src)]
    for p in (0.25, 0.5, 0.75):
      rgb, a = tl.unmaking(A[..., :3], A[..., 3], p, L.get('unmaking', {})); left = float((a > 0.5).sum() / max(m0.sum(), 1))
      o = rgb * a[..., None] + B * (1 - (1 - Sh) * min(1.0, left)) * (1 - a[..., None])
      e = emb([o])[0]; z = (realness(e) - rm) / rs; d = 1 - float(e @ es); px = float(np.abs(o - src).mean()); cl = float((CLICHE @ e).max()); lg = struct(B, o)
      solid = (a > 0.5) & m0; bot = int(np.nonzero(solid.any(1))[0].max()) if solid.any() else bot0
      iss = []
      if z < zs - DROP: iss.append('reads as CGI (z %+.1f vs plain %+.1f)' % (z, zs))
      if d < DIST and px < PIX: iss.append('too subtle (clip %.3f px %.3f)' % (d, px))
      if cl > cs + MARG: iss.append('closer to stock game looks (%.3f vs %.3f)' % (cl, cs))
      if lg < LEG: iss.append('world unreadable (struct %.2f)' % lg)
      if left > 0.03 and bot < bot0 - 3: iss.append('what is left hangs in the air (lowest row %d vs ground %d)' % (bot, bot0))
      res['unmaking'].append({'clip': '%s @%.2f' % (mid, p), 'real_z': round(float(z), 2), 'plain_z': round(float(zs), 2), 'clip_dist': round(d, 3), 'pix': round(px, 3), 'cliche': round(cl, 3), 'plain_cliche': round(cs, 3), 'legible': round(lg, 2), 'left': round(left, 2), 'issues': iss})
      row.append(('unmaking %.2f' % p + (' OK' if not iss else ' X'), o))
    rows.append((mid, row))
# Frozen lightning (frozen_bolt.py output in REAL_DIR/frozen_bolt): the stroke frame vs the frozen frames, same questions
# as the other looks (grounded, striking, not a stock look, legible). The shock radius itself is checked in tests.
FB = os.path.join(RD, 'frozen_bolt')
if os.path.isfile(os.path.join(FB, 'frozen.json')):
  res['frozen_bolt'] = []; src = np.asarray(Image.open(os.path.join(FB, 'stroke.jpg')).convert('RGB'), np.float32) / 255; es = emb([src])[0]
  zs = (realness(es) - rm) / rs; cs = float((CLICHE @ es).max()); row = [('stroke', src)]; LB = L.get('frozen_bolt', {})
  for t in LB.get('times_ms', [0.2, 1.0, 4.0]):
    o = np.asarray(Image.open(os.path.join(FB, 'frozen_%gms.jpg' % t)).convert('RGB'), np.float32) / 255
    e = emb([o])[0]; z = (realness(e) - rm) / rs; d = 1 - float(e @ es); px = float(np.abs(o - src).mean()); cl = float((CLICHE @ e).max()); lg = struct(src, o)
    iss = []
    if z < zs - DROP: iss.append('reads as CGI (z %+.1f vs plain %+.1f)' % (z, zs))
    if d < DIST and px < PIX: iss.append('too subtle (clip %.3f px %.3f)' % (d, px))
    if cl > cs + MARG: iss.append('closer to stock game looks (%.3f vs %.3f)' % (cl, cs))
    if lg < LEG: iss.append('world unreadable (struct %.2f)' % lg)
    res['frozen_bolt'].append({'clip': 'bolt @%gms' % t, 'real_z': round(float(z), 2), 'plain_z': round(float(zs), 2), 'clip_dist': round(d, 3), 'pix': round(px, 3), 'cliche': round(cl, 3), 'plain_cliche': round(cs, 3), 'legible': round(lg, 2), 'issues': iss})
    row.append(('frozen %gms' % t + (' OK' if not iss else ' X'), o))
  rows.append(('frozen lightning', row))
V = {k: {'pass_share': round(float(np.mean([not r['issues'] for r in v])), 2) if v else 0, 'clips': v} for k, v in res.items()}
for k in V: V[k]['verdict'] = 'PASS' if V[k]['pass_share'] >= G.get('pass_share', 0.8) else 'FIX'
json.dump(V, open(os.path.join(OD, 'looks_verdict.json'), 'w'), indent=1)
nf = len(rows) - len({r['clip'].split(' @')[0] for r in res.get('unmaking', [])}) - (1 if res.get('frozen_bolt') else 0); show = rows[:min(nf, 5)] + rows[nf:]   # some footage rows + every Unmaking object
H = 180; Wc = 320; S = Image.new('RGB', (Wc * 4, (H + 20) * max(1, len(show))), (16, 16, 16)); d = ImageDraw.Draw(S)
for r, (lab, row) in enumerate(show):
  for k, (nm, im) in enumerate(row):
    S.paste(Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((Wc, H)), (k * Wc, r * (H + 20) + 20)); d.text((k * Wc + 4, r * (H + 20) + 4), nm + ('  ' + lab if k == 0 else ''), fill=(255, 255, 255))
S.save(os.path.join(OD, 'looks_sheet.jpg'), quality=90)
print('LOOKS', json.dumps({k: (v['verdict'], v['pass_share']) for k, v in V.items()}))
