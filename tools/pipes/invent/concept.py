# Invention pipeline, step 2b: concept photos painted over the engine-form blockout (Z-Image-Turbo image-to-image through
# ComfyUI), N*3 tries, the best N kept by CLIP (closest to the brief, furthest from the listed mistakes, and whose
# outline still matches the blockout). Writes props/<id>/concept_<c>.png for props/generate.py --skip-images.
#   python3 concept.py ITEMS.json COMFY_DIR OUT_DIR BLOCKOUT_DIR [--cands 3] [--denoise 0.62]
import json, os, sys, shutil, argparse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'props'))
import comfy
ap = argparse.ArgumentParser(); ap.add_argument('items'); ap.add_argument('comfy'); ap.add_argument('out'); ap.add_argument('blk')
ap.add_argument('--cands', type=int, default=3); ap.add_argument('--denoise', type=float, default=0.62); a = ap.parse_args()
cfg = json.load(open(a.items)); INP = os.path.join(a.comfy, 'input'); OUTD = os.path.join(a.comfy, 'output'); comfy.wait_up()
import numpy as np, torch, open_clip
from PIL import Image
cm, _, cpre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device='cuda'); tok = open_clip.get_tokenizer('ViT-L-14')

def img2img(text, image, seed, prefix, den):
  p = {'28': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
       '30': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
       '29': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
       '11': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['28', 0], 'shift': 3}},
       '27': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['30', 0], 'text': text}},
       '33': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['27', 0]}},
       '40': {'class_type': 'LoadImage', 'inputs': {'image': image}},
       '41': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['40', 0], 'vae': ['29', 0]}},
       '3': {'class_type': 'KSampler', 'inputs': {'model': ['11', 0], 'positive': ['27', 0], 'negative': ['33', 0], 'latent_image': ['41', 0],
             'seed': seed, 'steps': 8, 'cfg': 1, 'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': den}},
       '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['29', 0]}},
       '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': prefix}}}
  im = comfy.run(p)['outputs']['9']['images'][0]; return os.path.join(OUTD, im.get('subfolder', ''), im['filename'])

def mask(png):   # object outline against the light studio background
  a_ = np.asarray(Image.open(png).convert('L').resize((256, 256)), np.float32) / 255; return a_ < np.median(a_[:16].ravel()) - 0.12

@torch.no_grad()
def clipscore(png, it):
  e = cm.encode_image(cpre(Image.open(png).convert('RGB')).unsqueeze(0).cuda()); e = e / e.norm(dim=-1, keepdim=True)
  labels = ['a photograph of an ' + it['name'] + ', ' + it['prompt'][:180]] + it.get('avoid', []) + ['a drawing or illustration', 'a clay or plastic model', 'an object cut off by the frame']
  t = cm.encode_text(tok(labels).cuda()); t = t / t.norm(dim=-1, keepdim=True); return float((100 * e @ t.T).softmax(-1)[0, 0])

for it in cfg['props']:
  d = os.path.join(a.out, it['id']); os.makedirs(d, exist_ok=True)
  blk = os.path.join(a.blk, it['id'] + '.png'); name = 'blk_' + it['id'] + '.png'; shutil.copy(blk, os.path.join(INP, name)); bm = mask(blk)
  text = it['prompt'] + '. ' + cfg['style']; pool = []
  for k in range(a.cands * 3):
    den = a.denoise + 0.06 * ((k % 3) - 1)
    try:
      src = img2img(text, name, 2000 + 11 * k, 'inv_%s_k%d' % (it['id'], k), den)
      m = mask(src); iou = float((m & bm).sum() / max(1, (m | bm).sum())); s = clipscore(src, it)
      pool.append((s * (0.5 + 0.5 * iou), s, iou, den, src)); print('TRY', it['id'], k, 'clip %.3f iou %.2f den %.2f' % (s, iou, den), flush=True)
    except Exception as e: print('IMGFAIL', it['id'], k, repr(e)[:400], flush=True)
  pool.sort(reverse=True)
  for c in range(min(a.cands, len(pool))): shutil.copy(pool[c][4], os.path.join(d, 'concept_%d.png' % c))
  json.dump([{'score': p[0], 'clip': p[1], 'iou': p[2], 'denoise': p[3]} for p in pool], open(os.path.join(d, 'concepts.json'), 'w'), indent=1)
  print('CONCEPTS', it['id'], [(round(p[1], 2), round(p[2], 2)) for p in pool], flush=True)
