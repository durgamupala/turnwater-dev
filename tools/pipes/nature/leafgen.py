# Leaf-sprig atlas for grown plants (grow.py): photographs of the species' shoots, cut out and packed 2x2.
#   python3 leafgen.py SPECIES.json ID OUT_DIR [COMFY_DIR]      (GPU pod with ComfyUI on :8188)
#   -> OUT_DIR/ID_atlas.png (RGBA 2048, straight alpha), OUT_DIR/leafgen.json (picks + scores), OUT_DIR/cands/*.png
# Sprig photos come from Z-Image-Turbo (Apache-2.0) as flat-lay specimen shots on white; that's how botanical
# reference photos look, and white keys cleanly. Each candidate is cut out (distance from the paper white, with a
# soft edge, holes kept), rejected if it touches the border (cropped sprig) or covers < 12% / > 70% of its frame, then
# CLIP-scored against the species' words; the best four become the atlas cells, each with its stem end at the cell's
# bottom centre (grow.py hangs cards from that edge). Colour is checked against real foliage: leaves greener than
# real (saturation) or paler than real (luma) are graded back.
import json, os, sys, glob, shutil
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'props'))
SPEC, ID, OUT = sys.argv[1:4]; COMFY = sys.argv[4] if len(sys.argv) > 4 else '/workspace/ComfyUI'
S = next(p for p in json.load(open(SPEC))['plants'] if p['id'] == ID); os.makedirs(OUT + '/cands', exist_ok=True)
import comfy
comfy.wait_up()
def zimage(text, seed, prefix):
  p = {'28': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
       '30': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
       '29': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
       '11': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['28', 0], 'shift': 3}},
       '27': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['30', 0], 'text': text}},
       '33': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['27', 0]}},
       '13': {'class_type': 'EmptySD3LatentImage', 'inputs': {'width': 1024, 'height': 1024, 'batch_size': 1}},
       '3': {'class_type': 'KSampler', 'inputs': {'model': ['11', 0], 'positive': ['27', 0], 'negative': ['33', 0], 'latent_image': ['13', 0],
             'seed': seed, 'steps': 8, 'cfg': 1, 'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': 1}},
       '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['29', 0]}},
       '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': prefix}}}
  im = comfy.run(p)['outputs']['9']['images'][0]; return os.path.join(COMFY, 'output', im.get('subfolder', ''), im['filename'])
def cutout(png):
  a = np.asarray(Image.open(png).convert('RGB')).astype(np.float32) / 255
  paper = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)]), 0)
  d = np.linalg.norm(a - paper, axis=2); sat = a.max(2) - a.min(2)
  al = np.clip((np.maximum(d, 1.6 * sat) - 0.06) / 0.12, 0, 1)     # leaf vs paper; shadows on paper are grey (low sat), leaves are not
  m = Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
  al = np.asarray(m).astype(np.float32) / 255
  # decontaminate the edge: undo the white fringe (straight alpha, colour divided out of the paper mix)
  rgb = np.clip((a - (1 - al[..., None]) * paper) / np.maximum(al[..., None], 0.15), 0, 1)
  return rgb, al
import torch, open_clip
cm, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device='cuda'); tok = open_clip.get_tokenizer('ViT-L-14')
labels = ['a photograph of ' + S['name'] + ' leaves on a twig', 'a drawing or illustration of leaves', 'leaves of a different plant', 'a flower', 'fruit']
with torch.no_grad(): T = cm.encode_text(tok(labels).cuda()); T = T / T.norm(dim=-1, keepdim=True)
prompt = S['src']['leaf_prompt']; pool = []
for k in range(int(os.environ.get('LEAF_CANDS', 12))):
  try:
    src = zimage(prompt, 4100 + 31 * k, 'tw_leaf_%s_%d' % (ID, k)); rgb, al = cutout(src)
    cover = float((al > 0.5).mean()); edge = float(np.concatenate([al[:6].ravel(), al[-6:].ravel(), al[:, :6].ravel(), al[:, -6:].ravel()]).mean())
    with torch.no_grad():
      e = cm.encode_image(pre(Image.open(src).convert('RGB')).unsqueeze(0).cuda()); e = e / e.norm(dim=-1, keepdim=True); sc = float((100 * e @ T.T).softmax(-1)[0, 0])
    ok = 0.12 < cover < 0.7 and edge < 0.02
    shutil.copy(src, '%s/cands/%d.png' % (OUT, k)); pool.append({'k': k, 'clip': round(sc, 3), 'cover': round(cover, 3), 'edge': round(edge, 4), 'ok': ok, 'rgb': rgb, 'al': al})
    print('LEAF', k, sc, cover, edge, ok, flush=True)
  except Exception as ex: print('LEAFFAIL', k, repr(ex)[:300])
best = sorted([p for p in pool if p['ok']], key=lambda p: -p['clip'])[:4]
if len(best) < 4: best += sorted([p for p in pool if not p['ok']], key=lambda p: -p['clip'])[:4 - len(best)]
# colour: real broadleaf foliage in daylight sits around sRGB luma 0.25-0.40, saturation 0.25-0.45 (leaf albedo
# 0.05-0.12 linear); generated leaves tend to be lusher. Grade toward the band without changing hue.
cells = []
for p in best:
  al = p['al']; rgb = p['rgb']; m = al > 0.5
  lum = (rgb[m] @ np.array([0.2126, 0.7152, 0.0722])).mean(); s = (rgb[m].max(1) - rgb[m].min(1)).mean()
  g = np.clip(0.32 / max(lum, 1e-3), 0.75, 1.15); ks = np.clip(0.38 / max(s, 1e-3), 0.7, 1.0)
  mean = rgb[m].mean(0); rgb = np.clip(((rgb - rgb.mean(2, keepdims=True)) * ks + rgb.mean(2, keepdims=True)) * g, 0, 1)
  ys, xs = np.where(m); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
  im = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), 'RGBA').crop((x0, y0, x1 + 1, y1 + 1))
  # stem end at the bottom: the stem is the end of the long axis with the least leaf mass
  w, h = im.size
  if w > h: im = im.rotate(90, expand=True); w, h = h, w
  A = np.asarray(im)[..., 3] > 128
  if A[: h // 5].sum() < A[-h // 5:].sum(): im = im.rotate(180)
  sc_ = 1000 / max(w, h); im = im.resize((max(1, int(w * sc_)), max(1, int(h * sc_))), Image.LANCZOS)
  cell = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0)); cell.paste(im, ((1024 - im.size[0]) // 2, 1024 - im.size[1] - 8)); cells.append(cell)
atlas = Image.new('RGBA', (2048, 2048), (0, 0, 0, 0))
for i, c in enumerate(cells): atlas.paste(c, ((i % 2) * 1024, (1 - i // 2) * 1024))   # glTF v is flipped: cell 0 = bottom-left in UV
# bleed colour into transparent texels (mip-mapped cut-outs otherwise grow dark/white halos)
A = np.asarray(atlas).astype(np.float32); al = A[..., 3:] / 255; rgb = A[..., :3]
blur = np.asarray(Image.fromarray(rgb.astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)
wb = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)[..., None] / 255
fill = blur / np.maximum(wb, 1e-3); rgb = np.where(al > 0.02, rgb, np.clip(fill, 0, 255))
Image.fromarray(np.dstack([rgb, A[..., 3]]).astype(np.uint8), 'RGBA').save('%s/%s_atlas.png' % (OUT, ID))
json.dump([{k: v for k, v in p.items() if k not in ('rgb', 'al')} for p in pool], open(OUT + '/leafgen.json', 'w'), indent=1)
print('LEAFGEN', ID, 'picked', [p['k'] for p in best], 'ok', sum(p['ok'] for p in pool), 'of', len(pool))
