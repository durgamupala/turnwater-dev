# Visual defect gate (owner 11 Dec 17:30, after claw hands / helmet hair / blobby boots on the outfit sheets that no
# gate caught). A vision-language model (Qwen2.5-VL-7B-Instruct, Apache-2.0, runs on the pod GPU) looks at OUR
# render and answers a fixed checklist of yes/no defect questions for the subject's kind. The same questions go to
# REAL photos of the subject (refs): a defect counts only when ours shows it and at most DEF_REF_MAX (25%) of the
# real photos are "seen" with it too (a model that calls every hand odd can't fail us on hands).
#   python3 defects.py OUT.json KIND "subject words" OURS.png [OURS2.png ...] [--refs DIR_or_jpgs ...]
#   KIND = person | animal | item | building | garment (person/garment add the body checks)
# Wide sheets (several figures side by side) are split into panels so small hands/faces are seen at full size.
import sys, os, json, glob, re
from PIL import Image
A = sys.argv[1:]; OUT, KIND, SUBJ = A[0], A[1], A[2]; rest = A[3:]
ours, refs = [], []; cur = ours
for x in rest:
  if x == '--refs': cur = refs; continue
  cur += sorted(glob.glob(os.path.join(x, '*.jpg')) + glob.glob(os.path.join(x, '*.png'))) if os.path.isdir(x) else [x]
REF_MAX = float(os.environ.get('DEF_REF_MAX', 0.25)); MODEL = os.environ.get('DEF_MODEL', 'Qwen/Qwen2.5-VL-7B-Instruct')
Q = {   # key: question; a YES means the defect is visible
  'white_patches': 'Are there unnatural white or pale blotches/patches on surfaces that look like glare or missing texture?',
  'floating': 'Does the subject look like it is floating above the ground, or sunk unnaturally into the ground?',
  'pasted': 'Does the subject look pasted or composited into the scene (lighting or sharpness not matching the surroundings)?',
  'interpenetration': 'Does any part pass through another solid part (a hand inside a leg, a limb through the body, an object through the ground or furniture)?',
  'blobby': 'Do shapes look melted, blobby or lumpy where a real object would have clear edges and structure?',
}
BODY = {
  'hands': 'Look closely at every visible hand. Is any hand deformed: claw-like, fingers fused, missing, extra, bent at impossible angles, or stiffly splayed like a mannequin?',
  'face': 'Is any face distorted, blank, mask-like, doll-like, or with eyes/mouth in wrong places?',
  'hair': 'Does the hair look like a solid helmet or cap shape instead of real hair with strands and a natural hairline?',
  'shoes': 'Do the shoes or feet look like shapeless blobs or lumps instead of real footwear or feet?',
  'garment': 'Does the clothing look wrong for what it should be (e.g. trousers that read as bare skin, a tunic that reads as a dress, cloth that looks like plastic or stone)?',
  'pose': 'Is the body pose unnatural: limbs twisted, joints bending the wrong way, a stiff T/A-pose, or balance that would make a real person fall?',
}
qs = dict(Q)
if KIND in ('person', 'garment'): qs.update(BODY)
if KIND == 'animal': qs.update({k: BODY[k] for k in ('face', 'pose')}); qs['legs'] = 'Are any legs or feet malformed, merged, missing or bending the wrong way?'
def panels(p):
  im = Image.open(p).convert('RGB'); w, h = im.size
  if KIND in ('person', 'garment', 'animal') and w > 1.9 * h:   # side-by-side sheet: one panel per figure
    n = max(2, round(w / (h * 0.8))); return [im.crop((int(i * w / n), 0, int((i + 1) * w / n), h)) for i in range(n)]
  return [im]
import torch
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
proc = AutoProcessor.from_pretrained(MODEL)
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL, torch_dtype=torch.bfloat16, device_map='cuda').eval()
def ask(im):
  lines = '\n'.join('%s: %s' % (k, q) for k, q in qs.items())
  prompt = ('This image shows %s. Inspect it like a strict art director comparing it to a real photograph. For each item answer '
            'yes or no, then a few words of evidence. Reply ONLY with JSON: {"key": ["yes"|"no", "evidence"], ...}.\n%s' % (SUBJ, lines))
  msgs = [{'role': 'user', 'content': [{'type': 'image', 'image': im}, {'type': 'text', 'text': prompt}]}]
  text = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
  inp = proc(text=[text], images=[im], return_tensors='pt').to('cuda')
  with torch.no_grad(): out = model.generate(**inp, max_new_tokens=600, do_sample=False)
  s = proc.batch_decode(out[:, inp['input_ids'].shape[1]:], skip_special_tokens=True)[0]
  m = re.search(r'\{.*\}', s, re.S)
  try: d = json.loads(m.group(0)) if m else {}
  except Exception: d = {}
  res = {}
  for k in qs:
    v = d.get(k)
    yes = (isinstance(v, list) and str(v[0]).lower().startswith('y')) or (isinstance(v, str) and v.lower().startswith('y'))
    res[k] = {'yes': bool(yes), 'evidence': (v[1] if isinstance(v, list) and len(v) > 1 else '')[:120]}
  return res, s[:1500]
ref_rate = {k: 0.0 for k in qs}; ref_log = []
rims = [im for p in refs[:int(os.environ.get('DEF_REFS', 6))] for im in [Image.open(p).convert('RGB')]]
for im in rims:
  im.thumbnail((1024, 1024)); r, raw = ask(im); ref_log.append({k: v['yes'] for k, v in r.items()})
  for k in qs: ref_rate[k] += r[k]['yes'] / max(1, len(rims))
rep = {'kind': KIND, 'subject': SUBJ, 'model': MODEL, 'ref_yes_rate': {k: round(v, 2) for k, v in ref_rate.items()}, 'refs': len(rims), 'images': []}
fails = []
for p in ours:
  for i, im in enumerate(panels(p)):
    im.thumbnail((1280, 1280)); r, raw = ask(im); bad = []
    for k, v in r.items():
      if v['yes'] and (not rims or ref_rate[k] <= REF_MAX): bad.append(k)
    rep['images'].append({'image': os.path.basename(p), 'panel': i, 'defects': bad, 'answers': r})
    fails += ['%s#%d %s (%s)' % (os.path.basename(p), i, k, r[k]['evidence']) for k in bad]
rep['fails'] = fails; rep['verdict'] = 'FAIL' if fails else 'PASS'
json.dump(rep, open(OUT, 'w'), indent=1)
print('DEFECTS', rep['verdict'], KIND, SUBJ, '| refs yes-rate', {k: v for k, v in rep['ref_yes_rate'].items() if v}, '|', '; '.join(fails[:8]))
