# Hi-res heads for image-to-3D people (GPU, next to ComfyUI). The body concept is 1024 px for a whole person, so the
# face gets ~120 px and TRELLIS gives a clay face. Here: crop the head+neck from the SAME concept photo (same person),
# upscale, Z-Image img2img at low denoise (adds real skin/eye/hair detail, keeps identity), then TRELLIS.2 on that
# portrait -> head_<c>.glb next to raw_<c>.glb. graft.py puts it on the rigged body.
#   python3 heads.py PEOPLE.json COMFY_DIR RESULTS/people [--only ids] [--denoise 0.42]
import json, os, sys, glob, shutil, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'props'))
import comfy
from ui2api import convert
import numpy as np
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('cfg'); ap.add_argument('comfy'); ap.add_argument('out')
ap.add_argument('--only', default=''); ap.add_argument('--denoise', type=float, default=0.42)
ap.add_argument('--faces', type=int, default=70000); ap.add_argument('--best', default=''); ap.add_argument('--tex', type=int, default=2048)
ap.add_argument('--crops', default='')
ap.add_argument('--img-only', action='store_true')   # 20 Dec: portrait only; faces are projected onto the body on CPU (project_face.py)   # DIR of <id>.png front head photos (headshot.py) when the concept photo is gone
a = ap.parse_args()
cfg = json.load(open(a.cfg)); P = {p['id']: p for p in cfg['props']}
INP = os.path.join(a.comfy, 'input'); OUTD = os.path.join(a.comfy, 'output')
comfy.wait_up(); info = comfy.get('/object_info')
ui = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'props', 'wf_image_to_3d.json')))
base = convert(ui, info, drop={246, 323, 247, 282, 252})

def crop_head(png):
  im = Image.open(png).convert('RGB'); a_ = np.asarray(im).astype(np.float32)
  bg = np.median(np.concatenate([a_[:20, :20].reshape(-1, 3), a_[:20, -20:].reshape(-1, 3)]), 0)
  m = np.abs(a_ - bg).sum(-1) > 40
  rows = np.where(m.sum(1) > 3)[0]; y0, y1 = rows[0], rows[-1]; H = y1 - y0
  hh = H / 7.3   # head height of an adult; children get bigger heads, so measure the neck: narrowest row below the head
  band = m[y0:y0 + int(H * 0.25)]
  w = band.sum(1).astype(float); cols = [np.where(r)[0] for r in band]
  # neck = narrowest row between 0.08H and 0.22H that sits under the head (before the T-pose arms widen it)
  lo, hi = int(H * 0.08), int(H * 0.22); neck = lo + int(np.argmin(w[lo:hi])) if hi > lo else int(hh)
  top = [c for c in cols[:max(2, neck)] if len(c)]; cx = float(np.median([c.mean() for c in top]))
  side = int(neck * 1.75); cy = y0 + neck * 0.62
  box = (int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2))
  c = im.crop(box).resize((1024, 1024), Image.LANCZOS)
  return c, box

def img2img(name, text, seed, prefix):
  p = {
    '28': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
    '30': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
    '29': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
    '11': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['28', 0], 'shift': 3}},
    '27': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['30', 0], 'text': text}},
    '33': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['27', 0]}},
    '40': {'class_type': 'LoadImage', 'inputs': {'image': name}},
    '41': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['40', 0], 'vae': ['29', 0]}},
    '3': {'class_type': 'KSampler', 'inputs': {'model': ['11', 0], 'positive': ['27', 0], 'negative': ['33', 0], 'latent_image': ['41', 0],
          'seed': seed, 'steps': 8, 'cfg': 1, 'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': a.denoise}},
    '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['29', 0]}},
    '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': prefix}},
  }
  h = comfy.run(p); im = h['outputs']['9']['images'][0]
  return os.path.join(OUTD, im.get('subfolder', ''), im['filename'])

def to3d(img_name, prefix):
  p = json.loads(json.dumps(base))
  p['122']['inputs']['image'] = img_name; p['316']['inputs']['value'] = True
  p['288']['inputs']['value'] = a.tex; p['186']['inputs']['target_face_count'] = a.faces
  for k in ('filename_prefix', 'filename'):
    if k in p['322']['inputs']: p['322']['inputs'][k] = prefix
  before = set(glob.glob(OUTD + '/**/*.glb', recursive=True)); comfy.run(p, timeout=2400)
  new = sorted(set(glob.glob(OUTD + '/**/*.glb', recursive=True)) - before, key=os.path.getmtime)
  return new[-1]

if a.crops:   # 20 Dec: tr5 never ran heads and its concepts were not pushed: head photos rendered from the rigged bodies
  B = json.load(open(a.best)) if a.best and os.path.exists(a.best) else {}
  for png in sorted(glob.glob(os.path.join(a.crops, '*.png'))):
    pid = os.path.basename(png)[:-4]
    if pid not in P or (a.only and pid not in a.only.split(',')): continue
    c = str(B.get(pid, {}).get('cand', 0)); d = os.path.join(a.out, pid); os.makedirs(d, exist_ok=True)
    outg = os.path.join(d, 'head_%s.glb' % c)
    if os.path.exists(outg) or (a.img_only and os.path.exists(os.path.join(d, 'headimg_%s.png' % c))): continue
    try:
      crop = Image.open(png).convert('RGB').resize((1024, 1024), Image.LANCZOS); cn = 'tw_head_%s_%s.png' % (pid, c)
      crop.save(os.path.join(INP, cn)); crop.save(os.path.join(d, 'headcrop_%s.png' % c))
      text = ('close-up photograph of the head, neck and top of the shoulders of ' + P[pid]['prompt'] +
              '. Facing the camera, plain light grey studio background, soft even light, sharp focus, photorealistic, natural skin with pores, '
              'clear detailed eyes, individual hair strands, no text')
      hp = img2img(cn, text, 4242 + int(c), 'tw_headimg_%s_%s' % (pid, c))
      shutil.copy(hp, os.path.join(d, 'headimg_%s.png' % c)); hn = 'tw_headimg_%s_%s.png' % (pid, c); shutil.copy(hp, os.path.join(INP, hn))
      if a.img_only: print('HEADIMG OK', pid, c, flush=True); continue
      g = to3d(hn, '3d/tw_head_%s_%s' % (pid, c)); shutil.copy(g, outg)
      json.dump({'crops': png, 'denoise': a.denoise}, open(os.path.join(d, 'head_%s.json' % c), 'w'))
      print('HEAD OK', pid, c, os.path.getsize(outg) >> 10, 'KB', flush=True)
    except Exception as e: print('HEAD FAIL', pid, c, repr(e)[:400], flush=True)
  print('HEADS_DONE'); sys.exit(0)
for d in sorted(glob.glob(os.path.join(a.out, '*'))):
  pid = os.path.basename(d)
  if pid not in P or (a.only and pid not in a.only.split(',')): continue
  B = json.load(open(a.best)) if a.best and os.path.exists(a.best) else {}
  for png in sorted(glob.glob(d + '/concept_*.png')):
    if pid in B and png.rsplit('_', 1)[1].split('.')[0] != str(B[pid]['cand']): continue
    c = png.rsplit('_', 1)[1].split('.')[0]; outg = os.path.join(d, 'head_%s.glb' % c)
    if os.path.exists(outg): continue
    try:
      crop, box = crop_head(png); cn = 'tw_head_%s_%s.png' % (pid, c); crop.save(os.path.join(INP, cn)); crop.save(os.path.join(d, 'headcrop_%s.png' % c))
      text = ('close-up photograph of the head, neck and top of the shoulders of ' + P[pid]['prompt'] +
              '. Facing the camera, plain light grey studio background, soft even light, sharp focus, photorealistic, natural skin with pores, '
              'clear detailed eyes, individual hair strands, no text')
      hp = img2img(cn, text, 4242 + int(c), 'tw_headimg_%s_%s' % (pid, c))
      shutil.copy(hp, os.path.join(d, 'headimg_%s.png' % c)); hn = 'tw_headimg_%s_%s.png' % (pid, c); shutil.copy(hp, os.path.join(INP, hn))
      g = to3d(hn, '3d/tw_head_%s_%s' % (pid, c)); shutil.copy(g, outg)
      json.dump({'box': box, 'denoise': a.denoise}, open(os.path.join(d, 'head_%s.json' % c), 'w'))
      print('HEAD OK', pid, c, os.path.getsize(outg) >> 10, 'KB', flush=True)
    except Exception as e: print('HEAD FAIL', pid, c, repr(e)[:400], flush=True)
print('HEADS_DONE')
