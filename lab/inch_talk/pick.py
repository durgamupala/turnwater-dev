"""From raw takes to what the game loads: pick.py LANG...   (python of the voice tool; EAR=large-v3-turbo; TAG=x when two run at once; PACK=0 only listens)
   Listens to every take with a speech recogniser, cuts off what was mumbled after the line, measures how near the voice is to its sample, keeps the best and writes
   game/public/inch/talk/<code>.mp3 (all lines one after the other) and <code>.json: line -> {t words, a first byte, n bytes, d seconds, e mouth, 30 a second, 0 to 9}
   /tmp/vox/again<TAG>.json: lines that need another take. A line nobody said well enough goes without a sound: the words are shown for the time they would take."""
import difflib, glob, json, os, re, subprocess, sys, unicodedata, numpy as np, librosa, soundfile as sf, uroman
from chatterbox.models.voice_encoder import VoiceEncoder
from safetensors.torch import load_file
import make
from ear import hear
V = make.V; OUT = make.H + '/../../game/public/inch/talk'; TAG = os.environ.get('TAG', ''); C = f'{V}/heard{TAG}.json'; seen = json.load(open(C)) if os.path.exists(C) else {}
ve = VoiceEncoder(); ve.load_state_dict(load_file(V + '/m/ve.safetensors')); ve.eval(); ur = uroman.Uroman(); refs = {}
emb = lambda x: (lambda e: e / np.linalg.norm(e))(ve.embeds_from_wavs([x], sample_rate=16000).mean(0))
rom = lambda s: re.sub('[^a-z0-9]', '', ur.romanize_string(''.join(c for c in unicodedata.normalize('NFKC', s) if not ('\u064b' <= c <= '\u0652'))).lower())
ratio = lambda a, b: difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
def judge(f, l, k, text):
    key = f'{f}:{os.path.getmtime(f):.0f}:{text}'
    if key in seen: return seen[key]
    r = make.who(k)
    if r not in refs: refs[r] = emb(librosa.load(f'{V}/ref/{r}.wav', sr=16000)[0])
    x, _ = librosa.load(f, sr=16000); b = rom(text); best = dict(ok=0, said='', end=len(x) / 16000)
    for full in (False, True):   # a doubtful line is heard again with the full window
        W = [w for s in hear(x, l, full, word_timestamps=True) for w in s.words]
        for i in range(1, len(W) + 1):
            q = ''.join(w.word for w in W[:i]); near = ratio(rom(q), b)
            if near > best['ok'] + .005: best = dict(ok=near, said=q, end=W[i - 1].end, nxt=W[i].start if i < len(W) else None)
        if best['ok'] >= .86: break
    # where the line ends: the first quiet moment after its last word
    h = 160; e = np.sqrt(np.convolve(x ** 2, np.ones(h * 3) / h / 3, 'same'))[::h]; lo = max(0, int((best['end'] - .05) * 100)); hi = min(len(e), max(lo + 8, int((min(best.get('nxt') or 1e9, best['end'] + .55) + .05) * 100))); z = e[lo:hi]
    q = np.nonzero(z < .035 * e.max())[0] if len(z) else []; cut = (lo + (int(q[0]) + 5 if len(q) else int(z.argmin()) if len(z) else 0)) / 100; y = x[:int(cut * 16000)]
    if len(y) < 1600: y = x; cut = len(x) / 16000
    t, _ = librosa.effects.trim(y, top_db=36); seen[key] = dict(ok=round(best['ok'], 2), said=best['said'].strip(), sim=round(float(emb(y if len(y) > 8000 else x) @ refs[r]), 2), cut=round(cut, 2), pace=round(len(b) / (len(t) / 16000), 1)); json.dump(seen, open(C, 'w'), ensure_ascii=False); return seen[key]
def finish(x, sr=24000):
    _, (a, b) = librosa.effects.trim(x, top_db=38); x = x[max(0, a - 900):b + 1900].copy(); n = 400; x[:n] *= np.linspace(0, 1, n); x[-1800:] *= np.linspace(1, 0, 1800)
    r = np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)); x = np.tanh(x * (.13 / r) / .9) * .9; sf.write(f'{V}/_p{TAG}.wav', np.concatenate([x, np.zeros(1200)]), sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{V}/_p{TAG}.wav', '-ac', '1', '-b:a', '56k', '-write_xing', '0', '-id3v2_version', '0', f'{V}/_p{TAG}.mp3'], check=True)
    S = np.abs(librosa.stft(x, n_fft=1024, hop_length=sr // 30, center=True)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024); v = np.sqrt((S[(fr > 200) & (fr < 3000)] ** 2).sum(0)); v = np.clip((v / np.percentile(v, 95) - .08) / .92, 0, 1) ** .65
    return open(f'{V}/_p{TAG}.mp3', 'rb').read(), round(len(x) / sr, 2), ''.join(str(int(round(min(1, q) * 9))) for q in v)
def ten(x, sr=24000):
    """one to ten said in one go, cut at the nine longest pauses"""
    h = sr // 100; e = np.sqrt(np.convolve(x ** 2, np.ones(h * 2) / h / 2, 'same'))[::h]; q = e < .06 * np.percentile(e, 98); runs, i = [], 0
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]: j += 1
            if i > 0 and j < len(q): runs.append((j - i, (i + j) // 2))
            i = j
        else: i += 1
    c = sorted(m for _, m in sorted(runs, reverse=True)[:9])
    if len(c) < 9 or min(np.diff([0] + c + [len(e)])) < 14: return None
    return [x[a * h:b * h] for a, b in zip([0] + c, c + [len(e)])]
if __name__ == '__main__':
    again = []; os.makedirs(OUT, exist_ok=True)
    for l in sys.argv[1:]:
        T, cand, poor, out, blob = make.rd(l), {}, [], {}, b''
        for k, s in T.items():
            fs = sorted(glob.glob(f'{V}/raw/{l}/{k}_[0-9].wav')); cand[k] = [(judge(f, l, k, make.said(s)), f) for f in fs]
        mid = np.median([j['pace'] for c in cand.values() for j, _ in c] or [1])
        for k, s in T.items():
            out[k] = dict(t=s, d=round(.5 + len(rom(s)) / mid, 2))
            if not cand[k]: poor.append(f'{k} none'); continue
            odd = lambda j: j['pace'] < mid * .5 or j['pace'] > mid * 2; score = lambda j: 2 * j['ok'] + j['sim'] - (.6 if odd(j) else 0); j, f = max(cand[k], key=lambda q: score(q[0])); sh = make.short(s); bad = j['ok'] < (.6 if sh else .8) or j['sim'] < (.55 if sh else .62) or odd(j)
            if bad: again.append([l, k]); poor.append(f"{k} ok {j['ok']} voice {j['sim']} pace {j['pace']}/{mid:.0f} [{s}] heard [{j['said']}]")
            if j['ok'] < .45: continue
            x, _ = librosa.load(f, sr=24000); x = x[:int(j['cut'] * 24000)]
            if k == 'S3.adam.10':
                p = ten(x)
                if p is None: poor.append('counting does not fall into ten'); again.append([l, k])
                else:
                    for i, y in enumerate(p): b, d, e = finish(y); out[f'S3.adam.{11 + i}'] = dict(t=re.split('[,，、،]', s)[i].strip(' .。।'), a=len(blob), n=len(b), d=d, e=e); blob += b
            b, d, e = finish(x); out[k].update(a=len(blob), n=len(b), d=d, e=e); blob += b
        if os.environ.get('PACK') != '0': open(f'{OUT}/{l}.mp3', 'wb').write(blob); json.dump(out, open(f'{OUT}/{l}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{l}: {sum("a" in v for v in out.values())} with sound, {len(poor)} doubtful, {len(blob) // 1000} KB, {sum(v["d"] for v in out.values()):.0f} s'); print('\n'.join('   ' + p for p in poor), flush=True)
    json.dump(again, open(f'{V}/again{TAG}.json', 'w'), ensure_ascii=False)
