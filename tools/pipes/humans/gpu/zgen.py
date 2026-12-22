# Repaint the cloth of each rendered view with Z-Image Turbo (Apache-2.0) through the pod's ComfyUI: img2img with a
# latent noise mask, so only clothes change and their folds/drape stay (denoise < 1). Writes <view>_g.png next to
# the views and a contact sheet (base | repaint) per crop.
#   python3 zgen.py VIEWDIR DENOISE [--prompt-set era1] [--seed 7]
import sys, os, json, shutil, random
import numpy as np
from PIL import Image
sys.path.insert(0, os.environ.get('PROPS', '/workspace/src/tools/pipes/props')); import comfy
VD, DN = sys.argv[1], float(sys.argv[2]); SEED = int(os.environ.get('ZSEED', '7'))
CIN, COUT = '/workspace/ComfyUI/input', '/workspace/ComfyUI/output'
CL = [int(x) for x in os.environ.get('ZCLS', os.environ.get('BAKE_CLS', '4,5,6')).split(',')]
STYLE = ('Real photograph, plain solid colours, no pattern, no tie-dye, no camouflage, natural daylight, documentary photo of a young African woman from the Stone Age. '
         'She wears clothes hand-made from tanned animal hide: ')
P = {'full': STYLE + 'a short-sleeved tunic of soft brushed deerskin with visible thick sinew stitching along the shoulder '
             'and side seams, a raw uneven hem, smoke-tanned leather with one smooth even pale-brown tone, plain undyed leather, natural creases; '
             'fitted buckskin leggings with a laced side seam; soft hide moccasins tied with leather thong. '
             'Realistic leather texture, no modern fabric, no print, no logo, no zip, no buttons.',
     'top': STYLE + 'close-up of a short-sleeved tunic of soft smoke-tanned deerskin, thick hand sinew stitching on the '
            'shoulder and side seams, raw cut edges, real suede nap and leather grain, one even plain tone, natural creases. No print, no logo.',
     'legs': STYLE + 'close-up of fitted buckskin leggings, soft plain suede of one even tone with real leather grain, a hand-laced side seam '
             'with leather thong, natural creases at the knees, worn and dusty. No denim, no pockets, no rivets.',
     'feet': STYLE + 'close-up of soft hide moccasins, one-piece tanned leather gathered and stitched over the toes, '
             'tied around the ankle with a leather thong, dusty and worn. No rubber soles, no laces, no logo.'}
views = json.load(open(os.path.join(VD, 'views.json'))); comfy.wait_up()


def wf(img, msk, text, seed, prefix, w, h):
  return {
    '28': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'z_image_turbo_bf16.safetensors', 'weight_dtype': 'default'}},
    '30': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'qwen_3_4b.safetensors', 'type': 'lumina2', 'device': 'default'}},
    '29': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'ae.safetensors'}},
    '11': {'class_type': 'ModelSamplingAuraFlow', 'inputs': {'model': ['28', 0], 'shift': 3}},
    '27': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['30', 0], 'text': text}},
    '33': {'class_type': 'ConditioningZeroOut', 'inputs': {'conditioning': ['27', 0]}},
    '40': {'class_type': 'LoadImage', 'inputs': {'image': img}},
    '41': {'class_type': 'LoadImageMask', 'inputs': {'image': msk, 'channel': 'red'}},
    '42': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['40', 0], 'vae': ['29', 0]}},
    '43': {'class_type': 'SetLatentNoiseMask', 'inputs': {'samples': ['42', 0], 'mask': ['41', 0]}},
    '3': {'class_type': 'KSampler', 'inputs': {'model': ['11', 0], 'positive': ['27', 0], 'negative': ['33', 0], 'latent_image': ['43', 0],
          'seed': seed, 'steps': int(os.environ.get('ZSTEPS', '9')), 'cfg': 1, 'sampler_name': 'res_multistep', 'scheduler': 'simple', 'denoise': DN}},
    '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['29', 0]}},
    '9': {'class_type': 'SaveImage', 'inputs': {'images': ['8', 0], 'filename_prefix': prefix}},
  }


def dilate(m, r):
  o = m.copy()
  for _ in range(r):
    o[1:] |= m[:-1]; o[:-1] |= m[1:]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]; m = o.copy()
  return o


tag = os.path.basename(os.path.normpath(VD)); rows = {}
for i, v in enumerate(views):
  n = v['name']; c = Image.open(os.path.join(VD, n + '_c.png')).convert('RGBA')
  bg = Image.new('RGBA', c.size, (150, 152, 156, 255)); bg.alpha_composite(c); base = bg.convert('RGB')   # photo-grey backdrop
  m = np.isin(np.array(Image.open(os.path.join(VD, n + '_m.png')).convert('RGB'))[..., 0], CL); m = dilate(m, int(os.environ.get('ZDILATE', '8')))
  bi, mi = '%s_%s_c.png' % (tag, n), '%s_%s_m.png' % (tag, n)
  base.save(os.path.join(CIN, bi)); Image.fromarray((m * 255).astype(np.uint8)).convert('RGB').save(os.path.join(CIN, mi))
  h = comfy.run(wf(bi, mi, P[v['crop']], SEED + i, 'ama_%s_%s' % (tag, n), v['w'], v['h']))
  im = h['outputs']['9']['images'][0]; src = os.path.join(COUT, im.get('subfolder', ''), im['filename'])
  g = Image.open(src).convert('RGB')
  if g.size != base.size: g = g.resize(base.size, Image.LANCZOS)
  # outside the cloth mask keep the base exactly (the model also redraws the unmasked latent edge a little)
  mm = Image.fromarray((m * 255).astype(np.uint8)); out = Image.composite(g, base, mm); out.save(os.path.join(VD, n + '_g.png'))
  rows.setdefault(v['crop'], []).append((base, out)); print('ZGEN', n, flush=True)
for crop, pr in rows.items():
  w, h = pr[0][0].size; s = 0.5; tw, th = int(w * s), int(h * s)
  sheet = Image.new('RGB', (tw * len(pr), th * 2), (40, 40, 40))
  for j, (a, b) in enumerate(pr): sheet.paste(a.resize((tw, th)), (j * tw, 0)); sheet.paste(b.resize((tw, th)), (j * tw, th))
  sheet.save(os.path.join(VD, 'sheet_%s.jpg' % crop), quality=88)
print('ZGEN_DONE', len(views))
