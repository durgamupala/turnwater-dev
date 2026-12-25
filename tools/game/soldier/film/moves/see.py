"""python3 see.py top.json out.png [how many of each]: rows of pictures of the falls found"""
import sys, io, contextlib, json
a = sys.argv[1:]; sys.argv = ['x']
import moves as m
from view import draw
from PIL import Image, ImageDraw
import numpy as np
with contextlib.redirect_stdout(io.StringIO()): m.aims()
from falls import best
T = json.load(open(a[0])); k = int(a[2]) if len(a) > 2 else 1; at = (0, .1, .2, .3, .45, .6, .8, 1., 1.3, 2.2); S = 190; J = [(n, i) for n in T for i in range(k)]; I = Image.new('RGB', (S * len(at), S * len(J)))
for y, (n, i) in enumerate(J):
    with contextlib.redirect_stdout(io.StringIO()): P = best({q: m.AIMS[q]['still'] for q in 'ABC'}, T[n][i])
    for x, t in enumerate(at): p = P[round(t * 30)]; I.paste(draw(m.row(p), .75, S, .22, (p.p[0], .8, p.p[2]), 2.3), (x * S, y * S))
    ImageDraw.Draw(I).text((4, y * S + 4), f'{n} {i}', fill=(0, 0, 0))
I.save(a[1])
