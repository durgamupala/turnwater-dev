"""Real-recording bar for every cue (runs on the pod: this container can't download from Hugging Face).

FSD50K = 51k human-labelled real recordings from Freesound, each clip with its own licence. We keep only licences that
allow commercial use (CC0, CC-BY); NC and Sampling+ are dropped. For each cue in cues.json: candidates = clips carrying
one of cue.ref classes, ranked by cue.ref_kw words in title/tags; CLAP (laion/larger_clap_general, Apache-2.0) keeps
only clips that sound like cue.prompt more than like cue.not (LESSONS: read what the refs are before trusting them),
dedupes near copies (cos > 0.97), keeps up to KEEP. Writes OUT/refs/<cue>/<fsd id>.ogg (listening copy, 8 s), OUT/ref_feats.json (gates.features of the full clip),
OUT/refs.json (licence, uploader, title, CLAP scores) and OUT/clap_refs.npz (audio embeddings per clip + text embeddings).

usage: python refs_pod.py cues.json OUT [KEEP=20] [CAND=90]
"""
import json, os, re, sys, csv
import numpy as np, soundfile as sf, librosa
from huggingface_hub import hf_hub_download

cues = json.load(open(sys.argv[1]))['cues']; OUT = sys.argv[2]
KEEP = int(sys.argv[3]) if len(sys.argv) > 3 else 12; CAND = int(sys.argv[4]) if len(sys.argv) > 4 else 90
REPO = 'Fhrozen/FSD50k'; CACHE = '/workspace/fsd50k'
os.makedirs(OUT + '/refs', exist_ok=True); os.makedirs(CACHE, exist_ok=True)
def get(p): return hf_hub_download(REPO, p, repo_type='dataset', local_dir=CACHE)

labels = {}
for split in ('dev', 'eval'):
  for r in csv.DictReader(open(get('labels/%s.csv' % split))):
    labels[(split, r['fname'])] = r['labels'].split(',')
info = {}
for split in ('dev', 'eval'):
  for k, v in json.load(open(get('metadata/%s_clips_info_FSD50K.json' % split))).items(): info[(split, k)] = v
def lic_ok(l):
  l = (l or '').lower(); return ('publicdomain/zero' in l or '/by/' in l) and 'nc' not in l.split('/')
def lic_name(l):
  l = (l or '').lower(); return 'CC0-1.0' if 'zero' in l else ('CC-BY-' + (re.findall(r'/by/([\d.]+)', l) or ['?'])[0])

from transformers import ClapModel, ClapProcessor
import torch
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
M = ClapModel.from_pretrained('laion/larger_clap_general').to(dev).eval(); P = ClapProcessor.from_pretrained('laion/larger_clap_general')
def _t(o):
  """transformers v5 returns an output object from get_*_features (projected embeds in pooler_output)"""
  import torch as _tt
  return o if _tt.is_tensor(o) else o.pooler_output
def _pa(ys):
  try: return P(audio=ys, sampling_rate=48000, return_tensors='pt')
  except (TypeError, ValueError): return P(audios=ys, sampling_rate=48000, return_tensors='pt')
def emb_text(ts):
  with torch.no_grad():
    x = P(text=ts, return_tensors='pt', padding=True).to(dev); e = _t(M.get_text_features(**x))
  e = e / e.norm(dim=-1, keepdim=True); return e.cpu().numpy()
def emb_audio(ys):
  with torch.no_grad():
    x = _pa(ys).to(dev); e = _t(M.get_audio_features(**x))
  e = e / e.norm(dim=-1, keepdim=True); return e.cpu().numpy()

REAL_T = ['a real field recording made with a microphone', 'a synthesized computer generated sound effect',
          'an electronic synthesizer tone', 'a retro 8-bit video game sound']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gates
feats = {c['id']: [] for c in cues}
store = {'real_text': emb_text(REAL_T)}; meta = {'real_text': REAL_T, 'cues': {}}
for cue in cues:
  want = set(cue['ref']); kws = [w.lower() for w in cue.get('ref_kw', [])]
  cand = []
  for key, labs in labels.items():
    if not want & set(labs): continue
    v = info.get(key) or {}
    if not lic_ok(v.get('license')): continue
    if any(w in (v.get('title') or '').lower() for w in cue.get('not_title', [])): continue  # read what the recording is (LESSONS)
    text = (v.get('title', '') + ' ' + ' '.join(v.get('tags', [])) + ' ' + v.get('description', '')[:300]).lower()
    cand.append((sum(w in text for w in kws), key, v))
  cand.sort(key=lambda c: -c[0]); cand = cand[:CAND]
  ys, keep = [], []
  for _, (split, fid), v in cand:
    try:
      y, sr = librosa.load(get('clips/%s/%s.wav' % (split, fid)), sr=48000, mono=True)
    except Exception as e:
      print('skip', fid, e); continue
    if len(y) < 4800: continue
    ys.append(y[:48000 * 12]); keep.append((split, fid, v))
  if not ys: print('NO REFS', cue['id']); continue
  ea = np.concatenate([emb_audio(ys[i:i + 16]) for i in range(0, len(ys), 16)])
  et = emb_text([cue['prompt']] + cue.get('not', []))
  s = ea @ et.T; on = s[:, 0] - (s[:, 1:].max(1) if s.shape[1] > 1 else 0)
  order = np.argsort(-s[:, 0]); chosen = []
  for i in order:
    if on[i] <= 0 or s[i, 0] < 0.15: continue
    if any(float(ea[i] @ ea[j]) > 0.97 for j in chosen): continue
    chosen.append(i)
    if len(chosen) >= KEEP: break
  import shutil; shutil.rmtree(OUT + '/refs/' + cue['id'], ignore_errors=True); shutil.rmtree(OUT + '/ship/' + cue['id'], ignore_errors=True)
  d = OUT + '/refs/' + cue['id']; os.makedirs(d, exist_ok=True); rows = []
  for i in chosen:
    split, fid, v = keep[i]
    with sf.SoundFile('%s/%s.ogg' % (d, fid), 'w', 48000, 1, format='OGG', subtype='VORBIS') as fo:  # listening copy, written in blocks (one-call Vorbis writes segfault)
      for b in range(0, min(len(ys[i]), 48000 * 8), 4096): fo.write(ys[i][b:min(b + 4096, 48000 * 8)])
    feats[cue['id']].append(gates.features(ys[i], 48000, cue))
    if cue.get('source') == 'real':  # shipping material: keep the full clip losslessly for real_build.py
      os.makedirs(OUT + '/ship/' + cue['id'], exist_ok=True); sf.write('%s/ship/%s/%s.flac' % (OUT, cue['id'], fid), ys[i], 48000)
    rows.append({'fsd_id': fid, 'split': split, 'file': 'refs/%s/%s.ogg' % (cue['id'], fid), 'title': v.get('title'), 'uploader': v.get('uploader'),
                 'licence': lic_name(v.get('license')), 'licence_url': v.get('license'), 'freesound': 'https://freesound.org/s/%s/' % fid,
                 'clap_prompt': round(float(s[i, 0]), 4), 'clap_margin': round(float(on[i]), 4), 'secs': round(len(ys[i]) / 48000, 2)})
  store[cue['id'] + '/audio'] = ea[chosen] if chosen else np.zeros((0, ea.shape[1])); store[cue['id'] + '/text'] = et
  meta['cues'][cue['id']] = {'candidates': len(ys), 'kept': len(rows), 'refs': rows}
  print(cue['id'], 'candidates', len(ys), 'kept', len(rows), flush=True)
  json.dump(meta, open(OUT + '/refs.json', 'w'), indent=1)
np.savez_compressed(OUT + '/clap_refs.npz', **store)
json.dump(feats, open(OUT + '/ref_feats.json', 'w'))
json.dump(meta, open(OUT + '/refs.json', 'w'), indent=1)
