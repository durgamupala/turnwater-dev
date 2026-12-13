"""Rebuild a pod's real-recording refs on CPU from what pods pushed, so a round can be pre-checked here (13 Dec: pods
were scarce; refs_pod.py needs Hugging Face + CLAP, which only pods reach).
  python3 cpu_refs.py CUES PUSHED R [SHIP]
PUSHED = a checkout of the agole results branch (pipes/<pod>/results/sound/refs/refs/<cue>/done.json from refs_pod.py).
Writes R/refs/refs/<cue>/ (listening refs), R/refs/ref_feats.json, R/refs/refs.json and the build material in SHIP
(flac), exactly what run_pod.sh reads. Cues with no finished refs anywhere are listed and left out."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ref_cache
cues = [c for c in json.load(open(sys.argv[1]))['cues'] if c.get('ref')]
ref_cache.PUSHED = sys.argv[2]; R = sys.argv[3]; SHIP = sys.argv[4] if len(sys.argv) > 4 else os.path.join(R, 'ship')
base = os.path.join(R, 'refs'); os.makedirs(os.path.join(base, 'refs'), exist_ok=True)
feats, meta, miss = {}, {'cues': {}}, []
# the pod job ran with KEEP 12, CAND 120 (pod_jobs.txt refs lines)
KEEP, CAND = int(os.environ.get('KEEP', 12)), int(os.environ.get('CAND', 120))
for c in cues:
  src = ref_cache.find(c, os.path.join(base, 'refs'), KEEP, CAND)
  if not src and os.environ.get('STALE_OK') == '1':  # cue edited since its refs were fetched: reuse them, dropping titles the new filter refuses
    src = ref_cache.find(c, os.path.join(base, 'refs'), KEEP, CAND, stale=True)
    if src: c = dict(c, ref_drop=c.get('ref_drop', []) + c.get('not_title', [])); print(c['id'], 'stale refs (cue edited since): pre-check only')
  if not src: miss.append(c['id']); continue
  st, nb = ref_cache.restore(src, os.path.join(base, 'refs'), SHIP, c)
  st, gone = ref_cache.curate(st, c, SHIP)
  if gone: print(c['id'], 'dropped', len(gone), 'off-topic refs:', '; '.join(map(str, gone)))
  feats[c['id']] = st['feats']; meta['cues'][c['id']] = st['meta']
json.dump(feats, open(os.path.join(base, 'ref_feats.json'), 'w')); json.dump(meta, open(os.path.join(base, 'refs.json'), 'w'), indent=1)
print('cpu_refs: %d cues with refs, %d without: %s' % (len(feats), len(miss), ' '.join(miss)))
