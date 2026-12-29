"""real people the ear has never heard: 40 short pieces a language of the FLEURS test part, each hidden among all sayings and the 39 others. Is it the one picked?"""
import json, random, subprocess, os, sys, numpy as np, soundfile as sf; from prep import FL; from sounds import LANGS
subprocess.run([sys.executable, 'cut.py', sys.argv[1], 'test', '0.35'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); random.seed(4); J = []; os.makedirs('test/real', exist_ok=True)
for l in LANGS:
    mm = np.memmap(f'/home/user/data/{l}_test.u8', np.uint8, 'r').reshape(-1, 80); idx = {e[0]: e for e in json.load(open(f'/home/user/data/{l}_test.json'))}; starts = np.array(sorted(idx))
    # the pieces point into the pictures; the sound itself is found again by its sentence
    from sounds import sound; rows = {}
    for r in open(f'/home/user/data/{FL[l]}/test.tsv', encoding='utf8').read().split('\n'):
        r = r.split('\t')
        if len(r) > 5: rows.setdefault((sound(r[2], l), int(r[5]) // 160), r[1])
    P = [p for p in json.load(open(f'/home/user/data/{l}_test_cut.json')) if 2 <= len(p[2].split()) <= 4 and 6 <= len(p[2]) <= 26]; random.shuffle(P); seen = set(); n = 0
    for a, m, t in P:
        s = int(starts[np.searchsorted(starts, a, 'right') - 1]); f = rows.get((idx[s][2], idx[s][1]))
        if not f or t in seen: continue
        x, _ = sf.read(f'/home/user/data/{FL[l]}/wav/test/{f}', dtype='float32'); x = x[(a - s) * 160:(a - s + m) * 160]; q = 'real/' + f'{l}_{n}.f32'; x.astype('<f4').tofile('test/' + q); seen.add(t); J.append(['../' + q, l, 'real', f'#{n}', t]); n += 1
        if n == 40: break
json.dump(J, open('test/real.json', 'w'), ensure_ascii=False); print(len(J))
