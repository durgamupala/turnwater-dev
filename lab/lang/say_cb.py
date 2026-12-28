"""Speaks lines with Chatterbox Multilingual (MIT): say_cb.py JOBS.json  [{lang, ref, text, out, ex, cfg, temp, seed}]; a line whose file is there is passed over."""
import sys, os, json, time, torch, torchaudio as ta
from safetensors.torch import load_file
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
torch.set_num_threads(int(os.environ.get('N', 2))); M = '/tmp/vox/m'
m = ChatterboxMultilingualTTS.from_local(M, 'cpu')
if os.environ.get('V3', '1') == '1': s = load_file(M + '/t3_mtl23ls_v3.safetensors'); m.t3.load_state_dict(s); m.t3.eval()
ref = None
for j in json.load(open(sys.argv[1])):
    if os.path.exists(j['out']): continue
    t = time.time(); torch.manual_seed(j.get('seed', 1))
    if ref != j['ref']: ref = j['ref']; m.prepare_conditionals(ref, exaggeration=j.get('ex', .5))
    w = m.generate(j['text'], j['lang'], exaggeration=j.get('ex', .5), cfg_weight=j.get('cfg', .4), temperature=j.get('temp', .7))
    ta.save(j['out'] + '.tmp.wav', w, m.sr); os.rename(j['out'] + '.tmp.wav', j['out']); print(j['out'], round(w.shape[1] / m.sr, 2), 's took', round(time.time() - t), flush=True)
