"""The ear: the listening half of Whisper tiny (Apache 2.0), its writing half thrown away and replaced by one layer that writes sounds."""
import torch, torch.nn as nn, torch.nn.functional as F
from sounds import LANGS, LETTERS
class Block(nn.Module):
    def __init__(s, d=384, h=6):
        super().__init__(); s.h = h; s.q = nn.Linear(d, d); s.k = nn.Linear(d, d, bias=False); s.v = nn.Linear(d, d); s.o = nn.Linear(d, d); s.n1 = nn.LayerNorm(d); s.n2 = nn.LayerNorm(d); s.a = nn.Linear(d, 4 * d); s.b = nn.Linear(4 * d, d)
    def forward(s, x, mask):
        B, T, D = x.shape; y = s.n1(x); f = lambda z: z.view(B, T, s.h, -1).transpose(1, 2)
        y = F.scaled_dot_product_attention(f(s.q(y)), f(s.k(y)), f(s.v(y)), attn_mask=mask); x = x + s.o(y.transpose(1, 2).reshape(B, T, D))
        return x + s.b(F.gelu(s.a(s.n2(x))))
class Ear(nn.Module):
    def __init__(s, d=384, layers=4):
        super().__init__(); s.c1 = nn.Conv1d(80, d, 3, padding=1); s.c2 = nn.Conv1d(d, d, 3, stride=2, padding=1); s.pos = nn.Parameter(torch.zeros(1500, d), requires_grad=False)
        s.layers = nn.ModuleList(Block(d) for _ in range(layers)); s.ln = nn.LayerNorm(d); s.lang = nn.Embedding(len(LANGS) + 1, d); nn.init.zeros_(s.lang.weight)
        s.out = nn.Linear(d, len(LETTERS) + 1); s.lid = nn.Linear(d, len(LANGS))
    def forward(s, m, n, lang):
        """m: batch x 80 x frames, n: frames of each, lang: 0..11, 12 = not told"""
        x = F.gelu(s.c2(F.gelu(s.c1(m)))).transpose(1, 2); T = x.shape[1]; n2 = (n + 1) // 2
        ok = torch.arange(T)[None] < n2[:, None]; mask = None if bool(ok.all()) else ok[:, None, None, :]
        x = x + s.pos[:T]; mid = None
        x = x + s.lang(lang)[:, None]
        for l in s.layers: x = l(x, mask)
        x = s.ln(x); p = (x * ok[..., None]).sum(1) / n2[:, None]
        return s.out(x), n2, s.lid(p)
def whisper():
    from transformers import WhisperModel
    w = WhisperModel.from_pretrained('openai/whisper-tiny').encoder.state_dict(); m = Ear(); d = {}
    for k, v in w.items():
        k = k.replace('conv1.', 'c1.').replace('conv2.', 'c2.').replace('embed_positions.weight', 'pos').replace('self_attn.q_proj', 'q').replace('self_attn.k_proj', 'k').replace('self_attn.v_proj', 'v').replace('self_attn.out_proj', 'o').replace('self_attn_layer_norm', 'n1').replace('final_layer_norm', 'n2').replace('fc1', 'a').replace('fc2', 'b')
        if k.startswith('layer_norm'): k = k.replace('layer_norm', 'ln')
        d[k] = v
    r = m.load_state_dict(d, strict=False); assert not r.unexpected_keys and all(k.split('.')[0] in ('lang', 'out', 'lid') for k in r.missing_keys), r; return m
