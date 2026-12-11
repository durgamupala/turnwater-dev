"""Side-by-side sheet: for each cue, our sound's spectrogram next to real recordings of the same thing, with the gate
verdict, so a person (or Claude) can see what differs. python sheet.py cues.json OURS_DIR REFS_DIR OUT.png [cue ...]"""
import json, sys, glob, os
import numpy as np, soundfile as sf, librosa, librosa.display
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

cues = json.load(open(sys.argv[1]))['cues']; O, R, OUT = sys.argv[2], sys.argv[3], sys.argv[4]; only = set(sys.argv[5:])
G = json.load(open(O + '/gates.json')) if os.path.exists(O + '/gates.json') else {}
C = json.load(open(O + '/clap.json')) if os.path.exists(O + '/clap.json') else {}
cues = [c for c in cues if (not only or c['id'] in only) and glob.glob('%s/%s/*.wav' % (O, c['id']))]
NR = 3
fig, axs = plt.subplots(len(cues), 1 + NR, figsize=(4 * (1 + NR), 2.3 * len(cues)), squeeze=False)
def spec(ax, p, title, secs):
  y, sr = librosa.load(p, sr=48000, mono=True, duration=secs)
  S = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=2048, hop_length=256)) + 1e-6, ref=np.max)
  librosa.display.specshow(S, sr=sr, hop_length=256, x_axis='time', y_axis='log', ax=ax, vmin=-80, vmax=0, cmap='magma')
  ax.set_title(title, fontsize=8); ax.set_xlabel(''); ax.set_ylabel('')
for i, c in enumerate(cues):
  secs = 6 if c['kind'] == 'loop' else 1.2
  f = sorted(glob.glob('%s/%s/*.wav' % (O, c['id'])))[0]; g = G.get(c['id'], {}); cl = C.get(c['id'], {})
  ok = g.get('pass_technical') and g.get('pass_real') and cl and not cl.get('fails')
  spec(axs[i, 0], f, '%s OURS %s' % (c['id'], 'PASS' if ok else 'not passing'), secs)
  why = (g.get('technical', []) + g.get('real', []) + cl.get('fails', []))[:2]
  axs[i, 0].text(0.01, 0.02, '\n'.join(w[:60] for w in why), transform=axs[i, 0].transAxes, fontsize=6, color='w', va='bottom')
  refs = sorted(glob.glob('%s/refs/%s/*.ogg' % (R, c['id'])))[:NR]
  for j in range(NR):
    if j < len(refs): spec(axs[i, 1 + j], refs[j], 'real #%s' % os.path.basename(refs[j])[:-4], secs)
    else: axs[i, 1 + j].axis('off')
plt.tight_layout(); plt.savefig(OUT, dpi=80)
