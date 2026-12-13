# Real-footage bar for effects (owner 10 Dec: the bar is the real thing). For each effect, fetch real VIDEOS of the same
# phenomenon from Wikimedia Commons (used only to MEASURE, never shipped; source URLs recorded), cut a few seconds of
# frames with ffmpeg, and write:
#   OUT/<id>/frames/<clip>_NNN.jpg   stills for qa/photo_ref.py-style comparison (real footage frames, not posed photos)
#   OUT/<id>/footage.json            per-clip temporal stats from effects/measure.py (flicker Hz, colour, change rate)
#   python3 ref_footage.py EFFECTS.json OUT [ids...]
import json, os, sys, subprocess, time, urllib.request, urllib.parse, urllib.error, hashlib, glob
import numpy as np
# Wikimedia robot policy needs a contact in the User-Agent (else 429): owner approved https://turnwater.app (13 Dec card)
REF_CONTACT = os.environ.get('REF_CONTACT', 'https://turnwater.app')
UA = {'User-Agent': 'TidewrightPipelines/1.0 (%s; asset quality check; effects reference footage, low rate)' % REF_CONTACT}
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('FX_REFCACHE', '/workspace/fx_refcache' if os.path.isdir('/workspace') else '/tmp/fx_refcache')
os.makedirs(CACHE, exist_ok=True)

WAITED = [0.0]   # total 429/5xx sleep this run: past FX_COMMONS_MAX_WAIT_S the breaker opens and only cached clips are used
def get(url, tries=6):   # (12 Dec: a pod slept on Commons 429s for an hour with the GPU idle; same breaker as qa/photo_ref.py)
  if WAITED[0] >= 1e9: raise urllib.error.URLError('Commons breaker open (rate-limited earlier in this run)')
  for k in range(tries):
    try:
      r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
      if r[:15].lower().startswith(b'<!doctype html'): raise urllib.error.HTTPError(url, 429, 'html error page', {}, None)
      return r
    except urllib.error.HTTPError as e:
      if e.code not in (429, 500, 502, 503, 504) or k == tries - 1: raise
      w = float((e.headers or {}).get('Retry-After') or 0) or min(120, 10 * 2 ** k); print('COMMONS_RETRY', e.code, w, flush=True)
      if WAITED[0] + w > float(os.environ.get('FX_COMMONS_MAX_WAIT_S', '600')):
        WAITED[0] = 1e9; print('COMMONS_BREAKER', e.code, 'no more waiting this run: cached clips only', flush=True); raise
      WAITED[0] += w; time.sleep(w)
    except urllib.error.URLError:
      if k == tries - 1: raise
      time.sleep(10 * 2 ** k)

# never footage of the thing itself, whatever the effect: satellite/weather products and screen captures (12 Dec fx17:
# campfire_smoke was judged against NOAA/CIRA satellite loops of wildfire smoke, which the CLIP filter let through)
GLOBAL_NOT = ['satellite', 'noaa', 'nasa', 'cira', 'viirs', 'goes-1', 'goes east', 'goes west', 'himawari', 'sentinel', 'radar', 'weather map', 'screen recording', 'screencast', 'simulation']
def search(q, n):
  u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search',
      'gsrsearch': q + ' filetype:video', 'gsrnamespace': 6, 'gsrlimit': 40, 'prop': 'imageinfo', 'iiprop': 'url|size|mime|mediatype'})
  f = os.path.join(CACHE, 'vq_' + hashlib.sha1(u.encode()).hexdigest() + '.json')
  if not os.path.exists(f):
    try: open(f, 'wb').write(get(u)); time.sleep(1)
    except Exception as e: print('  search failed', q, e, flush=True); return []   # breaker open / Commons down: cached queries still count
  d = json.load(open(f)); out = []
  for p in sorted(d.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
    ii = (p.get('imageinfo') or [{}])[0]
    if 'audio' in (ii.get('mime') or '') or ii.get('mediatype') == 'AUDIO': continue
    out.append({'title': p['title'], 'url': (ii.get('url') or '').split('?')[0], 'size': ii.get('size', 0), 'page': ii.get('descriptionurl')})
  return out[:n]

def transcoded(url):
  # Commons keeps small transcodes: .../transcoded/a/ab/Name.webm/Name.webm.480p.vp9.webm
  base = url.replace('/commons/', '/commons/transcoded/', 1); name = url.rsplit('/', 1)[1]
  return [base + '/' + name + s for s in ('.480p.vp9.webm', '.480p.webm', '.360p.vp9.webm', '.360p.webm')]

def fetch(v):
  f = os.path.join(CACHE, hashlib.sha1(v['url'].encode()).hexdigest()[:16] + '.vid')
  if os.path.exists(f) and os.path.getsize(f) > 10000: return f
  for u in transcoded(v['url']) + ([v['url']] if v['size'] < 60e6 else []):
    try: open(f, 'wb').write(get(u, tries=5)); time.sleep(2); return f   # two pods share Commons' rate limit
    except Exception as e: print('  skip', u.rsplit('/', 1)[1][:60], e)
  return None

def frames(vid, out, tag, start, secs, fps):
  os.makedirs(out, exist_ok=True)
  subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(secs), '-i', vid, '-vf', 'fps=%g,scale=-2:360' % fps,
                  '-q:v', '3', os.path.join(out, tag + '_%03d.jpg')], check=False)
  return sorted(glob.glob(os.path.join(out, tag + '_*.jpg')))

def event_time(vid, dur):
  # one-shot effects (explosion, splash): the judged window must start at the event, not at 30% of the video (that
  # was mostly aftermath, area CV ~0 vs ours 1.7). Biggest frame-to-frame luma jump at 5 fps over the first 2 min
  r = subprocess.run(['ffmpeg', '-v', 'error', '-t', str(min(dur, 120)), '-i', vid, '-vf', 'fps=5,scale=64:36,format=gray', '-f', 'rawvideo', '-'], capture_output=True)
  a = np.frombuffer(r.stdout, np.uint8)
  if a.size < 64 * 36 * 3: return None
  a = a[:a.size // (64 * 36) * 64 * 36].reshape(-1, 36, 64).astype(np.float32); d = np.abs(np.diff(a, axis=0)).mean((1, 2))
  return float(np.argmax(d) + 1) / 5.0

_CLIP = {}
def on_topic(paths, subject):
  # Commons titles lie ('steel' found pedal-steel guitars, 'Lightning' found a jet fighter): CLIP zero-shot on 3 frames,
  # the subject must beat every distractor. Returns (keep, p_subject); no CLIP installed -> keep everything
  try:
    import torch, open_clip
    from PIL import Image
  except ImportError: return True, None
  if not _CLIP:
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    m, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device=dev); m.eval()
    _CLIP.update(m=m, pre=pre, tok=open_clip.get_tokenizer('ViT-L-14-quickgelu'), dev=dev)
  C = _CLIP; pick = [paths[int(i)] for i in np.linspace(0, len(paths) - 1, 3)]
  txt = ['a photo of %s' % subject] + ['a photo of %s' % d for d in DISTRACT]
  with torch.no_grad():
    x = torch.stack([C['pre'](Image.open(p).convert('RGB')) for p in pick]).to(C['dev']); ie = C['m'].encode_image(x).float(); ie = ie / ie.norm(dim=-1, keepdim=True)
    te = C['m'].encode_text(C['tok'](txt).to(C['dev'])).float(); te = te / te.norm(dim=-1, keepdim=True)
    p = (100 * ie @ te.T).softmax(-1).mean(0).cpu().numpy()
  return bool(p[0] >= p[1:].max() or p[0] >= 0.3), round(float(p[0]), 3)   # 0.3: a city skyline under lightning is still lightning
DISTRACT = ['a person talking', 'a musical instrument', 'an aircraft', 'a building', 'a city street', 'a landscape in daylight',
            'text on a screen', 'a cartoon', 'a machine in a factory', 'a crowd of people', 'a vehicle', 'a sports game', 'a roller coaster',
            'a weather map or satellite image', 'a radar map with colours', 'a chart or diagram', 'a screen recording']

def main():
  spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]; only = set(sys.argv[3:])
  sys.path.insert(0, HERE); import measure
  for e in spec['effects'] + spec.get('look_footage', []):
    if only and e['id'] not in only: continue
    R = e.get('real') or {}
    if not R.get('query'): continue
    d = os.path.join(OUT, e['id']); os.makedirs(d, exist_ok=True); clips = []
    seen = set(); vids = []
    for q in R['query'].split(' | '):
      for v in search(q.strip(), 12):
        tl = v['title'].lower()
        if v['title'] in seen or any(w in tl for w in R.get('not_title', []) + GLOBAL_NOT): continue
        # Commons search matches descriptions too (a 1959 recruiting film came back for 'campfire'): the title must name it
        if R.get('title_any') and not any(w in tl for w in R['title_any']): continue
        seen.add(v['title']); vids.append(v)
    subj = e.get('judge', {}).get('subject') or e.get('catalog') or e['id']
    for v in vids[:R.get('clips', 6) * 3]:
      if len(clips) >= R.get('clips', 6): break
      f = fetch(v)
      if not f: continue
      tag = 'c%02d' % len(clips)
      dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip() or 0)
      st = max(0.0, min(dur * 0.3, dur - R.get('secs', 4) - 0.1))
      if R.get('window') == 'event':
        te = event_time(f, dur)
        if te is not None: st = max(0.0, min(te - 0.3, dur - R.get('secs', 4) - 0.1))
      fr = frames(f, os.path.join(d, 'frames'), tag, st, R.get('secs', 4), R.get('fps', 25))
      if len(fr) < 8: continue
      keep, ps = on_topic(fr, subj)
      if not keep:
        print(e['id'], 'OFF-TOPIC', v['title'][:60], ps, flush=True); [os.remove(p) for p in fr]; continue
      m = measure.measure(fr, R.get('fps', 25), e['kind'])
      clips.append({'tag': tag, 'title': v['title'], 'page': v['page'], 'p_subject': ps, 'start_s': round(st, 2), 'frames': len(fr), **m})
      print(e['id'], tag, v['title'][:60], json.dumps({k: m[k] for k in m if not isinstance(m[k], list)})[:300], flush=True)
    json.dump({'id': e['id'], 'query': R['query'], 'clips': clips}, open(os.path.join(d, 'footage.json'), 'w'), indent=1)
    print('FOOTAGE', e['id'], len(clips), 'clips', flush=True)

if __name__ == '__main__': main()
