"""makes spoken orders for the test only (never for teaching): every new wording and one known short one of each act, by two machine voices a language"""
import sys, os, json, random, wave, numpy as np
from piper import PiperVoice, SynthesisConfig
random.seed(3); E = '/home/user/ear/'; J = []; V = {r.split()[0]: r.split()[1:] for r in open('/home/user/piper/voices.txt')}
os.makedirs(E + 'test/wav', exist_ok=True); L = sys.argv[1:] or list(V)
for l in L:
    new = [r.rstrip('\n').split('|') for r in open(E + 'test/new.txt', encoding='utf8') if r.startswith(l + '|')]; known = [r.rstrip('\n').split(': ') for r in open(E + f'say/{l}.txt', encoding='utf8')]
    vs = [PiperVoice.load(f'/home/user/piper/m/{os.path.basename(v)}.onnx') for v in V[l] if os.path.exists(f'/home/user/piper/m/{os.path.basename(v)}.onnx.json')]; n = 0
    for kind, act, text in [('new', a, t) for _, a, t in new] + [('known', a, random.choice(p.split(' | '))) for a, p in known]:
        v = vs[n % len(vs)]; ns = v.config.num_speakers; c = SynthesisConfig(speaker_id=random.randrange(ns) if ns > 1 else None, length_scale=random.choice([.85, 1, 1.15]))
        x = np.concatenate([a.audio_float_array for a in v.synthesize(text, c)]); r = v.config.sample_rate; i = np.arange(0, len(x) - 1, r / 16000); x = np.interp(i, np.arange(len(x)), np.convolve(x, np.ones(1), 'same')).astype('<f4')
        x = np.concatenate([np.random.normal(0, .0008, 4800), x * .5, np.random.normal(0, .0008, 6400)]).astype('<f4'); f = f'{l}_{n:03d}.f32'; x.tofile(E + 'test/wav/' + f); J.append([f, l, kind, act, text]); n += 1
json.dump(J, open(E + 'test/jobs.json', 'w'), ensure_ascii=False); print(len(J))
