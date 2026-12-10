# Props pipeline, GPU half (runs on the rented machine next to a ComfyUI server):
#   1. concept photo per prop with Z-Image-Turbo (Apache-2.0), N candidates
#   2. image -> textured 3D with Pixal3D (MIT) or TRELLIS.2 (MIT) via ComfyUI's native nodes (no non-commercial deps)
#   python3 generate.py PROPS.json COMFY_DIR OUT_DIR [--only id,id] [--cands 2] [--model pixal3d|trellis2]
import json, os, sys, glob, shutil, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comfy
from ui2api import convert

ap = argparse.ArgumentParser()
ap.add_argument('props'); ap.add_argument('comfy'); ap.add_argument('out')
ap.add_argument('--only', default=''); ap.add_argument('--cands', type=int, default=2)
ap.add_argument('--model', default='pixal3d'); ap.add_argument('--faces', type=int, default=60000)
ap.add_argument('--tex', type=int, default=2048); ap.add_argument('--skip-images', action='store_true')
a = ap.parse_args()
cfg = json.load(open(a.props)); props = cfg['props']
if a.only: props = [p for p in props if p['id'] in a.only.split(',')]
os.makedirs(a.out, exist_ok=True)
INP = os.path.join(a.comfy, 'input'); OUTD = os.path.join(a.comfy, 'output')
comfy.wait_up()
info = comfy.get('/object_info')
log = open(os.path.join(a.out, 'generate.log'), 'a')
def say(*x):
  s = ' '.join(str(i) for i in x); print(s, flush=True); log.write(s + '\n'); log.flush()


def zimage(text, seed, prefix):
  p = {
    '28': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
    '30': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
    '29': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
    '11': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['28', 0], 'shift': 3}},
    '27': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['30', 0], 'text': text}},
    '33': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['27', 0]}},
    '13': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 1024, 'height': 1024, 'batch_size': 1}},
    '3': {'class_type': 'KSampler', 'inputs': {'model': ['11', 0], 'positive': ['27', 0], 'negative': ['33', 0], 'latent_image': ['13', 0],
          'seed': seed, 'steps': 8, 'cfg': 1, 'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': 1}},
    '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['29', 0]}},
    '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': prefix}},
  }
  h = comfy.run(p)
  im = h['outputs']['9']['images'][0]
  return os.path.join(OUTD, im.get('subfolder', ''), im['filename'])


ui = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'wf_image_to_3d.json')))
base = convert(ui, info, drop={246, 323, 247, 282, 252})


def to3d(img_name, prefix):
  p = json.loads(json.dumps(base))
  p['122']['inputs']['image'] = img_name
  p['316']['inputs']['value'] = (a.model == 'trellis2')
  p['288']['inputs']['value'] = a.tex
  p['186']['inputs']['target_face_count'] = a.faces
  for k in ('filename_prefix', 'filename'):
    if k in p['322']['inputs']: p['322']['inputs'][k] = prefix
  before = set(glob.glob(OUTD + '/**/*.glb', recursive=True))
  comfy.run(p, timeout=2400)
  new = sorted(set(glob.glob(OUTD + '/**/*.glb', recursive=True)) - before, key=os.path.getmtime)
  if not new: raise RuntimeError('no glb written')
  return new[-1]


json.dump(base, open(os.path.join(a.out, 'api_image_to_3d.json'), 'w'), indent=1)
json.dump({n['type']: info.get(n['type']) for n in ui['nodes'] if n['type'] in info}, open(os.path.join(a.out, 'object_info.json'), 'w'), indent=1)
# concept gate: make 3x the candidates, keep the ones CLIP finds closest to the description and furthest from
# the listed mistakes (e.g. "a metal axe head" for a stone hand axe)
import torch, open_clip
from PIL import Image
cm, _, cpre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device='cuda'); ctok = open_clip.get_tokenizer('ViT-L-14')
@torch.no_grad()
def concept_score(png, pr):
  e = cm.encode_image(cpre(Image.open(png).convert('RGB')).unsqueeze(0).cuda()); e = e / e.norm(dim=-1, keepdim=True)
  labels = ['a photograph of a ' + pr['name'] + ', ' + pr['prompt'][:200]] + pr.get('avoid', []) + ['several different objects', 'a drawing or illustration', 'an object cut off by the frame']
  t = cm.encode_text(ctok(labels).cuda()); t = t / t.norm(dim=-1, keepdim=True)
  return float((100 * e @ t.T).softmax(-1)[0, 0])

# photo bar at the concept stage (10 Dec): a concept must also look like REAL photos of the thing (museum and field
# photos from Commons via qa/photo_ref.py), not only match the words. Score = text match x (0.3 + typicality rank).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try: import photo_ref as PR
except Exception as e: PR = None; say('photo_ref unavailable', repr(e)[:200])
for pr in props:
  d = os.path.join(a.out, pr['id']); os.makedirs(d, exist_ok=True)
  REF = None
  if PR and pr.get('photo_query'):
    try: REF = PR.reference(pr['photo_query'], 24)
    except Exception as e: say('REFFAIL', pr['id'], repr(e)[:200])
  text = pr['prompt'] + '. ' + cfg['style']
  pool = []
  for k in range(a.cands * 3):
    try:
      src = zimage(text, 1000 + 7 * k + sum(map(ord, pr['id'])), 'tw_%s_k%d' % (pr['id'], k))
      sc_ = concept_score(src, pr)
      if REF: rk, _ = PR.typicality(REF, Image.open(src).convert('RGB')); sc_ = sc_ * (0.3 + rk)
      pool.append((sc_, src))
    except Exception as e: say('IMGFAIL', pr['id'], k, repr(e)[:500])
  pool.sort(reverse=True)
  say('CONCEPTS', pr['id'], [round(s, 3) for s, _ in pool])
  for c in range(a.cands):
    t0 = time.time()
    try:
      png = os.path.join(d, 'concept_%d.png' % c)
      if not (a.skip_images and os.path.exists(png)):
        shutil.copy(pool[c][1], png)
      shutil.copy(png, os.path.join(INP, '%s_%d.png' % (pr['id'], c)))
      t1 = time.time()
      g = to3d('%s_%d.png' % (pr['id'], c), '3d/tw_%s_%d' % (pr['id'], c))
      shutil.copy(g, os.path.join(d, 'raw_%d.glb' % c))
      say('OK', pr['id'], c, 'image %.0fs' % (t1 - t0), '3d %.0fs' % (time.time() - t1), os.path.getsize(g) // 1024, 'KB')
    except Exception as e:
      say('FAIL', pr['id'], c, repr(e)[:3000])
say('GENERATE_DONE')
