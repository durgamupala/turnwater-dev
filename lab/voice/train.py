import sys, json, os, time, random, math, numpy as np, torch, torch.nn.functional as F
from model import Ear, whisper; from sounds import LANGS, LETTERS
torch.set_num_threads(4); D = '/home/user/data/'; random.seed(1); np.random.seed(1)
OUT, HOURS, START, LR = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4])
C = {c: i + 1 for i, c in enumerate(LETTERS)}; enc = lambda t: [C[c] for c in t]
SOUND = ('en', 'fr', 'pt')                                              # labelled by sound (relabel.py): files nen_train.json ...
def load(s, share=lambda l: 1):
    o = []
    for l in LANGS:
        j = f"{D}{'n' if l in SOUND else ''}{l}_{s}.json"
        if os.path.exists(j):
            mm = np.memmap(f'{D}{l}_{s.replace("_cut", "")}.u8', np.uint8, 'r').reshape(-1, 80); o += [(mm, a, n, t, LANGS.index(l), share(l)) for a, n, t in json.load(open(j)) if t]
    return o
def extra(k, share):
    if not os.path.exists(f'{D}x_{k}.json'): print('missing', k); return []
    mm = np.memmap(f'{D}x_{k}.u8', np.uint8, 'r').reshape(-1, 80); return [(mm, a, n, t, LANGS.index(l), share) for a, n, t, l in json.load(open(f'{D}x_{k}.json')) if len(t) > 1]
def get(e, aug):
    mm, a, n, t, l = e[:5]; m = mm[a:a + n].astype(np.float32) / 18 - 10
    if aug and n < 500 and random.random() < .75:                 # quiet before and after, as between the tap and the word
        lo = np.sort(m, 0)[:max(2, n // 12)].mean(0) - random.uniform(0, .6); u = lambda k: lo + np.random.normal(0, .2, (k, 80)).astype(np.float32)
        m = np.concatenate([u(random.randint(0, 45)), m, u(random.randint(0, 80))]).astype(np.float32); n = len(m)
    if aug:
        if random.random() < .3 and 100 < n < 2300:                      # said faster or slower, voice higher or lower
            k = random.uniform(.85, 1.2); i = np.linspace(0, n - 1, max(int(n * k), 2 * len(t) + 20)); j = i.astype(int); f = (i - j)[:, None]; m = m[j] * (1 - f) + m[np.minimum(j + 1, n - 1)] * f
        if random.random() < .3:
            sh = random.uniform(-3, 3); i = np.clip(np.arange(80) + sh, 0, 79); j = i.astype(int); f = i - j; m = m[:, j] * (1 - f) + m[:, np.minimum(j + 1, 79)] * f
        if random.random() < .25:                                 # another recording or hiss underneath
            pk = m.max(); o = random.choice(TR); b = o[0][o[1]:o[1] + o[2]].astype(np.float32) / 18 - 10; b = np.resize(b, m.shape) if random.random() < .4 else np.random.normal(0, .25, m.shape).astype(np.float32) + np.linspace(0, random.uniform(-2, 1), 80, dtype=np.float32)
            b = b - b.max() + pk - random.uniform(.6, 2.2); m = np.log10(10 ** m + 10 ** b)
    m = np.maximum(m, m.max() - 8); m = (m + 4) / 4
    if aug:
        for _ in range(1):
            a = random.randint(0, 70); m[:, a:a + random.randint(0, 12)] = 0
            a = random.randint(0, len(m) - 1); m[a:a + random.randint(0, 12)] = 0
    return m, enc(t), l
def batch(es, aug):
    g = [get(e, aug) for e in es]; T = max(len(x[0]) for x in g); T += T % 2; m = torch.full((len(g), T, 80), -1.); n = torch.tensor([len(x[0]) for x in g])
    for i, x in enumerate(g): m[i, :len(x[0])] = torch.from_numpy(x[0]); m[i, len(x[0]):] = float(x[0].min())
    return m.transpose(1, 2), n, [x[1] for x in g], torch.tensor([x[2] for x in g])
def batches(es, frames, shuffle=True):
    es = sorted(es, key=lambda e: e[2] * (random.uniform(.93, 1.07) if shuffle else 1)); o, cur = [], []
    for e in es:
        if cur and (len(cur) + 1) * e[2] > frames: o.append(cur); cur = []
        cur.append(e)
    o.append(cur); random.shuffle(o) if shuffle else 0; return o
def cer(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a):
        q = [i + 1]
        for j, y in enumerate(b): q.append(min(p[j] + (x != y), p[j + 1] + 1, q[j] + 1))
        p = q
    return p[-1]
def greedy(lp):
    s = lp.argmax(-1).tolist(); return ''.join(LETTERS[c - 1] for i, c in enumerate(s) if c and (i == 0 or s[i - 1] != c))
def check(model, es, told=True):
    model.eval(); r = {l: [0, 0, 0, 0] for l in LANGS}
    with torch.no_grad(), torch.autocast('cpu', dtype=torch.bfloat16):
        for b in batches(es, 12000, False):
            m, n, t, l = batch(b, False); o, n2, lid = model(m, n, l if told else torch.full_like(l, 12))
            for i in range(len(b)):
                h = greedy(o[i, :n2[i]].float()); w = b[i][3]; q = r[LANGS[l[i]]]; q[0] += cer(h, w); q[1] += len(w); q[2] += int(lid[i].argmax() == l[i]); q[3] += 1
    model.train(); return {l: (round(100 * a / b, 1), round(100 * c / d)) for l, (a, b, c, d) in r.items() if b}
if __name__ == '__main__':
    TR = load('train', lambda l: .6 if l in SOUND else .25) + load('train_cut', lambda l: .8 if l in SOUND else .5) + sum((extra(k, p) for k, p in dict(sc=.6, ls=.6, fr=.6, pt=.6, pt_train=.6, ar_train=.7, zh_train=.8, ta_train=1, en_train=.6, fr_train=.6, es_train=.5).items()), []); print(__import__('collections').Counter(LANGS[e[4]] for e in TR)); DV = load('dev'); random.shuffle(DV); keep = {}; DV = [e for e in DV if keep.setdefault(e[4], []).append(1) or len(keep[e[4]]) <= 25]
    model = whisper()
    if START != '-': model.load_state_dict(torch.load(START))
    ps = [p for p in model.parameters() if p.requires_grad]; new = [p for k, p in model.named_parameters() if k.split('.')[0] in ('out', 'lang', 'lid')]; old = [p for p in ps if not any(p is q for q in new)]
    opt = torch.optim.AdamW([{'params': old, 'k': 1}, {'params': new, 'k': 1 if START != '-' else 10}], lr=LR, weight_decay=.01, betas=(.9, .98)); t0 = time.time(); step = 0; tot = au = 0; last = t0; done = False
    print(len(TR), 'recordings', round(sum(e[2] for e in TR) / 360000, 1), 'h', flush=True)
    while not done:
        NOW = [e for e in TR if random.random() < e[5]]; print('round', len(NOW), round(sum(e[2] for e in NOW) / 360000, 1), 'h', flush=True)
        for b in batches(NOW, 7000):
            f = (time.time() - t0) / 3600 / HOURS
            if f >= 1: done = True; break
            pass
            lr = LR * min(1, (step + 1) / 200) * (.5 + .5 * math.cos(math.pi * f) + .02)
            for g in opt.param_groups: g['lr'] = lr * g['k']
            m, n, t, l = batch(b, True); told = torch.where(torch.rand(len(b)) < .7, l, torch.full_like(l, 12))
            with torch.autocast('cpu', dtype=torch.bfloat16): o, n2, lid = model(m, n, told)
            lp = F.log_softmax(o.float(), -1).transpose(0, 1); loss = F.ctc_loss(lp, torch.tensor(sum(t, [])), n2, torch.tensor([len(x) for x in t]), zero_infinity=True)
            un = told == 12; lo = loss + (.1 * F.cross_entropy(lid[un].float(), l[un]) if un.any() else 0)
            opt.zero_grad(); lo.backward(); torch.nn.utils.clip_grad_norm_(ps, 1.); opt.step(); step += 1; tot += loss.item(); au += int(n.sum()); run = loss.item() if step == 1 else run * .96 + .04 * loss.item(); step % 50 == 0 and print(step, round(run, 3), flush=True)
            if time.time() - last > 540:
                print(f'{(time.time()-t0)/60:.0f} min step {step} loss {tot/max(1,step%10**9):.3f} heard {au/360000:.1f} h', check(model, DV), flush=True); torch.save(model.state_dict(), OUT); last = time.time(); tot = 0; au0 = au; step_ = step
    print('end', check(model, DV), 'not told', check(model, DV, False), flush=True); torch.save(model.state_dict(), OUT)
