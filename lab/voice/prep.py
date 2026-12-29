"""recordings -> loudness pictures (80 bands, 100 a second, 1 byte each), one file for each language and part"""
import sys, glob, os, json, csv, numpy as np, soundfile as sf, torch
from multiprocessing import Pool
from sounds import sound
M = torch.from_numpy(np.load('mel.npz')['mel_80']); W = torch.hann_window(400)
def mel(x):
    S = torch.stft(torch.from_numpy(x).float(), 400, 160, window=W, return_complex=True)[..., :-1].abs() ** 2
    return torch.log10((M @ S).clamp(min=1e-10)).T.numpy()          # frames x 80
q = lambda m: np.clip(np.round((m + 10) * 18), 0, 255).astype(np.uint8)
FL = {'en':'en_us','ar':'ar_eg','zh':'cmn_hans_cn','es':'es_419','fr':'fr_fr','pt':'pt_br','hi':'hi_in','bn':'bn_in','mr':'mr_in','te':'te_in','ta':'ta_in','gu':'gu_in'}
def one(a):
    torch.set_num_threads(1); p, t = a
    try: x, r = sf.read(p, dtype='float32')
    except Exception: return None
    if r != 16000 or len(x) < 8000 or len(x) > 16000 * 28 or np.abs(x).max() < 1e-3: return None
    return q(mel(x)), t
if __name__ == '__main__':
    for l in sys.argv[1:]:
        for s in ('test', 'dev', 'train'):
            d = f'/home/user/data/{FL[l]}'; rows = [r.split('\t') for r in open(f'{d}/{s}.tsv', encoding='utf8').read().split('\n') if r]
            jobs = [(f'{d}/wav/{s}/{r[1]}', sound(r[2], l)) for r in rows]; jobs = [j for j in jobs if j[1] and os.path.exists(j[0])]
            idx, at = [], 0
            with Pool(2) as P, open(f'/home/user/data/{l}_{s}.u8', 'wb') as f:
                for r in P.imap(one, jobs, 16):
                    if r is None: continue
                    f.write(r[0].tobytes()); idx.append([at, len(r[0]), r[1]]); at += len(r[0])
            json.dump(idx, open(f'/home/user/data/{l}_{s}.json', 'w')); print(l, s, len(idx), 'of', len(rows), round(at / 360000, 2), 'h', flush=True)
