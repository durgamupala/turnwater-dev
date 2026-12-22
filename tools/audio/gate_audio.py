#!/usr/bin/env python3
"""Audio release gate: run before every build that touches game/public/audio, CREDITS.json or the audio code.

  python3 tools/audio/gate_audio.py          (needs ffmpeg, numpy, scipy, pyloudnorm; exit 1 on any failure)

Checks every mp3 under game/public/audio:
  - true peak (4x oversampled) <= -1.0 dBTP
  - integrated loudness inside the folder's window (music -18, ambience -24, sfx a wide sanity window)
  - loops, with the list and loop points read from the code (audio.ts MUSIC_LEN / LOOP_PRE / XF, sample-exact Beds in audio.ts,
    audio.bed(...) ids in scene.ts), simulated the way audio.ts plays them:
      sample-exact loops (music, power_hold_loop): sample jump at the wrap vs the file's own continuation (in units of the local
      p99.9 step), click energy (>5 kHz, 2 ms) at the wrap vs the median around it, 100 ms RMS step
      chained beds (2 s overlap): RMS of 0.5 s windows across the overlap vs the bed's own body level, sample jump where copies start/end
  - credits: every CC BY entry of CREDITS.json (author, title, link, licence) is in the in-game Credits source
    (src/ui/credits_audio.ts, generated, not stale, inserted by shell.ts openCredits) and in CREDITS.md
"""
import glob, html, json, os, re, subprocess, sys
import numpy as np
import pyloudnorm as pyln
from scipy.signal import resample_poly, butter, sosfilt
from scipy.ndimage import uniform_filter1d

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUD = os.path.join(ROOT, 'game/public/audio')
SRC = os.path.join(ROOT, 'game/src')
TP_MAX = -1.0
LUFS_WIN = {'music': (-20.0, -16.0), 'amb': (-26.0, -22.0), 'sfx': (-32.0, -10.0)}
EXACT = dict(jump_ratio=0.5, hf_ratio=3.0, rms_step_db=6.0)       # sample-exact loops
CHAIN = dict(level_db=3.0, spread_pad_db=1.5, jump_ratio=1.5)    # chained beds

fails = []


def fail(msg):
    fails.append(msg); print('FAIL', msg)


def dec(p):
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', p]))['streams'][0]
    ch, sr = int(j['channels']), int(j['sample_rate'])
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-acodec', 'pcm_f32le', '-'])
    return np.frombuffer(raw, np.float32).reshape(-1, ch).astype(np.float64), sr


def lufs(x, sr):
    if len(x) < sr * 0.4: x = np.vstack([x, np.zeros((int(sr * 0.5), x.shape[1]))])
    return pyln.Meter(sr).integrated_loudness(x)


def tp(x):
    return 20 * np.log10(max(np.abs(resample_poly(x[:, c], 4, 1)).max() for c in range(x.shape[1])) + 1e-12)


def dbr(v): return 20 * np.log10(max(float(v), 1e-12))


def code_loops():
    a = open(os.path.join(SRC, 'audio/audio.ts'), encoding='utf-8').read()
    s = open(os.path.join(SRC, 'audio/scene.ts'), encoding='utf-8').read()
    ml = dict((k, float(v)) for k, v in re.findall(r'(\w+):\s*([\d.]+)', re.search(r'const MUSIC_LEN[^{]*\{([^}]*)\}', a).group(1)))
    m = re.search(r'const LOOP_PRE = ([\d.]+)', a); pre = float(m.group(1)) if m else 0.0   # branches without LOOP_PRE loop from the first sound
    xf = float(re.search(r'const XF = ([\d.]+)', a).group(1))
    exact = {'music/' + k: v for k, v in ml.items()}
    chain = {}
    for path, xfa, ln in re.findall(r"new Bed\(this, '\w+', '([\w/]+)', '\w+', ([\d.]+)(?:, ([\d.]+))?\)", a):
        if float(xfa) == 0: exact[path] = float(ln)
        else: chain[path] = float(xfa)
    for bid in set(re.findall(r"audio\.bed\('(\w+)'", s)):
        chain.setdefault('amb/' + bid, xf)
    return exact, chain, pre


def seam_exact(x, sr, ln, pre):
    """the loop as audio.ts plays it: first sound (decoder delay) + pre .. + ln"""
    i = int(np.argmax(np.abs(x[:, 0]) >= 1e-4)); s = i + int(round(pre * sr)); e = s + int(round(ln * sr))
    if e > len(x): return dict(err=f'loop end {e / sr:.3f}s past file end {len(x) / sr:.3f}s')
    N = int(0.1 * sr)
    y = np.vstack([x[e - N:e], x[s:s + N]])                                     # what is heard around the wrap
    d1 = np.abs(np.diff(y, axis=0)); ref1 = np.percentile(np.delete(d1, N - 1, 0), 99.9) + 1e-6
    jump = float(np.abs(x[s] - x[e]).max()) if e < len(x) else float(d1[N - 1].max())   # step vs the natural continuation (post-roll)
    h = sosfilt(butter(4, 5000, 'high', fs=sr, output='sos'), y.mean(1)); w = int(0.002 * sr)   # click = HF burst at the join
    en = np.array([(h[j:j + w] ** 2).sum() for j in range(0, 2 * N - w, w // 2)]); c = (N - w // 2) // (w // 2)
    hf = en[c - 1:c + 2].max() / (np.median(np.delete(en, range(c - 2, c + 3))) + 1e-15)
    v = int(0.1 * sr); step = dbr(np.sqrt((x[s:s + v] ** 2).mean())) - dbr(np.sqrt((x[e - v:e] ** 2).mean()))
    return dict(jump=round(jump, 4), jump_ratio=round(jump / ref1, 2), hf_ratio=round(float(hf), 2), rms_step_db=round(step, 1))


def seam_chain(x, sr, xf):
    m = x.mean(1); n = int(xf * sr); hop = len(m) - n
    y = np.zeros(hop + len(m)); y[:len(m)] += m; y[hop:] += m
    w = int(0.5 * sr)
    body = m[n:len(m) - n]; bw = np.sqrt(uniform_filter1d(body ** 2, w)[w // 2::w // 2])
    bdb = 20 * np.log10(bw + 1e-12); med = np.median(bdb); p5, p95 = np.percentile(bdb, 5), np.percentile(bdb, 95)
    ov = y[hop:hop + n]; ow = 20 * np.log10(np.sqrt(uniform_filter1d(ov ** 2, w)[w // 2:n - w // 2 + 1:w // 4]) + 1e-12)
    lo, hi = float(ow.min() - med), float(ow.max() - med)
    k = int(0.005 * sr)   # where a copy starts (hop) and where one ends (len): the only places a step can be
    edge = max(np.abs(np.diff(y[hop - k:hop + k])).max(), np.abs(np.diff(y[len(m) - k:len(m) + k])).max())
    jr = edge / (np.percentile(np.abs(np.diff(body)), 99.9) + 1e-9)
    return dict(seam_lo_db=round(lo, 1), seam_hi_db=round(hi, 1), mean_db=round(float(20 * np.log10(np.sqrt((ov ** 2).mean()) + 1e-12) - med), 1),
                body_p5=round(float(p5 - med), 1), body_p95=round(float(p95 - med), 1), jump_ratio=round(float(jr), 2), period_s=round(hop / sr, 1))


def credits():
    d = json.load(open(os.path.join(AUD, 'CREDITS.json'), encoding='utf-8'))
    if not os.path.exists(os.path.join(SRC, 'ui/credits_audio.ts')):   # branch before the generated in-game credits: check CREDITS.md only
        print('credits: NOTE src/ui/credits_audio.ts not on this branch; CC BY entries checked against CREDITS.md only')
        md = open(os.path.join(AUD, 'CREDITS.md'), encoding='utf-8').read()
        for x in d['third_party']:
            if 'CC BY' in x['licence'].upper().replace('-', ' '):
                for key in ('author', 'title', 'source_url', 'licence'):
                    if x[key] not in md: fail(f'credits: CC BY {key} "{x[key]}" not in CREDITS.md')
        return
    ts = open(os.path.join(SRC, 'ui/credits_audio.ts'), encoding='utf-8').read()
    sh = open(os.path.join(SRC, 'ui/shell.ts'), encoding='utf-8').read()
    md = open(os.path.join(AUD, 'CREDITS.md'), encoding='utf-8').read()
    oc = sh[sh.index('function openCredits'):]; oc = oc[:oc.index('\n}\n')]
    if '${AUDIO_CREDITS_HTML}' not in oc or "from './credits_audio'" not in sh: fail('credits: openCredits() does not insert AUDIO_CREDITS_HTML')
    if re.search(r'OpenGameArt\.org, CC0', oc): fail('credits: openCredits() still claims all effects are CC0')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/audio/gen_credits.py'), '--check'])
    if r.returncode: fail('credits: src/ui/credits_audio.ts is stale (run tools/audio/gen_credits.py)')
    n = 0
    for x in d['third_party']:
        if 'CC BY' not in x['licence'].upper().replace('-', ' '): continue
        n += 1
        for key in ('author', 'title', 'source_url', 'licence', 'licence_url'):
            v = x[key]
            if v not in ts and html.escape(v, quote=True) not in ts and json.dumps(html.escape(v, quote=True))[1:-1] not in ts:
                fail(f'credits: CC BY {key} "{v}" ({x["file"]}) not in the in-game credits')
        for key in ('author', 'title', 'source_url', 'licence'):
            if x[key] not in md: fail(f'credits: CC BY {key} "{x[key]}" not in CREDITS.md')
    print(f'credits: {n} CC BY entries checked against src/ui/credits_audio.ts, shell.ts openCredits, CREDITS.md')


def main():
    exact, chain, pre = code_loops()
    rows = []
    for p in sorted(glob.glob(AUD + '/*/*.mp3')):
        rel = os.path.relpath(p, AUD)[:-4]; folder = rel.split('/')[0]
        x, sr = dec(p); L = lufs(x, sr); T = tp(x); r = dict(file=rel, lufs=round(L, 1), tp=round(T, 2))
        if T > TP_MAX: fail(f'{rel}: true peak {T:.2f} dBTP > {TP_MAX}')
        lo, hi = LUFS_WIN[folder]
        if not lo <= L <= hi: fail(f'{rel}: {L:.1f} LUFS outside {folder} window [{lo}, {hi}]')
        if rel in exact:
            q = seam_exact(x, sr, exact[rel], pre); r.update(loop='exact', **q)
            if 'err' in q: fail(f'{rel}: {q["err"]}')
            else:
                for k, lim in EXACT.items():
                    if abs(q[k]) > lim: fail(f'{rel}: seam {k} {q[k]} > {lim}')
        elif rel in chain:
            q = seam_chain(x, sr, chain[rel]); r.update(loop=f'chain {chain[rel]}s', **q)
            if abs(q['mean_db']) > CHAIN['level_db']: fail(f'{rel}: overlap level {q["mean_db"]} dB vs body median (> {CHAIN["level_db"]})')
            if q['seam_lo_db'] < q['body_p5'] - CHAIN['spread_pad_db'] or q['seam_hi_db'] > q['body_p95'] + CHAIN['spread_pad_db']:
                fail(f'{rel}: overlap windows {q["seam_lo_db"]}..{q["seam_hi_db"]} dB outside body p5..p95 {q["body_p5"]}..{q["body_p95"]} (+-{CHAIN["spread_pad_db"]})')
            if q['jump_ratio'] > CHAIN['jump_ratio']: fail(f'{rel}: overlap sample jump {q["jump_ratio"]}x body p99.9')
        rows.append(r); print(json.dumps(r), flush=True)
    for k in list(exact) + list(chain):
        if not os.path.exists(os.path.join(AUD, k + '.mp3')): fail(f'{k}: looped in code but no file')
    credits()
    print(f'\n{len(rows)} files, {len(exact)} sample-exact loops, {len(chain)} chained beds: ' + ('PASS' if not fails else f'{len(fails)} FAILURES'))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
