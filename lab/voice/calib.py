"""how sure must the sense be: learns when the first answer is right, as in the game (5 other buttons possible), from machine voices, plain talk and every second one of the real people's words (rw_a; rw_b is only for the result). Writes four numbers into sense.js"""
import json, subprocess, re, os, numpy as np, torch
J = json.load(open('test/rw.json')); json.dump(J[::2], open('test/rw_a.json', 'w')); json.dump(J[1::2], open('test/rw_b.json', 'w'))
H = re.search(r'here: ([\d.]+)', open('web/sense.js').read())[1]
subprocess.run(['node', 'game.mjs', 'tune.json,tune_chat.json,rw_a.json', './ear.bin'], cwd='web', env={**os.environ, 'H': H, 'OUT': 'calib_heard.json'}, check=True, stdout=subprocess.DEVNULL)
R = [r for r in json.load(open('test/calib_heard.json')) if r['top']]; f = lambda r: [r['top'][0]['q'], (r['top'][0]['s'] - (r['top'][1]['s'] if len(r['top']) > 1 else 0)) / 10, r['top'][0]['s'] / 10]
X = torch.tensor([f(r) for r in R]); y = torch.tensor([float(r['t'] != 'chat' and r['top'][0]['act'] == r['act']) for r in R]); w = torch.zeros(4, requires_grad=True); o = torch.optim.LBFGS([w], max_iter=200)
def c(): o.zero_grad(); l = torch.nn.functional.binary_cross_entropy_with_logits(X @ w[:3] + w[3], y) + 1e-4 * (w[:3] ** 2).sum(); l.backward(); return l
o.step(c); p = torch.sigmoid(X @ w[:3] + w[3]).detach().numpy(); y = y.numpy(); t = np.array([r['t'] for r in R]); print('weights', w.detach().numpy().round(2))
for k in (.4, .5, .55, .6, .65, .7, .8): print(k, 'does right %.3f wrong %.3f | not possible: another %.3f | talk %.3f' % (((p > k) & (y == 1))[t == 'can'].mean(), ((p > k) & (y == 0))[t == 'can'].mean(), ((p > k) & (y == 0))[t == 'cannot'].mean(), (p > k)[t == 'chat'].mean()))
n = [round(float(v), 2) for v in w.detach()]; s = open('web/sense.js').read(); open('web/sense.js', 'w').write(re.sub(r'sure: \[[^\]]*\]', 'sure: ' + str(n), s))
