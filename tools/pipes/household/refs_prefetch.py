"""Fetch the real reference photos for every household item ONCE, slowly, into the shared refcache (12 Dec: hh9b got
NO_REFS for 8 of 11 items because Commons answered 429 mid-run and photo_ref's breaker then skipped every later item).

Runs in the background on a pod (no GPU, no CLIP): pod job line starts it with nohup and returns at once.
Writes the same files photo_ref.py reads: /workspace/photo_cache (this pod) and /workspace/results/refcache (pushed
with the pod's results, read by every later pod). Gentle: COMMONS_GAP_S 3 s between requests; on a 429 it waits
(Retry-After, at most 10 min) and goes on with the same item, so a rate limit costs time, never a whole item.
  python3 refs_prefetch.py household.json [ids,comma,separated]
"""
import json, os, sys, time
os.environ.setdefault('REF_SOURCE', 'openimages'); os.environ.setdefault('COMMONS_GAP_S', '3.0'); os.environ.setdefault('COMMONS_MAX_WAIT_S', '100000')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
import photo_ref as R

items = json.load(open(sys.argv[1]))['items']; only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 and sys.argv[2] else None
tot_ok = tot_fail = 0
for it in items:
  if only and it['id'] not in only: continue
  q = it.get('photo_query', it['name']); ok = fail = 0; t0 = time.time()
  for attempt in range(4):
    R._waited[0] = 0; R._deadline[0] = time.time() + 3600
    try: ph = R.commons(q, 30); break
    except Exception as e: print('PREFETCH_QUERY_RETRY', it['id'], type(e).__name__, str(e)[:80], flush=True); time.sleep(120); ph = []
  for t, u in ph:
    for attempt in range(3):
      R._waited[0] = 0; R._deadline[0] = time.time() + 3600
      try: R.fetch(u); ok += 1; break
      except Exception as e:
        err = '%s: %s' % (type(e).__name__, str(e)[:80])
        if '429' in err or 'Too Many' in err: time.sleep(90); continue
        fail += 1; break
    else: fail += 1
  tot_ok += ok; tot_fail += fail
  print('PREFETCH', it['id'], repr(q[:50]), 'results', len(ph), 'cached', ok, 'failed', fail, '%.0fs' % (time.time() - t0), flush=True)
print('PREFETCH_DONE cached', tot_ok, 'failed', tot_fail, flush=True)
