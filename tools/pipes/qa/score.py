# Automatic quality check, shared by every pipeline. For each asset candidate folder (concept image + renders +
# lod.json) it scores with CLIP ViT-L/14 (OpenAI weights, MIT):
#   fidelity  = how close the 3D render is to the concept/reference photo (cosine, 0..1)
#   realism   = probability CLIP calls the render "a real photograph" against game-art / clay / broken-scan labels
#   budget    = triangle and texture limits met
# and writes a side-by-side sheet: reference | render front | side | back | far LOD, with the numbers and a verdict.
#   python3 score.py ITEMS.json OUT_DIR      ITEMS = [{"id","name","ref","renders":[...],"lod":path,"tris":N,"cand":k}]
import json, sys, os
import torch, open_clip
from PIL import Image, ImageDraw, ImageFont

items = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
model, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device=dev)
tok = open_clip.get_tokenizer('ViT-L-14'); model.eval()
PASS_FID, PASS_REAL = 0.80, 0.45


@torch.no_grad()
def emb_img(p):
  e = model.encode_image(pre(Image.open(p).convert('RGB')).unsqueeze(0).to(dev)); return e / e.norm(dim=-1, keepdim=True)


@torch.no_grad()
def emb_txt(ts):
  e = model.encode_text(tok(ts).to(dev)); return e / e.norm(dim=-1, keepdim=True)


try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 20)
except Exception: font = ImageFont.load_default()
res = []
for it in items:
  ref = emb_img(it['ref']); rs = [r for r in it['renders'] if os.path.exists(r)]
  if not rs: continue
  fid = float(sum((emb_img(r) @ ref.T).item() for r in rs[:3]) / len(rs[:3]))
  n = it['name']
  labels = ['a photograph of a real %s' % n, 'a low-poly video game model of a %s' % n, 'a smooth clay or plastic toy %s' % n,
            'a broken melted blurry 3D scan', 'a cartoon drawing of a %s' % n]
  T = emb_txt(labels)
  real = float((100 * emb_img(rs[0]) @ T.T).softmax(-1)[0, 0])
  ref_real = float((100 * ref @ T.T).softmax(-1)[0, 0])
  lod = json.load(open(it['lod'])) if os.path.exists(it.get('lod', '')) else {}
  budget = ('lod' not in it) or (bool(lod) and lod.get('lod_tris', [1e9])[0] <= it.get('tris', 1e9) * 1.05)
  # pipeline-level checks (each one is a flaw we have seen; a failure names it)
  issues = []
  rest = lod.get('rest', {}); col = lod.get('color', {})
  if rest and rest.get('footprint_ratio', 1) < 0.15: issues.append('balanced on a point (would topple)')
  if col.get('albedo_vs_photo') and not 0.75 <= col['albedo_vs_photo'] <= 1.3: issues.append('colour off vs photo x%.2f' % col['albedo_vs_photo'])
  if col.get('render_clipped', 0) > 0.01: issues.append('check render overexposed')
  if col.get('render_luma') and not 0.12 <= col['render_luma'] <= 0.62: issues.append('check render exposure %.2f' % col['render_luma'])
  for k, v in (it.get('checks') or {}).items():
    if not v.get('ok', True): issues.append(k + ': ' + v.get('why', 'failed'))
  ok = fid >= PASS_FID and budget and not issues
  r = {'id': it['id'], 'cand': it.get('cand', 0), 'fidelity': round(fid, 3), 'realism': round(real, 3), 'ref_realism': round(ref_real, 3), 'budget_ok': budget,
       'verdict': 'PASS' if ok else 'REVIEW', 'issues': issues, 'lod': lod, 'score': round(0.6 * fid + 0.4 * real, 4)}
  res.append(r)
  W = 384; ims = [Image.open(it['ref']).convert('RGB')] + [Image.open(p).convert('RGB') for p in rs]
  sheet = Image.new('RGB', (W * len(ims), W + 70), (18, 20, 24)); dr = ImageDraw.Draw(sheet)
  for i, im in enumerate(ims): sheet.paste(im.resize((W, W)), (i * W, 0))
  dr.text((8, W + 8), '%s (cand %d)  ref | front | side | back | far LOD2' % (it['id'], r['cand']), fill=(230, 230, 230), font=font)
  dr.text((8, W + 38), 'fidelity %.2f  realism %.2f (ref %.2f)  tris %s  tex %s  size %s m  -> %s' % (fid, real, ref_real, lod.get('lod_tris'), lod.get('textures'), lod.get('size_m'), r['verdict']),
          fill=(120, 230, 140) if ok else (240, 190, 90), font=font)
  if issues: dr.text((W * 2, W + 8), 'issues: ' + '; '.join(issues)[:120], fill=(240, 120, 100), font=font)
  sheet.save(os.path.join(OUT, 'qa_%s_%d.jpg' % (it['id'], r['cand'])), quality=86)
  print('QA', json.dumps(r), flush=True)
json.dump(res, open(os.path.join(OUT, 'qa.json'), 'w'), indent=1)
