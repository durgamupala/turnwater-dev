"""jobs.py KIND OUT LANG...   KIND: later (scenes after S7), again (what pick_later.py doubted), main (Nora's days and what was unclear in S1 to S7)"""
import sys, os, json; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import later, make
kind, out, *L = sys.argv[1:]; J = []; V = '/tmp/vox'
SAID = V + '/said.json'; said = json.load(open(SAID)) if os.path.exists(SAID) else {}
OLD = {'S16.adam.1', 'S15.x_general.2'} if not said else set()
def add(l, k, who, text, n, folder):
    f = f'{V}/ref/{who}.wav'; o = f'{V}/raw/{folder}/{k}_{n}.wav'
    if os.path.exists(o) and (said.get(o, text) != text or k in OLD): os.remove(o)
    said[o] = text
    if os.path.exists(f) and not os.path.exists(o):
        os.makedirs(os.path.dirname(o), exist_ok=True); ex, cfg = make.STYLE.get(who, (.5, .4)); J.append(dict(lang=l, ref=f, text=make.said(text), out=o, seed=n * 11 + len(k), ex=ex, cfg=cfg, temp=.7 if n < 3 else .6, mode='spk'))
NORA = ['S2.maia.1', 'S5.maia.1', 'R.nora.1', 'R.nora.2', *(f'R.nora.{i}' for i in (3, 13, 4, 14, 5, 15, 6, 16, 7, 8))]
for l in L:
    if kind == 'main':
        T = make.rd(l)
        for k in NORA:
            for n in (5, 6, 7): add(l, k, make.who(k), T[k], n, l)
    elif kind == 'later':
        for k, v in later.ALL.items():
            if v.get(l) and k not in ('S25.you.2', 'S23.maia.4'):
                for n in (1, 2): add(l, k, later.ref(v['who']), v[l], n, 'later_' + l)
    else:
        f = f'{V}/again_later_{l}.json'
        for _, k in json.load(open(f)) if os.path.exists(f) else []:
            v = later.ALL[k]; have = [n for n in range(1, 9) if os.path.exists(f'{V}/raw/later_{l}/{k}_{n}.wav')]
            for n in [n for n in range(1, 9) if n not in have][:3] if len(have) < 6 else []: add(l, k, later.ref(v['who']), v[l], n, 'later_' + l)
json.dump(said, open(SAID, 'w'), ensure_ascii=False); json.dump(J, open(out, 'w'), ensure_ascii=False); print(kind, L, len(J), 'jobs')
