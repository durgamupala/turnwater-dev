"""Chatterbox Multilingual on a graphics card: say_cb_gpu.py JOBS.json ME OF   (several side by side, each takes every OF-th job)"""
import sys, os, json, time, torch, torchaudio as ta
from safetensors.torch import load_file
from chatterbox.mtl_tts import ChatterboxMultilingualTTS as C
from chatterbox.models.t3.inference.alignment_stream_analyzer import AlignmentStreamAnalyzer as A
me, of = int(sys.argv[2]), int(sys.argv[3]); J = [j for j in json.load(open(sys.argv[1]))[me::of] if not os.path.exists(j['out'])]; torch.set_num_threads(2)
m = C.from_local('/tmp/vox/m', 'cuda'); m.t3.load_state_dict(load_file('/tmp/vox/m/t3_mtl23ls_v3.safetensors')); m.t3.to('cuda').eval(); look = A.step
def step(self, logits, *a, **k):
    try: return look(self, logits, *a, **k)
    except IndexError: return logits
A.step = step; most = 1000; t3 = m.t3.inference; m.t3.inference = lambda *a, **k: t3(*a, **{**k, 'max_new_tokens': most}); ref = None; J.sort(key=lambda j: (j['out'][-5], j['ref'])); print('loaded', len(J), flush=True)
for j in J:
    try:
        t = time.time(); torch.manual_seed(j['seed'])
        if ref != j['ref']: m.prepare_conditionals(j['ref'], exaggeration=j['ex']); ref = j['ref']
        most = int(50 + len(j['text'].encode()) * {'ar': 1.7, 'zh': 2.4}.get(j['lang'], 3)); w = m.generate(j['text'], j['lang'], exaggeration=j['ex'], cfg_weight=j['cfg'], temperature=j['temp'])
        ta.save(j['out'] + '.tmp.wav', w.cpu(), m.sr); os.rename(j['out'] + '.tmp.wav', j['out']); print('took', round(time.time() - t, 1), j['out'], flush=True)
    except Exception as e: print('BAD', j['out'], repr(e)[:200], flush=True)
