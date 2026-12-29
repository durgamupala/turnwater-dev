"""long read sentences -> short pieces of one to six words, as people give orders: the ear itself finds where each word was said. Only new marks into the same recordings."""
import sys, json, random, numpy as np, torch
from multiprocessing import Pool
from model import Ear; from sounds import LANGS, LETTERS
D = '/home/user/data/'; C = {c: i + 1 for i, c in enumerate(LETTERS)}
def align(lp, t):
    y = [0]; [y.extend((C[c], 0)) for c in t]; y = np.array(y); S = len(y); T = len(lp); e = lp[:, y]; a = np.full(S, -1e9, np.float32); a[0] = e[0, 0]; a[1] = e[0, 1]; bp = np.zeros((T, S), np.int8)
    skip = np.zeros(S, bool); skip[3::2] = y[3::2] != y[1:-2:2]
    for i in range(1, T):
        b = np.r_[-1e9, a[:-1]]; c = np.where(skip, np.r_[-1e9, -1e9, a[:-2]], -1e9); m = np.maximum(np.maximum(a, b), c); bp[i] = np.where(m == a, 0, np.where(m == b, 1, 2)); a = (m + e[i]).astype(np.float32)
    s = S - 1 if a[S - 1] > a[S - 2] else S - 2; score = a[s] / T; at = np.zeros(T, int)
    for i in range(T - 1, -1, -1): at[i] = s; s -= int(bp[i, s])
    return at, score
def pieces(a):
    lp, (off, n, t), l, sd = a; r = random.Random(sd); at, sc = align(lp, t); ws = []; p = 0
    for w in t.split(' '):
        i = np.where((at >= 2 * p + 1) & (at <= 2 * (p + len(w)) - 1))[0]; ws.append((int(i[0]), int(i[-1]), w)) if len(i) else ws.append(None); p += len(w) + 1
    o = []; k = 0
    while k < len(ws):
        m = min(r.choice([1, 1, 2, 2, 3, 3, 4, 6]), len(ws) - k); g = ws[k:k + m]
        if all(g) and len(''.join(w[2] for w in g)) > 2:
            b0 = ws[k - 1][1] if k and ws[k - 1] else 0; b1 = ws[k + m][0] if k + m < len(ws) and ws[k + m] else len(lp)
            s = max((g[0][0] + b0) // 2 if k else 0, g[0][0] - 12); e = min((g[-1][1] + b1 + 2) // 2 if k + m < len(ws) else len(lp), g[-1][1] + 14)
            if e - s > 12: o.append([off + 2 * s, min(2 * (e - s), n - 2 * s), ' '.join(w[2] for w in g)])
        k += m
    return o, float(sc)
if __name__ == '__main__':
    part = sys.argv[2]; share = float(sys.argv[3]); torch.set_num_threads(4); m = Ear(); m.load_state_dict(torch.load(sys.argv[1])); m.eval()
    with Pool(4) as P:
        for li, l in enumerate(LANGS):
            idx = json.load(open(f'{D}{l}_{part}.json')); random.seed(7); random.shuffle(idx); idx = sorted(idx[:int(len(idx) * share)], key=lambda e: e[1]); mm = np.memmap(f'{D}{l}_{part}.u8', np.uint8, 'r').reshape(-1, 80); out = []; sc = []
            for k in range(0, len(idx), 12):
                b = idx[k:k + 12]; T = max(e[1] for e in b); T += T % 2; x = np.zeros((len(b), T, 80), np.float32)
                for i, e in enumerate(b): v = mm[e[0]:e[0] + e[1]].astype(np.float32) / 18 - 10; v = np.maximum(v, v.max() - 8); x[i, :e[1]] = (v + 4) / 4
                with torch.no_grad(), torch.autocast('cpu', dtype=torch.bfloat16): o, n2, _ = m(torch.from_numpy(x).transpose(1, 2), torch.tensor([e[1] for e in b]), torch.full((len(b),), li))
                o = o.float().log_softmax(-1).numpy()
                for r, s in P.map(pieces, [(o[i, :n2[i]], b[i], l, k * 50 + i) for i in range(len(b)) if n2[i] > 2 * len(b[i][2]) * .55]): out += r; sc.append(s)
            json.dump(out, open(f'{D}{l}_{part}_cut.json', 'w')); print(l, len(idx), '->', len(out), 'pieces', round(sum(e[1] for e in out) / 360000, 2), 'h, fit', round(float(np.mean(sc)), 3), flush=True)
