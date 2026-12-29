"""real people saying single words (MLCommons Multilingual Spoken Words, CC BY 4.0): all words of the game, many people each, and a few of every other word. Read straight from the stream, only what is kept is written."""
import sys, json, tarfile, urllib.request, zlib, pickle, re, os, time
from multiprocessing import Pool
U = 'https://huggingface.co/datasets/MLCommons/ml_spoken_words/resolve/main/'; OUT = '/home/user/more/w/'; L = {'en': 'en', 'fr': 'fr', 'es': 'es', 'pt': 'pt', 'ar': 'ar', 'ta': 'ta', 'zh-CN': 'zh'}
REST = {'en': (3, 2), 'fr': (2, 3), 'es': (2, 2), 'pt': (1, 5), 'ar': (1, 20), 'ta': (1, 99), 'zh-CN': (1, 40)}     # one in A other words, B people each
def games(l):
    P = [p.strip().lower() for r in open(f'/home/user/ear/say/{L[l]}.txt', encoding='utf8') for p in r.split(': ', 1)[1].split('|')]
    return set(w for p in P for w in re.findall(r"[^\s?!,.¿¡]+", p)), set(p for p in P if ' ' not in p)
def one(a):
    l, s, path = a; toks, single = games(l); cap = {}; o = []; n = 0; A, B = REST[l]
    for k in range(4):
        try:
            cap, o, n = {}, [], 0
            with urllib.request.urlopen(U + path, timeout=60) as f, tarfile.open(fileobj=f, mode='r|gz', bufsize=1 << 20) as t:
                for m in t:
                    if not m.isfile(): continue
                    n += 1; w = os.path.basename(m.name).split('_common_voice')[0]; c = cap.get(w, 0)
                    if s == 'test': top = 8 if w in single else 0
                    else: top = 90 if w in single else 40 if w in toks else B if zlib.crc32(w.encode()) % A == 0 else 0
                    if c >= top or (top > 20 and n % 3 and c > 20): continue
                    cap[w] = c + 1; o.append((w, m.name, t.extractfile(m).read()))
            break
        except Exception as e: print('again', path, e, flush=True); time.sleep(5 * k + 3)
    pickle.dump(o, open(f'{OUT}{L[l]}_{s}_{os.path.basename(path).split(".")[0]}.pkl', 'wb')); return l, s, n, len(o)
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); J = []
    for l in sys.argv[1].split(','):
        for x in json.load(open(f'/home/user/more/o_{l}.json')):
            for s in ('train', 'test'):
                if x['type'] == 'file' and f'/{s}/audio' in x['path'] and not os.path.exists(f'{OUT}{L[l]}_{s}_{os.path.basename(x["path"]).split(".")[0]}.pkl'): J.append((l, s, x['path']))
    T = {}; t0 = time.time()
    with Pool(6) as P:
        for l, s, n, k in P.imap_unordered(one, J): a = T.setdefault((l, s), [0, 0, 0]); a[0] += 1; a[1] += n; a[2] += k
    print(T, round(time.time() - t0), 's')
