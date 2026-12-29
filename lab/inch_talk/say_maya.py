"""Speaks lines with Maya 2 Native (Apache 2.0) on an ordinary processor: say_maya.py JOBS.json [{lang, ref, ref_text, text, out, seed, voice}].
   Their own engine needs a graphics card; this uses the plain decoder in their scripts/s2_serve_controls.py with the settings of the engine."""
import sys, os, json, time, numpy as np, torch, soundfile as sf
if all(os.path.exists(j['out']) for j in json.load(open(sys.argv[1]))): sys.exit()  # nothing to say, nothing to load
R = '/tmp/vox/mayasrc'; sys.path[:0] = [R, R + '/scripts']
from transformers import MimiModel
from tts.data.packing_v2 import PackerV2
from tts.model.load_s3 import load_model_for_eval
from tts.tokens import AEOS_CLASS
from scripts import s2_serve_controls as S
from maya3.api import Ecapa, load_audio
from maya3.prompt import Voice, V5Builder, NamedSpeakerBuilder
from maya3 import guards as G
torch.set_num_threads(1); BB = '/tmp/vox/maya/backbone'; dt = torch.bfloat16 if os.environ.get('DT', 'f32') == 'bf16' else torch.float32
t = time.time(); m, _ = load_model_for_eval('/tmp/vox/maya', device='cpu', dtype=dt, cfg={'model': {'backbone': BB, 'attn': 'sdpa'}, 'data': {'max_tokens': 8192}}, config=R + '/configs/s3_fresh_v1.yaml', amortize_frac=1.0, require_anchor=True, verbose=False); m.eval()
# whole numbers (int8) make the big network slur its words, so it stays as it is. The small one takes it well: a third faster
for part in os.environ.get('PARTS', 'depth').split(): torch.ao.quantization.quantize_dynamic(getattr(m, part), {torch.nn.Linear}, torch.qint8, inplace=True)
import gc, ctypes; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)  # give back what the big numbers took, or there is no room for two
Q = int(os.environ.get('Q', 16))  # sixteen of the 32 layers of sound, as their own server does: the rest is finer than a phone plays and takes most of the time
packer = PackerV2(m.backbone.tokenizer, m.backbone.token_ids, max_tokens=8192); prior = S.load_prior(R + '/configs/text_frames_prior.json'); dur = G.DurationPrior(); mimi = MimiModel.from_pretrained('/tmp/vox/mimi').eval(); ec = Ecapa('/tmp/vox/ecapa', 'cpu'); print('loaded', round(time.time() - t), flush=True)
voices = {}
@torch.inference_mode()
def voice(j):
    k = j.get('voice') or j['ref'] + j.get('mode', 'icl_spk')
    if k in voices: return voices[k]
    if j.get('voice'): v = Voice(k, 'named', builder=NamedSpeakerBuilder(), meta={'name': k})
    else:
        w = load_audio(j['ref']); codes = mimi.encode(torch.as_tensor(w)[None, None], num_quantizers=32).audio_codes[0].numpy().astype(np.int64); mode = j.get('mode', 'icl_spk')
        v = Voice(k, mode, clips=[] if mode == 'spk' else [{'text': j['ref_text'], 'codes': codes, 'lang': j.get('ref_lang', 'en')}], ecapa=ec(w)); v.prefix = V5Builder().prefix(packer, v)
    v.spk_refs = (v.ecapa if v.ecapa is not None else np.zeros(192, np.float32)).reshape(1, 192).astype(np.float32); use = v.mode in ('spk', 'icl_spk')
    v.mem = m.depth.spk_memory(torch.as_tensor(v.spk_refs)[None].to(next(m.depth.parameters()).dtype), 'ecapa', null_mask=torch.tensor([not use])); v.rmask = torch.ones(1, 1, dtype=torch.bool); voices[k] = v; return v
class Ses(S.ServeSession):
    @torch.inference_mode()
    def say(self, prompt, cap, least, temp=.9, rep=.8):
        h = self._step(prompt); out, H, why = [], 0., 'cap'
        for t in range(cap):
            lg = self.m.backbone.cb0_logits(h).float()[0]; p = lg.softmax(-1); pe = float(p[AEOS_CLASS])
            if t >= least:
                H = 1 - (1 - H) * (1 - pe)
                if int(lg.argmax()) == AEOS_CLASS or pe >= .35 or H >= .6: why = 'end'; break
            q = lg.clone(); q[AEOS_CLASS] = -1e9
            for c in {int(f[0]) for f in out[-12:]}: q[c] -= rep
            q = q / temp; kth = q.topk(64).values[-1]; q[q < kth] = -1e9; c0 = int(torch.multinomial(q.softmax(-1), 1))
            f = S.depth_generate(self.m.depth, h.to(next(self.m.depth.parameters()).dtype), torch.tensor([c0]), self.mem, self.q, .7, 64, 0., self.rmask)[0]; out.append(f); h = self._step(self.m.audio_in.frames(f[None, :], f.shape[0])[None].to(prompt.dtype))
        return torch.stack(out, -1), why
J = [j for j in json.load(open(sys.argv[1])) if not os.path.exists(j['out'])]; P = int(os.environ.get('P', 2)); me = 0
for i in range(1, P):  # as in say_cb.py: several at a time from one copy in memory
    if os.fork() == 0: me = i; break
torch.set_num_threads(int(os.environ.get('N', 2)))
for j in J[me::P]:
    t = time.time(); torch.manual_seed(j.get('seed', 1)); v = voice(j); text = j['text']
    with torch.inference_mode():
        ex = (v.builder or V5Builder()).example(packer, v, text, j['lang']); emb, _ = S.prompt_from_example(ex, m, 'cpu', dt, 32); ef, er = S.expected_frames(prior, j['lang'], len(text)); cap = max(int(ef * .5) + 8, dur.cap_frames(text, j['lang'], 2.2, 1.2))
        codes, why = Ses(m, v.mem, v.rmask, q_serve=Q, device='cpu').say(emb.to(dt), cap, max(4, int(.5 * ef)), j.get('temp', .9)); w = mimi.decode(codes[None].long())[0][0, 0].numpy()
    sf.write(j['out'] + '.tmp.wav', w, 24000); os.rename(j['out'] + '.tmp.wav', j['out']); print(j['out'], round(len(w) / 24000, 2), 's', why, 'took', round(time.time() - t), flush=True); del w, codes, emb, ex; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
if me: os._exit(0)
for _ in range(1, P): os.wait()
