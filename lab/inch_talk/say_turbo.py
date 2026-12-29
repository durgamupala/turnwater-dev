"""Speaks English lines with Chatterbox Turbo (MIT, English only), several times faster than the many-language one: say_turbo.py JOBS.json, same jobs as say_cb.py. P copies side by side, N threads each."""
import sys, os, json, time, gc, ctypes
os.environ.setdefault('ONEDNN_PRIMITIVE_CACHE_CAPACITY', '48'); os.environ.setdefault('LRU_CACHE_CAPACITY', '48')
if all(os.path.exists(j['out']) for j in json.load(open(sys.argv[1]))): sys.exit()
import torch, torchaudio as ta, soundfile as sf, librosa
import chatterbox.models.t3.t3 as T; T.tqdm = lambda x, **k: x
from chatterbox.tts_turbo import ChatterboxTurboTTS as C
torch.set_num_threads(1); m = C.from_local('/tmp/vox/turbo', os.environ.get('DEV', 'cpu'))
if os.environ.get('INT8', '0') == '1': torch.ao.quantization.quantize_dynamic(m.t3.tfmr, {torch.nn.Linear}, torch.qint8, inplace=True)
C.DEC_COND_LEN = 6 * 24000; gc.collect(); most = 400; inf = m.t3.inference_turbo; m.t3.inference_turbo = lambda *a, **k: inf(*a, **{**k, 'max_gen_len': most})
J = [j for j in json.load(open(sys.argv[1]))[int(os.environ.get('ME', 0))::int(os.environ.get('OF', 1))] if not os.path.exists(j['out'])]; P = int(os.environ.get('P', 2)); me = 0; ref = None; J.sort(key=lambda j: 0)
for i in range(1, P):
    if os.fork() == 0: me = i; break
torch.set_num_threads(int(os.environ.get('N', 2)))
with torch.inference_mode():
    for j in J[me::P]:
        t = time.time(); torch.manual_seed(j.get('seed', 1))
        if os.path.exists(j['out']): continue
        if ref != j['ref']: ref = j['ref']; m.prepare_conditionals(ref)
        most = int(60 + len(j['text']) * 3.2); w = m.generate(j['text'], temperature=j.get('temp', .8)); os.makedirs(os.path.dirname(j['out']), exist_ok=True)
        ta.save(j['out'] + '.tmp.wav', w, m.sr); os.rename(j['out'] + '.tmp.wav', j['out']); print(j['out'], round(w.shape[1] / m.sr, 2), 's took', round(time.time() - t, 1), flush=True); del w; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
if me: os._exit(0)
for _ in range(1, P): os.wait()
