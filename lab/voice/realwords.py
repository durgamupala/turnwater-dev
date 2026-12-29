"""real people saying one of the game's own single words (test part of Multilingual Spoken Words, never taught): test/rw.json for try.mjs / game.mjs"""
import glob, pickle, io, json, os, numpy as np, soundfile as sf; J = []; os.makedirs('test/rw', exist_ok=True)
for l in ('en', 'fr', 'es', 'pt', 'ar'):
    A = {}; n = 0
    for r in open(f'say/{l}.txt', encoding='utf8'):
        a, p = r.rstrip('\n').split(': ', 1)
        for x in p.split(' | '): A.setdefault(x.lower(), a)
    for f in sorted(glob.glob(f'/home/user/more/w/{l}_test_*.pkl')):
        for w, _, b in pickle.load(open(f, 'rb')):
            if w not in A: continue
            x, r = sf.read(io.BytesIO(b), dtype='float32'); x = np.interp(np.arange(0, len(x), r / 16000), np.arange(len(x)), x) if r != 16000 else x
            z = np.random.default_rng(n); x = np.concatenate([z.normal(0, 3e-4, 4800), x, z.normal(0, 3e-4, 6400)]).astype('<f4'); q = f'rw/{l}_{n}.f32'; x.tofile('test/' + q); J.append(['../' + q, l, 'known', A[w], w]); n += 1
    print(l, n, len({j[4] for j in J if j[1] == l}))
json.dump(J, open('test/rw.json', 'w'), ensure_ascii=False)
