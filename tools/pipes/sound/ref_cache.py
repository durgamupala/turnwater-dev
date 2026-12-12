"""Keep the real-recording build material between pods (rebuilding it took ~65 min of every 3-6 h pod).
  python3 ref_cache.py save CUES R SHIP   after a refs job: SHIP flacs -> R/ship_cache/<cue>/<id>.ogg + STAMP (cues.json hash)
  python3 ref_cache.py load CUES R SHIP OUT   at worker start: newest cache under OUT/pipes/*/results/sound with the same
                                              STAMP -> R/refs + SHIP; prints 'restored <pod>' (exit 0) or 'none' (exit 1)
The pod pushes /workspace/results every 5 min (files < 40 MB) and starts with that branch in /workspace/out, so a cache
one pod saved is there for the next. Vorbis ~6x smaller than flac; the build material is cut and judged after decoding,
like every other ogg we ship."""
import sys, os, glob, hashlib, shutil
import numpy as np, soundfile as sf

def stamp(cues): return hashlib.sha1(open(cues, 'rb').read()).hexdigest()[:16]

def save(cues, R, SHIP):
  C = os.path.join(R, 'ship_cache'); shutil.rmtree(C, ignore_errors=True); n = 0
  for f in sorted(glob.glob(os.path.join(SHIP, '*', '*.flac'))):
    cue, fid = f.split(os.sep)[-2], os.path.basename(f)[:-5]; y, sr = sf.read(f, dtype='float32')
    if y.ndim > 1: y = y.mean(1)
    os.makedirs(os.path.join(C, cue), exist_ok=True)
    with sf.SoundFile(os.path.join(C, cue, fid + '.ogg'), 'w', sr, 1, format='OGG', subtype='VORBIS') as fo:  # block writes: one-call Vorbis writes segfault
      for i in range(0, len(y), sr): fo.write(y[i:i + sr])
    n += 1
  open(os.path.join(C, 'STAMP'), 'w').write(stamp(cues) + '\n'); print('saved', n, 'clips')

def load(cues, R, SHIP, OUT):
  want = stamp(cues); best = None
  for st in glob.glob(os.path.join(OUT, 'pipes', '*', 'results', 'sound', 'ship_cache', 'STAMP')):
    base = os.path.dirname(os.path.dirname(st))
    if open(st).read().strip() != want or not os.path.exists(os.path.join(base, 'refs', 'ref_feats.json')): continue
    if best is None or os.path.getmtime(st) > os.path.getmtime(best): best = st
  if not best: print('none'); return 1
  base = os.path.dirname(os.path.dirname(best)); shutil.rmtree(os.path.join(R, 'refs'), ignore_errors=True)
  shutil.copytree(os.path.join(base, 'refs'), os.path.join(R, 'refs')); n = 0
  for f in glob.glob(os.path.join(base, 'ship_cache', '*', '*.ogg')):
    cue, fid = f.split(os.sep)[-2], os.path.basename(f)[:-4]; y, sr = sf.read(f, dtype='float32')
    os.makedirs(os.path.join(SHIP, cue), exist_ok=True); sf.write(os.path.join(SHIP, cue, fid + '.flac'), y, sr); n += 1
  print('restored', best.split(os.sep)[-5], n, 'clips'); return 0

if __name__ == '__main__':
  a = sys.argv[1:]
  sys.exit(save(*a[1:4]) or 0 if a[0] == 'save' else load(*a[1:5]))
