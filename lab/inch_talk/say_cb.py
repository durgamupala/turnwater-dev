"""Speaks lines with Chatterbox Multilingual (MIT): say_cb.py JOBS.json  [{lang, ref, text, out, ex, cfg, temp, seed}]; a line whose file is there is passed over."""
import sys, os, json, time, gc, ctypes
# every line has another length: without these the memory of old shapes is kept until none is left
os.environ.setdefault('ONEDNN_PRIMITIVE_CACHE_CAPACITY', '48'); os.environ.setdefault('LRU_CACHE_CAPACITY', '48')
if all(os.path.exists(j['out']) for j in json.load(open(sys.argv[1]))): sys.exit()  # nothing to say, nothing to load
import torch, torchaudio as ta
from safetensors.torch import load_file
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
torch.set_num_threads(1); M = '/tmp/vox/m'
m = ChatterboxMultilingualTTS.from_local(M, 'cpu')
if os.environ.get('V3', '1') == '1': s = load_file(M + '/t3_mtl23ls_v3.safetensors'); m.t3.load_state_dict(s); m.t3.eval()
# half precision only where the processor is made for it (avx512_bf16 or amx in lscpu): 15 s a line instead of 36, the same voice. Elsewhere it is slower
half = lambda f: lambda *a, **k: whole(run(f, a, k))
def run(f, a, k):
    with torch.autocast('cpu', torch.bfloat16): return f(*a, **k)
whole = lambda r: tuple(whole(x) for x in r) if isinstance(r, tuple) else r.float() if torch.is_tensor(r) and r.is_floating_point() else r
if os.environ.get('HALF', str(int('bf16' in open('/proc/cpuinfo').read()))) == '1': m.t3.inference = half(m.t3.inference); m.s3gen.flow.inference = half(m.s3gen.flow.inference)
# twice as fast again: whole numbers in the big network, five seconds of the sample for the sound of the voice, eight steps in place of ten
if os.environ.get('FAST', '1') == '1':
    if os.environ.get('INT8', '0') == '1': torch.ao.quantization.quantize_dynamic(m.t3.tfmr, {torch.nn.Linear}, torch.qint8, inplace=True)   # only English stays clear with it, Arabic turned to mumbling
    ChatterboxMultilingualTTS.DEC_COND_LEN = 5 * 24000; was = m.s3gen.inference; m.s3gen.inference = lambda *a, **k: was(*a, **{**k, 'n_cfm_timesteps': 8})
# a word as short as No. trips the watcher that looks for repeats: then it goes on without it
from chatterbox.models.t3.inference.alignment_stream_analyzer import AlignmentStreamAnalyzer as A; look = A.step
def step(self, logits, *a, **k):
    try: return look(self, logits, *a, **k)
    except IndexError: return logits
A.step = step
most = 1000; t3 = m.t3.inference; m.t3.inference = lambda *a, **k: t3(*a, **{**k, 'max_new_tokens': most})
ref = None; J = [j for j in json.load(open(sys.argv[1])) if not os.path.exists(j['out'])]
# two at a time from one copy in memory: each takes every second line
P = int(os.environ.get('P', 2)); me = 0
for i in range(1, P):
    if os.fork() == 0: me = i; break
torch.set_num_threads(int(os.environ.get('N', 2)))
for j in J[me::P]:
    t = time.time(); torch.manual_seed(j.get('seed', 1))
    if ref != j['ref']: ref = j['ref']; m.prepare_conditionals(ref, exaggeration=j.get('ex', .5))
    most = int(50 + len(j['text'].encode()) * {'hi': 1.2, 'ar': 1.7, 'zh': 2.4}.get(j['lang'], 3))   # 25 a second: when it mumbles on it is stopped
    w = m.generate(j['text'], j['lang'], exaggeration=j.get('ex', .5), cfg_weight=j.get('cfg', .4), temperature=j.get('temp', .7))
    ta.save(j['out'] + '.tmp.wav', w, m.sr); os.rename(j['out'] + '.tmp.wav', j['out']); print(j['out'], round(w.shape[1] / m.sr, 2), 's took', round(time.time() - t), flush=True); del w; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
if me: os._exit(0)
for _ in range(1, P): os.wait()
