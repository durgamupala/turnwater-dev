"""The voice programs sometimes babble or breathe on after a short line. trim.py (same python as voices.py) takes the doubtful lines that voices.py wrote to
   /tmp/vox/again.json, finds where the line itself ends, cuts there in the quietest spot and saves that as one more take (number + 4), which voices.py then judges like any other."""
import difflib, glob, json, os, re, sys, unicodedata, numpy as np, soundfile as sf, librosa, uroman
from faster_whisper import WhisperModel
import make
RAW = os.environ.get('RAW', '/tmp/vox/raw'); w = WhisperModel(os.environ.get('EAR', 'small'), device='cpu', compute_type='int8', cpu_threads=int(os.environ.get('N', 2))); ur = uroman.Uroman(); W = make.who(); n = 0
rom = lambda s: re.sub('[^a-z]', '', ur.romanize_string(''.join(c for c in unicodedata.normalize('NFKC', s) if not ('\u064b' <= c <= '\u0652'))).lower())
# trim.py LANG...: every line of these languages, for the breathing and mumbling a speech recogniser passes over
L = sys.argv[1:]
for a in [dict(lang=l, who=q, id=k) for l in L for q in W for k in W[q]] if L else json.load(open('/tmp/vox/again.json')):
    want = rom(make.said(a['lang'], W[a['who']][a['id']]))
    for f in sorted(glob.glob(f"{RAW}/{a['lang']}/{a['who']}_{a['id']}_[1-4].wav")):
        out = f[:-5] + str(int(f[-5]) + 4) + '.wav'
        if os.path.exists(out): continue
        x, sr = sf.read(f, dtype='float32'); words = [q for s in w.transcribe(librosa.resample(x, orig_sr=sr, target_sr=16000), language=a['lang'], beam_size=3, condition_on_previous_text=False, word_timestamps=True)[0] for q in s.words]; best = (0, 0)
        for i in range(1, len(words) + 1): best = max(best, (difflib.SequenceMatcher(None, rom(''.join(q.word for q in words[:i])), want, autojunk=False).ratio(), -i))
        if best[0] < .6: continue
        i = -best[1]; end = words[i - 1].end; nxt = words[i].start if i < len(words) else len(x) / sr; h = sr // 100; e = np.sqrt(np.convolve(x ** 2, np.ones(h * 3) / h / 3, 'same'))[::h]
        lo, hi = int((end - .05) * 100), min(len(e), max(int((min(nxt, end + .5) + .05) * 100), int(end * 100) + 8))
        if hi - lo < 3: continue
        # the first quiet moment after the last word, else the quietest one
        z = e[lo:hi]; q = np.nonzero(z < .03 * e.max())[0]; c = (lo + (int(q[0]) + 4 if len(q) else int(z.argmin()))) * h
        if c > len(x) - (.5 if L else .25) * sr: continue
        y = x[:c].copy(); m = min(len(y), int(.05 * sr)); y[-m:] *= np.linspace(1, 0, m); sf.write(out, y, sr); n += 1; print(a['lang'], a['who'], a['id'], round(len(x) / sr, 2), 'to', round(c / sr, 2), round(best[0], 2), flush=True)
print(n, 'cut')
