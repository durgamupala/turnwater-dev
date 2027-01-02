# The main theme as it was recorded (tools/audio/compose.py, render.py), cut for the trailer, and under it what Raju missed on 2 Jan: a bass. Light at first, growing, deepest where the giant comes.
# trailer bar -> bar of the theme (its first bar begins half a second into the recording: measured, and heard by nobody before, so the first trailer ran half a second behind its cuts). Cuts only where a bar begins; the hall of what ends goes on over the cut.
from scipy.signal import fftconvolve as _fc
PARTS = [(0, 0, 4, 1.7), (4, 12, 12, 1.0), (16, 24, 3, 1.9)]   # at, from, bars, gain
GIANT = 13.5; b = lambda n: 4 * n
HARM = 'Dm Dm Bb Bb F F C C Dm Bb F C Dm Bb Gm A'.split() + 'Bb F C Dm Bb F Gm Dm'.split() + 'Dm Bb F C Gm Bb Asus A'.split(); ROOTS = {'Dm': 38, 'Bb': 34, 'F': 29, 'C': 36, 'Gm': 31, 'A': 33, 'Asus': 33}; FIF = {'Dm': 45, 'Bb': 41, 'F': 48, 'C': 43, 'Gm': 50, 'A': 52, 'Asus': 52}; MID = {'Dm': (53, 57), 'Bb': (53, 58), 'F': (53, 57), 'C': (52, 55), 'Gm': (55, 58), 'A': (52, 57), 'Asus': (52, 57)}
H = {}; [H.__setitem__(at + i, HARM[fr + i]) for at, fr, n, g in PARTS for i in range(n)]
# how strong the bass is in every bar, dB under its greatest
P = {0: -99, 1: -21, 2: -17, 3: -14, 4: -11, 5: -10, 6: -9, 7: -8, 8: -7, 9: -6, 10: -10, 11: -7.5, 12: -4.5, 13: -2.5, 14: 0, 15: 0, 16: -11, 17: -12, 18: -10}
amp = lambda q: 10 ** (P[int(q)] / 20)
DEEP = 1.0; DRUM = 1.0
def bass(k, t, d, m, g, v, **kw):
    """two desks, a hair apart"""
    for o in (0, 1): n0 = I[k]; I[k] = (n0[0], n0[1] + (-.22, .22)[o], n0[2], g); note(k, t + o * .014, d, m + (0, .05)[o], v, **kw); I[k] = n0
DRUMF = 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_'; BD = 'VSCO 1 Percussion/drums/bass/bdrum_f*.wav'
for q, h in H.items():
    a = amp(q); r = ROOTS[h]; big = q >= GIANT - .5 and q < 16; same = q > 0 and H.get(q - 1) == h
    if a < 1e-4: continue
    at = 1.2 if q < 4 else .12; bass('cb', b(q), 3.95, r, a * 2.6, .5 + .5 * a, att=at); bass('vc', b(q), 3.95, r + 12, a * 1.5, .5 + .5 * a, att=at); note('vla', b(q), 3.9, MID[h][0], .25 + .3 * a, att=.5); note('vc', b(q), 3.9, MID[h][1], .25 + .3 * a, att=.5)
    if 4 <= q < 10 or 11.5 <= q < 16 or q == 11: bass('tu', b(q), 3.8, r if r > 30 else r + 12, a * 1.3, .55 + .4 * a); note('tb', b(q), 3.8, r + 12, .45 + .55 * a)
    if 12 <= q < 16: note('tb', b(q), 3.8, FIF[h], .4 + .5 * a); note('hn', b(q), 3.8, r + 24, .3 + .35 * a)
    if 6 <= q < 10 or 12 <= q < 16:
        for i in range(8): bass('cbs', b(q) + i / 2, .5, r if i % 4 != 3 else r + 12, a * 1.5, .9 if i % 2 == 0 else .7); note('vcs', b(q) + i / 2, .5, r + 12, .75 * (1 if i % 2 == 0 else .75) * (a + .2))
    if 4 <= q < 16 and q != 10: hit(DRUMF + 'f*.wav', b(q), .55 * a + .08, 0, .45); hit(BD, b(q), .5 * a, 0, .4)
    if 6 <= q < 10 or 12 <= q < 16: hit(DRUMF + 'mf*.wav', b(q) + 2, .36 * a, .1, .45); hit(DRUMF + 'mf*.wav', b(q) + 3.5, .28 * a, -.1, .45)
for t in (b(GIANT), b(GIANT) + 2, b(14) + 2, b(15), b(15) + 2): hit(DRUMF + 'ff*.wav', t, .9, 0, .55); hit(DRUMF + 'ff*.wav', t, .7, 0, .5, rate=.62); hit('VSCO 1 Percussion/varMetal/Gong/gong_hit_f.wav', t, .14, .2, .6, last_=2.5)
hit(DRUMF + 'ff*.wav', b(16), .8, 0, .7, rate=.7)
def finish(x):
    """x: everything new, already in its hall. A soft deep tone follows the roots from the storm on; overtones let a small speaker tell the bass too; then the theme over it"""
    n = len(x); tt = np.arange(n) / SR; f = np.zeros(n); g = np.zeros(n)
    for q, h in H.items():
        i, j = int(q * BAR * SR), int((q + 1) * BAR * SR); m = ROOTS[h]; m = m if m < 36 else m - 0; f[i:j] = 440 * 2 ** ((m - 69) / 12); g[i:j] = (amp(q) ** 1.5 if 4 <= q < 16 else 0)
    w = int(.06 * SR); g = np.convolve(g, np.hanning(2 * w) / w, 'same'); sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * g * .055
    lowp = sosfilt(butter(2, 170, fs=SR, output='sos'), x.mean(1)); k = np.abs(lowp).max() + 1e-9; over = np.tanh(lowp / k * 5) + .35 * np.abs(np.tanh(lowp / k * 4)); over = sosfilt(butter(2, [150, 900], 'band', fs=SR, output='sos'), over) * k * .22; x = x + over[:, None]
    import subprocess; r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../public/audio/music/theme.mp3'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; th = np.frombuffer(r, np.float32).reshape(-1, 2); base = np.zeros_like(x)
    for at, fr, bars, gn in PARTS:
        i, a, L = int(at * BAR * SR), int((fr * BAR + .5) * SR), int(bars * BAR * SR); s = th[a:a + L + (SR * 3 if at == 16 else 0)] * gn; s = s.copy(); e = int(.03 * SR); s[-e:] *= np.linspace(1, 0, e)[:, None]; s[:int(.004 * SR)] *= np.linspace(0, 1, int(.004 * SR))[:, None]; s = s[:n - i]; base[i:i + len(s)] += s
        if at != 16: last_ = s[-int(1.2 * SR):] * np.linspace(0, 1, int(1.2 * SR))[:, None] ** 2; t = np.stack([_fc(last_[:, c], ir[:, c]) for c in (0, 1)], 1)[len(last_) - e:]; t[:e] *= np.linspace(0, 1, e)[:, None]; z = i + len(s) - e; t = t[:n - z] * .6; base[z:z + len(t)] += t
    rms = lambda q: np.sqrt((q ** 2).mean()); c = slice(int(14 * BAR * SR), int(16 * BAR * SR)); x = x / rms(x[c]) * rms(base[c]) * LEVEL; sub = sub / rms(sub[c]) * rms(base[c]) * .55
    print('theme and bass, every bar, dB', [(round(float(20 * np.log10(rms(base[int(i * BAR * SR):int((i + 1) * BAR * SR)]) + 1e-9))), round(float(20 * np.log10(rms((x + sub[:, None])[int(i * BAR * SR):int((i + 1) * BAR * SR)]) + 1e-9)))) for i in range(19)]); return base + x + sub[:, None]
LEVEL = 1.0
