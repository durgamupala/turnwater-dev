#!/usr/bin/env python3
"""Fill the shared reference-photo store OFF the pods (12 Dec: Commons and then Openverse answered 429 to every pod;
~$30 of pod time was producing NO_REFS verdicts).

Runs photo_ref's own search + fetch code (same cache file names, so pods find the files with no network call), slowly,
from a thread container, honouring Retry-After. Photos are re-saved at REF_W px wide (default 384: CLIP sees 224, the
stats 256) to keep the store small enough for git.

  python3 tools/pipes/qa/ref_prefetch.py QUERIES.jsonl STORE_DIR [--have HAVE.txt]
     QUERIES.jsonl : one ["query", n] per line (n = the subject's 'n', default 24: it is part of the cache key)
     STORE_DIR     : agole checkout's pipes/refstore/results/refcache (photo_ref globs /workspace/out/pipes/*/results/refcache)
     HAVE.txt      : names already in any pushed refcache (skip those queries/photos)
Prints PREFETCH lines; writes STORE_DIR/../prefetch.json (per query: photos stored, or the error).
Collect queries with: ref_prefetch.py --collect (scans every branch's tools/pipes/**/*.json for photo_query/query/ref_query).
"""
import sys, os, json, types, time, hashlib, io
# photo_ref imports torch/open_clip at module level for scoring; prefetch needs only its search + fetch code
for m in ('torch', 'open_clip'):
  if m not in sys.modules:
    st = types.ModuleType(m); st.cuda = types.SimpleNamespace(is_available=lambda: False); st.no_grad = lambda: (lambda f: f); sys.modules[m] = st
a = [x for x in sys.argv[1:] if not x.startswith('--')]
QF, STORE = a[0], a[1]
HAVE = set()
if '--have' in sys.argv: HAVE = set(open(sys.argv[sys.argv.index('--have') + 1]).read().split())
os.makedirs(STORE, exist_ok=True)
os.environ.setdefault('COMMONS_GAP_S', '4')            # one request every 4 s: well under the API's per-IP limit
os.environ.setdefault('COMMONS_MAX_WAIT_S', '1e12')   # no breaker: this is the slow lane, it may wait
os.environ['REF_SOURCE'] = 'commons'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import photo_ref as pr
pr.CACHE = STORE; pr.SHARE_W = None
EXTRA = os.environ.get('REF_EXTRA', '')   # dir holding the q_*.json already pushed by pods (no new API call for those)
def _shared(name):
  for d in (EXTRA, STORE):
    if d and os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
  return None
pr._shared = _shared
_orig_get = pr._get
def _get(url, tries=8):   # thumbnails (upload.wikimedia.org) are a cache host: a short gap; the search API keeps COMMONS_GAP_S
  g = os.environ['COMMONS_GAP_S']
  if 'upload.wikimedia.org' in url or 'thumb.wikimedia.org' in url: os.environ['COMMONS_GAP_S'] = os.environ.get('THUMB_GAP_S', '0.4')
  try: return _orig_get(url, tries)
  finally: os.environ['COMMONS_GAP_S'] = g
pr._get = _get
W = int(os.environ.get('REF_W', '384'))
from PIL import Image
rep = {}
qs = [json.loads(l) for l in open(QF) if l.strip()]
t0 = time.time()
for i, (q, n) in enumerate(qs):
  try:
    hits = pr.commons(q, n)
  except Exception as e:
    rep[q] = 'search failed: %s %s' % (type(e).__name__, str(e)[:80]); print('PREFETCH', i, 'SEARCH_FAIL', q[:50], rep[q], flush=True); continue
  got = 0; skip = 0
  for t, u in hits:
    nm = hashlib.sha1(u.encode()).hexdigest() + '.jpg'
    if nm in HAVE or os.path.exists(os.path.join(STORE, nm)): got += 1; continue
    try:
      pr._deadline[0] = 0; p = pr.fetch(u)   # saves STORE/<sha1(url)>.jpg at 640 px
      f = os.path.join(STORE, nm)
      if os.path.exists(f):
        im = Image.open(f).convert('RGB')
        if im.size[0] > W: im.resize((W, max(1, int(W * im.size[1] / im.size[0])))).save(f, quality=85)
      got += 1
    except Exception as e: skip += 1
  rep[q] = {'hits': len(hits), 'photos': got, 'skipped': skip}
  print('PREFETCH', i, len(qs), q[:50], rep[q], '%.0f min' % ((time.time() - t0) / 60), flush=True)
  json.dump(rep, open(os.path.join(STORE, '..', 'prefetch.json'), 'w'), indent=1)
print('PREFETCH_DONE', sum(1 for v in rep.values() if isinstance(v, dict) and v['photos'] >= 8), 'of', len(qs), 'queries with >= 8 photos')
