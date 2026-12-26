"""Bram's counter top, cutting board, paper and string: python counter.py <work folder> <out folder>
work: q/plank_N.png (pictures.py with counter_pictures.json), cb/ (the scanned board "wooden_cutting_board", Poly Haven, CC0, 2k gltf), near.json (dump_near.cjs: the old pieces with their place in the baked light).
Writes counter.glb (places in the room: x = s, y, z = -w; uv = picture, uv1 = the old piece's place in light_ground.webp), counter_col.png, counter_nor.png (relief in r g, roughness in b)."""
import json, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
W, O = sys.argv[1:3]; rng = np.random.default_rng(7); TW, TH = 4096, 2048
col = np.zeros((TH, TW, 3), np.float32); hgt = np.zeros((TH, TW), np.float32); rough = np.full((TH, TW), .6, np.float32); nrm = np.zeros((TH, TW, 2), np.float32)
def pic(n): return np.asarray(Image.open(n).convert('RGB'), np.float32) / 255
def noise(h, w, sy, sx):
    a = nd.zoom(rng.random((int(h / sy) + 3, int(w / sx) + 3)), (sy, sx), order=3)[:h, :w]; return ((a - a.mean()) / a.std()).astype(np.float32)
# ---- the counter: three walnut boards, each of four pictures laid end to end and blended along the grain
TOP = (0, 1000); EDGE = (1008, 1072); BACK = (1080, 1144); END = (1152, 1216)
PL = {n: pic(f'{W}/q/plank_{n}.png') for n in (1, 5, 6, 7, 8, 9)}
def flat(a):  # the lamp's fall-off and its drift of colour taken out, so that pictures of one wood meet unseen
    return a * np.clip(a.mean((0, 1)) / nd.gaussian_filter(a, (170, 75, 0), mode='nearest'), .5, 2)
def segment(n, h, L, shift, fx, fy, share=.62):
    a = PL[n][40:-40, 110:-110]; w = a.shape[1]; cw = int(w * share); x = int((w - cw) * shift); a = flat(a[:, x:x + cw])
    if fx: a = a[:, ::-1]
    if fy: a = a[::-1]
    a = np.rot90(a); return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((L, h), Image.LANCZOS), np.float32) / 255
def board(h, plan, share=.62):
    n = len(plan); over = 300; L = (TW + over * (n - 1)) // n + 1; out = np.zeros((h, TW, 3), np.float32)
    for i, (k, s, fx, fy) in enumerate(plan):
        a = segment(k, h, L, s, fx, fy, share); a *= (np.array([.098, .058, .036], np.float32) ** (1 / 2.2) / a.mean((0, 1))); x = i * (L - over); m = np.ones((h, L, 1), np.float32)
        if i: r = (np.arange(over) / over)[None] + .22 * noise(h, over, 9, 90); m[:, :over, 0] = np.clip((r - .5) * 3 + .5, 0, 1)
        e = min(TW, x + L); a, m = a[:, :e - x], m[:, :e - x]; out[:, x:e] = out[:, x:e] * (1 - m) + a * m
    return out
B = [(334, [(9, .1, 0, 0), (6, .9, 1, 1), (1, .5, 0, 0), (7, .2, 1, 0), (5, .8, 0, 1), (8, .4, 1, 0)], 1.08), (333, [(8, .8, 0, 1), (5, .3, 0, 0), (9, .9, 1, 1), (6, .1, 0, 0), (1, .2, 1, 1), (7, .7, 0, 0)], .88), (333, [(7, .5, 0, 1), (1, .9, 1, 0), (8, .1, 1, 0), (5, .7, 1, 1), (6, .4, 0, 0), (9, .5, 0, 1)], 1.0)]
y = 0
for h, plan, k in B: col[y:y + h] = board(h, plan) * k; y += h
top = col[:1000]; g = top.mean(2); fine = g - nd.gaussian_filter(g, (3, 12)); hgt[:1000] = fine * 1.6
wear = nd.gaussian_filter(noise(1000, TW, 120, 330), 8); band = np.exp(-((np.arange(1000) / 1000 - .22) / .2) ** 2)[:, None]  # hands and coins: the buyer's side (low rows) is rubbed paler
top *= (1 + .06 * wear + .10 * band * (1 + .3 * wear))[..., None]
rough[:1000] = .56 - .07 * band + .05 * wear + (.5 - g) * .10
def scratch(y, x, a, L, d, bright):
    t = np.linspace(0, 1, int(L)); bend = rng.normal(0, .02) * L; yy = y + np.sin(a) * L * t + bend * t * (1 - t) * 4; xx = x + np.cos(a) * L * t * .8; f = np.minimum(1, 6 * np.minimum(t, 1 - t)) * d
    iy, ix = yy.astype(int), xx.astype(int); ok = (iy > 3) & (iy < 996) & (ix > 2) & (ix < TW - 3); iy, ix, f = iy[ok], ix[ok], f[ok]
    top[iy, ix] *= (1 + bright * f)[:, None]; hgt[iy, ix] -= f * .10
for _ in range(560): c = (rng.normal(1500, 420), rng.normal(480, 190)) if rng.random() < .55 else (rng.random() * TW, rng.random() * 1000); scratch(c[1], c[0], rng.normal(0, .8) if rng.random() < .6 else rng.random() * 6.3, 20 + rng.exponential(70), rng.random() ** 2, .16 if rng.random() < .75 else -.2)
for yy in (334, 667):  # the seams: a hair wide, dirt in them, not perfectly even
    d = np.abs(np.arange(1000)[:, None] - yy - .6 * noise(1, TW, 1, 200)); v = np.exp(-(d / 2.1) ** 2); top *= (1 - .72 * v * (.85 + .15 * noise(1, TW, 1, 60)))[..., None]; hgt[:1000] -= 1.8 * np.exp(-(d / 3.2) ** 2)
yy, xx = np.mgrid[0:1000, 0:TW]
for cy, cx, r, k in ((250, 2830, 41, .13), (620, 760, 46, .10), (180, 1980, 38, .09)):  # rings a cup left
    q = np.hypot(yy - cy, (xx - cx) * 1.236); top *= (1 - k * np.exp(-((q - r) / 2.2) ** 2) * np.clip(.6 + .5 * noise(1000, TW, 40, 40), 0, 1))[..., None]
for (a, b), plan in ((EDGE, [(6, .2, 0, 0), (9, .7, 1, 0), (5, .4, 0, 1), (8, .6, 0, 0)]), (BACK, [(1, .2, 0, 0), (7, .7, 1, 0), (8, .4, 0, 1), (9, .6, 0, 0)])):
    col[a:b] = board(b - a, plan, .2) * .92; e = col[a:b].mean(2); hgt[a:b] = (e - nd.gaussian_filter(e, (2, 12))) * 1.5; rough[a:b] = .55
h, w = END[1] - END[0], 800; q = noise(h, w, 3, 3) * .5 + noise(h, w, 1.5, 1.5) * .5; ring = np.sin((np.hypot(np.mgrid[0:h, 0:w][0] + 150, (np.mgrid[0:h, 0:w][1] % 267 - 133) * .8) + 3 * noise(h, w, 30, 60)) * .75)  # end grain: rings and pores
col[END[0]:END[1], :w] = np.array([.30, .235, .19])[None, None] * (1 + .10 * ring + .09 * q)[..., None]; hgt[END[0]:END[1], :w] = .12 * ring + .08 * q; rough[END[0]:END[1], :w] = .75
lum = col[:1144].mean(2, keepdims=True) + 1e-4; col[:1144] = lum * nd.gaussian_filter(col[:1144] / lum, (5, 14, 0))  # its colour changes slower than its grain: no pink and blue specks once squeezed
# ---- the scanned board: its top and sides, turned to lie along
BX, BY, BW, BH = 0, 1232, 1420, 800
D, R, A = [pic(f'{W}/cb/textures/wooden_cutting_board_{k}_2k.jpg') for k in ('diff', 'nor_gl', 'arm')]; cut = int(.563 * 2048)
def turned(a): return np.asarray(Image.fromarray((np.rot90(a[:, :cut]) * 255).astype(np.uint8)).resize((BW, BH), Image.LANCZOS), np.float32) / 255
col[BY:BY + BH, BX:BX + BW] = (lambda d: (d.mean(2, keepdims=True) * .42 + d * .58) * np.array([.86, .82, .79]))(turned(D)); n = turned(R) * 2 - 1; nrm[BY:BY + BH, BX:BX + BW] = np.stack([n[..., 1], -n[..., 0]], 2); rough[BY:BY + BH, BX:BX + BW] = np.clip(turned(A)[..., 1], .45, .95)  # rot90: old v becomes -u... the relief turns with it
# ---- paper: thin soft wrapping paper, seen from above, and the sides of the pile
PX, PY, PW, PH = 1440, 1232, 760, 680; f = .5 * noise(PH, PW, 2, 7) + .5 * noise(PH, PW, 6, 3) + .8 * noise(PH, PW, 40, 40)
fold = np.zeros((PH, PW), np.float32)
for _ in range(9): a = rng.random() * 6.28; p = rng.random(2) * (PH, PW); d = (np.mgrid[0:PH, 0:PW][0] - p[0]) * np.cos(a) + (np.mgrid[0:PH, 0:PW][1] - p[1]) * np.sin(a) + 5 * noise(PH, PW, 160, 160); fold += rng.normal(0, 1) * np.exp(-np.abs(d) / 5) * np.clip(noise(PH, PW, 200, 200), 0, 1)
col[PY:PY + PH, PX:PX + PW] = np.array([.70, .640, .560])[None, None] * (1 + .008 * f + .03 * fold)[..., None]; hgt[PY:PY + PH, PX:PX + PW] = .05 * f + .5 * fold; rough[PY:PY + PH, PX:PX + PW] = .92
SY = PY + PH + 8; SH = 112; line = np.repeat(rng.random(SH)[:, None], PW, 1) * .6 + .4 * rng.random((SH, 1)) + .10 * noise(SH, PW, 1.2, 60); line = (line - line.mean()) / line.std()
col[SY:SY + SH, PX:PX + PW] = np.array([.62, .572, .505])[None, None] * (1 + .11 * line)[..., None]; hgt[SY:SY + SH, PX:PX + PW] = .35 * line; rough[SY:SY + SH, PX:PX + PW] = .95
# ---- string: wound round a cone, one lay over the other; and a plain length of it
CX, CY, CW, CH = 2216, 1232, 1400, 520
def strands(h, w, ang, pitch, off):  # w goes once round and must close
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); turns = round(ang * w / pitch); p = yy / pitch + xx * turns / w + off; i = np.floor(p); f = p - i - .5; r = 1 - (2 * f) ** 2; own = (np.sin(i * 12.9898 + 3) * 43758.5) % 1; ply = np.sin((xx * 1.0 + f * pitch * 1.3 * (1 if ang > 0 else -1)) * 6.283 * round(w / 11.0) / w + own * 6.28); return np.clip(r, 0, 1) ** .5, ply, own
h1, p1, o1 = strands(CH, CW, .33, 16, 0); h2, p2, o2 = strands(CH, CW, -.33, 16, .4)  # each turn lies over some and under others
own4 = lambda i, k: (np.sin(np.floor(i / 5) * 12.9898 + k) * 43758.5) % 1
yy, xx = np.mgrid[0:CH, 0:CW]; q1 = own4(np.floor(yy / 16 + xx * round(.33 * CW / 16) / CW) % round(.33 * CW / 16), 3); z1, z2 = h1 + 1.6 * (q1 > .5), h2 + .8; up = z1 > z2; hh = np.where(up, h1, h2) * np.clip(np.abs(z1 - z2) * 2.5, .6, 1); ply = np.where(up, p1, p2); own = np.where(up, o1, o2)
col[CY:CY + CH, CX:CX + CW] = np.array([.60, .515, .395])[None, None] * ((.36 + .64 * np.clip(hh, 0, 1)) * (1 + .09 * ply + .14 * (own - .5)) * (1 + .05 * noise(CH, CW, 1.3, 1.3)))[..., None]; hgt[CY:CY + CH, CX:CX + CW] = 4.0 * hh + .5 * ply; rough[CY:CY + CH, CX:CX + CW] = .93
TX, TY, TWd, THt = 2216, 1768, 1400, 40; yy, xx = np.mgrid[0:THt, 0:TWd]; tw = np.sin((xx / 14 + yy / THt * 1.0) * 6.283 * 1.0); col[TY:TY + THt, TX:TX + TWd] = np.array([.58, .50, .385]) * (1 + .20 * tw + .05 * noise(THt, TWd, 1.5, 1.5))[..., None]; hgt[TY:TY + THt, TX:TX + TWd] = 1.2 * tw; rough[TY:TY + THt] = .93
KX, KY, KS = 3640, 1232, 200; yy, xx = np.mgrid[0:KS, 0:KS]; r = np.hypot(yy - 99.5, xx - 99.5) / 100; col[KY:KY + KS, KX:KX + KS] = np.array([.50, .40, .29]) * (np.where(r < .5, .16, 1) * (1 + .06 * np.sin(r * 55)))[..., None]; rough[KY:KY + KS, KX:KX + KS] = .9  # the end of the cardboard tube
# ---- old brass, rubbed bright where it is touched, and the links of a chain
MX, MY, MW, MH = 3640, 1440, 440, 440; a1, a2 = noise(MH, MW, 60, 60), noise(MH, MW, 5, 5); dirt = np.clip(.13 * a1 + .05 * a2 + .16, 0, 1); col[MY:MY + MH, MX:MX + MW] = np.array([.85, .70, .46]) * (1 - dirt[..., None] * np.array([.30, .38, .45])); hgt[MY:MY + MH, MX:MX + MW] = .04 * a2; rough[MY:MY + MH, MX:MX + MW] = np.clip(.27 + .30 * dirt + .03 * a2, .2, .7)
LX, LY, LW, LH = 3640, 1888, 440, 32; yy, xx = np.mgrid[0:LH, 0:LW]; link = np.abs(np.sin(xx / 22 * np.pi)) ** .5; col[LY:LY + LH, LX:LX + LW] = np.array([.80, .62, .36]) * (.25 + .75 * link)[..., None]; hgt[LY:LY + LH, LX:LX + LW] = 5 * link; rough[LY:LY + LH, LX:LX + LW] = .4
# ---- the last centimetre round everything that stands on the wood, too fine for the room's light picture; and under the loose end on the paper
gs = 10.29 + (np.arange(TW) + .5) / TW * 3.49; gw = 8.39 + (np.arange(1000) + .5 - 2) / 996 * .69; GS, GW = np.meshgrid(gs, gw); dark = np.ones((1000, TW), np.float32)
def near_(d, k=.42, wide=.011): global dark; dark *= 1 - k * np.exp(-np.clip(d, 0, None) / wide)
def rect(x, w, hx, hw, a=0, **q): c_, s_ = np.cos(a), np.sin(a); u_, v_ = np.abs((GS - x) * c_ + (GW - w) * s_) - hx, np.abs((GW - w) * c_ - (GS - x) * s_) - hw; near_(np.hypot(np.clip(u_, 0, None), np.clip(v_, 0, None)) + np.minimum(np.maximum(u_, v_), 0), **q)
rect(12.38, 8.80, .175, .085); rect(13.35, 8.84, .17, .14); rect(11.2245, 8.76, .123, .138); rect(11.6, 8.7505, .225, .130, k=.5, wide=.014); rect(10.8495, 8.7205, .208, .160, .139, k=.22, wide=.014)
for x, w, R1 in ((12.27, 8.685, .018), (12.315, 8.685, .015), (12.36, 8.685, .012), (12.405, 8.685, .010)): near_(np.hypot(GS - x, GW - w) - R1, .55, .009)
col[:1000] *= dark[..., None]
TAIL = [(11.249, 8.7225), (11.262, 8.727), (11.266, 8.715), (11.262, 8.690), (11.240, 8.672), (11.214, 8.668), (11.196, 8.650), (11.200, 8.632)]; q_ = np.linspace(0, 1, 300); pq = np.stack([nd.gaussian_filter1d(np.interp(q_, np.linspace(0, 1, 8), [t[i] for t in TAIL]), 15, mode='nearest') for i in (0, 1)], 1); sh_ = np.zeros((PH, PW), np.float32); sh_[np.clip(((pq[:, 1] - 8.76) / .137 * .5 + .5) * (PH - 16) + 8, 0, PH - 1).astype(int), np.clip(((pq[:, 0] + .001 - 11.2245) / .1225 * .5 + .5) * (PW - 16) + 8, 0, PW - 1).astype(int)] = 1; sh_ = nd.gaussian_filter(sh_, 5); yy, xx = np.mgrid[0:PH, 0:PW]; rc = np.hypot((xx - 8) / (PW - 16) * .245 - .123, ((yy - 8) / (PH - 16) * .274 - .137)) - .0365; col[PY:PY + PH, PX:PX + PW] *= ((1 - .45 * sh_ / sh_.max()) * (1 - .45 * np.exp(-np.clip(rc, 0, None) / .008)))[..., None]
# the relief of the pictures, from their heights
gy, gx = np.gradient(nd.gaussian_filter(hgt, .5)); own = np.stack([-gx, gy], 2) * 1.0; scan = np.zeros((TH, TW), bool); scan[BY:BY + BH, BX:BX + BW] = True; own[scan] = nrm[scan]; ln = np.sqrt(1 + (own ** 2).sum(2)); own[~scan] /= ln[~scan][:, None]
Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{O}/counter_col.png'); Image.fromarray((np.clip(np.dstack([own * .5 + .5, rough]), 0, 1) * 255 + .5).astype(np.uint8)).resize((TW // 2, TH // 2), Image.BOX).save(f'{O}/counter_nor.png')
# ---- shapes. Each: points (s, y, w), triangles, uv in picture dots
V, UV, F, OF = [], [], [], []
def add(p, uv, f, of, mid=None):
    b = sum(map(len, V)); p = np.asarray(p, float); f = np.array(f)
    if mid is not None: t = p[f]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * -1; back = ((t.mean(1) - mid) * n).sum(1) < 0; f[back] = f[back][:, ::-1]  # facing away from the middle (the third axis is turned round later)
    V.append(np.asarray(p, float)); UV.append(np.asarray(uv, float)); F.append(np.asarray(f) + b); OF.append(np.full(len(f), of))
def grid(a, b, n, m, wrap=False): i, j = np.mgrid[0:n - 1, 0:m - 1]; q = (i * m + j).ravel(); return np.concatenate([np.stack([q, q + 1, q + m], 1), np.stack([q + 1, q + m + 1, q + m], 1)])
MID = {'counter': (12.03, 1.21, 8.735), 'cone': (11.225, 1.31, 8.76)}
def sheet(P, U, of, mid=None): add(P.reshape(-1, 3), U.reshape(-1, 2), grid(0, 0, *P.shape[:2]), of, MID.get(of, mid))
S0, S1, Y0, Y1, W0, W1 = 10.29, 13.78, 1.19, 1.235, 8.39, 9.08; r = .010; arc = np.linspace(0, np.pi / 2, 4)
s = np.linspace(S0 + r, S1 - r, 15); u = (s - S0) / (S1 - S0) * TW
prof = [(W0, Y0, 0, EDGE[1])] + [(W0, Y0 + .004, 0, EDGE[1] - 5)] + [(W0 + r - r * np.cos(t), Y1 - r + r * np.sin(t), t, None) for t in arc]  # across: up the front, over the worn edge
def vrow(w): return TOP[0] + 2 + (w - W0) / (W1 - W0) * 996
def strip(rows, of): P = np.array([[(x, y, w) for x in s] for w, y, v in rows]); U = np.array([[(x, v) for x in u] for w, y, v in rows]); sheet(P, U, of)
def ev(band, y): return band[1] - 3 - (y - Y0) / (Y1 - Y0) * (band[1] - band[0] - 6)
strip([(W0 + .004, Y0, EDGE[1] - 1), (W0, Y0 + .003, ev(EDGE, Y0 + .003)), (W0, Y1 - r, ev(EDGE, Y1 - r)), (W0 + r * (1 - np.cos(.55)), Y1 - r + r * np.sin(.55), ev(EDGE, Y1 - r * .4))], 'counter')
T = [(W0 + r * (1 - np.cos(t)), Y1 - r + r * np.sin(t)) for t in (.55, 1.05, np.pi / 2)]; T += [(w, Y1) for w in np.linspace(W0 + r, W1 - r, 7)[1:]]; T += [(W1 - r * (1 - np.cos(t)), Y1 - r + r * np.sin(t)) for t in (1.05, .55)]
strip([(w, y, vrow(w)) for w, y in T], 'counter')
strip([(W1 - r * (1 - np.cos(.55)), Y1 - r + r * np.sin(.55), ev(BACK, Y1 - r * .4)), (W1, Y1 - r, ev(BACK, Y1 - r)), (W1, Y0, ev(BACK, Y0))], 'counter')
ring = [(W0, Y0), (W0, Y1 - r)] + T + [(W1, Y1 - r), (W1, Y0)]
for S, k in ((S0, 1), (S1, -1)):  # the ends, their rim rounded too
    for (ins, out) in ((( 0, r), (r * .3, r * .3)), ((r * .3, r * .3), (r, 0))):
        rows = []
        for a, b in (ins, out):
            rows.append([(S + k * a, y - (b if y > Y1 - r - 1e-6 else 0) * 1.0, np.clip(w, W0 + b * .5, W1 - b * .5)) for w, y in ring])
        P = np.array(rows); U = np.stack([(P[..., 2] - W0) / (W1 - W0) * 780 + 10, END[1] - 3 - (P[..., 1] - Y0) / (Y1 - Y0) * 58], 2); sheet(P, U, 'counter')
    P = np.array([[(S, Y0, w) for w, y in ring], [(S, y - (r if y > Y1 - r - 1e-6 else 0), np.clip(w, W0 + r * .5, W1 - r * .5)) for w, y in ring]]); U = np.stack([(P[..., 2] - W0) / (W1 - W0) * 780 + 10, END[1] - 3 - (P[..., 1] - Y0) / (Y1 - Y0) * 58], 2); sheet(P, U, 'counter')
Z = np.load(f'{W}/board.npz'); p, n, uv, f = Z['P'].copy(), Z['N'], Z['U'], Z['I']; c = np.array([11.6, 0, 8.7505]); f = f[(n[f].mean(1)[:, 1] > -.7) & (uv[f][:, :, 0].max(1) < .562)]
p *= (.46 / np.ptp(p[:, 0]), .0415 / p[:, 1].max(), .269 / np.ptp(p[:, 2])); q = np.stack([c[0] + p[:, 0], Y1 + p[:, 1], c[2] - p[:, 2]], 1); fa = np.cos(np.radians(1.5)); fb = np.sin(np.radians(1.5))
add(q, np.stack([BX + uv[:, 1] * BW, BY + (1 - uv[:, 0] / (cut / 2048)) * BH], 1), f, 'board')
# the pile: thin layers of sheets, none lying quite true, the uppermost with a corner lifting
CS, CWm = 11.2245, 8.76; NL = 22; t = .0338 / NL
for i in range(NL):
    a, hx, hw = rng.normal(0, .009) * (1 + .9 * i / NL) * (i < NL - 1), .1225 + rng.normal(0, .0008), .1370 + rng.normal(0, .0010); o = rng.normal(0, .0013, 2) * (1 + 1.2 * i / NL) * (i < NL - 1); ca, sa = np.cos(a), np.sin(a)
    m = 13; x = np.linspace(-1, 1, m); gx_, gy_ = np.meshgrid(x, x, indexing='ij'); X, Yw = gx_ * hx, gy_ * hw; top_ = max(0, i - NL + 4) / 3; lift = top_ * (.050 * np.clip((gx_ - gy_) / 2 - .60, 0, 1) ** 1.7 + .020 * np.clip((-gx_ - gy_) / 2 - .70, 0, 1) ** 1.7 + .0012 * np.clip(-gy_ - .7, 0, 1) * (1 + np.sin(gx_ * 5)))
    P = np.stack([CS + o[0] + X * ca - Yw * sa, Y1 + (i + 1) * t + lift, CWm + o[1] + X * sa + Yw * ca], 2)
    if i >= NL - 4: sheet(P, np.stack([PX + 8 + (gx_ + 1) / 2 * (PW - 16), PY + 8 + (gy_ + 1) / 2 * (PH - 16)], 2), 'paper', (CS, Y1 - 5, CWm))
    else: k = [0, m - 1]; sheet(P[np.ix_(k, k)], np.stack([PX + 8 + (gx_ + 1) / 2 * (PW - 16), PY + 8 + (gy_ + 1) / 2 * (PH - 16)], 2)[np.ix_(k, k)], 'paper', (CS, Y1 - 5, CWm))
    for E_, U_, tr in ((P[0], x, 0), (P[-1], x, 1), (P[:, 0], x, 1), (P[:, -1], x, 0)):
        if i < NL - 4: E_, U_ = E_[[0, -1]], U_[[0, -1]]
        lo = E_.copy(); lo[:, 1] = np.maximum(Y1 + i * t, E_[:, 1] - t * .5) if i >= NL - 4 else Y1 + i * t; v0 = SY + 4 + (i * 9.6) % 100; Q = np.stack([E_, lo]); sheet(Q, np.stack([np.stack([PX + 8 + (U_ + 1) / 2 * (PW - 16), np.full(len(U_), v)], 1) for v in (v0, v0 + 5)]), 'pile', (CS, Y1 + (i + .5) * t, CWm))
# the string on its cone, standing on the pile
yb = Y1 + NL * t; cs, cw = 11.225, 8.76; prof = [(.0365, 0), (.0395, .003), (.0402, .009), (.0385, .025), (.0335, .050), (.0278, .076), (.0262, .083), (.0238, .0875), (.0195, .0885)]; na = 29; an = np.linspace(0, 2 * np.pi, na); hs = np.cumsum([0] + [np.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]) for i in range(1, len(prof))]); hs /= hs[-1]
bump = lambda a, y: 1 + .012 * np.sin(3 * a + y * 60) + .008 * np.sin(5 * a - y * 90)
P = np.array([[(cs + R_ * bump(a, y) * np.cos(a), yb + y, cw + R_ * bump(a, y) * np.sin(a)) for a in an] for R_, y in prof]); U = np.array([[(CX + a / (2 * np.pi) * (CW - 1), CY + CH - 4 - h_ * (CH - 8)) for a in an] for h_ in hs]); sheet(P, U, 'cone')
tube = [(.0195, .0884), (.0115, .0870), (.0110, .098), (.0104, .0986), (.0072, .0986), (.0068, .0975)]
for i in range(len(tube) - 1):
    (r0, y0), (r1, y1) = tube[i:i + 2]; P = np.array([[(cs + R_ * np.cos(a), yb + y, cw + R_ * np.sin(a)) for a in an[::2]] for R_, y in ((r0, y0), (r1, y1))])
    U = np.array([[(CX + a / (2 * np.pi) * (CW - 1), v) for a in an[::2]] for v in (CY + 5, CY + 60)]) if i == 0 else np.array([[(KX + 100 + rr * np.cos(a), KY + 100 + rr * np.sin(a)) for a in an[::2]] for rr in ((62, 92) if i < 3 else (92, 60))]); sheet(P, U, 'cone')
P = np.array([[(cs + R_ * np.cos(a), yb + .0975 - .0002, cw + R_ * np.sin(a)) for a in an[::2]] for R_ in (.0069, .0001)]); sheet(P, np.array([[(KX + 100 + rr * np.cos(a), KY + 100 + rr * np.sin(a)) for a in an[::2]] for rr in (40, 5)]), 'cone')
# its loose end: off the foot of the cone, over the paper, over its rim, a little way on the wood
def lay(x, w): inside = abs(x - CS) < .1225 and abs(w - CWm) < .1375; return yb if inside else Y1
key = np.array([(11.236, 8.7215), (11.249, 8.7225), (11.262, 8.727), (11.266, 8.715), (11.262, 8.690), (11.240, 8.672), (11.214, 8.668), (11.196, 8.650), (11.200, 8.632)]); tt = np.linspace(0, 1, 40); kt = np.linspace(0, 1, len(key)); from_ = np.stack([nd.gaussian_filter1d(np.interp(tt, kt, key[:, i]), 2.2, mode='nearest') for i in (0, 1)], 1)
R_ = .0010; ce = np.array([(x, lay(x, w) + R_ + (.009 * (1 - i / 7) if i < 7 else 0), w) for i, (x, w) in enumerate(from_)]); tan = np.gradient(ce, axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None]; side = np.cross(tan, (0, 1, 0)); side /= np.linalg.norm(side, axis=1)[:, None]; up_ = np.cross(side, tan); a6 = np.linspace(0, 2 * np.pi, 7); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ce, axis=0), axis=1))])
P = np.array([[ce[i] + R_ * (np.cos(a) * side[i] + np.sin(a) * up_[i]) for a in a6] for i in range(len(ce))]); U = np.array([[(TX + 4 + run[i] * 9000, TY + 2 + a / 6.283 * 36) for a in a6] for i in range(len(ce))])
for i in range(len(ce) - 1): sheet(P[i:i + 2], U[i:i + 2], 'paper', ce[i:i + 2].mean(0))
# ---- boxes with worn edges: the foot of the scales, the cash box with its lid
def box(lo, hi, e, of, u0, v0):
    lo, hi = np.array(lo), np.array(hi); mid = (lo + hi) / 2; h = (hi - lo) / 2; rim = np.zeros((4, 4), int); rim[[0, 3]] += 1; rim[:, [0, 3]] += 1
    for ax, b, c in ((0, 2, 1), (1, 0, 2), (2, 0, 1)):
        for sg in (-1, 1):
            if ax == 1 and sg < 0: continue
            g_ = lambda q: np.array([lo[q] + e * .30, lo[q] + e, hi[q] - e, hi[q] - e * .30]); B_, C_ = np.meshgrid(g_(b), g_(c), indexing='ij'); P = np.zeros((4, 4, 3)); P[..., b] = B_; P[..., c] = C_; P[..., ax] = mid[ax] + sg * h[ax] - sg * e * np.array([0, .30, .42])[rim]
            if ax != 1: P[:, 0, 1] = lo[1]
            sheet(P, np.stack([u0 + (P[..., b] - lo[b]) * 1174 + ax * 37, v0 + (P[..., c] - lo[c]) * 1450], 2), of, mid)
def lathe(prof, x, w, y, na=24, of='brass'):  # a turned piece: outward is to the right of the way its outline is drawn, foot to top
    prof = np.array(prof, float); a = np.linspace(0, 2 * np.pi, na + 1); run_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    for i in range(len(prof) - 1):
        q = prof[i:i + 2]; P = np.array([[(x + R1 * np.cos(t_), y + y_, w + R1 * np.sin(t_)) for t_ in a] for R1, y_ in q]); v0 = MY + 6 + (run_[i] * 1500) % 330; U = np.array([[(MX + 6 + t_ / 6.2832 * 300, v) for t_ in a] for v in (v0, v0 + min(90, (run_[i + 1] - run_[i]) * 1500))])
        f = grid(0, 0, 2, na + 1); d = q[1] - q[0]; p = P.reshape(-1, 3); t_ = p[f]; nn_ = -np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]); rad = t_.mean(1) - (x, 0, w); rad[:, 1] = 0; rad /= np.maximum(np.linalg.norm(rad, axis=1), 1e-9)[:, None]; want = rad * d[1]; want[:, 1] = -d[0]; back = (nn_ * want).sum(1) < 0; f[back] = f[back][:, ::-1]; add(p, U.reshape(-1, 2), f, of)
def rod(pts, rad, of='brass', chain=False, na=6):  # rad: one number, or for every point its half width across and up
    pts = np.array(pts, float); rad = np.asarray(rad, float); rad = np.full((len(pts), 2), rad) if rad.ndim == 0 else np.repeat(rad[:, None], 2, 1) if rad.ndim == 1 else rad; tan = np.gradient(pts, axis=0); a = np.linspace(0, 2 * np.pi, na + 1); at_, last = 0, None
    for i, c in enumerate(pts):
        t_ = tan[i] / np.linalg.norm(tan[i]); up1 = np.array([0, 1, 0.]) if abs(t_[1]) < .9 else np.array([0, 0, 1.]); sd = np.cross(t_, up1); sd /= np.linalg.norm(sd); up2 = np.cross(sd, t_); ring_ = [c + rad[i][0] * np.cos(q) * sd + rad[i][1] * np.sin(q) * up2 for q in a]
        if last is not None:
            L_ = np.linalg.norm(c - pts[i - 1]) * (2600 if chain else 900); at_ = at_ if at_ + L_ < 430 else 0; X_, Y_, H_ = (LX, LY, 28) if chain else (MX, MY, 60); U = [[(X_ + 3 + at_ + g_, Y_ + 2 + q / 6.2832 * H_) for q in a] for g_ in (0, L_)]; at_ += L_; sheet(np.array([last, ring_]), np.array(U), of, pts[i - 1:i + 1].mean(0))
        last = ring_
box((12.205, 1.235, 8.715), (12.555, 1.253, 8.885), .004, 'foot', 2690, 40); box((12.217, 1.253, 8.727), (12.543, 1.270, 8.873), .005, 'foot', 2700, 250)
box((13.18, 1.235, 8.70), (13.52, 1.336, 8.98), .003, 'cash', 2690, 500); box((13.174, 1.336, 8.694), (13.526, 1.342, 8.986), .002, 'cash', 2690, 560); box((13.184, 1.342, 8.704), (13.516, 1.3535, 8.976), .006, 'cash', 2800, 590)
for x in (13.1795, 13.5205):  # brass angles up the corners, one leg on each side, held by two pins
    e = 1 if x < 13.3 else -1
    box((min(x, x + e * .016), 1.236, 8.6990), (max(x, x + e * .016), 1.335, 8.7006), .0008, 'brass', MX + 20, MY + 100); box((min(x - e * .0006, x + e * .001), 1.236, 8.6990), (max(x - e * .0006, x + e * .001), 1.335, 8.716), .0008, 'brass', MX + 20, MY + 100)
    for y in (1.252, 1.319): rod([(x + e * .009, y, 8.6994), (x + e * .009, y, 8.6980)], .0019, na=8)
box((13.335, 1.288, 8.6985), (13.365, 1.327, 8.7004), .0012, 'brass', MX + 60, MY + 60); rod([(13.35, 1.311, 8.6990), (13.35, 1.311, 8.6978)], .0040, na=10); box((13.3487, 1.300, 8.6974), (13.3513, 1.311, 8.6984), .0002, 'foot', TX + 1410, TY); rod([(13.33, 1.356, 8.84), (13.335, 1.364, 8.84), (13.35, 1.367, 8.84), (13.365, 1.364, 8.84), (13.37, 1.356, 8.84)], .0024, na=8)
for x in (13.33, 13.37): lathe([(.006, 0), (.006, .001), (.0035, .002), (.0028, .005)], x, 8.84, 1.3532, 12)
SX, SW = 12.38, 8.80
lathe([(.034, 0), (.034, .003), (.031, .006), (.024, .008), (.018, .013), (.0125, .020), (.0105, .028), (.0135, .034), (.0165, .042), (.0165, .049), (.0120, .058), (.0085, .066), (.0100, .069), (.0100, .073), (.0075, .076), (.0062, .200), (.0056, .285), (.0085, .288), (.0085, .293), (.0060, .297), (.0060, .322), (.0040, .326), (.0050, .330), (.0072, .335), (.0072, .341), (.0045, .346), (.0008, .348)], SX, SW, 1.270)
bl, br, bm = np.array([12.158, 1.578, SW - .0085]), np.array([12.602, 1.592, SW - .0085]), np.array([SX, 1.590, SW - .0085])
beam = lambda k: bl + (br - bl) * k + np.array([0, .010 * (1 - (2 * k - 1) ** 2), 0]); ks = np.linspace(0, 1, 17)
rod([beam(k) for k in ks], [(.0022, .0035 + .0075 * (1 - abs(2 * k - 1)) ** 1.3) for k in ks], na=8)
rod([bm + (0, 0, -.005), bm + (0, 0, .010)], .0045, na=10); rod([bm + (0, -.004, -.0035), bm + (.002, -.060, -.0035), bm + (.0036, -.112, -.0035)], [.0022, .0014, .0006])
rod([(SX + .024 * np.sin(q), 1.471 + .006 * (1 - np.cos(q)), SW - .0095) for q in np.linspace(-1, 1, 7)], [(.0008, .0035)] * 7); rod([(SX, 1.4695, SW - .010), (SX, 1.4695, SW)], .0025)
for e_, yp in ((beam(0), 1.3245), (beam(1), 1.3355)):
    x, w = e_[0], SW - .0085
    lathe([(.0005, 0), (.040, .0003), (.058, .002), (.0705, .008), (.0765, .0145), (.0785, .0150), (.0785, .0165), (.0765, .0168), (.0700, .0095), (.0575, .0034), (.040, .0016), (.0005, .0013)], x, w, yp, 36)
    h0 = np.array([x, e_[1] - .012, w]); rod([(x, e_[1] + .004, w - .0035), (x + .0035, e_[1], w - .0045), (x + .0035, e_[1] - .006, w - .002), (x, e_[1] - .010, w), (x - .003, e_[1] - .012, w), (x, e_[1] - .015, w)], .0010)
    for q in (.5, 2.594, 4.689): rim_ = np.array([x + .0770 * np.cos(q), yp + .0160, w + .0770 * np.sin(q)]); d = rim_ - h0; rod([h0 + d * k + (0, -.0035 * np.sin(np.pi * k), 0) for k in np.linspace(0, 1, 7)], .0013, chain=True, na=5); rod([rim_ + (0, -.004, 0), rim_ + (0, .003, 0)], .0024)
for x, w, R1, H in ((12.27, 8.685, .0180, .0305), (12.315, 8.685, .0150, .0255), (12.36, 8.685, .0120, .0205), (12.405, 8.685, .0100, .0170)):
    lathe([(R1 * .93, 0), (R1, .0012), (R1, H * .80), (R1 * .92, H * .86), (R1 * .55, H * .90), (R1 * .33, H * .96), (R1 * .30, H * 1.06), (R1 * .42, H * 1.14), (R1 * .56, H * 1.22), (R1 * .56, H * 1.30), (R1 * .40, H * 1.38), (.0004, H * 1.41)], x, w, 1.235, 20)
V, UV, F = np.concatenate(V), np.concatenate(UV), np.concatenate(F); OF = np.concatenate(OF)
# soft normals over each shape, sharp where it turns more than 40 degrees; outward is checked below
P3 = V.copy(); P3[:, 2] *= -1; tri = P3[F]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); ar = np.linalg.norm(fn, axis=1); keep = ar > 1e-12; F, fn, ar, OF = F[keep], fn[keep], ar[keep], OF[keep]; un = fn / ar[:, None]
for of, mid in (('counter', (12.03, 1.21, -8.735)), ('board', (11.6, 1.25, -8.75)), ('cone', (cs, 1.31, -cw))):
    m = OF == of; print(of, 'faces', m.sum(), 'facing out', round(float((((P3[F[m]].mean(1) - mid) * un[m]).sum(1) > -1e-4).mean()), 3))
# ---- the old pieces' light
near = json.load(open(f'{W}/near.json')); sh, th = np.array(near['shell_ground'], object), np.array(near['thing_ground'], object)
def old(a, lo, hi): a = a.astype(float); q = a[:, :, :3].reshape(len(a), -1, 3); return a[((q > np.array(lo) - 1e-3) & (q < np.array(hi) + 1e-3)).all((1, 2))]
OLD = {'counter': old(sh, (10.29, 1.19, 8.39), (13.78, 1.235, 9.08)), 'board': old(th, (11.37, 1.235, 8.616), (11.83, 1.277, 8.885)), 'paper': old(sh, (11.09, 1.2349, 8.61), (11.36, 1.27, 8.91)), 'pile': old(sh, (11.09, 1.2485, 8.61), (11.36, 1.2555, 8.91)), 'brass': old(sh, (12.07, 1.235, 8.66), (12.68, 1.626, 8.90)), 'foot': old(sh, (12.21, 1.235, 8.72), (12.55, 1.27, 8.88)), 'cash': old(sh, (13.17, 1.235, 8.69), (13.53, 1.353, 8.99)), 'cone': old(sh, (11.18, 1.2705, 8.715), (11.27, 1.386, 8.805))}
def charts(T):  # triangles that share corners in the light picture
    par = list(range(len(T)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    s = {}
    for i, t_ in enumerate(T):
        for c in t_:
            k = tuple(np.round(c[5:7], 5))
            if k in s: par[f(i)] = f(s[k])
            else: s[k] = i
    return np.array([f(i) for i in range(len(T))])
def closest(p, T):  # nearest point of any triangle: its shares of the three corners
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; v0, v1, v2 = b - a, c - a, p - a; d00, d01, d11, d20, d21 = [(x * y).sum(1) for x, y in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))]; den = np.maximum(d00 * d11 - d01 * d01, 1e-18); v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; best = None
    ins = (v >= 0) & (w >= 0) & (v + w <= 1); cand = [np.where(ins[:, None], np.stack([1 - v - w, v, w], 1), np.nan)]
    for i, j in ((0, 1), (1, 2), (0, 2)): e = T[:, j] - T[:, i]; t_ = np.clip(((p - T[:, i]) * e).sum(1) / np.maximum((e * e).sum(1), 1e-18), 0, 1); q = np.zeros((len(T), 3)); q[:, i] = 1 - t_; q[:, j] = t_; cand.append(q)
    C = np.stack(cand); X = (C[..., None] * T[None]).sum(2); d = np.where(np.isnan(C[..., 0]), 1e9, ((X - p) ** 2).sum(2)); k = np.unravel_index(np.argmin(d), d.shape); return d[k], k[1], C[k]
key, nv, nuv, nl, nn, nf, fo = {}, [], [], [], [], [], []
adj = {}
for i, t_ in enumerate(F):
    for c in t_: adj.setdefault((OF[i],) + tuple(np.round(P3[c], 5)), []).append(i)
for of, T in OLD.items():
    ch = charts(T); T3 = T[:, :, :3].copy(); tn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); tn /= np.maximum(np.linalg.norm(tn, axis=1), 1e-12)[:, None]; tn *= -1  # the third axis is turned round
    print(of, 'old triangles', len(T), 'charts', len(set(ch)))
    for i in np.where(OF == of)[0]:
        n = un[i] * (1, 1, -1); face = V[F[i]].mean(0); al = tn @ n; ok = al > al.max() - .2
        if of == 'counter': n = np.round(n, 2) + (0, .06, 0); ax = np.argmax(np.abs(n)); ok = tn[:, ax] * np.sign(n[ax]) > .8  # one side, one piece of the light picture
        if of == 'paper' and n[1] > .4: ok = (tn[:, 1] > .8) & (T3[:, :, 1].min(1) > 1.268)
        idx = np.where(ok)[0]; _, k, _ = closest(face, T3[idx]); c0 = ch[idx[k]]; same = idx[ch[idx] == c0]; out = []
        for c in F[i]:
            K = (c, c0, of)
            nb = adj[(of,) + tuple(np.round(P3[c], 5))]; good = [q for q in nb if un[q] @ un[i] > .76]; no = fn[good].sum(0); no /= np.linalg.norm(no); K += tuple(np.round(no, 2))
            if K not in key: _, k, b = closest(V[c], T3[same]); key[K] = len(nv); nv.append(P3[c]); nuv.append(UV[c] / (TW, TH)); nl.append((b[:, None] * T[same[k], :, 5:7]).sum(0)); nn.append(no)
            out.append(key[K])
        nf.append(out); fo.append(of == 'brass')
order = np.argsort(np.array(fo), kind='stable'); nf = np.array(nf)[order]; wood = 3 * int((~np.array(fo)).sum())
A = [np.array(nv, '<f4'), np.array(nn, '<f4'), np.array(nuv, '<f4'), np.array(nl, '<f4'), np.array(nf, '<u4').reshape(-1)]; print('points', len(nv), 'triangles', len(nf))
blob, views = b'', []
for i, a in enumerate(A): views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': 34963 if i == 4 else 34962}); blob += a.tobytes()
ac = [{'bufferView': i, 'componentType': 5126 if i < 4 else 5125, 'count': len(a), 'type': ('VEC3', 'VEC3', 'VEC2', 'VEC2', 'SCALAR')[i], **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if i == 0 else {})} for i, a in enumerate(A)][:4] + [{'bufferView': 4, 'componentType': 5125, 'type': 'SCALAR', 'count': wood}, {'bufferView': 4, 'componentType': 5125, 'type': 'SCALAR', 'byteOffset': wood * 4, 'count': len(A[4]) - wood}]
at = {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'TEXCOORD_1': 3}
J = json.dumps({'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0, 1]}], 'nodes': [{'mesh': 0, 'name': 'counter'}, {'mesh': 1, 'name': 'brass'}], 'meshes': [{'primitives': [{'attributes': at, 'indices': 4 + i}]} for i in (0, 1)], 'accessors': ac, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}).encode(); J += b' ' * (-len(J) % 4)
open(f'{O}/counter.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(J) + len(blob)) + struct.pack('<I4s', len(J), b'JSON') + J + struct.pack('<I4s', len(blob), b'BIN\0') + blob)
