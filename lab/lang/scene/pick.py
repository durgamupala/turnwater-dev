"""Best take of each line, cut after the last word, one scene as one sound file: pick.py LANG OUT.mp3 (cb python, EAR=recogniser)"""
import difflib, glob, os, re, subprocess, sys, unicodedata, numpy as np, soundfile as sf, librosa, uroman
from faster_whisper import WhisperModel
from make_scene import S, WHO, ID
l, OUT = sys.argv[1:3]; w = WhisperModel(os.environ['EAR'], device='cpu', compute_type='int8', cpu_threads=4); ur = uroman.Uroman()
rom = lambda s: re.sub('[^a-z]', '', ur.romanize_string(''.join(c for c in unicodedata.normalize('NFKC', s) if not ('\u064b' <= c <= '\u0652'))).lower())
sm = lambda a, b: difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(); parts = []
for who, k, text in zip(WHO, ID, S[l]):
    T = []
    for f in sorted(glob.glob(f'/tmp/vox/raw2/{l}/{who}_{k}_[0-9].wav')):
        x, sr = sf.read(f, dtype='float32'); W = [q for s in w.transcribe(librosa.resample(x, orig_sr=sr, target_sr=16000), language=l, beam_size=3, condition_on_previous_text=False, word_timestamps=True)[0] for q in s.words]
        if not W: continue
        b = max(range(1, len(W) + 1), key=lambda i: (sm(rom(''.join(q.word for q in W[:i])), rom(text)), -i)); ok = sm(rom(''.join(q.word for q in W[:b])), rom(text)); end = int((W[b - 1].end + (.35 if b == len(W) else min(.3, max(.04, W[b].start - W[b - 1].end)))) * sr)
        y, _ = librosa.effects.trim(x[:end], top_db=36); T.append((ok, len(W) - b == 0, f[-5], ''.join(q.word for q in W[:b]), y, sr))
    T.sort(key=lambda t: (round(t[0], 2), t[1]), reverse=True); ok, _, n, said, y, sr = T[0]; print(l, who, k, 'take', n, round(ok, 2), f'{len(y) / sr:.1f}s', '|', text, '|', said, flush=True)
    y = y * (.13 / np.sqrt(np.mean(y[np.abs(y) > .02 * np.abs(y).max()] ** 2))); y = np.tanh(y / .9) * .9; m = int(.03 * sr); y[-m:] *= np.linspace(1, 0, m); parts += [y, np.zeros(int(sr * (1.1 if k in ('door', 'bread') and who != 'hero' or k == 'door' else .4)), np.float32)]
sf.write('/tmp/vox/_s.wav', np.concatenate(parts), sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '/tmp/vox/_s.wav', '-b:a', '96k', OUT], check=True)
