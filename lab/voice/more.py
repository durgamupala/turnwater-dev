"""the extra recordings -> loudness pictures: Speech Commands (single English words), LibriSpeech (English), MLS (French, Portuguese), Multilingual Spoken Words. All CC BY 4.0. Out: data/x_<set>.u8 + .json [at, length, sounds, language]"""
import sys, json, io, glob, pickle, tarfile, random, collections, numpy as np, soundfile as sf, torch
from multiprocessing import Pool
from prep import mel, q; from sounds import sound, words, LANGS
W = '/home/user/more/'; D = '/home/user/data/'; random.seed(5)
def one(a):
    torch.set_num_threads(1); b, t, l = a
    try: x, r = sf.read(io.BytesIO(b), dtype='float32')
    except Exception: return None
    if x.ndim > 1: x = x.mean(1)
    if r != 16000: n = int(len(x) * 16000 / r); x = np.interp(np.arange(n) * r / 16000, np.arange(len(x)), x).astype(np.float32)
    if len(x) < 6000 or len(x) > 16000 * 18 or np.abs(x).max() < 2e-3: return None
    return q(mel(x)), t, l
def src(k):
    random = __import__('random').Random(5)
    if k == 'sc':
        n = collections.Counter()
        with tarfile.open(W + 'sc.tgz', 'r|gz') as t:
            for m in t:
                w = m.name.split('/')[1] if m.name.count('/') == 2 else ''
                if not m.isfile() or not m.name.endswith('.wav') or w.startswith('_') or n[w] >= 350: continue
                n[w] += 1; yield t.extractfile(m).read(), w, 'en'
    elif k in ('ls', 'fr', 'pt'):
        import pyarrow.parquet as pq
        for f, share in {'ls': [('ls0', .55), ('ls1', .55)], 'fr': [('fr9', .7), ('frd', .5)], 'pt': [('pt9', .7), ('ptd', .8)]}[k]:
            P = pq.ParquetFile(f'{W}{f}.parquet'); tx = [c for c in ('text', 'transcript') if c in P.schema_arrow.names][0]
            for b in P.iter_batches(64, columns=['audio', tx]):
                for r in b.to_pylist():
                    if random.random() < share: yield r['audio']['bytes'], r[tx].lower(), 'en' if k == 'ls' else k
    else:
        l, s = k.split('_')
        for f in sorted(glob.glob(f'{W}w/{l}_{s}_*.pkl')):
            for w, _, b in pickle.load(open(f, 'rb')): yield b, w, l
if __name__ == '__main__':
    if sys.argv[1] == 'need':
        N = set()
        for k in sys.argv[2:]:
            if k == 'sc': N |= {('en', w) for w in 'backward bed bird cat dog down eight five follow forward four go happy house learn left marvin nine no off on one right seven sheila six stop three tree two up visual wow yes zero'.split()}; continue
            for b, t, l in src(k):
                if l in ('en', 'fr', 'pt'): N |= {(l, w) for w in words(t, l)}
        print('\n'.join(f'{l} {w}' for l, w in sorted(N)))
    else:
        for k in sys.argv[1:]:
            idx, at = [], 0
            with Pool(4) as P, open(f'{D}x_{k}.u8', 'wb') as f:
                for r in P.imap(one, ((b, sound(t, l), l) for b, t, l in src(k)), 32):
                    if r is None or not r[1] or len(r[0]) < len(r[1]) * 2 * 1.1: continue
                    f.write(r[0].tobytes()); idx.append([at, len(r[0]), r[1], r[2]]); at += len(r[0])
            json.dump(idx, open(f'{D}x_{k}.json', 'w')); print(k, len(idx), round(at / 360000, 2), 'h', random.sample(idx, 3) if idx else '', flush=True)
