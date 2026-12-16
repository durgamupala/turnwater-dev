# Photo bar check (owner, 10 Dec: "the bar is real photos"). For each subject, fetch real photographs of the same
# thing (Wikimedia Commons search; used only to MEASURE, never shipped; URLs recorded) and test whether our render
# sits inside the cloud of real photos:
#   clip_rank   = share of real photos that are LESS typical than our render (similarity to the photo centroid,
#                 leave-one-out for photos). 0 = less typical than every photo, 0.5 = a median photo.
#   stat_z      = how far the render's mean luma, contrast, saturation and colourfulness sit from the photos (z-scores)
#   PASS when clip_rank >= 0.15 and every |z| <= 2.0 (inside the normal spread of real photos)
# Writes photo_ref.json + a sheet per subject (render | 5 nearest photos | 3 farthest).
#   python3 photo_ref.py SUBJECTS.json OUT_DIR       (run on a pod: commons is not reachable from the dev container)
# SUBJECTS = [{"id","query","renders":[paths], "n":24}]
import re, json, os, sys, io, urllib.request, urllib.parse, hashlib
import numpy as np, torch, open_clip
from PIL import Image, ImageDraw, ImageFont
# Wikimedia's robot policy (https://w.wiki/4wJS) requires a contact in the User-Agent: without one, every request from the
# pods and dev containers got 429 'does not comply with our robot policy' (12 Dec). REF_CONTACT = a URL or address the
# owner approved; never put a personal detail here without their OK.
REF_CONTACT = os.environ.get('REF_CONTACT', 'https://turnwater.app')   # owner OK 13 Dec 02:14 UTC (decision card)
UA = {'User-Agent': 'TidewrightPipelines/1.0 (%sasset quality check; low-rate reference fetch)' % (REF_CONTACT + '; ' if REF_CONTACT else '')}
CACHE = '/workspace/photo_cache' if os.path.isdir('/workspace') else '/tmp/photo_cache'
os.makedirs(CACHE, exist_ok=True)
# shared reference cache (10 Dec: Commons hard-rate-limited pods with Retry-After 600 s): every pod also writes what it
# fetched to results/refcache (pushed with its results), and reads every other pod's pushed refcache before asking
# Commons, so each query/photo is fetched once across all pods
SHARE_W = '/workspace/results/refcache' if os.path.isdir('/workspace/results') else None
if SHARE_W: os.makedirs(SHARE_W, exist_ok=True)
import glob as _glob, shutil as _sh, time as _time
def _shared(name):
  for d in [CACHE] + sorted(_glob.glob(os.environ.get('REFCACHE_GLOB', '/workspace/out/pipes/*/results/refcache'))):   # CPU pre-check: qa/precheck.sh points this at a sparse agole clone
    f = os.path.join(d, name)
    if os.path.exists(f):
      try:
        if not name.endswith(('.json', '.csv')): Image.open(f).verify()   # query caches are json: verify() called them bad and every pod re-asked Commons
        return f
      except Exception: print('REFCACHE_BAD', f, flush=True)   # an error page cached as .jpg: refetch instead of failing forever
  return None
def _keep(name, src):
  if SHARE_W and not os.path.exists(os.path.join(SHARE_W, name)):
    try: _sh.copy(src, os.path.join(SHARE_W, name))
    except OSError: pass
BUDGET = float(os.environ.get('COMMONS_BUDGET_S', '600'))   # most waiting per query before giving up (NO_REFS, not a stuck run)
_deadline = [0.0]
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
model = pre = None
def _load():
  global model, pre
  if model is None:
    model, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device=dev); model.eval()

_last = [0.0]; _waited = [0.0]
def _get(url, tries=6):
  # Commons rate-limits bursts (HTTP 429 on p22, 10 Dec): back off and retry, honouring Retry-After
  import time, urllib.error
  for k in range(tries):
    if _waited[0] >= 1e9: raise urllib.error.URLError('Commons breaker open (rate-limited earlier in this run)')
    gap = float(os.environ.get('COMMONS_GAP_S', '1.0')) - (time.time() - _last[0])   # 12 Dec p42: bursts of thumbnails got 429 with Retry-After 1, four times, then gave up
    if gap > 0: time.sleep(gap)
    _last[0] = time.time()
    try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    except urllib.error.HTTPError as e:
      if e.code not in (429, 500, 502, 503, 504) or k == tries - 1: raise
      wait = min(300.0, max(float(e.headers.get('Retry-After') or 0), 5 * 2 ** k))   # exponential even when Retry-After says 1 s
      if _deadline[0] and _time.time() + wait > _deadline[0]: print('COMMONS_GIVE_UP', e.code, flush=True); raise
      if _waited[0] + wait > float(os.environ.get('COMMONS_MAX_WAIT_S', '240')):   # 12 Dec p44: bld21 slept 300 s per thumbnail for an hour, GPU idle
        _waited[0] = 1e9; print('COMMONS_BREAKER', e.code, 'Commons is rate-limiting this pod: no more waiting in this run (cached refs only)', flush=True); raise
      _waited[0] += wait
      print('COMMONS_RETRY', e.code, 'wait', wait, flush=True); time.sleep(wait)
    except urllib.error.URLError:
      if k == tries - 1: raise
      time.sleep(min(300, 15 * 2 ** k))
def commons(q, n):
  # 'a | b | c' = union of several searches (11 Dec: 'open sea surface' alone returned SST maps and frozen Azov ice)
  if ' | ' in q:
    out = []; seen = set()
    for qq in q.split(' | '):
      for t, u in _commons1(qq.strip(), n):
        if t not in seen: seen.add(t); out.append((t, u))
    return out[:2 * n]
  return _commons1(q, n)
def _commons1(q, n):
  # fewer than 8 hits: retry with the query shortened from the front ("replica prehistoric wooden wheel" ->
  # "prehistoric wooden wheel" -> "wooden wheel"), so every pipeline gets a reference set
  if q.startswith(('oi:', 'nasa:')): return _commons(q, n)   # source-tagged alternatives are never shortened into a Commons search
  words = q.split(); best = []
  for k in range(0, max(1, len(words) - 1)):
    r = _commons(' '.join(words[k:]), n)
    if len(r) > len(best): best = r
    if len(best) >= 8: break
  return best
def _commons_api(q, n):
  u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'generator': 'search',
      'gsrsearch': q + ' filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': min(50, n * 2), 'prop': 'imageinfo', 'iiprop': 'url|mime|size', 'iiurlwidth': 640})
  nm = 'q_' + hashlib.sha1(u.encode()).hexdigest() + '.json'; qc = _shared(nm)     # search results cached per query
  if qc: d = json.load(open(qc))
  else: qc = os.path.join(CACHE, nm); d = json.loads(_get(u)); json.dump(d, open(qc, 'w'))
  _keep(nm, qc)
  out = []
  for p in sorted(d.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
    ii = (p.get('imageinfo') or [{}])[0]
    if ii.get('mime') in ('image/jpeg', 'image/png') and ii.get('width', 0) >= 400: out.append((p['title'], ii['thumburl']))
  return out[:n]
def _get_plain(url, tries=4):
  import time, urllib.error
  for k in range(tries):
    try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
    except urllib.error.HTTPError as e:
      if e.code not in (429, 500, 502, 503, 504) or k == tries - 1: raise
      time.sleep(min(60.0, max(float(e.headers.get('Retry-After') or 0), 5 * 2 ** k)))
    except urllib.error.URLError:
      if k == tries - 1: raise
      time.sleep(10 * 2 ** k)
def _openverse(q, n):
  """CC-licensed photographs from Openverse (Flickr, museums...), QA references only, never shipped (12 Dec: Commons
  answered 429 to every pod and to the dev container for hours; hh9b lost 8 of 11 verdicts)."""
  u = 'https://api.openverse.org/v1/images/?' + urllib.parse.urlencode({'q': q, 'page_size': min(50, n * 2), 'category': 'photograph', 'mature': 'false'})
  nm = 'ov_' + hashlib.sha1(u.encode()).hexdigest() + '.json'; qc = _shared(nm)
  if qc: d = json.load(open(qc))
  else: qc = os.path.join(CACHE, nm); d = json.loads(_get_plain(u)); json.dump(d, open(qc, 'w'))
  _keep(nm, qc)
  out = []
  for r in d.get('results', []):
    if (r.get('width') or 0) >= 400 and r.get('thumbnail'): out.append(('OV ' + (r.get('title') or r.get('id', '')), r['thumbnail']))
  return out[:n]
_OI = {}
def _oi_index():
  """Open Images V7 boxes (validation + test, human-verified, CC-BY photos on S3): class MID -> [(area, split, image,
  box)], largest first. 12 Dec: Commons AND Openverse answer 429/401 to every pod, so household items had no refs."""
  if _OI: return _OI
  base = 'https://storage.googleapis.com/openimages/'
  names = {}
  for line in _cached_text(base + 'v7/oidv7-class-descriptions-boxable.csv', 'oi_classes.csv').splitlines():
    mid, _, nm = line.partition(','); names[nm.strip().lower()] = mid
  idx = {}
  for split, f in (('validation', 'v5/validation-annotations-bbox.csv'), ('test', 'v5/test-annotations-bbox.csv')):
    for line in _cached_text(base + f, 'oi_' + split + '_bbox.csv').splitlines()[1:]:
      c = line.split(',')
      if len(c) < 13 or c[10] != '0' or c[11] != '0' or c[12] != '0': continue   # not group-of, not a depiction (drawing/toy), not seen from inside
      if c[9] != '0': continue   # not truncated by the frame edge: the whole thing is in the picture, like our shots
      x0, x1, y0, y1 = map(float, c[4:8]); a = (x1 - x0) * (y1 - y0)
      if not 0.08 <= a <= 0.75: continue   # big in the frame, with some of its room around it (full-frame boxes were close-up interiors)
      idx.setdefault(c[2], []).append((a, split, c[0], (x0, y0, x1, y1)))
  # validation+test hold 1-4 usable boxes for most hand tools (hammer 1, wrench 4, drill 3, screwdriver 1): add the
  # train split, pre-filtered by the same rules (whole, not group/depiction/inside, area 0.08-0.75), 40 largest per
  # class, built once from oidv6-train-annotations-bbox.csv into oi_train_boxes.csv (1.4 MB, devices 12 Dec)
  extra = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'oi_train_boxes.csv')
  if os.path.exists(extra):
    for line in open(extra).read().splitlines()[1:]:
      c = line.split(',')
      if len(c) == 7: idx.setdefault(c[0], []).append((float(c[2]), 'train', c[1], (float(c[3]), float(c[5]), float(c[4]), float(c[6]))))
  for v in idx.values(): v.sort(reverse=True)
  _OI['names'] = names; _OI['idx'] = idx; return _OI
def _cached_text(url, nm):
  p = _shared(nm)
  if not p:
    p = os.path.join(CACHE, nm); tmp = p + '.part%d' % os.getpid(); open(tmp, 'wb').write(_get_plain(url)); os.replace(tmp, p)
  return open(p, encoding='utf-8').read()
def _openimages(cls, n):
  oi = _oi_index(); mid = oi['names'].get(cls.strip().lower())
  if not mid: print('OI_NO_CLASS', cls, flush=True); return []
  out = []
  for a, split, iid, b in oi['idx'].get(mid, [])[:2 * n]:
    out.append(('OI %s %s' % (cls, iid), 'https://open-images-dataset.s3.amazonaws.com/%s/%s.jpg#crop=%.4f,%.4f,%.4f,%.4f' % ((split, iid) + b)))
  return out[:2 * n]
def _nasa(q, n):
  """NASA Image and Video Library (images-api.nasa.gov, public domain): spacecraft and telescope photographs of
  real moons, planets, comets, nebulae and spacecraft, which Open Images has no class for (12 Dec: Commons and
  Openverse refuse the pods). 'nasa:<search words>' alternative in a photo query; the medium-size rendition."""
  u = 'https://images-api.nasa.gov/search?' + urllib.parse.urlencode({'q': q, 'media_type': 'image', 'page_size': min(100, n * 3)})
  nm = 'nasa_' + hashlib.sha1(u.encode()).hexdigest() + '.json'; qc = _shared(nm)
  if qc: d = json.load(open(qc))
  else: qc = os.path.join(CACHE, nm); d = json.loads(_get_plain(u)); json.dump(d, open(qc, 'w'))
  _keep(nm, qc)
  out = []
  for it in d.get('collection', {}).get('items', []):
    href = next((l.get('href') for l in it.get('links', []) if l.get('render') == 'image' and l.get('href')), None)
    meta = (it.get('data') or [{}])[0]
    if href: out.append(('NASA ' + (meta.get('title') or meta.get('nasa_id', ''))[:80], href.replace('~thumb.', '~medium.').replace(' ', '%20')))
  return out[:2 * n]
_OIL = {}
def _openimages_label(lab, n):
  """'oil:<label>': WHOLE Open Images photos with a human-verified image-level label (validation + test). Boxes can't
  give rooms (no 'living room' box class; inside-of boxes are excluded), but image labels have Living room, Kitchen,
  Bedroom, Bathroom, Classroom, Hospital, Hut, Cottage... (buildings thread 12 Dec, interiors)."""
  if not _OIL:
    base = 'https://storage.googleapis.com/openimages/v7/'
    _OIL['names'] = {}
    for line in _cached_text(base + 'oidv7-class-descriptions.csv', 'oi_classes_all.csv').splitlines():
      mid, _, nm = line.partition(','); _OIL['names'][nm.strip().strip('"').lower()] = mid
    _OIL['idx'] = {}
    for split, f in (('validation', 'oidv7-val-annotations-human-imagelabels.csv'), ('test', 'oidv7-test-annotations-human-imagelabels.csv')):
      for line in _cached_text(base + f, 'oil_' + split + '.csv').splitlines()[1:]:
        c = line.split(',')
        if len(c) >= 4 and c[3] not in ('0', '0.0'): _OIL['idx'].setdefault(c[2], []).append((split, c[0]))
  mid = _OIL['names'].get(lab.strip().lower())
  if not mid: print('OIL_NO_LABEL', lab, flush=True); return []
  return [('OIL %s %s' % (lab, iid), 'https://open-images-dataset.s3.amazonaws.com/%s/%s.jpg' % (split, iid)) for split, iid in _OIL['idx'].get(mid, [])[:2 * n]]
def _met(q, n):
  """'met:<words>': CC0 open-access photos from the Metropolitan Museum's collection API (no key). 13 Dec works: era I
  and early industrial things (querns, adzes, looms, lamps) have no Open Images label; museum photos of real objects
  do. Search + object records are cached in the refcache like Commons searches; QA references only, never shipped."""
  base = 'https://collectionapi.metmuseum.org/public/collection/v1/'
  # /v1/search was retired 1 Oct 2026 (pods got HTTP 410, 13 Dec): paginated /v1.1/search, same filters + offset/limit
  u = 'https://collectionapi.metmuseum.org/public/collection/v1.1/search?' + urllib.parse.urlencode({'hasImages': 'true', 'q': q, 'limit': max(30, 3 * n)})
  nm = 'met_' + hashlib.sha1(u.encode()).hexdigest() + '.json'; qc = _shared(nm)
  if qc: d = json.load(open(qc))
  else:
    ids = (json.loads(_get_plain(u)).get('objectIDs') or [])[:3 * n]; d = []
    for i in ids:
      try: o = json.loads(_get_plain(base + 'objects/%d' % i))
      except Exception: continue
      if o.get('isPublicDomain') and o.get('primaryImageSmall'): d.append(('MET %s %s' % (o.get('title', ''), i), o['primaryImageSmall']))
      if len(d) >= 2 * n: break
    qc = os.path.join(CACHE, nm); json.dump(d, open(qc, 'w'))
  _keep(nm, qc)
  return [tuple(x) for x in d][:2 * n]
def _commons(q, n):
  if q.startswith('oil:'): return _openimages_label(q[4:], n)
  if q.startswith('met:'):
    try: return _met(q[4:], n)
    except Exception as e: print('MET_FAIL', q[:40], type(e).__name__, str(e)[:60], flush=True); return []
  if q.startswith('nasa:'):
    try: return _nasa(q[5:], n)
    except Exception as e: print('NASA_FAIL', q[:40], type(e).__name__, str(e)[:60], flush=True); return []
  # 'oi:<Open Images class>' alternatives in a photo query: crops of that class from Open Images (S3, no rate limit)
  if q.startswith('oi:'): return _openimages(q[3:], n)
  if os.environ.get('REF_SOURCE') == 'openimages': return []   # Commons/Openverse rate-limit the pods: Open Images alternatives only
  # Commons first; when it rate-limits (or REF_SOURCE=openverse), Openverse photographs instead
  if os.environ.get('REF_SOURCE', 'commons') != 'openverse':   # 13 Dec works: no breaker test here, so cached Commons searches in the pushed refcache still count (_get raises once the breaker is open)
    try:
      r = _commons_api(q, n)
      if r: return r
    except Exception as e: print('COMMONS_FALLBACK', q[:40], type(e).__name__, str(e)[:60], flush=True)
  try: return _openverse(q, n)
  except Exception as e: print('OPENVERSE_FAIL', q[:40], type(e).__name__, str(e)[:60], flush=True); return []

def _url_forms(url):
  # Commons moved thumbnails (Dec 2026): thumb.wikimedia.org + standard widths (960px) + utm_* query, where the pushed
  # refcache was filled from upload.wikimedia.org .../640px-. Same picture, other names: look under all of them first.
  base = re.sub(r'\?utm_[^#]*$', '', url)
  old = re.sub(r'^https://thumb\.wikimedia\.org/', 'https://upload.wikimedia.org/', re.sub(r'/\d+px-', '/640px-', base))
  return [url, base, old]
def fetch(url):
  names = [hashlib.sha1(u.encode()).hexdigest() + '.jpg' for u in _url_forms(url)]; nm = names[0]
  p = next((q for q in (_shared(n) for n in names) if q), None)
  if not p:
    # standard widths only (a 640 px thumbnail now answers 400 'Use thumbnail sizes listed'); the query string dropped
    if 'open-images-dataset' in url or 'metmuseum.org' in url: data = _get_plain(url.split('#')[0])
    else: data = _get_plain(url) if 'openverse.org' in url else _get(re.sub(r'/640px-', '/500px-', _url_forms(url)[1]))
    try: im_ = Image.open(io.BytesIO(data)); im_.load()   # an HTML error page / 429 body saved as .jpg used to stay in the cache and fail silently on every later run (sound refs had 367 silent skips this way)
    except Exception as e: raise RuntimeError('not an image (%d bytes, starts %r): %s' % (len(data), data[:20], type(e).__name__))
    p = os.path.join(CACHE, nm)
    if '#crop=' in url:   # Open Images box, 15 % margin each side, inside the frame
      x0, y0, x1, y1 = map(float, url.split('#crop=')[1].split(',')); W_, H_ = im_.size; mx_, my_ = 0.15 * (x1 - x0), 0.15 * (y1 - y0)
      im_ = im_.crop((int(max(0, x0 - mx_) * W_), int(max(0, y0 - my_) * H_), int(min(1, x1 + mx_) * W_), int(min(1, y1 + my_) * H_)))
    im_ = im_.convert('RGB'); im_.resize((640, max(1, int(640 * im_.size[1] / im_.size[0])))).save(p, quality=85)   # small enough to share via git
  _keep(nm, p)
  return Image.open(p).convert('RGB')

@torch.no_grad()
def emb(ims):
  _load(); e = torch.cat([model.encode_image(pre(i).unsqueeze(0).to(dev)) for i in ims]); return (e / e.norm(dim=-1, keepdim=True)).cpu().numpy()

def stats(im):
  a = np.asarray(im.resize((256, 256)), np.float32) / 255; l = a @ [0.2126, 0.7152, 0.0722]
  mx, mn = a.max(-1), a.min(-1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
  rg = a[..., 0] - a[..., 1]; yb = 0.5 * (a[..., 0] + a[..., 1]) - a[..., 2]
  colourful = np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())
  # owner 11 Dec 02:57: a pale, smooth, blobby quern and a flat, glint-less sea 'passed' on whole-frame stats. The
  # subject sits mid-frame in ours and in the photos, so the centre crop's brightness/saturation is the subject's;
  # detail = mean |Laplacian| of luma (speckle, lichen, ripples, glints), whole frame and centre.
  c_ = slice(64, 192); lc, sc_ = l[c_, c_], sat[c_, c_]
  def det(x): return float(np.abs(4 * x[1:-1, 1:-1] - x[:-2, 1:-1] - x[2:, 1:-1] - x[1:-1, :-2] - x[1:-1, 2:]).mean())
  return np.array([l.mean(), l.std(), sat.mean(), colourful, lc.mean(), sc_.mean(), det(l), det(lc)])
NAMES = ['luma', 'contrast', 'saturation', 'colourfulness', 'centre_luma', 'centre_saturation', 'detail', 'centre_detail']
GATED_GREY = [0, 1, 4, 6, 7]
def temb(texts):
  _load(); tok = open_clip.get_tokenizer('ViT-L-14')
  with torch.no_grad(): t = model.encode_text(tok(texts).to(dev))
  return (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()
def on_topic(P, query, neg=()):
  """indices of reference photos that actually show the subject (10 Dec, from the invention thread: Commons returned
  pavilions and drawings for 'ancient wooden trough'). Zero-shot: the photo must match 'a photo of <query>' better
  than generic off-topic captions."""
  query = query.split(' | ')[0]   # the first alternative names the subject
  T = temb(['a photo of ' + query, 'a drawing, diagram, map or illustration', 'a building or landscape', 'text or a document', 'a group of people', 'a 3D render or computer graphics image'] + list(neg))   # 12 Dec hh11b: Open Images 'Chair' gave a CG armchair as a REAL reference   # neg: item-specific look-alikes (frozen sea for open sea)
  sc_ = 100 * P @ T.T; pr = np.exp(sc_ - sc_.max(1, keepdims=True)); pr /= pr.sum(1, keepdims=True)
  return [i for i in range(len(P)) if pr[i, 0] >= 0.5 or ('building' in query or 'house' in query or 'landscape' in query or 'aerial' in query or 'valley' in query) and pr[i, 0] + pr[i, 2] >= 0.6]
PERSONISH = ('person', 'people', 'man', 'woman', 'child', 'girl', 'boy', 'elder', 'walker', 'hunter', 'crowd', 'family', 'dancer', 'player')
def relevance(P, s, titles):
  """13 Dec owner: 'some times you are comparing with wrong photos' (Andromeda for the Milky Way, a 2.27 m throne for a
  dining chair, a CG render in the armchair's REAL set, archers for a bow, clarinets for bone). Shared ref-relevance gate,
  run before any scoring: (1) zero-shot subject match vs off-topic captions, where the item's own name counts as the
  subject too and 'people using it', renders, scale models and giant monuments count as off-topic; (2) drop refs that sit
  far outside the rest of the reference set (robust z of leave-one-out similarity < REF_OUTLIER_Z, default -2.5).
  Returns (kept indices, [(title, reason)]) and the caller logs every drop."""
  subj = (s.get('subject') or s['query']).split(' | ')[0]
  if subj.startswith(('oi:', 'oil:', 'met:', 'nasa:')): subj = subj.split(':', 1)[1]
  name = re.sub(r'[_\d]+', ' ', str(s['id'])).strip()
  pos = ['a photo of ' + subj] + (['a photo of a ' + name] if name and name.lower() not in subj.lower() else [])
  person = any(w in (subj + ' ' + name).lower().split() for w in PERSONISH)
  # 13 Dec pods: 'people holding or using residential tower' and 'a building or landscape' dropped the right refs for
  # buildings and room/interior shots (hw11p 137 drops). Big subjects keep building/landscape refs and get no 'people using'.
  big = any(w in (subj + ' ' + name).lower() for w in ('building', 'house', 'landscape', 'aerial', 'valley', 'tower', 'interior', 'room', 'kitchen',
            'hall', 'street', 'city', 'bridge', 'apartment', 'office', 'temple', 'block', 'cottage', 'hut', 'tent', 'ship', 'boat', 'aircraft', 'plane',
            'locomotive', 'train', 'crane', 'dock', 'harbour', 'harbor', 'sea', 'river', 'shore', 'beach', 'sky', 'moon', 'planet', 'star', 'galaxy', 'forest'))
  neg = ['a drawing, diagram, map or illustration', 'a building or landscape', 'text or a document', 'a 3D render or computer graphics image',
         'a small scale model or toy', 'a giant statue or monument'] + ([] if person else ['a group of people'] + ([] if big else ['a close-up of a person or of hands']))   # names no subject: 'people holding or using a <item>' won on plain shots of the item itself (hh8c log stool all dropped, tally sticks, trestle table)
  # 13 Dec (effects footprints dropped as 'animal tracks', works Albion press as 'modern offset'): an item's own 'not'
  # captions are near-twins of its subject, so in one softmax they split the mass ~50/50 and pushed true refs under 0.5.
  # Now the generic off-topic captions decide as before, and an item 'not' drops a photo only when it clearly wins
  # (>= REF_NOT_P, default 0.75) in a softmax of the subject against the item's 'not' captions alone.
  nots = list(s.get('not', []))
  T = temb(pos + neg); sc_ = 100 * P @ T.T; pr = np.exp(sc_ - sc_.max(1, keepdims=True)); pr /= pr.sum(1, keepdims=True)
  ps = pr[:, :len(pos)].sum(1); bl = pr[:, len(pos) + 1]
  if nots:
    Tn = temb(pos + nots); sn_ = 100 * P @ Tn.T; pn = np.exp(sn_ - sn_.max(1, keepdims=True)); pn /= pn.sum(1, keepdims=True)
  NP_ = float(os.environ.get('REF_NOT_P', '0.75'))
  keep, drop = [], []
  for i in range(len(P)):
    top_ = (pos + neg)[len(pos) + int(np.argmax(pr[i, len(pos):]))]
    if nots and pn[i, len(pos):].max() >= NP_: drop.append((titles[i], 'looks like: ' + nots[int(np.argmax(pn[i, len(pos):]))])); continue
    if ps[i] >= 0.5 or big and ps[i] + bl[i] >= 0.6 or ps[i] >= 0.3 and top_.startswith('a close-up of a person'): keep.append(i)   # the thing in use is still the thing, unless it barely shows
    else: drop.append((titles[i], 'looks like: ' + top_))
  if len(keep) >= 10:
    Q = P[keep]; c = Q.sum(0); loo = np.array([Q[k] @ ((c - Q[k]) / (len(Q) - 1)) for k in range(len(Q))])
    med = np.median(loo); mad = 1.4826 * np.median(np.abs(loo - med)) + 1e-6; zz = (loo - med) / mad
    lim = float(os.environ.get('REF_OUTLIER_Z', '-2.5'))
    drop += [(titles[keep[k]], 'outlier in the reference set (z %.1f)' % zz[k]) for k in range(len(keep)) if zz[k] < lim]
    keep = [keep[k] for k in range(len(keep)) if zz[k] >= lim]
  return keep, drop
def dedupe(P):
  """indices of photos that are not near-copies of an earlier one (Commons often holds the same museum shot 3-4
  times, which skews the real-photo cloud: 10 Dec, clay pot set had one photo x4)"""
  Pn = P / np.linalg.norm(P, axis=1, keepdims=True); keep = []
  for i in range(len(P)):
    if all(float(Pn[i] @ Pn[j]) < 0.95 for j in keep): keep.append(i)
  return keep
def reference(query, n=24):
  """real-photo cloud for a subject: embeddings, centroid, leave-one-out typicality of each photo"""
  # bounded wait (11 Dec p39: called from props/generate.py with no deadline, Commons answered 429 + Retry-After 600
  # for every thumbnail and the GPU sat idle; the concept stage can go on without refs)
  _deadline[0] = _time.time() + float(os.environ.get('COMMONS_REF_BUDGET_S', '120'))
  ims = []
  fails = 0
  for t, u in commons(query, n):
    try: ims.append(fetch(u))
    except Exception as e: fails += 1; err = '%s: %s' % (type(e).__name__, str(e)[:80])
  if fails: print('FETCH_SKIP reference', query[:40], fails, err, flush=True)
  if len(ims) < 6: print('REFS_MISSING', repr(query[:60]), 'photos', len(ims), 'fetch fails', fails, '(Commons 429? pushed refcache empty?)', flush=True); return None
  P = emb(ims); P = P[dedupe(P)]; P = P[on_topic(P, query)]
  if len(P) < 8: print('REFS_MISSING', repr(query[:60]), 'on-topic photos', len(P), flush=True); return None
  c = P.mean(0); cn = c / np.linalg.norm(c)
  loo = np.array([P[i] @ ((c * len(P) - P[i]) / (len(P) - 1)) for i in range(len(P))]) / np.linalg.norm(c)
  return {'P': P, 'cn': cn, 'loo': loo, 'n': len(ims)}
def typicality(ref, im):
  e = emb([im])[0]; sim = float(e @ ref['cn']); return float((ref['loo'] < sim).mean()), sim
REF_CHECKS_PATH = os.environ.get('REF_CHECKS', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_checks.json'))
try: REF_CHECKS = json.load(open(REF_CHECKS_PATH))
except Exception: REF_CHECKS = {}
def gather(s):
 """the reference set that judges subject s: search (cached), title filters, eye-check drops, fetch, dedupe, relevance.
 Shared by the scorer below and qa/ref_audit.py, so the audit sheet shows exactly the photos that judge."""
 try: ph = commons(s['query'], s.get('n', 24))
 except Exception as e: print('COMMONS_FAIL', s['id'], repr(e)[:80]); ph = []
 ims = []; used = []
 NT = [w.lower() for w in s.get('not_title', [])]   # title words that mark off-subject hits (ice, temperature, map)
 # shared defaults (household 13 Dec, 39 hut items): archive find sheets, negatives, watercolours and design drawings
 # are not photos of the thing; REF_NOT_TITLE_DEFAULT=0 turns them off for a subject that IS such a record
 if os.environ.get('REF_NOT_TITLE_DEFAULT', '1') != '0' and not s.get('keep_archive_titles'):
   NT += [w for w in ('findid', 'dura-europos', 'archival photograph', ', nga', 'design for a', 'index of american design') if w not in NT]
 ph = [(t, u) for t, u in ph if not any(w in t.lower() for w in NT)]
 TA = [w.lower() for w in s.get('title_any', [])]    # optional: the title must name the subject (effects footprints)
 if TA: ph = [(t, u) for t, u in ph if any(w in t.lower() for w in TA)]
 NEED = [w.lower() for w in s.get('need_title', [])]   # title must name the thing (sound thread: a bar built from the wrong thing judges nothing)
 if NEED: ph = [(t, u) for t, u in ph if any(w in t.lower() for w in NEED)]
 # 15 Dec owner ('real photo taken itself is bad ... might have made pipeline build bad'): refs are eye-checked with
 # qa/ref_audit.py and the verdict per title is kept in qa/ref_checks.json {id: {seen: [titles], drop: [titles]}}.
 # Dropped titles never judge; a ref title nobody has looked at yet makes the item 'refs unchecked' (see report).
 eye = REF_CHECKS.get(str(s.get('ref_id') or s['id'])) or {}   # ref_id: many subjects share one eye-checked set (every kitchen render -> 'room_kitchen')
 if eye.get('drop'): ph = [(t, u) for t, u in ph if t not in set(eye['drop'])]
 fails = []
 for t, u in ph:
   try: ims.append(fetch(u)); used.append(t)
   except Exception as e: fails.append('%s: %s' % (type(e).__name__, str(e)[:80]))
 if fails: print('FETCH_SKIP', s['id'], len(fails), 'of', len(ph), fails[0], flush=True)   # never skip silently: 'no refs' must not hide failed downloads
 if len(ims) < 6: return {'no_refs': {'verdict': 'NO_REFS', 'photos': len(ims), 'fetch_failed': len(fails), 'first_error': fails[0] if fails else None}, 'ims': ims, 'used': used, 'ph': ph, 'eye': eye}
 P = emb(ims); kk = dedupe(P); P = P[kk]; ims = [ims[i] for i in kk]; used = [used[i] for i in kk]
 kk, dropped = relevance(P, s, used) if os.environ.get('REF_RELEVANCE', '1') != '0' else (on_topic(P, s.get('subject') or s['query'], s.get('not', [])), []); P = P[kk]; ims = [ims[i] for i in kk]; used = [used[i] for i in kk]
 for t_, why_ in dropped: print('REF_DROP', s['id'], why_, '|', t_[:90], flush=True)
 if len(ims) < 8: return {'no_refs': {'verdict': 'NO_REFS', 'photos': len(ims), 'refs_dropped': dropped}, 'ims': ims, 'used': used, 'P': P, 'dropped': dropped, 'ph': ph, 'eye': eye}
 return {'ims': ims, 'used': used, 'P': P, 'dropped': dropped, 'ph': ph, 'eye': eye}
if __name__ == '__main__':
 S = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
 report = {}
 for s in S:
   _deadline[0] = _time.time() + BUDGET
   g_ = gather(s); ims, used = g_['ims'], g_['used']
   if 'no_refs' in g_: report[s['id']] = g_['no_refs']; continue
   P, dropped, eye = g_['P'], g_['dropped'], g_['eye']
   c = P.mean(0)
   loo = np.array([P[i] @ ((c * len(P) - P[i]) / (len(P) - 1)) for i in range(len(P))])   # each photo vs the others
   # 13 Dec minds (LESSONS, PR 187): frame-filling material crops ('crops_*') scored contrast z -3.6..-4.3 against WHOLE
   # photos of the same stuff; stats on each ref's centre square (35% of the short side) put leather within 2 sd.
   # Per item 'ref_crop' or env REF_CROP overrides; CLIP typicality still uses the whole photo.
   rc_ = float(s.get('ref_crop') or os.environ.get('REF_CROP') or (0.35 if str(s['id']).startswith('crops_') else 0))
   def _cc(i):
     if not rc_: return i
     w_, h_ = i.size; e_ = max(8, int(min(w_, h_) * rc_)); x_, y_ = (w_ - e_) // 2, (h_ - e_) // 2; return i.crop((x_, y_, x_ + e_, y_ + e_))
   st = np.array([stats(_cc(i)) for i in ims]); mu, sd = st.mean(0), st.std(0) + 1e-6
   # historic subjects (skin tents, early houses) are mostly black-and-white archive photos: judging a colour render
   # against them penalises colour, not realism. If most references are greyscale, compare a greyscale render and
   # skip the colour stats (10 Dec: hide tents ranked 0.00 against 1900s plates).
   GREY = float(np.mean(st[:, 2] < 0.06)) > 0.5
   res = []
   for r in s['renders']:
     if not os.path.exists(r): continue
     im = Image.open(r).convert('RGB')
     if GREY: im = im.convert('L').convert('RGB')
     e = emb([im])[0]; cn = c / np.linalg.norm(c); sim = float(e @ cn)
     rank = float((loo / np.linalg.norm(c) < sim).mean()); z = (stats(im) - mu) / sd
     # stricter bar (owner 10 Dec 11:40: a longhouse that "looks nothing like" the photos passed at rank 0.19):
     # at least as typical as 30% of the real photos, image stats within 1.5 sd
     ZMAX = float(os.environ.get('PHOTO_ZMAX', '1.5')); RMIN = float(os.environ.get('PHOTO_RMIN', '0.3'))
     iss = ['%s off real photos (z %+.1f)' % (NAMES[k], z[k]) for k in (GATED_GREY if GREY else range(len(NAMES))) if abs(z[k]) > ZMAX]
     if rank < RMIN: iss.insert(0, 'less typical than %d%% of real photos' % round((1 - rank) * 100))
     # photo vs render (10 Dec: blobby image-to-3D firewood and faceted hearth stones passed on image stats and mean-photo
     # similarity). realness = CLIP similarity to 'a photograph of X' minus the mean similarity to four render
     # descriptions, scored against the same measure on the real photos (z). A raw softmax called every image a render.
     T_ = temb(['a photograph of %s' % s['query'], 'a 3D render of %s' % s['query'], 'a low-poly 3D model of %s' % s['query'],
                'a CGI image of %s' % s['query'], 'a video game asset of %s' % s['query']])
     real_ref = P @ T_[0] - (P @ T_[1:].T).mean(1); rm, rsd = float(real_ref.mean()), float(real_ref.std() + 1e-4)
     realness = float(e @ T_[0] - (e @ T_[1:].T).mean()); p_photo = (realness - rm) / rsd      # z vs real photos
     PZ = float(os.environ.get('PHOTO_REALZ', '-4.0'))   # lab3 10 Dec: REAL scans through our best shot reach -3..-6; the renderer gap is tracked, the asset must match a real scan
     if p_photo < PZ: iss.append('reads as a 3D render, not a photo (realness z %+.1f)' % p_photo)
     # 16 Dec (owner review: items sat small in wide empty shots while real photos fill the frame): qa/framing.py
     # compares the subject's box in our frame (prop_shot RENDER.frame.json) with the subject box rembg finds in each
     # real photo; FRAMING=0 off. Renders without a .frame.json (scenes, rooms, skies) are not judged.
     fr_info = None
     if os.environ.get('FRAMING', '1') != '0' and os.path.exists(r + '.frame.json'):
       try:
         import framing as _fr
         if '_fills' not in s: s['_fills'] = _fr.ref_fills(ims, used)
         fi_, fr_info = _fr.check(json.load(open(r + '.frame.json')).get('frame_cover'), s['_fills'])
         if fi_: iss.append(fi_)
       except Exception as e_: print('FRAMING_SKIP', repr(e_)[:80])
     res.append({'render': r, 'p_photo': round(p_photo, 2), 'realness_z': round(p_photo, 2), 'clip_sim': round(sim, 3), 'clip_rank': round(rank, 3), 'stat_z': {NAMES[k]: round(float(z[k]), 2) for k in range(len(NAMES))},
                 'issues': iss, 'framing': fr_info, 'verdict': 'PASS' if not iss else 'FIX'})
     order = np.argsort(-(P @ e)); W = 300; sheet = Image.new('RGB', (W * 9, W + 40), (20, 20, 20)); d = ImageDraw.Draw(sheet)
     for k, img in enumerate([im] + [ims[i] for i in order[:5]] + [ims[i] for i in order[-3:]]):
       t = img.copy(); t.thumbnail((W, W)); sheet.paste(t, (k * W, 40))
     d.text((6, 6), '%s  %s  rank %.2f  realness z %+.1f  %s' % (s['id'], os.path.basename(r), rank, p_photo, '; '.join(iss) or 'PASS'), fill=(255, 255, 255))
     d.text((W + 6, 24), 'nearest real photos ->', fill=(200, 200, 200)); d.text((W * 6 + 6, 24), 'farthest real photos ->', fill=(200, 200, 200))
     sheet.save(os.path.join(OUT, '%s_%s.jpg' % (s['id'], os.path.splitext(os.path.basename(r))[0])), quality=85)
     # owner sheet: ours big, labelled, beside the two closest real photos at the same height
     HH = 720; parts = [('OURS', im)] + [('REAL', ims[i]) for i in order[:2]]; tiles = []
     for lab, img in parts:
       t = img.copy(); t = t.resize((max(1, int(t.width * HH / t.height)), HH)); tiles.append((lab, t))
     ow = Image.new('RGB', (sum(t.width for _, t in tiles) + 20 * (len(tiles) + 1), HH + 40), (245, 245, 245)); x0 = 20
     try: fnt = ImageFont.load_default(size=44)
     except Exception: fnt = None
     dd = ImageDraw.Draw(ow)
     for lab, t in tiles:
       ow.paste(t, (x0, 20)); dd.rectangle([x0, 20, x0 + 170, 84], fill=(200, 40, 40) if lab == 'OURS' else (40, 40, 40))
       dd.text((x0 + 14, 26), lab, fill=(255, 255, 255), font=fnt); x0 += t.width + 20
     ow.save(os.path.join(OUT, 'OWNER_%s_%s.jpg' % (s['id'], os.path.splitext(os.path.basename(r))[0])), quality=88)
   # VIEWS (wear + props 14 Dec: one framing/turn moved the same asset 1-3 z points; a pot scored -6.4..-9.5 by turn):
   # renders named NAME.v1.png, NAME.v2.png, NAME.v3.png ... are views of ONE subject. The view with the MEDIAN realness
   # stands for the group (verdict, control comparison); the other views stay in the report marked view_of and are not
   # judged. A control listed as any one view of its group selects the whole group. qa/views.sh renders them.
   import re as _rv
   _grp = {}
   for x in res:
     m_ = _rv.match(r'(.*)\.v\d+(\.[A-Za-z]+)$', os.path.basename(x['render']))
     if m_: _grp.setdefault(m_.group(1) + m_.group(2), []).append(x)
   _ctl_base = os.path.basename(s.get('control') or '')
   for g_, xs in _grp.items():
     if len(xs) < 2: continue
     xs_ = sorted(xs, key=lambda x: x['p_photo']); med = xs_[(len(xs_) - 1) // 2] if len(xs_) % 2 else xs_[len(xs_) // 2 - 1]   # median; even count: the lower middle
     for x in xs: x['view_group'] = g_; x['view_scores'] = [y['p_photo'] for y in xs_]
     for x in xs:
       if x is not med: x['view_of'] = os.path.basename(med['render'])
     if any(os.path.basename(x['render']) == _ctl_base for x in xs): s['control'] = med['render']
   _views = [x for x in res if x.get('view_of')]; res = [x for x in res if not x.get('view_of')]
   # a control (our render of the REAL thing through the same renderer) must pass first; if it fails, the renderer
   # or check setup is wrong, not the asset
   ctl = [x for x in res if s.get('control') and os.path.basename(x['render']) == os.path.basename(s['control'])]
   if ctl:
     # with a control (the REAL subject through the same renderer): the renderer is judged on image statistics
     # (|z| <= 2), and the asset on how close it gets to the control's similarity to real photos (within 0.03).
     # CLIP rank alone is unstable for subjects whose photo set mixes composites, icons and maps.
     c0 = ctl[0]; cz_ok = all(abs(v) <= 2.0 for v in c0['stat_z'].values())
     for x in res:
       x['issues'] = [i for i in x['issues'] if not i.startswith('less typical') and not i.startswith('reads as a 3D render')]
       if x is c0: x['issues'] = [i for i in x['issues'] if 'off real photos' not in i or abs(float(i.split('z ')[1].rstrip(')'))) > 2.0]   # renderer check stays at 2 sd
       # control-relative stats (devices 14 Dec: real pocket-watch/cassette/flashlight scans fail contrast/saturation in
       # room_shot because the refs are product/museum close-ups): a stat the REAL control also misses is judged against
       # the control (|z - z_ctl| <= 1.5) instead of blocking every item; the renderer gap stays in the report.
       # PHOTO_CTL_RELATIVE=0 restores the old blanket 'fix the renderer first'.
       if not cz_ok and os.environ.get('PHOTO_CTL_RELATIVE', '1') == '1':
         x['renderer_stats_off'] = {k: v for k, v in c0['stat_z'].items() if abs(v) > 2.0}
         if x is not c0:
           keep_ = []
           for i in x['issues']:
             k_ = next((k for k in x['renderer_stats_off'] if i.startswith(k + ' off real photos')), None)
             if k_ is None: keep_.append(i)
             elif abs(x['stat_z'][k_] - c0['stat_z'][k_]) > 1.5: keep_.append('%s off the real-subject control (z %+.1f vs control %+.1f)' % (k_, x['stat_z'][k_], c0['stat_z'][k_]))
           x['issues'] = keep_
         else: x['issues'] = [i for i in x['issues'] if not any(i.startswith(k + ' off real photos') for k in x['renderer_stats_off'])]
       elif not cz_ok: x['issues'].append('control (real subject, same renderer) image stats off: fix the renderer first')
       if x is not c0 and x['p_photo'] < c0['p_photo'] - 0.5:
         x['issues'].append('reads more like a render than the real-subject control (realness z %+.1f vs %+.1f)' % (x['p_photo'], c0['p_photo']))
       x['renderer_gap_z'] = c0.get('p_photo')        # how far even a real scan sits from real photos (renderer work, not the asset's)
       if not cz_ok and os.environ.get('PHOTO_CTL_RELATIVE', '1') != '1': pass
       elif x is not c0 and x['clip_sim'] < c0['clip_sim'] - 0.02:
         x['issues'].append('further from real photos than the real-subject control (%.3f vs %.3f)' % (x['clip_sim'], c0['clip_sim']))
       x['verdict'] = 'PASS' if not x['issues'] else 'FIX'
   report[s['id']] = {'query': s['query'], 'photos': len(ims), 'photo_titles': used, 'refs_dropped': dropped, 'renders': res, 'other_views': _views,
                      'grey_refs': GREY, 'ref_stats': {NAMES[k]: [round(float(mu[k]), 4), round(float(sd[k]), 4)] for k in range(len(NAMES))},   # mean, sd: lets shots be tuned off-pod
                      'verdict': 'PASS' if res and all(x['verdict'] == 'PASS' for x in res) else 'FIX',
                      'refs_checked': bool(eye.get('seen')) and all(t in set(eye['seen']) for t in used), 'refs_unchecked': [t for t in used if t not in set(eye.get('seen') or [])][:40]}
   print('PHOTO_REF', s['id'], report[s['id']]['verdict'], [(x['clip_rank'], x['issues']) for x in res], flush=True)
 json.dump(report, open(os.path.join(OUT, 'photo_ref.json'), 'w'), indent=1)
