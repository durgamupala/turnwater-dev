# Cuts the trailer: python3 lab/front/cut.py EDIT.json SHOTS_DIR OUT.mp4 [--silent] [--still t,t,...]   EDIT: {"clips":[{"shot","from","len"}], "words":[[t,len,text,size?]], "music":[[from,len]], "title":t}
import sys, json, glob, os, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ed, shots, out = sys.argv[1:4]; E = json.load(open(ed)); H = os.path.dirname(os.path.abspath(__file__)); PUB = H + '/../../public/'; FPS = 30; W, HH = 1280, 720; SR = 48000
total = sum(c['len'] for c in E['clips']); N = round(total * FPS); font = lambda s, b='Regular': ImageFont.truetype(f'/usr/share/fonts/truetype/liberation/LiberationSerif-{b}.ttf', s)
def words(text, size, track=0, y=0.5):
    f = font(size); im = Image.new('L', (W, HH), 0); d = ImageDraw.Draw(im); lines = text.split('\n'); lh = size * 1.3; y0 = HH * y - lh * len(lines) / 2
    for i, l in enumerate(lines):
        w = sum(d.textlength(c, f) + track for c in l) - track if track else d.textlength(l, f); x = (W - w) / 2
        if track:
            for c in l: d.text((x, y0 + i * lh), c, 255, f); x += d.textlength(c, f) + track
        else: d.text((x, y0 + i * lh), l, 255, f)
    sh = np.asarray(im.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255; return np.asarray(im, np.float32)[..., None] / 255, np.clip(sh * 1.9, 0, 0.72)[..., None]
def sign(f): a = np.asarray(Image.open(f'{H}/{f}').convert('RGBA'), np.float32); return a[..., 3:] / 255, np.zeros((HH, W, 1), np.float32), a[..., :3]   # a picture laid over the film
WD = [(w[0], w[1], *sign(w[2])) if w[2].endswith('.png') else (w[0], w[1], *words(w[2], w[3] if len(w) > 3 else 54, w[4] if len(w) > 4 else 0, w[5] if len(w) > 5 else 0.8), np.array([246, 240, 228], np.float32)) for w in E['words']]
at = []; t = 0
for c in E['clips']: at.append((t, c)); t += c['len']
def frame(i):
    t = i / FPS; k = max(j for j, (a, _) in enumerate(at) if a <= t + 1e-6); a, c = at[k]; u = t - a
    if c['shot']:
        fs = files(c['shot']); n = round((c['from'] + u * c.get('speed', 1)) * FPS); im = np.asarray(Image.open(fs[min(n, len(fs) - 1)]).convert('RGB'), np.float32)
    else: im = np.zeros((HH, W, 3), np.float32)
    if c.get('in'): im = im * min(1, u / c['in'])
    if c.get('out'): im = im * min(1, max(0, (c['len'] - u) / c['out']))
    for (s, l, tx, sh, ink) in WD:
        if s <= t < s + l:
            q = min(1, (t - s) / 0.35, (s + l - t) / 0.35); im = im * (1 - sh * q) ; im = im * (1 - tx * q) + ink * tx * q
    return im.clip(0, 255).astype(np.uint8)
_f = {}
def files(s):
    if s not in _f: _f[s] = sorted(glob.glob(f'{shots}/{s}/*.jpg')); assert _f[s], s
    return _f[s]
for c in E['clips']:
    if c['shot']: n = len(files(c['shot'])) / FPS; assert c['from'] + c['len'] * c.get('speed', 1) <= n + 0.05, (c, n)
if '--still' in sys.argv:
    for s in sys.argv[sys.argv.index('--still') + 1].split(','): Image.fromarray(frame(round(float(s) * FPS))).save(f'{out}_{s}.jpg', quality=90)
    sys.exit()
def load(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, np.float32).reshape(-1, 2).copy()
if '--silent' not in sys.argv:
    M = int(total * SR); mus = np.zeros((M + SR * 4, 2), np.float32); theme = None if E.get('score') else load(PUB + 'audio/music/theme.mp3'); p = 0; X = int(0.05 * SR)
    if E.get('score'): s = load(E['score'] if os.path.isabs(E['score']) else H + '/' + E['score'])[:len(mus)]; mus[:len(s)] += s
    for f, l, g_ in [] if E.get('score') else E['music']:
        a = int(f * SR); n = int(l * SR); s = theme[a:a + n + X] * g_; r = np.linspace(0, 1, X)[:, None]
        if p: s[:X] *= r
        s[-X:] *= r[::-1]; q = int(p * SR); s = s[:len(mus) - q]; mus[q:q + len(s)] += s; p += l
    fx = np.zeros_like(mus); rng = np.random.default_rng(3); cache = {}; left = {}  # every recording of a kind is used once before any comes again
    LIKE = {'shout': ('heave', 1, 1), 'far': ('musket', .35, .72), 'push': ('heave', .7, 1), 'hush': ('whoosh', .45, .8), 'whiff': ('whoosh', .6, 1.2), 'thud': ('earth', .9, .85), 'thump': ('earth', .8, .65), 'blast': ('cannon', .8, 1), 'bang': ('cannon', .6, 1.3), 'thunder': ('rumble', 1, .7), 'water': ('splash', .7, .9), 'clank': ('metal', 1, .9), 'stone': ('bricks', 1, 1)}
    for a, c in at:
        ev = ([] if not c['shot'] or c.get('mute') else json.load(open(f"{shots}/{c['shot']}.json"))) ; add = [[c['from'] + x[0], x[1], x[2], 0, 0, x[3] if len(x) > 3 else 1, 0] for x in c.get('snd', [])]; fade = 0.12
        for (ts, pool, vol, d, pan, rate, after), mine in [(e, 0) for e in ev] + [(e, 1) for e in add]:
            u = ts + after - c['from']
            if u < -0.6 or u > c['len']: continue
            l = LIKE.get(pool, (pool, 1, 1)); fs = sorted(glob.glob(PUB + f'next/arms_sfx/{l[0]}_*.mp3'))
            if not fs: continue
            fn = (left.setdefault(l[0], []) or left[l[0]].extend(rng.permutation(fs)) or left[l[0]]).pop() if True else fs[0]; k = (fn, round(rate * l[2], 2))
            if k not in cache:
                b = load(fn); idx = np.arange(0, len(b) - 1, k[1]); cache[k] = b[idx.astype(int)]
            bed = 0.22 if not mine and pool in ('rumble', 'crowd') else 1; b = cache[k] * bed * vol * l[1] * c.get('gain', 1) / (1 + max(0, d) / 18); pan = max(-1, min(1, pan)) * 0.6; b = b * np.array([math.sqrt((1 - pan) / 2), math.sqrt((1 + pan) / 2)], np.float32) * 1.3
            st = int((a + u) * SR); cut = 0
            if u < 0: cut = int(-u * SR); st = int(a * SR)
            end = int((a + c['len'] + fade * 4) * SR); b = b[cut:cut + max(0, end - st)].copy(); n = min(len(b), int(fade * 3 * SR))
            if len(b) < 50: continue
            if end - st <= len(b) + 1: b[-n:] *= np.linspace(1, 0, n)[:, None]
            b = b[:len(fx) - st]; fx[st:st + len(b)] += b
    for s, pool, vol, rate in E.get('hits', []):
        b = load(PUB + f'next/arms_sfx/{pool}.mp3'); b = b[np.arange(0, len(b) - 1, rate).astype(int)] * vol; st = int(s * SR); b = b[:len(fx) - st]; fx[st:st + len(b)] += b
    fx = np.tanh(fx * 1.1) / 1.1; env = np.abs(fx).max(1); k = int(.05 * SR); env = np.convolve(env, np.ones(k) / k, 'same'); mix = mus * E.get('musicGain', .95) * (1 - 0.35 * np.clip(env * 2.2, 0, 1))[:, None] + fx * E.get('fxGain', .6)
    mix = mix[:M]; n = int(E.get('tail', 2.5) * SR); mix[-n:] *= np.linspace(1, 0, n)[:, None] ** 1.5; mix = np.tanh(mix * 1.15) * 0.88; mix.astype(np.float32).tofile('/tmp/mix.f32')
    print('loudness each 5 s', [round(float(20 * np.log10(np.sqrt((mix[i:i + 5 * SR] ** 2).mean()) + 1e-9))) for i in range(0, M, 5 * SR)], 'peak', round(float(np.abs(mix).max()), 2), 'music', [round(float(20 * np.log10(np.sqrt((mus[i:i + 5 * SR] ** 2).mean()) + 1e-9))) for i in range(0, M, 5 * SR)], 'sounds', [round(float(20 * np.log10(np.sqrt((fx[i:i + 5 * SR] ** 2).mean()) + 1e-9))) for i in range(0, M, 5 * SR)])
    if '--sound' in sys.argv: sys.exit()
args = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{HH}', '-r', str(FPS), '-i', '-']
if '--silent' not in sys.argv: args += ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '/tmp/mix.f32', '-af', f"volume={E.get('gain', 3)}dB,alimiter=limit=0.84:level=false", '-ar', '48000', '-c:a', 'aac', '-b:a', '160k']
args += ['-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', str(E.get('crf', 23)), '-maxrate', '3.3M', '-bufsize', '7M', '-g', '60', '-movflags', '+faststart', out]
p = subprocess.Popen(args, stdin=subprocess.PIPE)
for i in range(N): p.stdin.write(frame(i).tobytes())
p.stdin.close(); assert p.wait() == 0; print(out, round(total, 2), 's', os.path.getsize(out) // 1000, 'kB')
