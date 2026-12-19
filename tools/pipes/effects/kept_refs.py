# CPU photo bar on EYE-CHECKED refs only (19 Dec, owner: no pod until an item passes every gate on CPU).
# The dev container can't download Commons, but every pod pushes what it fetched to agole pipes/*/results/refcache
# (qa/precheck.sh keeps a sparse checkout). This turns qa/ref_checks.json 'seen' minus 'drop' (the photos a person
# kept on the ref_audit sheet) back into (title, url) pairs via the cached Commons search answers, so photo_ref.gather
# judges against exactly the kept photos, fetched from the refcache, with no network.
# Use: FX_KEPT_REFS=1 REFCACHE_GLOB='/tmp/refcache_agole/pipes/*/results/refcache' python judge.py ...
import os, json, glob

def _index(globpat):
  idx = {}
  for d in sorted(glob.glob(globpat)):
    for f in glob.glob(os.path.join(d, 'q_*.json')):
      try: pages = (json.load(open(f)).get('query') or {}).get('pages') or {}
      except Exception: continue
      for p in pages.values():
        ii = (p.get('imageinfo') or [{}])[0]
        if ii.get('thumburl') and p.get('title') not in idx: idx[p['title']] = ii['thumburl']
  return idx

def kept(sid, checks):
  e = checks.get(str(sid)) or {}
  drop = set(e.get('drop', [])); return [t for t in e.get('seen', []) if t not in drop]

def patch(PR):
  """make PR.commons answer with the kept titles of the subject being gathered (by query string)"""
  idx = _index(os.environ.get('REFCACHE_GLOB', '/tmp/refcache_agole/pipes/*/results/refcache'))
  orig_gather = PR.gather
  def gather(s):
    ts = kept(s['id'], PR.REF_CHECKS)
    if not ts: return orig_gather(s)
    oil = [t for t in ts if not t.startswith('File:')]   # Open Images refs keep the normal path (reachable on CPU)
    pairs = [(t, idx[t]) for t in ts if t in idx]
    print('KEPT_REFS', s['id'], 'kept', len(ts), 'found in refcache', len(pairs), 'open images', len(oil), flush=True)
    if oil: return orig_gather(s)
    saved = PR.commons; PR.commons = lambda q, n: pairs
    try: return orig_gather(dict(s, n=max(len(pairs), 1)))
    finally: PR.commons = saved
  PR.gather = gather
