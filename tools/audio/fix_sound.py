#!/usr/bin/env python3
"""Sound QA fixes before launch (review_sound.md, 21 Dec 2026). Reads the shipped mp3s at BASE (git) and rewrites them.

  python3 tools/audio/fix_sound.py all            (or: music beds storm tram hold echo steps boom thunder_far crack)

- music: the reverb tail past the loop end is wrapped onto the head (end flows into start), level -18 LUFS, and the file gets
  PRE s of pre-roll (= end of the loop) and post-roll (= start of the loop), so the file is periodic around the loop and
  audio.ts can loop at off+PRE .. off+PRE+MUSIC_LEN without a tick even if the decoder delay is detected a little off.
- beds: the linear 2 s fades are cut off; the loop body is trimmed at points where the level matches the bed's median, then
  given equal-power (sin/cos) 2 s fades (the Bed chainer overlaps copies by 2 s: uncorrelated noise keeps constant power);
  -24 LUFS. storm: the baked thunder (48-65 s) is cut out with a 1 s equal-power crossfade.
- tram_loop: 40 s non-periodic bed shuffled from the 10 s recording (random 2.5-4.5 s grains, +-1.5 % rate, 0.7 s xfades).
- power_hold_loop: re-synthesised 20 s periodic (all partials and LFOs on a 1/20 Hz grid, circular reverb) with pre/post-roll;
  played sample-exact by audio.ts (no crossfade). power_echo: dry voice fades out (was cut at 1.6 s), no wrap-around roll.
- footsteps: each family normalised to its median (metal to -22.5 LUFS, about +4 LU; scene.ts adds the rest), true peak <= -1 dBTP by a look-ahead limiter.
- boom / thunder_far: a saturated, band-passed copy adds 150 Hz-2.5 kHz harmonics that phone speakers can play.
- lightning_crack: stepped-leader ticks + a broadband tearing crack + the low onset of thunder_close; level near thunder_close.
"""
import os, subprocess, sys, json
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
from scipy.ndimage import minimum_filter1d, uniform_filter1d
import pyloudnorm as pyln

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUD = os.path.join(ROOT, 'game/public/audio')
BASE = '221bf455'   # shipped audio before these fixes
MUSIC_LEN = dict(theme=106.6667, valley=123.8710, root=116.3636, lesson=132.4138, spark=91.4286)   # = audio.ts
PRE = 0.5          # s of pre/post-roll in looped files (= audio.ts LOOP_PRE)
R = np.random.default_rng(2112)


def orig(rel):
    """decoded shipped file at BASE -> (x[n,ch] float64, sr)"""
    data = subprocess.check_output(['git', '-C', ROOT, 'show', f'{BASE}:game/public/audio/{rel}.mp3'])
    return dec_bytes(data)


def dec_bytes(data):
    sr = 44100
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=channels,sample_rate', '-of', 'json', '-i', '-'], input=data, capture_output=True)
    s = json.loads(p.stdout)['streams'][0]; ch = int(s['channels']); sr = int(s['sample_rate'])
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', '-', '-f', 'f32le', '-acodec', 'pcm_f32le', '-'], input=data, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).astype(np.float64), sr


def enc(rel, x, sr, br):
    x = np.clip(x, -1, 1).astype(np.float32); ch = x.shape[1]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', str(ch), '-i', '-', '-c:a', 'libmp3lame', '-b:a', br,
                    os.path.join(AUD, rel + '.mp3')], input=x.tobytes(), check=True)
    print('wrote', rel, f'{len(x) / sr:.2f}s', 'LUFS %.1f TP %.2f' % (lufs(x, sr), tp(x)), flush=True)


def lufs(x, sr):
    if len(x) < sr * 0.4: x = np.vstack([x, np.zeros((int(sr * 0.5), x.shape[1]))])
    return pyln.Meter(sr).integrated_loudness(x)


def tp(x):
    return 20 * np.log10(max(np.abs(resample_poly(x[:, c], 4, 1)).max() for c in range(x.shape[1])) + 1e-12)


def db(g): return 10 ** (g / 20)
def sos(kind, f, sr, o=2): return butter(o, f, kind, fs=sr, output='sos')
def filt(x, kind, f, sr, o=2): return sosfilt(sos(kind, f, sr, o), x, axis=0)


def limit(x, sr, ceil=-1.3, att=0.0015, rel=0.06):
    """look-ahead peak limiter on 4x-oversampled peaks; repeats until true peak <= ceil"""
    for _ in range(4):
        if tp(x) <= ceil: break
        up = np.max([np.abs(resample_poly(x[:, c], 4, 1)) for c in range(x.shape[1])], axis=0)
        pk = up[:len(x) * 4].reshape(-1, 4).max(1)[:len(x)]
        pk = np.concatenate([pk, np.zeros(len(x) - len(pk))])
        g = np.minimum(1, db(ceil - 0.15) / np.maximum(pk, 1e-9))
        la = max(1, int(att * sr))
        g = minimum_filter1d(g, 2 * la + 1)
        # release: gain rises back slowly (control rate 16 samples)
        k = 16; gc = g[:len(g) // k * k].reshape(-1, k).min(1); a = np.exp(-k / (rel * sr)); y = np.empty_like(gc); v = 1.0
        for i, gi in enumerate(gc):
            v = gi if gi < v else gi + (v - gi) * a; y[i] = v
        g2 = np.repeat(y, k); g2 = np.concatenate([g2, np.full(len(g) - len(g2), y[-1] if len(y) else 1)])
        g2 = np.minimum(g2, g); g2 = uniform_filter1d(g2, la)
        g2 = np.minimum(g2, minimum_filter1d(g, 2 * la + 1))
        x = x * g2[:, None]
    return x


def to_lufs(x, sr, target, ceil=-1.3):
    x = x * db(target - lufs(x, sr))
    x = limit(x, sr, ceil)
    for _ in range(8):   # limiting lowers loudness a little: nudge back
        d = target - lufs(x, sr)
        if abs(d) < 0.15: break
        x = limit(x * db(d), sr, ceil)
    return x


def ep_fades(y, n):
    u = np.arange(n) / n
    y = y.copy(); y[:n] *= np.sin(np.pi / 2 * u)[:, None]; y[-n:] *= np.cos(np.pi / 2 * u)[:, None]
    return y


def rolls(y, P):
    """periodic file: last P samples of the loop, the loop, first P samples of the loop"""
    return np.vstack([y[-P:], y, y[:P]])


# ---------------------------------------------------------------- music
def music():
    for k, L_s in MUSIC_LEN.items():
        x, sr = orig('music/' + k)
        i = int(np.argmax(np.abs(x[:, 0]) >= 1e-4)); L = int(round(L_s * sr)); e = i + L
        y = x[i:min(e, len(x))].copy()
        if len(y) < L: y = np.vstack([y, np.zeros((L - len(y), 2))])
        tail = x[e:]
        if len(tail):
            tail = tail[:L].copy(); n = len(tail); f = min(n, int(0.05 * sr))
            if f: tail[-f:] *= np.linspace(1, 0, f)[:, None]
            y[:n] += tail
        y = seam_blend(y, sr)
        y = to_lufs(y, sr, -18.0, -1.3)
        enc('music/' + k, rolls(y, int(PRE * sr)), sr, '112k')


def lpc_extend(h, n, order=48):
    """continue signal h by n samples with linear prediction (autocorrelation method)"""
    from scipy.linalg import solve_toeplitz
    hw = h * np.hanning(len(h)); r = np.correlate(hw, hw, 'full')[len(hw) - 1:len(hw) + order]; r[0] *= 1.0001
    a = solve_toeplitz(r[:order], r[1:order + 1])
    buf = list(h[-order:]); out = []
    for _ in range(n):
        v = float(np.dot(a, buf[::-1][:order])); out.append(v); buf.append(v); buf = buf[-order:]
    return np.array(out)


def seam_blend(y, sr, ms=12, guard_ms=6):
    """the loop's end flows into its start: the last guard_ms of the old file (MP3 end-padding garbage) are replaced by a
    linear-prediction continuation of the music before them, which carries on over the first ms of the head while the real
    head fades in (same music on both sides, so an equal-gain raised-cosine fade); length and beat grid unchanged"""
    F, G = int(ms / 1000 * sr), int(guard_ms / 1000 * sr); w = 0.5 - 0.5 * np.cos(np.pi * np.arange(F) / F)
    z = y.copy()
    for c in range(y.shape[1]):
        ext = lpc_extend(y[-G - 2048:-G, c], G + F)
        z[-G:, c] = ext[:G]
        z[:F, c] = ext[G:] * (1 - w) + y[:F, c] * w
    return z


# ---------------------------------------------------------------- beds
def bed_from(x, sr, xf=2.0, search=5.0, cut=None):
    m = x.mean(1); n = int(xf * sr)
    body = x[n + int(0.05 * sr): len(x) - n - int(0.05 * sr)]
    if cut:   # remove [a, b) s (file time) with a 1 s equal-power crossfade
        a, b = int(cut[0] * sr) - n, int(cut[1] * sr) - n; F = int(1.0 * sr); u = np.arange(F) / F
        mid = body[a:a + F] * np.cos(np.pi / 2 * u)[:, None] + body[b:b + F] * np.sin(np.pi / 2 * u)[:, None]
        body = np.vstack([body[:a], mid, body[b + F:]])
    mb = body.mean(1); w = int(0.1 * sr); nb = int(round(xf / 0.1)); S = int(search / 0.1)
    # 0.1 s window powers; the overlap of tail (cos^2) over head (sin^2) is scored like tools/audio/gate_audio.py does:
    # its mean level at the body median, none of its 0.5 s windows outside the body's p5..p95, small trims preferred
    k = len(mb) // w; pw = (mb[:k * w].reshape(k, w) ** 2).mean(1)
    sm = lambda v: np.convolve(v, np.ones(5) / 5, 'valid'); Ld = lambda v: 10 * np.log10(v + 1e-18)
    bd = Ld(sm(pw)); med, p5, p95 = np.median(bd), np.percentile(bd, 5), np.percentile(bd, 95)
    u = (np.arange(nb) + 0.5) / nb; ci, si = np.cos(np.pi / 2 * u) ** 2, np.sin(np.pi / 2 * u) ** 2
    best = None
    for ia in range(0, S):
        for ib in range(k - S, k - nb + 1):
            ov = pw[ib:ib + nb] * ci + pw[ia:ia + nb] * si; o = Ld(sm(ov))
            c = abs(Ld(ov.mean()) - med) + max(0, o.max() - p95) + max(0, p5 - o.min()) + 0.02 * (ia + (k - nb - ib)) * 0.1
            if best is None or c < best[0]: best = (c, ia, ib)
    a = best[1] * w; b = (best[2] + nb) * w
    y = body[a:b]
    return ep_fades(y, n)


def beds(only=None):
    for k in ['campfire', 'herd', 'highward_city', 'highward_wind', 'river', 'tribe_murmur', 'valley_day', 'valley_night']:
        if only and k not in only: continue
        x, sr = orig('amb/' + k)
        enc('amb/' + k, to_lufs(bed_from(x, sr, search=8.0), sr, -24.0), sr, '96k')


def storm():
    x, sr = orig('amb/storm')
    enc('amb/storm', to_lufs(bed_from(x, sr, search=3.0, cut=(47.6, 65.0)), sr, -24.0), sr, '96k')


def tram():
    x, sr = orig('amb/tram_loop'); n = int(2.0 * sr)
    src = x[n:len(x) - n]                # 6 s without the fades
    src = src - src.mean(0)              # DC 0.0011 in the source
    F = int(0.7 * sr); u = np.arange(F) / F; fi, fo = np.sin(np.pi / 2 * u)[:, None], np.cos(np.pi / 2 * u)[:, None]
    out = np.zeros((0, 2))
    while len(out) < 42 * sr:
        r = 1 + R.uniform(-0.015, 0.015); g = resample_poly(src, 1000, int(round(1000 * r)), axis=0)
        ln = int(R.uniform(2.5, 4.5) * sr); s0 = int(R.integers(0, len(g) - ln)); seg = g[s0:s0 + ln] * db(R.uniform(-1.2, 1.2))
        if len(out) == 0: out = seg; continue
        out = np.vstack([out[:-F], out[-F:] * fo + seg[:F] * fi, seg[F:]])
    enc('amb/tram_loop', to_lufs(ep_fades(out[:42 * sr], n), sr, -24.0), sr, '96k')


# ---------------------------------------------------------------- own synthesis (power_hold_loop, power_echo)
SR = 48000


def shimmer(t, f0, gain=1, grid=None):
    s = 0
    for k, a in ((1, 1), (2.76, .5), (5.4, .25), (8.93, .12)):
        f = f0 * k
        if grid: f = round(f * grid) / grid
        s = s + a * np.sin(2 * np.pi * f * t + k)
    return s * gain


def circ_verb(x, rt=2.2, wet=.3):
    n = int(rt * SR); t = np.arange(n) / SR; rng = np.random.default_rng(11)
    w = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / rt)[:, None]; w = filt(w, 'low', 6000, SR); w /= np.sqrt((w ** 2).sum())
    N = len(x); y = np.zeros_like(x)
    for c in range(2):
        h = np.zeros(N); m = min(n, N); h[:m] = w[:m, c]
        y[:, c] = np.real(np.fft.ifft(np.fft.fft(x[:, c]) * np.fft.fft(h)))   # circular: the tail wraps onto the head
    return x * (1 - wet * .3) + y * wet


def hold():
    P = 20.0; t = np.arange(int(P * SR)) / SR; G = P   # every frequency on a 1/20 Hz grid -> exactly periodic in 20 s
    q = lambda f: round(f * G) / G
    d = sum(np.sin(2 * np.pi * q(f) * t + p) * a for f, p, a in ((55, 0, 1), (55.4, 1, 1), (82.5, 2, .5), (110.3, 0, .25)))
    rng = np.random.default_rng(5); spec = np.fft.rfft(rng.standard_normal((len(t), 2)), axis=0)
    fr = np.fft.rfftfreq(len(t), 1 / SR); spec[fr < 5000] = 0; ice = np.fft.irfft(spec, len(t), axis=0); ice = ice / ice.std() * .03 * .7   # periodic HP noise
    ice *= (1 + .5 * np.sin(2 * np.pi * .25 * t))[:, None]
    tones = np.stack([shimmer(t, 1318, .06, G), shimmer(t, 1319.5, .06, G)], 1) * (0.6 + 0.4 * np.sin(2 * np.pi * .15 * t))[:, None]
    loop = circ_verb(np.stack([d, d], 1) * .35 + ice + tones, wet=.3)
    loop = loop - loop.mean(0)
    loop = to_lufs(loop, SR, -14.0, -1.5)
    y = resample_poly(np.vstack([loop, loop, loop]), 147, 160, axis=0)   # 48k -> 44.1k on 3 periods, keep the middle one
    L = int(round(P * 44100)); y = y[L:2 * L]
    enc('sfx/power_hold_loop', rolls(y, int(PRE * 44100)), 44100, '128k')


def echo():
    t = np.arange(int(1.6 * SR)) / SR; f = 880 * 2 ** (-3 * t / t[-1]); ph = 2 * np.pi * np.cumsum(f) / SR
    s = sum(np.sin(k * ph) / k for k in range(1, 8)) * (1 + .3 * np.sin(2 * np.pi * 14 * t)) * np.exp(-t * 1.2)
    a = int(.004 * SR); s[:a] *= np.linspace(0, 1, a) ** 2
    r = int(.25 * SR); s[-r:] *= np.cos(np.pi / 2 * np.arange(r) / r) ** 2       # was cut off at 1.6 s (the click)
    s = np.concatenate([s, np.zeros(int(1.7 * SR))])
    dry = np.stack([s, np.concatenate([np.zeros(240), s[:-240]])], 1) * .5        # was np.roll: the end wrapped onto sample 0
    y = circ_verb_lin(dry, .5)
    ab = np.abs(y).max(1); end = np.where(ab > 10 ** (-62 / 20) * ab.max())[0][-1] + int(.03 * SR); y = y[:end]
    y[-int(.02 * SR):] *= np.linspace(1, 0, int(.02 * SR))[:, None]
    y = y / np.abs(y).max() * db(-1.5)
    y = resample_poly(y, 147, 160, axis=0)
    enc('sfx/power_echo', limit(y, 44100, -1.3), 44100, '128k')


def circ_verb_lin(x, wet):
    rt = 2.2; n = int(rt * SR); t = np.arange(n) / SR; rng = np.random.default_rng(11)
    w = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / rt)[:, None]; w = filt(w, 'low', 6000, SR); w /= np.sqrt((w ** 2).sum())
    y = np.stack([fftconvolve(x[:, c], w[:, c]) for c in range(2)], 1); out = np.zeros_like(y); out[:len(x)] = x * (1 - wet * .3)
    return out + y * wet


# ---------------------------------------------------------------- footsteps
def steps():
    for fam in ['grass', 'dirt', 'metal', 'glass', 'gravel', 'snow', 'stone', 'wood']:
        xs = [orig(f'sfx/fs_{fam}_{i}') for i in range(1, 7)]
        L = [lufs(x, sr) for x, sr in xs]; med = float(np.median(L))
        target = -22.5 if fam == 'metal' else med
        for i, ((x, sr), l) in enumerate(zip(xs, L), 1):
            y = to_lufs(x, sr, target, -1.3)
            enc(f'sfx/fs_{fam}_{i}', y, sr, '96k')


# ---------------------------------------------------------------- phone-audible lows
def harmonics(x, sr, lo, hi, drive, mix):
    """saturate the lows (odd + even harmonics), keep lo..hi Hz, add to the dry sound"""
    pk = np.abs(x).max()
    s = np.tanh(drive * x / pk) + 0.35 * (np.tanh(drive * x / pk) ** 2 - np.mean(np.tanh(drive * x / pk) ** 2, 0))
    s = filt(s, 'band', [lo, hi], sr, 2)
    s = s / (np.sqrt((s ** 2).mean()) + 1e-12) * np.sqrt((x ** 2).mean())
    return x + s * mix


def phone_lufs(x, sr):
    return lufs(filt(x, 'high', 550, sr, 4), sr)


def peaks():
    """untouched files whose true peak is a hair over -1 dBTP (review S3): a fraction of a dB down"""
    for rel in ['sfx/goat_3', 'sfx/splash']:
        x, sr = orig(rel); enc(rel, x * db(-1.4 - tp(x) if tp(x) > -1.4 else 0), sr, '96k')


def boom():
    x, sr = orig('sfx/boom')
    t = np.arange(len(x)) / sr
    knock = filt(R.standard_normal((len(x), 2)), "band", [300, 2000], sr) * np.exp(-t * 28)[:, None] * 0.5   # short body/transient
    y = harmonics(x, sr, 350, 1600, 6.0, 1.2) + knock * np.abs(x).max() * 1.5
    a = int(0.002 * sr); y[:a] *= np.linspace(0, 1, a)[:, None]
    y = to_lufs(y, sr, lufs(x, sr) + 1.0, -1.3)
    print('boom phone-band LUFS %.1f -> %.1f' % (phone_lufs(x, sr), phone_lufs(y, sr)))
    enc('sfx/boom', y, sr, '128k')


def thunder_far():
    x, sr = orig('sfx/thunder_far')
    ab = np.abs(x).max(1); end = np.where(ab > 10 ** (-60 / 20))[0][-1] + int(0.25 * sr)
    x = x[:end].copy(); f = int(0.2 * sr); x[-f:] *= np.linspace(1, 0, f)[:, None]
    lowpart = filt(x, 'low', 400, sr)
    y = harmonics(lowpart, sr, 450, 3000, 5.0, 1.5) - lowpart + x
    y = to_lufs(y, sr, lufs(x, sr), -1.3)
    print('thunder_far phone-band LUFS %.1f -> %.1f' % (phone_lufs(x, sr), phone_lufs(y, sr)))
    enc('sfx/thunder_far', y, sr, '128k')


# ---------------------------------------------------------------- lightning crack
def crack():
    sr = 44100; n = int(1.8 * sr); t = np.arange(n) / sr; y = np.zeros((n, 2))
    tc, _ = orig('sfx/thunder_close')
    t0 = 0.045   # main return stroke after the stepped-leader ticks
    for k in range(6):   # leader: short broadband ticks, getting louder, across the stereo field
        at = 0.004 + k * 0.006 + R.uniform(-0.0015, 0.0015); L = int(R.uniform(0.0008, 0.0025) * sr); a = int(at * sr)
        g = R.standard_normal((L, 2)) * np.hanning(L)[:, None] * (0.006 + 0.004 * k) * np.array([1 - 0.5 * R.random(), 1 - 0.5 * R.random()])
        y[a:a + L] += g
    s = t - t0; on = (s >= 0)
    main = R.standard_normal((n, 2)) * (np.exp(-np.clip(s, 0, None) * 30) * on)[:, None]                     # the crack
    tear = np.zeros(n)                                                                                      # tearing: dense random impulses decaying over ~0.35 s
    for at in t0 + np.cumsum(R.exponential(1 / 900, 600)):
        if at > t0 + 0.5: break
        i = int(at * sr); tear[i] += R.uniform(.3, 1) * np.exp(-(at - t0) * 9) * R.choice([-1, 1])
    tear = fftconvolve(tear, np.exp(-np.arange(int(.0015 * sr)) / (.0004 * sr)))[:n]
    tear = np.stack([tear, np.roll(tear, 37)], 1)
    sizzle = filt(R.standard_normal((n, 2)), 'high', 2500, sr) * (np.exp(-np.clip(s, 0, None) * 5) * on)[:, None] * 0.25
    hi = filt(main * 1.0 + tear * 1.4 + sizzle, 'high', 300, sr)
    body = np.zeros((n, 2)); m = min(n - int(t0 * sr), len(tc)); seg = tc[:m].copy()                  # low weight: thunder_close's own onset
    seg *= np.exp(-np.arange(m) / sr * 2.2)[:, None]; seg[-int(.2 * sr):] *= np.linspace(1, 0, int(.2 * sr))[:, None]
    body[int(t0 * sr):int(t0 * sr) + m] = filt(seg, 'low', 900, sr) * 0.6
    dry = hi + body
    # a short outdoor slap: 2 echoes off hills
    for dt, g in ((0.11, .25), (0.23, .15)):
        k = int(dt * sr); dry[k:] += filt(dry[:-k], 'low', 4000, sr) * g
    a = int(0.003 * sr); dry[:a] *= np.linspace(0, 1, a)[:, None]
    f = int(.05 * sr); dry[-f:] *= np.linspace(1, 0, f)[:, None]
    tcl = lufs(tc, sr)
    y = to_lufs(dry, sr, tcl + 0.5, -1.3)   # +0.5: the mp3 encode's 16 kHz low-pass takes ~1 LU off this bright sound
    print('thunder_close %.1f LUFS; crack %.1f LUFS' % (tcl, lufs(y, sr)))
    enc('sfx/lightning_crack', y, sr, '128k')


if __name__ == '__main__':
    jobs = dict(music=music, beds=beds, storm=storm, tram=tram, hold=hold, echo=echo, steps=steps, boom=boom, peaks=peaks, thunder_far=thunder_far, crack=crack)
    for a in (sys.argv[1:] or ['all']):
        for k, fn in jobs.items():
            if a in ('all', k): fn()
