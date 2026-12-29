"""One minute to listen to, put together from what the game loads: clip.py LANG OUT.mp3"""
import json, subprocess, sys, numpy as np
R = __file__.rsplit('/lab/', 1)[0] + '/game/public/inch/'; SR = 32000; L, OUT = sys.argv[1:3]
dec = lambda b: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-'], input=b, capture_output=True, check=True).stdout, 'f4')
T = json.load(open(R + f'talk/{L}.json')); TB = open(R + f'talk/{L}.mp3', 'rb').read(); S = json.load(open(R + 'sound/sounds.json')); SB = open(R + 'sound/sounds.mp3', 'rb').read()
Y = np.zeros(SR * 150); t = 0.; top = 0
def put(x, at, g=1.):
    global top; a = int(at * SR); Y[a:a + len(x)] += x * g; top = max(top, a + len(x))
def snd(n, at, g=1., d=None, i=0):
    a, b, kind, m = S['s'][n]; x = dec(SB[a:a + b])
    if kind == 'loop': p = int(S['pad'] * SR); n_ = int(m[0] * SR); x = np.resize(x[p:p + n_], int(d * SR)).copy(); k = int(.8 * SR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
    else: x = x[int(m[i][0] * SR):int((m[i][0] + m[i][1]) * SR)]
    put(x, at, g)
def say(k, gap=.35, g=1.):
    global t; v = T[k]
    if 'a' in v: put(dec(TB[v['a']:v['a'] + v['n']]), t, g)
    t += v['d'] + gap
# the kitchen
snd('kettle', 0, .5, 14); snd('crowd', 0, .6, 12); snd('bread', .3, .7, 4.35); t = 1.2; say('S1.maia.1', .5); say('S1.you.1', .4); say('S1.maia.2', .8); snd('whistle', t, .8); t += 3.95; snd('glass', t, .9); snd('hum', t + .2, 1., 5.5); t += 1.8; say('S1.maia.3', .9); snd('send', t); t += .7; say('S1.maia.4', .7); snd('bang', t, .8); t += .6; say('S1.you.2', .8); say('S1.maia.5', .4); say('S1.you.3', .8); say('S1.maia.7', .4); say('S1.you.5', 1.2)
# the street, then the yard
snd('crowd', 11.2, .6, t - 11.2)
a = t; snd('bell', a, .35, 12); say('S2.ladder1.1', .25); say('S2.ladder2.1', .9); say('S2.theo.1', .3, .7); say('S2.theo.5', 1.2, .7); b = t; say('S3.theo.1', .1); say('S3.adam.1', .4); say('S3.theo.2', .5); say('S3.adam.2', .8)
for i, n in enumerate(('S3.theo.7', 'S3.theo.8')): snd('throw', t - .1, .8, i=i); say(n, .5); snd('ball', t - .1, .8, i=i)
snd('glass_far', t + .3); t += 1.2; say('S3.brandt.1', .5); say('S3.adam.3', .4); say('S3.theo.4', 1.4); snd('town', a, .5, t - a)
# the lane
a = t; say('S5.theo.1', .15); say('S5.adam.1', .1); snd('rifles', t, .8); snd('breath', t + .9, .5, 5); t += 6.2; say('S5.jonas.1', 1); snd('wind', a, .4, t - a)
Y = Y[:top]; Y = np.tanh(Y / max(1, np.abs(Y).max() / 1.1)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '96k', OUT], input=Y.astype('f4').tobytes(), check=True); print(OUT, round(top / SR), 's')
