import json, sys, numpy as np, sounds, sounds_old as O; from prep import FL
D = '/home/user/data/'
if sys.argv[1] == 'need':
    W = {l: set() for l in ('en', 'fr', 'pt')}
    for l in W:
        for s in ('train', 'dev', 'test'):
            for r in open(f'{D}{FL[l]}/{s}.tsv', encoding='utf8'): r = r.split('\t'); W[l].update(sounds.words(r[2], l)) if len(r) > 5 else 0
        for r in open(f'say/{l}.txt', encoding='utf8'): W[l].update(sounds.words(r.split(': ', 1)[1].replace('|', ' '), l))
    for l in W: print('\n'.join(f'{l} {w}' for w in sorted(W[l])))
else:
    for l in ('en', 'fr', 'pt'):
        for s in ('train', 'dev', 'test'):
            raw = {}
            for r in open(f'{D}{FL[l]}/{s}.tsv', encoding='utf8'):
                r = r.split('\t')
                if len(r) > 5: raw[O.sound(r[2], l)] = r[2]
            idx = json.load(open(f'{D}{l}_{s}.json')); st = np.array([e[0] for e in idx]); new = [[a, n, sounds.sound(raw[t], l)] for a, n, t in idx]; cut = f'{D}{l}_{s}_cut.json'; bad = 0
            try: P = json.load(open(cut))
            except FileNotFoundError: P = None
            json.dump(new, open(f'{D}n{l}_{s}.json', 'w'))
            if P:
                o = []
                for a, n, t in P:
                    e = idx[int(np.searchsorted(st, a, 'right')) - 1]; W = [(x, O.sound(x, l), sounds.sound(x, l)) for x in sounds.words(raw[e[2]], l)]; W = [w for w in W if w[1]]; k = t.split(' '); ow = [w[1] for w in W]
                    at = [i for i in range(len(ow) - len(k) + 1) if ow[i:i + len(k)] == k]
                    if at: o.append([a, n, sounds.tidy(' '.join(w[2] for w in W[at[0]:at[0] + len(k)]))])
                    else: bad += 1
                json.dump(o, open(f'{D}n{l}_{s}_cut.json', 'w')); print(l, s, len(o), 'pieces, lost', bad, o[5], P[5])
            print(l, s, new[3])
