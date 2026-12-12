"""CLAP checks for our sounds (pod): does it sound like the cue (prompt vs its 'not' list), is it as close to the real
recordings as they are to each other (centroid distance vs the refs' leave-one-out 90th percentile), and does it read
as a recording rather than a synth (real-vs-synth text margin, relative to the real refs: fail only if > 1 sd below them).
usage: python clap_score.py cues.json SYNTH_OUT REFS_OUT -> SYNTH_OUT/clap.json"""
import json, sys, glob, os
import numpy as np, librosa, torch
from transformers import ClapModel, ClapProcessor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
cues = json.load(open(sys.argv[1]))['cues']; OUT = sys.argv[2]; R = sys.argv[3]
Z = np.load(R + '/clap_refs.npz'); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
M = ClapModel.from_pretrained('laion/larger_clap_general').to(dev).eval(); P = ClapProcessor.from_pretrained('laion/larger_clap_general')
def _t(o):
  """transformers v5 returns an output object from get_*_features (projected embeds in pooler_output)"""
  import torch as _tt
  return o if _tt.is_tensor(o) else o.pooler_output
def _pa(ys):
  try: return P(audio=ys, sampling_rate=48000, return_tensors='pt')
  except (TypeError, ValueError): return P(audios=ys, sampling_rate=48000, return_tensors='pt')
def emb_audio(ys):
  with torch.no_grad():
    x = _pa(ys).to(dev); e = _t(M.get_audio_features(**x))
  return (e / e.norm(dim=-1, keepdim=True)).cpu().numpy()
RT = Z['real_text']; res = {}
def realm(e): s = e @ RT.T; return s[:, 0] - s[:, 1:].max(1)
for c in cues:
  fs = sorted(glob.glob('%s/%s/*.wav' % (OUT, c['id'])))
  if not fs or c['id'] + '/audio' not in Z.files: continue
  import gates; ea = emb_audio([y[:48000 * 10] for y in gates.judged(fs, c)])  # footsteps judged as walks
  ra = Z[c['id'] + '/audio']; et = Z[c['id'] + '/text']
  s = ea @ et.T; margin = s[:, 0] - (s[:, 1:].max(1) if s.shape[1] > 1 else 0)
  rs = ra @ et.T if len(ra) else np.zeros((0, et.shape[0])); rmargin = rs[:, 0] - (rs[:, 1:].max(1) if rs.shape[1] > 1 else 0)
  fails = []
  if np.median(margin) <= 0: fails.append('sounds more like "%s" than the cue' % c['not'][int(np.argmax(np.median(s[:, 1:], 0)))])
  if len(ra) >= 4:
    if np.median(s[:, 0]) < np.percentile(rs[:, 0], 10): fails.append('prompt match %.3f below real p10 %.3f' % (np.median(s[:, 0]), np.percentile(rs[:, 0], 10)))
    cen = ra.mean(0); cen /= np.linalg.norm(cen)
    loo = []
    for i in range(len(ra)):
      c2 = np.delete(ra, i, 0).mean(0); c2 /= np.linalg.norm(c2); loo.append(1 - float(ra[i] @ c2))
    d = 1 - ea @ cen; lim = float(np.percentile(loo, 90))
    if np.median(d) > lim: fails.append('CLAP distance to real %.3f > real spread %.3f' % (np.median(d), lim))
    rm = realm(ra); om = realm(ea)
    if np.median(om) < np.median(rm) - max(np.std(rm), 0.02): fails.append('reads as synth: real-vs-synth %.3f vs real recordings %.3f' % (np.median(om), np.median(rm)))
  else:
    fails.append('fewer than 4 real refs: CLAP bar not set')
  res[c['id']] = {'fails': fails, 'prompt': round(float(np.median(s[:, 0])), 3), 'margin': round(float(np.median(margin)), 3),
                  'real_prompt_p10': round(float(np.percentile(rs[:, 0], 10)), 3) if len(rs) else None,
                  'realness': round(float(np.median(realm(ea))), 3), 'dist': round(float(np.median(1 - ea @ (ra.mean(0) / np.linalg.norm(ra.mean(0))))), 3) if len(ra) else None, 'real_realness': round(float(np.median(realm(ra))), 3) if len(ra) else None,
                  'per_judged': [round(float(m), 3) for m in margin]}
  print(c['id'], 'PASS' if not fails else fails, flush=True)
json.dump(res, open(OUT + '/clap.json', 'w'), indent=1)
