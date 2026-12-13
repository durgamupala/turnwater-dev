"""Keep the real-recording refs between pods, cue by cue (a full refs run takes ~65 min; pods were often stopped
part way through, and the old whole-run cache was only saved at the very end, so nothing carried over).

refs_pod.py calls these for every cue:
  find(cue, OUT, KEEP, CAND)  -> a finished copy of this cue's refs (same cue entry, same KEEP/CAND), searched in OUT
                                 (this pod) and /workspace/out/pipes/*/results/sound/refs (what earlier pods pushed)
  restore(src, OUT, SHIP, cue)-> copies the listening oggs + done.json into OUT, decodes build material to SHIP flacs
  save(OUT, SHIP, cue, state) -> OUT/refs/<cue>/done.json + build/<id>.ogg (pushed with the pod's 5-minute report)
The stamp hashes only that cue's entry, so editing one cue re-runs that cue alone. Vorbis is ~6x smaller than flac;
the build material is cut and judged after decoding, like every other ogg we ship."""
import os, glob, json, hashlib, shutil
import soundfile as sf

PUSHED = os.environ.get('REF_PUSHED', '/workspace/out')

BUILD_ONLY = {'ref_drop', 'loop_single', 'garble'}  # keys that change how a sound is built from refs, not which refs: editing them keeps the saved refs
def stamp(cue, KEEP, CAND):
  cue = {k: v for k, v in cue.items() if k not in BUILD_ONLY}
  return hashlib.sha1((json.dumps(cue, sort_keys=True) + '|%s|%s' % (KEEP, CAND)).encode()).hexdigest()[:16]

def curate(st, cue, SHIP=None):
  """drop off-topic real recordings from a cue's refs AFTER they are found (13 Dec: a train whistle and two bicycle bells
  judged the bulb horn, a church bell and wind chimes the cabin chime, cafe noise the kettle): any ref or build clip whose
  title has a cue['ref_drop'] word. Words come from eye-checking the titles. (An automatic CLAP-outlier filter was tried
  and dropped the real ship recordings from ship_whistle, whose refs are mostly steam trains: the majority isn't truth.)
  Returns (state, dropped titles)."""
  drop = [w.lower() for w in cue.get('ref_drop', [])]; R = st['meta'].get('refs', [])
  bad = lambda v: any(w in (v.get('title') or '').lower() for w in drop)
  keep = [i for i, v in enumerate(R) if not bad(v)]
  gone = [R[i].get('title') for i in range(len(R)) if i not in keep]
  if gone:
    st = dict(st); st['meta'] = dict(st['meta'])
    st['feats'] = [st['feats'][i] for i in keep]; st['meta']['refs'] = [R[i] for i in keep]
    if len(st.get('audio') or []) == len(R): st['audio'] = [st['audio'][i] for i in keep]  # CLAP rows go with their refs
    st['meta']['kept'] = len(keep); st['meta']['dropped'] = gone
  B = st['meta'].get('build', []); bb = [v for v in B if bad(v)]
  if bb:
    st = dict(st); st['meta'] = dict(st['meta']); st['meta']['build'] = [v for v in B if not bad(v)]
    for v in bb:
      gone.append('build: %s' % v.get('title'))
      if SHIP:
        try: os.remove(os.path.join(SHIP, cue['id'], '%s.flac' % v['fsd_id']))
        except OSError: pass
  return st, gone

def find(cue, OUT, KEEP, CAND, stale=False):
  want = stamp(cue, KEEP, CAND); best = None  # stale=True (CPU pre-check only): any saved copy for this cue id
  G = lambda *a: glob.glob(os.path.join(PUSHED, 'pipes', '*', 'results', 'sound', *a, cue['id'], 'done.json'))
  for f in [os.path.join(OUT, cue['id'], 'done.json')] + sorted(G('refs') + G('refs', 'refs')):  # the pod job writes $R/refs/refs/<cue>
    try: st = json.load(open(f))
    except Exception: continue
    if st.get('stamp') != want and not stale: continue
    d = os.path.dirname(f); nb = len(glob.glob(os.path.join(d, 'build', '*.ogg')))
    if nb < len(st['meta'].get('build', [])): continue  # build material not all pushed yet
    if best is None or nb > best[1]: best = (d, nb)
  return best and best[0]

def _ogg(path, y, sr):
  with sf.SoundFile(path, 'w', sr, 1, format='OGG', subtype='VORBIS') as fo:  # block writes: one-call Vorbis writes segfault
    for i in range(0, len(y), sr): fo.write(y[i:i + sr])

def save(OUT, SHIP, cue, state):
  d = os.path.join(OUT, cue['id']); b = os.path.join(d, 'build'); shutil.rmtree(b, ignore_errors=True); os.makedirs(b)
  for f in sorted(glob.glob(os.path.join(SHIP, cue['id'], '*.flac'))):
    y, sr = sf.read(f, dtype='float32'); _ogg(os.path.join(b, os.path.basename(f)[:-5] + '.ogg'), y.mean(1) if y.ndim > 1 else y, sr)
  json.dump(state, open(os.path.join(d, 'done.json'), 'w'))

def restore(src, OUT, SHIP, cue):
  d = os.path.join(OUT, cue['id']); s = os.path.join(SHIP, cue['id'])
  if os.path.abspath(src) != os.path.abspath(d):
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(src, d)
  shutil.rmtree(s, ignore_errors=True); os.makedirs(s); n = 0
  for f in glob.glob(os.path.join(d, 'build', '*.ogg')):
    y, sr = sf.read(f, dtype='float32'); sf.write(os.path.join(s, os.path.basename(f)[:-4] + '.flac'), y, sr); n += 1
  return json.load(open(os.path.join(d, 'done.json'))), n
