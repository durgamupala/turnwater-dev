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
def numbers(l):
    """the ear writes 41 where forty-one was said: back into the words of the language, taken from the lines themselves"""
    T, cm = make.rd(l), '[,，、،] ?'; one = lambda s: re.split('[.。।]', s)[0]; N = {i + 1: w.strip(' .。।') for i, w in enumerate(re.split(cm, T['S3.adam.10']))}
    a = one(T['S3.adam.1']); N[19] = a[:-1] if l == 'zh' else a.rsplit(' ', 1)[0]; N[41] = one(T['S3.adam.5']); N[31], N[32] = re.split(cm, one(T['S4.adam.2'])); return N
nums = {}
def words(q, l):
    if l not in nums: nums[l] = numbers(l)
    # 12345678910 written in one go is the counting
    q = unicodedata.normalize('NFKC', q); q = ''.join(str(unicodedata.digit(c)) if c.isdigit() else c for c in q); q = re.sub(r'1[ ,.-]*2[ ,.-]*3[ ,.-]*4[ ,.-]*5[ ,.-]*6[ ,.-]*7[ ,.-]*8[ ,.-]*9[ ,.-]*10', ' '.join(nums[l][i] for i in range(1, 11)), q); return re.sub(r'\d+', lambda m: ' ' + nums[l].get(int(m[0]), m[0]) + ' ', q)
def judge(f, l, k, text):
    j = judge_(f, l, k, text)
    if l in make.MAYA:   # Maya stops by itself where the line ends, and the ear's clock is often wrong in these languages: nothing is cut off unless far too much is there
        x, _ = librosa.load(f, sr=16000); t, _ = librosa.effects.trim(x, top_db=36); p = len(rom(text)) / (len(t) / 16000)
        if p > 6 or j['pace'] < p * 1.12: j = {**j, 'beg': 0., 'cut': round(len(x) / 16000, 2), 'pace': round(p, 1)}
    return j
def judge_(f, l, k, text):
    key = f'{f}:{os.path.getmtime(f):.0f}:{text}'
    if key in seen: return seen[key]
    r = make.who(k)
    if r not in refs: refs[r] = emb(librosa.load(f'{V}/ref/{r}.wav', sr=16000)[0])
    x, _ = librosa.load(f, sr=16000); b = rom(text); best = dict(ok=0, said='', end=len(x) / 16000, a=0)
    for full in (False, True):   # a doubtful line is heard again with the full window
        W = [w for s in hear(x, l, full, word_timestamps=True) for w in s.words]; R = [rom(words(w.word, l)) for w in W]
        for a in range(min(9, len(W))):   # it also mumbles before the line now and then
            for i in range(a + 1, len(W) + 1):
                q = ''.join(w.word for w in W[a:i]); near = ratio(''.join(R[a:i]), b) - (.04 if a else 0)
                if near > best['ok'] + .005: best = dict(ok=near, said=q, end=W[i - 1].end, nxt=W[i].start if i < len(W) else None, a=W[a].start if a else 0, z=W[a - 1].end if a else 0)
        if best['ok'] >= (.86 if l in ('en', 'es', 'fr', 'pt', 'zh', 'ar') else .5): break
    # where the line ends: the first quiet moment after its last word
    h = 160; e = np.sqrt(np.convolve(x ** 2, np.ones(h * 3) / h / 3, 'same'))[::h]; lo = max(0, int((best['end'] - .05) * 100)); hi = min(len(e), max(lo + 8, int((min(best.get('nxt') or 1e9, best['end'] + .55) + .05) * 100))); z = e[lo:hi]
    q = np.nonzero(z < .035 * e.max())[0] if len(z) else []; cut = (lo + (int(q[0]) + 5 if len(q) else int(z.argmin()) if len(z) else 0)) / 100; beg = 0.
    if best.get('a'): p0, p1 = max(0, int((min(best['z'], best['a']) - .12) * 100)), int((best['a'] + .08) * 100); beg = (p0 + int(e[p0:max(p1, p0 + 1)].argmin())) / 100
    y = x[int(beg * 16000):int(cut * 16000)]
    if len(y) < 1600: y = x; beg, cut = 0., len(x) / 16000
    t, _ = librosa.effects.trim(y, top_db=36); seen[key] = dict(ok=round(best['ok'], 2), said=best['said'].strip(), sim=round(float(emb(y if len(y) > 8000 else x) @ refs[r]), 2), beg=round(beg, 2), cut=round(cut, 2), pace=round(len(b) / (len(t) / 16000), 1)); json.dump(seen, open(C, 'w'), ensure_ascii=False); return seen[key]
def radio(x, sr):
    """as an old set on a kitchen shelf gives it back: no depth, no height, a little rough, now and then a bit weaker"""
    F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / sr); F *= 1 / (1 + (330 / np.maximum(q, 1)) ** 6) / (1 + (q / 3300) ** 8) * (1 + .7 * np.exp(-((q - 1700) / 600) ** 2)); y = np.fft.irfft(F, len(x)); y = np.tanh(y / np.abs(y).max() * 1.8)
    F = np.fft.rfft(y); y = np.fft.irfft(F / (1 + (q / 3600) ** 10), len(x)); t = np.arange(len(x)) / sr; return y * (1 - .16 * np.sin(2 * np.pi * .7 * t) ** 2 - .08 * np.sin(2 * np.pi * 3.1 * t + 1) ** 2) * np.abs(x).max()
def finish(x, sr=24000, slow=1, on_radio=False):
    if slow < .985:   # said in a rush: slower, the voice stays as high as it was
        sf.write(f'{V}/_s{TAG}.wav', x, sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{V}/_s{TAG}.wav', '-af', f'atempo={slow:.3f}', f'{V}/_t{TAG}.wav'], check=True); x = sf.read(f'{V}/_t{TAG}.wav')[0]
    _, (a, b) = librosa.effects.trim(x, top_db=38); x = x[max(0, a - 900):b + 1900].copy(); n = 400; x[:n] *= np.linspace(0, 1, n); x[-1800:] *= np.linspace(1, 0, 1800)
    if on_radio: x = radio(x, sr)
    # a dull take is made as clear as a real voice close by: from 1.2 kHz up, at most 7 dB, for the small speaker of a phone
    F = np.fft.rfft(x); q = np.fft.rfftfreq(len(x), 1 / sr); P2 = np.abs(F) ** 2; low = 10 * np.log10(P2[(q > 1000) & (q < 4000)].sum() / P2[(q > 80) & (q < 1000)].sum()); g = np.clip(-10 - low, 0, 7); x = np.fft.irfft(F * 10 ** (g / 20 / (1 + (1200 / np.maximum(q, 1)) ** 3)), len(x))
    r = np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)); x = np.tanh(x * (.13 / r) / .9) * .9; sf.write(f'{V}/_p{TAG}.wav', np.concatenate([x, np.zeros(1200)]), sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{V}/_p{TAG}.wav', '-ac', '1', '-b:a', '56k', '-write_xing', '0', '-id3v2_version', '0', f'{V}/_p{TAG}.mp3'], check=True)
    S = np.abs(librosa.stft(x, n_fft=1024, hop_length=sr // 30, center=True)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024); v = np.sqrt((S[(fr > 200) & (fr < 3000)] ** 2).sum(0)); v = np.clip((v / np.percentile(v, 95) - .08) / .92, 0, 1) ** .65
    return open(f'{V}/_p{TAG}.mp3', 'rb').read(), round(len(x) / sr, 2), ''.join(str(int(round(min(1, q) * 9))) for q in v)
def ten(x, sr=24000):
    """one to ten said in one go, cut at nine quiet places. They count in a steady beat, so of all quiet places those are taken that lie evenly: the best way over all nine together"""
    h = sr // 100; e = np.sqrt(np.convolve(x ** 2, np.ones(h * 5) / h / 5, 'same'))[::h]; e = np.minimum(e / np.percentile(e, 95), 1); on = np.nonzero(e > .12)[0]; a, b = max(0, on[0] - 3), min(len(e), on[-1] + 6); q = e[a:b]; n = len(q); mean = n / 10
    if mean < 20: return None
    far = lambda d: ((d - mean) / mean) ** 2 * .5; best = np.full((10, n), 1e9); back = np.zeros((10, n), int); best[0, 0] = 0
    for k in range(1, 10):
        for t in range(int(k * mean * .5), n - 8):
            c = np.arange(max(0, int(t - 2 * mean)), max(0, int(t - .45 * mean)))
            if len(c): v = best[k - 1, c] + far(t - c); m = int(v.argmin()); best[k, t] = v[m] + q[t] * 1.5; back[k, t] = c[m]
    end = best[9] + far(n - np.arange(n)); t = int(end.argmin()); cost = end[t]; c = []
    for k in range(9, 0, -1): c.append(t); t = back[k, t]
    c = c[::-1]
    return [x[(a + u) * h:(a + v) * h] for u, v in zip([0] + c, c + [n])] if cost < 3 else None
if __name__ == '__main__':
    again = []; os.makedirs(OUT, exist_ok=True)
    for l in sys.argv[1:]:
        T, cand, poor, out, blob = make.rd(l), {}, [], {}, b''
        for k, s in T.items():
            fs = sorted(glob.glob(f'{V}/raw/{l}/{k}_[0-9].wav')); cand[k] = [(judge(f, l, k, make.said(s)), f) for f in fs]
        mid = np.median([j['pace'] for c in cand.values() for j, _ in c] or [1])
        for k, s in T.items():
            out[k] = dict(t=s, d=round(.5 + len(rom(s)) / mid, 2))
            if not cand[k]: poor.append(f'{k} none'); again.append([l, k]); continue
            odd = lambda j: (j['pace'] < mid * .5 and (j['ok'] < .95 or j['pace'] < mid * .3)) or j['pace'] > mid * 2; falls = lambda j, f: k != 'S3.adam.10' or ten(librosa.load(f, sr=24000)[0][int(j['beg'] * 24000):int(j['cut'] * 24000)]) is not None; score = lambda j: 2 * j['ok'] + j['sim'] - (.6 if odd(j) else 0); j, f = max(cand[k], key=lambda q: score(q[0]) + falls(*q)); sh = make.short(s); bad = j['ok'] < (.72 if sh else .8) - (.1 if l in make.MAYA[1:] else 0) or j['sim'] < (.55 if sh else .62) or odd(j)
            if bad: again.append([l, k]); poor.append(f"{k} ok {j['ok']} voice {j['sim']} pace {j['pace']}/{mid:.0f} [{s}] heard [{j['said']}]")
            if j['ok'] < .45: continue
            x, _ = librosa.load(f, sr=24000); x = x[int(j['beg'] * 24000):int(j['cut'] * 24000)]
            if k == 'S3.adam.10':
                p = ten(x)
                if p is None: poor.append('counting does not fall into ten'); again.append([l, k])
                else:
                    for i, y in enumerate(p): b, d, e = finish(y); out[f'S3.adam.{11 + i}'] = dict(t=(lambda w: w[:1].upper() + w[1:] + s[-1])(re.split('[,，、،]', s)[i].strip(' .。।')), a=len(blob), n=len(b), d=d, e=e); blob += b
            b, d, e = finish(x, slow=float(np.clip(1.2 * mid / j['pace'], .84, 1)), on_radio=k[0] == 'R'); out[k].update(a=len(blob), n=len(b), d=d, e=e); blob += b
        if os.environ.get('PACK') != '0': open(f'{OUT}/{l}.mp3', 'wb').write(blob); json.dump(out, open(f'{OUT}/{l}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{l}: {sum("a" in v for v in out.values())} with sound, {len(poor)} doubtful, {len(blob) // 1000} KB, {sum(v["d"] for v in out.values()):.0f} s'); print('\n'.join('   ' + p for p in poor), flush=True)
    json.dump(again, open(f'{V}/again{TAG}.json', 'w'), ensure_ascii=False)
