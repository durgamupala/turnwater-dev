# The notes. Beats from 0; bar b begins at beat 4*b. D minor. The theme: one small step up and back (an inch), then the leap.   Cuts: 0 opening | bar 4 the wall | 6.5 riders | 10 the Late | 10.5 ball | 11.5 tiger | 12 ship | 13 storm | 13.5 giant | 15 wall | 16 the last road | 17 title
b = lambda n: 4 * n
# 1. the opening, bars 0 to 3: one piano, one violin, low strings; the shell comes
chord('cb', 0, 15.4, 'D2', .32, swell=(.35, 1.3), att=1.6); chord('vc', 0, 15.4, 'D2 A2', .26, swell=(.2, 1.3), att=2)
for t, m, v in ((1, 'D4', .5), (1, 'D3', .4), (5, 'A#3', .45), (5, 'F4', .42), (9, 'G3', .46), (9, 'D4', .42), (13, 'A3', .5), (13, 'E4', .46)): note('pno', t, 3.6, N(m), v)
line('solo', 2, 'A4:1.5 A#4:.5 A4:2 D5:3 C5:1 A#4:2 A4:1 G4:1 A4:3', .5, swell=(.8, 1.1))
chord('vla', 4, 3.9, 'D4 F4', .24, swell=(.2, 1), att=.8); chord('vla', 8, 3.9, 'D4 G4', .28, swell=(.7, 1.1), att=.4); chord('vla', 12, 3.6, 'E4 A4', .36, swell=(.6, 1.7), att=.3); chord('vln', 12, 3.6, 'C#5 E5', .32, swell=(.3, 1.9), att=.8); chord('tb', 13, 2.7, 'A2', .4, swell=(.2, 1.5), att=.6)
hit('VSCO 1 Percussion/drums/bass/bdrum_mp_*.wav', 0, .30); hit('VSCO 1 Percussion/drums/bass/bdrum_mp_*.wav', 8, .34); hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav', 12.6, .30, .2, .4, rel=2.75)
# 2. the fight, bars 4 to 9: the low strings run
ROOTS = {4: 'D', 5: 'A#', 6: 'F', 7: 'C', 8: 'G', 9: 'A', 12: 'D', 13: 'A#', 14: 'F', 15: 'A'}; THIRD = {4: 'F', 5: 'D', 6: 'A', 7: 'E', 8: 'A#', 9: 'C#', 12: 'F', 13: 'D', 14: 'A', 15: 'C#'}; FIFTH = {4: 'A', 5: 'F', 6: 'C', 7: 'G', 8: 'D', 9: 'E', 12: 'A', 13: 'F', 14: 'C', 15: 'E'}
def up(n, lo): return lo + (NN[n] - lo) % 12
def drive(bar, v, high=False, to=8):
    r, h, f = ROOTS[bar], THIRD[bar], FIFTH[bar]; lo = up(r, 38); pat = [lo, lo, up(f, lo), lo, up(h, lo + 7), lo, up(f, lo), lo + 12]
    for i in range(to * 2):
        a = v * (1.12 if i % 4 == 0 else .82 if i % 2 else .92); t = b(bar) + i / 4; m = pat[i % 8]; note('vcs', t, .25, m, a)
        if i % 2 == 0: note('cbs', t, .25, up(r, 33), a * .85)
        if high: note('vlas', t, .25, m + 12, a * .85); note('vlns', t, .25, up([r, h, f, h][i % 4], 69), a * .72)
for q, v in ((4, .62), (5, .66), (6, .72), (7, .76), (8, .8), (9, .86)): drive(q, v, q >= 6)
def low(bar, v, d=3.9, **k): r = ROOTS[bar]; note('cb', b(bar), d, up(r, 29), v, **k); note('tu', b(bar), d, up(r, 31), v * .75, **k); note('tb', b(bar), d, up(r, 43), v * .7, **k); note('tb', b(bar), d, up(FIFTH[bar], 46), v * .6, **k)
for q, v in ((4, .5), (5, .5), (6, .6), (7, .62), (8, .7), (9, .78)): low(q, v)
# horns have the theme, violins take it over an octave higher
line('hn', b(4), 'A3:2 A#3:1 A3:1 D4:3 C4:1 A3:2 C4:1 F4:1 E4:3 C4:1', .78); line('vc', b(4), 'A3:2 A#3:1 A3:1 D4:3 C4:1', .62); line('vla', b(5), 'D4:2 F4:2', .55); line('vln', b(5), 'A#4:2 D5:2', .5, swell=(.4, 1.3))
line('vln', b(6), 'A4:2 C5:1 F5:1 E5:3 C5:1 D5:2 D#5:1 D5:1 E5:2 C#5:1 E5:1', .74); line('vla', b(6), 'F4:2 A4:2 G4:3 E4:1 G4:4 A4:4', .5); line('hn', b(8), 'A#3:2 D4:2 E4:2 A4:2', .8); line('tp', b(9), 'A4:2 C#5:1 E5:1', .5, swell=(.5, 1.3))
DR = 'VSCO 1 Percussion/drums/other/ethnic/giant/mallet/EthnicLargeMallet_hit_'; BD = 'VSCO 1 Percussion/drums/bass/bdrum_f*.wav'; TE = 'VSCO 1 Percussion/drums/tenor/tenor_lower/*.wav'; TI = {38: 'Percussion/Timpani/Timpani2_Hit_v4*.wav', 45: 'Percussion/Timpani/Timpani5_Hit_v4*.wav'}
def drums(bar, v, busy):
    for t, g in ((0, 1), (1.5, .6), (2, .8), (3.5, .6)): hit(DR + 'f*.wav', b(bar) + t, v * g, -.1, .45)
    hit(BD, b(bar), v * .9, 0, .4)
    if busy:
        for i in range(8): hit(DR + 'mf*.wav', b(bar) + i / 2 + .25, v * .38 * (1.3 if i % 4 == 3 else 1), .25, .45)
for q, v, w in ((4, .55, 0), (5, .5, 0), (6, .6, 1), (7, .62, 1), (8, .68, 1), (9, .74, 1)): drums(q, v, w)
for i in range(8): hit(DR + 'ff*.wav', b(9) + 3 + i / 8, .25 + i * .055, 0, .45)
hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_ff.wav', b(4), .34, .3, .45); hit('VSCO 1 Percussion/varMetal/Gong/gong_hit_f.wav', b(4), .30, .4, .5); hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_f.wav', b(6), .22, .3, .45); hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav', b(9) + .6, .34, .2, .4, rel=2.75)
# 3. the Late, half a bar: all stops, cold high strings half a step apart; then the ball: a slow waltz remembered
hit('VSCO 1 Percussion/varMetal/Gong/gong_hit_mf.wav', b(10), .36, .2, .6); chord('vlnt', b(10), 2.1, 'A5 A#5', .32, swell=(1, .6)); chord('cb', b(10), 2.1, 'E2', .5, swell=(1, .5)); chord('tb', b(10), 1.9, 'A#2 E3', .42, swell=(1.1, .4))
for i, (r, p) in enumerate((('G2', 'D4 A#4'), ('D#3', 'D#4 G4'), ('A2', 'E4 A4'))): t = b(10.5) + i * 4 / 3; note('harp', t, 1.3, N(r), .5); [note('harp', t + k * 4 / 9, .9, N(m), .4) for k in (1, 2) for m in p.split()]
line('solo', b(10.5), 'D5:1.33 D#5:.89 D5:.44 C#5:1.34', .62); chord('vla', b(10.5), 2.6, 'G3 A#3', .25, att=.3); chord('vc', b(10.5) + 2.6, 1.4, 'A2 G3', .3, att=.3, swell=(.6, 1.3))
# tiger: the low strings wake
for i in range(8): note('vcs', b(11.5) + i / 4, .25, 38 + (1 if i in (3, 7) else 0), .45 + .05 * i); note('cbs', b(11.5) + i / 4, .25, 38, .4 + .05 * i)
hit(DR + 'f*.wav', b(11.5), .5); hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_woodmall_roll_cresc.wav', b(11.5), .28, -.2, .4, rel=1.6)
# 4. ship, storm, giant, wall, bars 12 to 15: everybody
for q, v in ((12, .84), (13, .9), (14, .95), (15, 1)): drive(q, v, True, 8 if q < 15 else 7); low(q, v * .95); drums(q, .62 + .09 * (q - 12), 1)
line('hn', b(12), 'A3:2 A#3:1 A3:1 D4:3 C4:1 F4:2 E4:1 C4:1 E4:2 A4:2', .95); line('tb', b(12), 'A3:2 A#3:1 A3:1 D4:3 C4:1 C4:2 C4:2 C#4:2 E4:2', .72); line('tp', b(13), 'D5:3 C5:1 F5:2 E5:1 C5:1 E5:2 A5:2', .66)
line('vln', b(12), 'A5:2 A#5:1 A5:1 D6:3 C6:1 C6:2 A5:1 C6:1 C#6:4', .86); line('vln', b(12), 'A4:2 A#4:1 A4:1 D5:3 C5:1 F5:2 E5:1 C5:1 E5:2 A5:2', .8); line('vla', b(12), 'F4:4 F4:4 A4:4 A4:4', .7)
# the giant's steps
for t in (b(13.5), b(13.5) + 2, b(14) + 2, b(15)): hit('VSCO 1 Percussion/varMetal/Gong/gong_hit_ff.wav', t, .26, .2, .5, last_=2.2); hit(DR + 'ff*.wav', t, .8, 0, .5)
for q in (12, 14): hit('VSCO 1 Percussion/varMetal/Cymbals/clash/*.wav', b(q), .30, .25, .5)
for i in range(12): hit(DR + 'ff*.wav', b(15) + 2.5 + i / 8, .25 + i * .045, 0, .45)
hit('VSCO 1 Percussion/varMetal/Cymbals/susp/susp_hit_softmall_roll2_cresc.wav', b(15) + .6, .42, .2, .4, rel=2.75)
# 5. one blow, then quiet: the last road, the theme alone on the piano, and the major third at the end
hit(DR + 'ff*.wav', b(16), 1.5, 0, .6); hit(DR + 'ff*.wav', b(16), 1.3, .1, .6, rate=.72); hit(BD, b(16), 1.4, 0, .6); hit('VSCO 1 Percussion/varMetal/Gong/gong_hit_fff.wav', b(16), .40, .2, .6); hit('VSCO 1 Percussion/varMetal/Cymbals/clash/*.wav', b(16), .30, .2, .6); low(16, .8, 1.2) if 16 in ROOTS else [note(k, b(16), .9, m, v) for k, m, v in (('cb', 38, .9), ('tu', 38, .7), ('tb', 50, .8), ('tb', 57, .7), ('hn', 62, .8))]
chord('vc', b(16) + .6, 3.6, 'D2 A2', .32, att=1, swell=(.5, 1)); line('pno', b(16) + 1, 'A4:1 A#4:.5 A4:1.5 D5:4', .55); line('pno', b(16) + 1, 'D3:3 A#2:4', .42)
chord('cb', b(17), 11, 'D2', .36, att=.8, swell=(.7, 1)); chord('vc', b(17), 3.9, 'A#2 F3', .34, att=.6); chord('vla', b(17), 3.9, 'D4 F4', .32, att=.6); line('solo', b(17) + 1, 'D5:2 E5:1', .46, swell=(.7, 1.1))
chord('vc', b(18), 6, 'D3 A3', .44, att=.5, swell=(.8, .5)); chord('vla', b(18), 6, 'D4 A4', .4, att=.5, swell=(.8, .5)); chord('vln', b(18), 6, 'F#5', .4, att=.7, swell=(.7, .5)); line('solo', b(18), 'F#5:5', .5, swell=(1, .4)); chord('hn', b(18), 5, 'D3 A3', .36, att=.4, swell=(.8, .3)); [note('harp', b(18) + i * .22, 4, N(m), .5) for i, m in enumerate('D3 A3 D4 F#4 A4 D5'.split())]; hit('VSCO 1 Percussion/drums/bass/bdrum_mp_*.wav', b(18), .4)
