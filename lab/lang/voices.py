"""From raw takes to what the game loads: voices.py LANG...   (in the voice tool's own python; RAW=/tmp/vox/raw)
   Listens to every take of every line (/tmp/vox/raw/<lang>/<who>_<line>_<take>.wav) with a speech recogniser and measures how near the voice is to the
   approved one, keeps the best, trims and levels it, and works out how far the mouth is open. Writes mouths/<lang>.json, game/public/lang/voice_<lang>.json
   (English: game/public/audio/voice/*.mp3, and for the people the length and the mouth in game/src/foot/*lines.ts) and /tmp/vox/again.json: lines that need another take.
   A line nobody could say well enough is left out: then the game keeps the English voice and shows the words."""
import base64, difflib, glob, io, json, os, re, subprocess, sys, unicodedata, numpy as np, librosa, soundfile as sf, uroman
from chatterbox.models.voice_encoder import VoiceEncoder
from safetensors.torch import load_file
import make
from ear import hear
H = os.path.dirname(os.path.abspath(__file__)); G = os.path.join(H, '../../game'); V = '/tmp/vox'; RAW = os.environ.get('RAW', V + '/raw')
ve = VoiceEncoder(); ve.load_state_dict(load_file(V + '/m/ve.safetensors')); ve.eval(); ur = uroman.Uroman()
emb = lambda x: (lambda e: e / np.linalg.norm(e))(ve.embeds_from_wavs([x], sample_rate=16000).mean(0)); refs = {}
rom = lambda s: re.sub('[^a-z]', '', ur.romanize_string(''.join(c for c in unicodedata.normalize('NFKC', s) if not ('\u064b' <= c <= '\u0652'))).lower())
TAG = os.environ.get('TAG', '')  # two languages at once: give each run its own TAG
C = f'{V}/judged{TAG}.json'; seen = json.load(open(C)) if os.path.exists(C) else {}
def judge(f, l, text, who):
    k = f'{f}:{os.path.getmtime(f):.0f}'
    if k not in seen:
        r = make.REF[who]
        if r not in refs: refs[r] = emb(librosa.load(f'{V}/ref/{r}.wav', sr=16000)[0])
        x, _ = librosa.load(f, sr=16000); b = rom(text); ok, said = 0, ''
        for full in (False, True):  # a doubtful line is heard again with the full window
            q = ' '.join(s.text for s in hear(x, l, full)); near = difflib.SequenceMatcher(None, rom(q), b, autojunk=False).ratio()
            if near >= ok: ok, said = near, q
            if ok >= .88: break
        y, _ = librosa.effects.trim(x, top_db=36)
        # letters a second: far too few means it said something of its own after the line
        seen[k] = dict(ok=round(ok, 2), sim=round(float(emb(x) @ refs[r]), 2), said=said.strip(), pace=round(len(b) / (len(y) / 16000), 1)); json.dump(seen, open(C, 'w'), ensure_ascii=False)
    return seen[k]
def finish(f):
    x, sr = librosa.load(f, sr=24000); _, (a, b) = librosa.effects.trim(x, top_db=36); x = x[max(0, a - 1400):b + 2400].copy(); n = 480; x[:n] *= np.linspace(0, 1, n); x[-2400:] *= np.linspace(1, 0, 2400)
    r = np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)); x = np.tanh(x * (.13 / r) / .9) * .9; sf.write(f'{V}/_v{TAG}.wav', x, sr); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{V}/_v{TAG}.wav', '-ac', '1', '-b:a', '48k', f'{V}/_v{TAG}.mp3'], check=True)
    # the mouth, as in lab/footwalk/bram_voice.py: loudness of the voiced part (200 to 3000 Hz)
    S = np.abs(librosa.stft(x, n_fft=1024, hop_length=sr // 30, center=True)); fr = librosa.fft_frequencies(sr=sr, n_fft=1024); v = np.sqrt((S[(fr > 200) & (fr < 3000)] ** 2).sum(0)); h = np.sqrt((S[fr > 4000] ** 2).sum(0)); v = v / np.percentile(v, 95); v = np.clip((v - .08) / .92, 0, 1) ** .65 * np.clip(1.3 - h / (np.percentile(h, 97) + 1e-6) * .7 * (h > v * S.max() * 0), .35, 1)
    return open(f'{V}/_v{TAG}.mp3', 'rb').read(), round(len(x) / sr, 2), ''.join(str(int(round(min(1, q) * 9))) for q in v)
again = []; W = make.who()
for l in sys.argv[1:]:
    mouths, files, poor, none = {}, {}, [], 0
    cand = {}
    for who in W:
        for k, s in W[who].items():
            text = make.said(l, s); T = [(judge(f, l, text, who), f) for f in sorted(glob.glob(f'{RAW}/{l}/{who}_{k}_[0-9].wav'))]
            if not T: none += l != 'en' or who == 'teller'; continue  # the people's English lines are there already; only new ones come here
            cand[who, k] = (text, T)
    mids = {q: float(np.median(p)) for q in (0, 1) if (p := [j['pace'] for (h, _), (_, T) in cand.items() for j, _ in T if (h == 'teller') == q])}  # the teller takes his time
    for (who, k), (text, T) in cand.items():
        mid = mids[who == 'teller']; odd = lambda j: j['pace'] < mid * .55 or j['pace'] > mid * 2; score = lambda j: j['ok'] * 2 + j['sim'] - (.6 if odd(j) else 0); j, f = max(T, key=lambda q: score(q[0]) + .12 * (q[1][-5] > '4')); short = len(rom(text)) < 14  # a cut take (trim.py) wins when it is as good
        if j['ok'] < (.62 if short else .8) or j['sim'] < .62 or odd(j): again.append(dict(lang=l, who=who, id=k, take=len(T) + 1)); poor.append(f"{who}_{k} {j['ok']} {j['sim']} {j['pace']}/{mid:.0f} [{text}] heard [{j['said']}]")
        if j['ok'] < .5 or score(j) < 1.3: continue
        b, d, env = finish(f)
        if l == 'en':
            open(f'{G}/public/audio/voice/{who}_{k}.mp3', 'wb').write(b)
            if who != 'teller':  # the length and the mouth stand in the code
                p = f'{G}/src/foot/{who}lines.ts'; c = open(p).read(); c, n = re.subn(rf"(\n  {k}: {{ say: .*?, d: )[\d.]+(, env: ')\d*'", lambda m: f"{m[1]}{d}{m[2]}{env}'", c); assert n == 1, (who, k, n); open(p, 'w').write(c)
            continue
        files[f'{who}_{k}'] = base64.b64encode(b).decode(); mouths.setdefault(who, {})[k] = dict(d=d, env=env, rom=rom(text)) if who != 'teller' else dict(d=d, env='')
    if l != 'en': os.makedirs(H + '/mouths', exist_ok=True); json.dump(mouths, open(f'{H}/mouths/{l}.json', 'w'), indent=0); json.dump(files, open(f'{G}/public/lang/voice_{l}.json', 'w'), separators=(',', ':'))
    print(f'{l}: {len(cand)} spoken, {none} still to record, {len(poor)} doubtful, {sum(map(len, files.values())) // 1000} KB'); print('\n'.join('   ' + p for p in poor), flush=True)
json.dump(again, open(f'{V}/again{TAG}.json', 'w'))
