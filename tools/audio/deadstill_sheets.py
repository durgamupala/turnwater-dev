#!/usr/bin/env python3
"""Spectrogram sheets for Deadstill renders: /tmp/sndqa/venv/bin/python3 tools/audio/deadstill_sheets.py DIR NAME [NAME...]
For each NAME: DIR/NAME_sheet.png (the 60 s battle) and DIR/NAME_cues_sheet.png (every cue alone): full-band spectrogram,
the same through the phone-speaker model of gate_deadstill.py, and momentary loudness (400 ms) full vs phone with the calls marked."""
import json, os, sys
import numpy as np, soundfile as sf, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gate_deadstill as G


def curve(x, sr):
    w, h = int(0.4 * sr), int(0.05 * sr); return np.arange(0, len(x) - w, h) / sr + 0.2, np.array([G.kloud(x[i:i + w], sr) if np.max(np.abs(x[i:i + w])) > 1e-6 else -70 for i in range(0, len(x) - w, h)])


def sheet(wav, marks, title, out):
    x, sr = sf.read(wav, always_2d=True); p = G.phone(x, sr); fig, ax = plt.subplots(3, 1, figsize=(18, 10), sharex=True, gridspec_kw={'height_ratios': [2, 2, 1.4]})
    for a, y, name in ((ax[0], x, 'full band'), (ax[1], p, 'phone speaker model (HP 350 Hz 24 dB/oct, LP 9 kHz, +6 dB at 2-4 kHz)')):
        f, t, S = signal.spectrogram(y.mean(1), sr, nperseg=2048, noverlap=1536); a.pcolormesh(t, f, 10 * np.log10(S + 1e-12), shading='auto', vmin=-120, vmax=-30, cmap='magma'); a.set_yscale('symlog', linthresh=200); a.set_ylim(20, 16000); a.set_ylabel('Hz'); a.set_title(f'{title}: {name}', loc='left')
        a.axhspan(300, 6000, color='cyan', alpha=0.04)
    t, lf = curve(x, sr); _, lp = curve(p, sr); ax[2].plot(t, lf, lw=0.9, label='full band'); ax[2].plot(t, lp, lw=0.9, label='phone'); ax[2].set_ylim(-45, 0); ax[2].set_ylabel('LUFS (M)'); ax[2].grid(alpha=0.3); ax[2].legend(loc='lower right')
    for tm, lab in marks: ax[2].axvline(tm, color='k', alpha=0.15, lw=0.6); ax[2].text(tm, -2, lab, rotation=90, fontsize=6, va='top')
    ax[2].set_xlabel('s'); fig.tight_layout(); fig.savefig(out, dpi=80); plt.close(fig)


d = sys.argv[1]
for n in sys.argv[2:]:
    J = json.load(open(os.path.join(d, n + '_cues.json')))
    sheet(os.path.join(d, n + '.wav'), [(e['t'], e['f'] + '(' + ','.join(str(v) for v in e['a']) + ')') for e in J['battle'] if not (e['f'] == 'blast' and e['a'][0] < 1 and e['a'][1] > 200)], f'{n}: 60 s battle', os.path.join(d, n + '_sheet.png'))
    sheet(os.path.join(d, n + '_cues.wav'), [(q['t'], q['name']) for q in J['cues']], f'{n}: cues alone', os.path.join(d, n + '_cues_sheet.png')); print('sheets', n)
