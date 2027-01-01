"""Three cows lowing, made from nothing (no recording): a rough throat tone through four moving resonances, mouth shut at first ("mm"), then open, then sinking. python3 moo.py OUTDIR"""
import sys, subprocess, numpy as np
import wave
SR = 32000
def moo(seed, f, dur, top):
    r = np.random.default_rng(seed); n = int(SR * dur); t = np.arange(n) / SR; u = t / dur
    pitch = f * np.interp(u, [0, .12, .35, .7, 1], [.82, .95, top, top * .97, .72]); sl = np.cumsum(r.normal(0, 1, n)); sl -= np.linspace(sl[0], sl[-1], n); k = np.ones(900) / 900; pitch = pitch * (1 + .012 * np.sin(6.283 * 5.1 * t + 1) + .006 * np.convolve(r.normal(0, 1, n), k, 'same') * 30)
    ph = np.cumsum(pitch) / SR; x = ph % 1; g = np.where(x < .62, .5 - .5 * np.cos(np.pi * x / .31 * 1.0), 0) ; g = np.diff(g, prepend=0) * 9   # the throat opens slowly and shuts hard
    g *= 1 + .28 * np.sin(np.pi * ph) * np.interp(u, [0, .3, .8, 1], [.6, .5, .9, 1.5]); g += r.normal(0, .035, n) * (.4 + .6 * (x < .5))
    opn = np.interp(u, [0, .16, .34, .8, 1], [0, .1, 1, .85, .25]); out = np.zeros(n)
    for a, b, bw, am in [(210, 470, 90, 1.0), (620, 880, 130, .75), (1500, 1750, 220, .22), (2500, 2700, 320, .09)]:
        fr = a + (b - a) * opn; y = np.zeros(n); z1 = z2 = 0.0; R = np.exp(-np.pi * bw / SR); c = 2 * R * np.cos(2 * np.pi * fr / SR); gg = (1 - R) * 1.4; gl = g * (1 if a < 300 else 1) * (am if a < 300 else 1) * (1 if a < 300 else 0.1 + .9 * opn) * (1 if a < 300 else am)
        for i in range(n): v = gg * gl[i] + c[i] * z1 - R * R * z2; z2 = z1; z1 = v; y[i] = v
        out += y
    lo = out / np.abs(out).max(); hi = np.diff(out, prepend=0); hi = np.diff(hi, prepend=0) * .6 + hi * .5; out = .42 * lo + 1.1 * hi / np.abs(hi).max(); out = np.tanh(2.1 * out)   # lifted where a phone's speaker lives
    out *= np.interp(u, [0, .07, .3, .78, 1], [0, .5, 1, .8, 0]); d = int(.031 * SR); e = out.copy()
    for m, q in [(1, .16), (2.7, .1), (5.3, .06)]: s = int(d * m); e[s:] += out[:-s] * q
    return e / np.abs(e).max() * .8
o = sys.argv[1]
for i, a in enumerate([(1, 118, 1.9, 1.22), (2, 96, 2.3, 1.12), (3, 165, 1.35, 1.3)]):
    w = f'/tmp/moo_{i+1}.wav'; q = wave.open(w, 'wb'); q.setparams((1, 2, SR, 0, 'NONE', '')); q.writeframes((moo(*a) * 32767).astype('<i2').tobytes()); q.close(); print(w)
    if o != '-': subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', w, '-ac', '1', '-b:a', '64k', f'{o}/moo_{i+1}.mp3'], check=True)
