"""Real-recording bar for every cue (runs on the pod: this container can't download from Hugging Face).

FSD50K = 51k human-labelled real recordings from Freesound, each clip with its own licence. We keep only licences that
allow commercial use (CC0, CC-BY); NC and Sampling+ are dropped. For each cue in cues.json: candidates = clips carrying
one of cue.ref classes, ranked by cue.ref_kw words in title/tags; CLAP (laion/larger_clap_general, Apache-2.0) keeps
only clips that sound like cue.prompt more than like cue.not (LESSONS: read what the refs are before trusting them),
dedupes near copies (cos > 0.97), keeps up to KEEP. Writes OUT/refs/<cue>/<fsd id>.ogg (listening copy, 8 s), OUT/ref_feats.json (gates.features of the full clip),
OUT/refs.json (licence, uploader, title, CLAP scores) and OUT/clap_refs.npz (audio embeddings per clip + text embeddings).

usage: python refs_pod.py cues.json OUT [KEEP=20] [CAND=90]
"""
import json, os, re, sys, csv, time
import numpy as np, soundfile as sf, librosa
from huggingface_hub import hf_hub_download

cues = [c for c in json.load(open(sys.argv[1]))['cues'] if c.get('ref')]; OUT = sys.argv[2]  # synth_only cues have no real recordings (no 'ref')
KEEP = int(sys.argv[3]) if len(sys.argv) > 3 else 12; CAND = int(sys.argv[4]) if len(sys.argv) > 4 else 90
COMMONS_MAX = int(os.environ.get('COMMONS_MAX', 24)); COMMONS_S = float(os.environ.get('COMMONS_S', 360))
SHIP = os.environ.get('SHIP', '/workspace/sndship')  # build material stays on the pod disk (too big to push)
REPO = 'Fhrozen/FSD50k'; CACHE = os.environ.get('FSD_CACHE', '/workspace/fsd50k')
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
  if l and not l.startswith('http'): return l  # Commons short names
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

def openverse(queries, limit=20):
  """real recordings found through Openverse audio search (Freesound, Jamendo, ccMixter...; CC0 / CC-BY / public domain
  mark only). 12 Dec: Commons answered 429 to the pods for hours; other pipelines' photo refs moved to Openverse too.
  Wikimedia-hosted results are left out (same rate limit). Same record shape as commons()."""
  import requests, re as _re
  H = {'User-Agent': 'TurnwaterSoundPipeline/0.1 (asset research)'}; out = {}
  for q in queries:
    try:
      r = requests.get('https://api.openverse.org/v1/audio/', params=dict(q=q, license='cc0,by,pdm', page_size=limit, mature='false'), headers=H, timeout=60).json()
    except Exception as e:
      print('openverse search failed', q, type(e).__name__, e); continue
    for x in r.get('results', []):
      lic = (x.get('license') or '').lower(); src = (x.get('source') or x.get('provider') or '').lower()
      if lic not in ('cc0', 'by', 'pdm') or 'wikimedia' in src or not x.get('url'): continue
      if (x.get('duration') or 0) > 600000: continue  # > 10 min: long mixes, slow to fetch
      name = {'cc0': 'CC0-1.0', 'pdm': 'PDM-1.0'}.get(lic, 'CC-BY-%s' % (x.get('license_version') or '4.0'))
      fid = 'o_' + _re.sub(r'[^A-Za-z0-9]+', '_', str(x.get('id', '')))[:40]
      out[fid] = {'title': x.get('title') or '', 'uploader': (x.get('creator') or '')[:80], 'license': name, 'url': x['url'],
                  'page': x.get('foreign_landing_url'), 'tags': [t.get('name', '') for t in (x.get('tags') or []) if isinstance(t, dict)], 'description': ''}
  return out
REF_SOURCE = os.environ.get('REF_SOURCE', 'openverse')  # 'commons' to try Wikimedia Commons search first

def commons(queries, limit=40):
  """real recordings from Wikimedia Commons (pod only: the cloud container gets 429). Reference use; shipping needs CC0/PD/CC-BY."""
  import requests, urllib.parse
  H = {'User-Agent': 'TurnwaterSoundPipeline/0.1 (asset research)'}; out = {}
  for q in queries:
    try:
      r = requests.get('https://commons.wikimedia.org/w/api.php', params=dict(action='query', format='json', generator='search',
          gsrsearch=q + ' filetype:audio', gsrnamespace=6, gsrlimit=limit, prop='imageinfo', iiprop='url|size|extmetadata'), headers=H, timeout=60).json()
    except Exception as e:
      print('commons search failed', q, e); continue
    for pg in (r.get('query') or {}).get('pages', {}).values():
      ii = pg['imageinfo'][0]; em = ii.get('extmetadata', {}); lic = (em.get('LicenseShortName', {}) or {}).get('value', '')
      l = lic.lower()
      if not ('cc0' in l or 'public domain' in l or l.startswith('cc by') or l.startswith('cc-by') or l.startswith('pd')): continue  # PD-US, PD-old etc. (78 rpm transfers)
      if ii.get('size', 0) > 15e6 or ii['url'].lower().endswith(('.mid', '.midi')): continue
      import re as _re
      fid = 'c_' + _re.sub(r'[^A-Za-z0-9]+', '_', pg['title'][5:])[:60]
      out[fid] = {'title': pg['title'][5:], 'uploader': _re.sub('<[^>]+>', '', (em.get('Artist', {}) or {}).get('value', ''))[:80], 'license': lic,
                  'url': ii['url'], 'page': ii.get('descriptionurl'), 'tags': [], 'description': _re.sub('<[^>]+>', '', (em.get('ImageDescription', {}) or {}).get('value', ''))[:300]}
  return out
def load_commons(v):
  """download once (cached), politely: upload.wikimedia.org answers bursts with 429 and error pages, which round5 then
  failed to decode (367 'skip' lines with an empty message, so music got no real bar). Retry with backoff, check the
  answer is audio, keep a short hashed file name (long Cyrillic names hit 'File name too long')."""
  import requests, hashlib, time
  d = os.environ.get('COMMONS_CACHE', '/workspace/commons_cache'); os.makedirs(d, exist_ok=True)
  url = v['url'].split('?')[0]; ext = os.path.splitext(url)[1][:6] or '.bin'
  f = os.path.join(d, hashlib.sha1(url.encode()).hexdigest()[:20] + ext)
  if not os.path.exists(f):
    W = float(os.environ.get('COMMONS_WAIT', 5))
    for k in range(3):
      r = requests.get(url, headers={'User-Agent': 'TurnwaterSoundPipeline/0.1 (asset research)'}, timeout=60)
      if r.status_code == 200 and not r.headers.get('content-type', '').startswith('text/'): break
      time.sleep(min(20, W * 2 ** k))
    else:
      raise RuntimeError('commons download %s -> HTTP %s %s' % (url[-60:], r.status_code, r.headers.get('content-type', '')))
    open(f, 'wb').write(r.content); time.sleep(min(1.0, W))  # one file a second
  try:
    return librosa.load(f, sr=48000, mono=True, duration=60)[0]
  except Exception as e:
    raise RuntimeError('decode %s: %s %r' % (os.path.basename(f), type(e).__name__, e))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gates, ref_cache
known = {l for labs in labels.values() for l in labs}  # FSD50K vocabulary: a misspelt or missing class silently matched nothing
for cue in cues:
  bad = [r for r in cue['ref'] if r not in known]
  if bad: print('WARNING', cue['id'], 'ref classes not in FSD50K:', bad, flush=True)
feats = {c['id']: [] for c in cues}
store = {'real_text': emb_text(REAL_T)}; meta = {'real_text': REAL_T, 'cues': {}}
for cue in cues:
  src = ref_cache.find(cue, OUT + '/refs', KEEP, CAND)
  if src:  # finished on this or an earlier pod for the same cue entry: reuse (pods often stop part way)
    st, nb = ref_cache.restore(src, OUT + '/refs', SHIP, cue)
    st, gone = ref_cache.curate(st, cue, SHIP)
    if gone: print(cue['id'], 'dropped off-topic refs:', '; '.join(map(str, gone)), flush=True)
    feats[cue['id']] = st['feats']; meta['cues'][cue['id']] = st['meta']
    store[cue['id'] + '/audio'] = np.array(st['audio'], dtype=np.float32).reshape(-1, len(st['text'][0])); store[cue['id'] + '/text'] = np.array(st['text'], dtype=np.float32)
    print(cue['id'], 'reused', src.split('/pipes/')[-1].split('/')[0] if '/pipes/' in src else 'here', 'kept', len(st['meta']['refs']), 'build', nb, flush=True); continue
  want = set(cue['ref']); kws = [w.lower() for w in cue.get('ref_kw', [])]
  cand = []
  for key, labs in ([] if cue.get('only_commons') else labels.items()):
    if not want & set(labs): continue
    v = info.get(key) or {}
    if not lic_ok(v.get('license')): continue
    if any(w in (v.get('title') or '').lower() for w in cue.get('not_title', [])): continue  # read what the recording is (LESSONS)
    text = (v.get('title', '') + ' ' + ' '.join(v.get('tags', [])) + ' ' + v.get('description', '')[:300]).lower()
    if cue.get('need_title') and not any(w in (v.get('title', '') + ' ' + ' '.join(v.get('tags', []))).lower() for w in cue['need_title']): continue  # title/tags must name the thing (generic 'footsteps' gave wood and carpet for stone)
    cand.append((sum(w in text for w in kws), key, v))
  cand.sort(key=lambda c: -c[0]); cand = cand[:CAND]
  if not cand and not cue.get('only_commons'): print('WARNING', cue['id'], 'no FSD50K candidates: check ref class names', cue['ref'], flush=True)
  if cue.get('commons'):
    found = commons(cue['commons']) if REF_SOURCE == 'commons' else {}
    found = found or openverse(cue['commons'])
    for fid, v in found.items():
      tt = (v['title'] + ' ' + ' '.join(v.get('tags', []))).lower()
      if any(w in v['title'].lower() for w in cue.get('not_title', [])): continue
      if cue.get('need_title') and not any(w in tt for w in cue['need_title']): continue
      if sum(c[1][0] == 'commons' for c in cand) < COMMONS_MAX: cand.append((9, ('commons', fid), v))
  ys, full, keep = [], [], []; t_c, c_fail = None, 0
  for _, (split, fid), v in cand:
    try:
      if split == 'commons':
        # Commons is slow and rate-limited: knap_flint (4 queries, ~160 files, some 60 MB) held refs7 for 1 h+ and two
        # earlier pods ended inside it. Per cue: at most COMMONS_MAX files, COMMONS_S seconds, stop after 3 failures in a row.
        t_c = t_c or time.time()
        if time.time() - t_c > COMMONS_S or c_fail >= 3: print('commons budget used', cue['id'], 'failures in a row', c_fail, flush=True); break
        y = load_commons(v)
        # long Commons recordings: take the loudest 12 s (the event), not the silent lead-in
        if len(y) > 48000 * 12:
          m = len(y) // 4800; e = (y[:m * 4800] ** 2).reshape(m, 4800).sum(1)  # 0.1 s energies (no O(n*w) convolve)
          k = int(np.argmax(np.convolve(e, np.ones(120), 'valid'))); y = y[k * 4800:k * 4800 + 48000 * 12]
      else:
        y, sr = librosa.load(get('clips/%s/%s.wav' % (split, fid)), sr=48000, mono=True)
    except Exception as e:
      print('skip', fid, type(e).__name__, e); c_fail += split == 'commons'; continue
    c_fail = 0 if split == 'commons' else c_fail
    if len(y) < 4800: continue
    ys.append(y[:48000 * 12]); full.append(y[:48000 * 30]); keep.append((split, fid, v))
  if not ys: print('NO REFS', cue['id']); continue
  ea = np.concatenate([emb_audio(ys[i:i + 16]) for i in range(0, len(ys), 16)])
  et = emb_text([cue['prompt']] + cue.get('not', []))
  s = ea @ et.T; on = s[:, 0] - (s[:, 1:].max(1) if s.shape[1] > 1 else 0)
  order = np.argsort(-s[:, 0]); chosen = []
  for i in order:
    if on[i] <= 0 or s[i, 0] < 0.15: continue
    if any(float(ea[i] @ ea[j]) > 0.97 for j in chosen): continue
    chosen.append(i)
    if len(chosen) >= 2 * KEEP: break
  # two disjoint sets of equally good real recordings: 'bar' (judges) and 'build' (material the sound is made from)
  build = chosen[1::2]; chosen = chosen[0::2]
  import shutil; shutil.rmtree(OUT + '/refs/' + cue['id'], ignore_errors=True); shutil.rmtree(SHIP + '/' + cue['id'], ignore_errors=True)
  d = OUT + '/refs/' + cue['id']; os.makedirs(d, exist_ok=True); rows = []
  for i in chosen:
    split, fid, v = keep[i]
    with sf.SoundFile('%s/%s.ogg' % (d, fid), 'w', 48000, 1, format='OGG', subtype='VORBIS') as fo:  # listening copy, written in blocks (one-call Vorbis writes segfault)
      for b in range(0, min(len(ys[i]), 48000 * 8), 4096): fo.write(ys[i][b:min(b + 4096, 48000 * 8)])
    feats[cue['id']].append(gates.features(ys[i], 48000, cue))
    rows.append({'fsd_id': fid, 'split': split, 'file': 'refs/%s/%s.ogg' % (cue['id'], fid), 'title': v.get('title'), 'uploader': v.get('uploader'),
                 'licence': lic_name(v.get('license')), 'licence_url': v.get('license'), 'source': v.get('page') or 'https://freesound.org/s/%s/' % fid,
                 'clap_prompt': round(float(s[i, 0]), 4), 'clap_margin': round(float(on[i]), 4), 'secs': round(len(ys[i]) / 48000, 2)})
  brows = []
  for i in build:  # build material: full clip, lossless, only licences that allow shipping (CC0 / public domain / CC-BY)
    split, fid, v = keep[i]; ln = lic_name(v.get('license')); l = ln.lower()
    if 'sa' in l.replace('-', ' ').split() or 'nc' in l: continue
    os.makedirs(SHIP + '/' + cue['id'], exist_ok=True); sf.write('%s/%s/%s.flac' % (SHIP, cue['id'], fid), full[i], 48000)
    brows.append({'fsd_id': fid, 'title': v.get('title'), 'uploader': v.get('uploader'), 'licence': ln, 'licence_url': v.get('license'),
                  'source': v.get('page') or 'https://freesound.org/s/%s/' % fid, 'clap_prompt': round(float(s[i, 0]), 4), 'secs': round(len(full[i]) / 48000, 2)})
  store[cue['id'] + '/audio'] = ea[chosen] if chosen else np.zeros((0, ea.shape[1])); store[cue['id'] + '/text'] = et
  meta['cues'][cue['id']] = {'candidates': len(ys), 'kept': len(rows), 'refs': rows, 'build': brows}
  st = {'stamp': ref_cache.stamp(cue, KEEP, CAND), 'feats': feats[cue['id']], 'meta': meta['cues'][cue['id']],
        'audio': store[cue['id'] + '/audio'].tolist(), 'text': et.tolist()}
  ref_cache.save(OUT + '/refs', SHIP, cue, st)  # saved whole: curate() runs on use, so a ref_drop edit never needs the pod again
  st, gone = ref_cache.curate(st, cue, SHIP)
  if gone: print(cue['id'], 'dropped off-topic refs:', '; '.join(map(str, gone)), flush=True)
  feats[cue['id']] = st['feats']; meta['cues'][cue['id']] = st['meta']
  store[cue['id'] + '/audio'] = np.array(st['audio'], dtype=np.float32).reshape(-1, len(st['text'][0]))
  print(cue['id'], 'candidates', len(ys), 'kept', len(rows), flush=True)
  # pods run near full disks (12 Dec p54: 'No space left' in the FSD50K download): drop this cue's downloaded clips once
  # its refs and build material are saved (a clip is rarely a candidate for two cues; hf_hub_download fetches it again if so)
  for _, (split, fid), v in cand:
    if split != 'commons':
      try: os.remove(os.path.join(CACHE, 'clips', split, fid + '.wav'))
      except OSError: pass
  json.dump(meta, open(OUT + '/refs.json', 'w'), indent=1)
np.savez_compressed(OUT + '/clap_refs.npz', **store)
json.dump(feats, open(OUT + '/ref_feats.json', 'w'))
json.dump(meta, open(OUT + '/refs.json', 'w'), indent=1)
