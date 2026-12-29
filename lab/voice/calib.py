"""how sure must the sense be: learns from the tune set when the first answer is right; writes three numbers into sense.js"""
import json, subprocess, re, numpy as np, torch, sys
J = json.load(open('test/tune.json')) + json.load(open('test/tune_chat.json')); json.dump(J, open('test/calib_jobs.json', 'w'), ensure_ascii=False)
subprocess.run(['node', 'try.mjs', './ear.bin'], cwd='web', env={**__import__('os').environ, 'JOBS': 'calib_jobs.json', 'OUT': 'calib_heard.json', 'P': '2'}, check=True, stdout=subprocess.DEVNULL)
R = [r for r in json.load(open('test/calib_heard.json')) if r['top']]; f = lambda r: [r['top'][0]['q'], (r['top'][0]['s'] - r['top'][1]['s']) / 10, r['top'][0]['s'] / 10]
X = torch.tensor([f(r) for r in R]); y = torch.tensor([float(r['kind'] != 'chat' and r['top'][0]['act'] == r['act']) for r in R]); w = torch.zeros(4, requires_grad=True); o = torch.optim.LBFGS([w], max_iter=200)
def c(): o.zero_grad(); l = torch.nn.functional.binary_cross_entropy_with_logits(X @ w[:3] + w[3], y) + 1e-4 * (w[:3] ** 2).sum(); l.backward(); return l
o.step(c); p = torch.sigmoid(X @ w[:3] + w[3]).detach().numpy(); y = y.numpy(); k = np.array([r['kind'] == 'chat' for r in R]); print('weights', w.detach().numpy().round(2), 'first right', y[~k].mean().round(3))
for t in (.3, .4, .5, .6, .7, .8): print(t, 'does right', round(float(((p > t) & (y == 1))[~k].mean()), 3), 'does wrong', round(float(((p > t) & (y == 0))[~k].mean()), 3), 'acts on chat', round(float((p > t)[k].mean()), 3), '| chat asks >.15', round(float((p > .15)[k].mean()), 2))
n = [round(float(v), 2) for v in w.detach()]; t = open('web/sense.js').read(); open('web/sense.js', 'w').write(re.sub(r'sure: \[[^\]]*\]', 'sure: ' + str(n), t))
