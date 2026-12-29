"""another set of spoken orders, only for setting the numbers of the sense (never counted in the result): known sayings, half of them with small words around them"""
import json, random, os, numpy as np, sys
from piper import PiperVoice, SynthesisConfig
random.seed(11); np.random.seed(11); E = '/home/user/ear/'; V = {r.split()[0]: r.split()[1:] for r in open('/home/user/piper/voices.txt')}; J = []; os.makedirs(E + 'test/tune', exist_ok=True)
AROUND = {'en': ['um {}', '{} please', 'hey {} man', 'I want to {}'], 'ar': ['يلا {}', '{} لو سمحت', 'طيب {} هلق', 'بدي {}'], 'zh': ['那个 {}', '请{}', '你{}吧', '我想{}'], 'es': ['oye {}', '{} por favor', 'pues {} ya', 'quiero que {}'], 'fr': ['euh {}', "{} s'il te plaît", 'bon {} maintenant', 'je veux que tu {}'], 'pt': ['ô {}', '{} por favor', 'então {} logo', 'quero que {}'], 'hi': ['अरे {}', '{} यार', 'ज़रा {} ना', 'भाई {}'], 'bn': ['এই {}', '{} তো', 'একটু {} না', 'ভাই {}'], 'mr': ['अरे {}', '{} ना', 'जरा {} रे', 'आता {}'], 'te': ['ఒరేయ్ {}', '{} రా', 'కొంచెం {} ప్లీజ్', 'ఇప్పుడు {}'], 'ta': ['டேய் {}', '{} டா', 'கொஞ்சம் {} ப்ளீஸ்', 'இப்போ {}'], 'gu': ['અરે {}', '{} ને', 'જરા {} ભાઈ', 'હવે {}']}
for l in sys.argv[1:] or V:
    vs = [PiperVoice.load(f'/home/user/piper/m/{os.path.basename(v)}.onnx') for v in V[l] if os.path.exists(f'/home/user/piper/m/{os.path.basename(v)}.onnx.json')]; n = 0
    for r in open(E + f'say/{l}.txt', encoding='utf8'):
        a, p = r.rstrip('\n').split(': ')
        for k in range(2):
            t = random.choice(p.split(' | ')); t = random.choice(AROUND[l]).format(t) if k else t; v = random.choice(vs); ns = v.config.num_speakers
            x = np.concatenate([q.audio_float_array for q in v.synthesize(t, SynthesisConfig(speaker_id=random.randrange(ns) if ns > 1 else None, length_scale=random.choice([.8, .95, 1.1])))]); i = np.arange(0, len(x) - 1, v.config.sample_rate / 16000); x = np.interp(i, np.arange(len(x)), x)
            x = np.concatenate([np.random.normal(0, .0015, 4800), x * .5 + np.random.normal(0, .0015, len(x)), np.random.normal(0, .0015, 7000)]).astype('<f4'); f = f'tune/{l}_{n:03d}.f32'; x.tofile(E + 'test/' + f); J.append(['../' + f, l, 'around' if k else 'plain', a, t]); n += 1
json.dump(J, open(E + 'test/tune.json', 'w'), ensure_ascii=False); print(len(J))
