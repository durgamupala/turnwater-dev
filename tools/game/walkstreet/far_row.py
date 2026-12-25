"""The eight houses of the far row, each with its own shape: python3 far_row.py OUT -> OUT/far_row.json and OUT/far_row.png, the row drawn to scale.
Fronts, lengths, storeys, walls, roofs, doors of the shops and trade signs stay as plan.py and town.py have them; this adds what deep.py needs to build no two neighbours alike. No red, no number on any door."""
import json, os, random, sys, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan import rows
F = lambda w, h, v, head, win, frame, shut='', **k: dict(w=w, h=h, v=v, head=head, window=win, frame=frame, shutters=shut, **k)  # one floor of windows: v = sill above that floor
HOUSES = {  # by z: outline (roof: eaves or gable to the street, rise, dormers), upper floors from the first up, ground floor of a home (deep_home.DEFAULT), signs of age
 -7.0: dict(word='bare brick, stone frames, one window walled up', wall='wall5', keep=1., paint=0, paint2=0, roof=dict(kind='eaves', rise=3.3, dormers=[(.5, 'round')], chimney=.88, eaves='cornice'), corners='stones', band=True,
   up=[F(1.0, 1.75, .75, 'hood', 'sash', 'moulded'), F(1.0, 1.35, .85, 'flat', 'sash', 'moulded', blind=[0])], home=dict(case='pillars', leaf='panels', steps=2, frame='moulded', shutters='', window='sash', wall='wall5', grate=2), age=['window over the door walled up long ago in bricks of another batch', 'rust below the pipe clamps'], lean=.02),
 1.0: dict(word='low and broad under a deep roof, board shutters', wall='wall1', keep=.70, paint=3, paint2=3, roof=dict(kind='eaves', rise=4.4, dormers=[(.28, 'peak'), (.72, 'peak')], chimney=.10, eaves='rafters'), corners='plain', band=False,
   up=[F(1.1, 1.45, .85, 'timber', 'casement', 'plain', 'boards')], age=['the ridge sags a hand in the middle', 'one shutter gone, its pins left'], lean=-.03),
 16.3: dict(word='the tall wide one, stone corners and a great cornice', wall='wall0', keep=.66, paint=2, paint2=2, roof=dict(kind='eaves', rise=3.5, dormers=[(.30, 'round'), (.70, 'round')], chimney=.5, eaves='cornice'), corners='stones', band=True,
   up=[F(1.05, 1.85, .65, 'hood', 'casement', 'stones', 'slats'), F(1.05, 1.35, .85, 'flat', 'casement', 'stones', 'slats')], age=['plaster gone in one large place by the pipe', 'one piece of the band replaced in paler stone'], lean=.0),
 31.2: dict(word='narrow, its gable to the street, hoist beam at the top', wall='wall3', keep=.78, paint=0, paint2=0, roof=dict(kind='gable', rise=4.3, top='steps', dormers=[], chimney=.85, eaves='gable', loft=dict(w=1.0, h=1.5, beam=True)), corners='plain', band=False,
   up=[F(.95, 1.8, .75, 'segment', 'casement', 'plain', 'slats'), F(.95, 1.35, .85, 'segment', 'casement', 'plain')], home=dict(case='arch', leaf='pair', steps=1, frame='moulded', window='casement', shutters='slats', wall='wall3', keep=.78, grate=1, door_w=1.2), age=['iron wall ties at both upper floors', 'the coat worn thin beneath the loft door'], lean=.05),
 38.6: dict(word='low, brick with pale stone lines', wall='wall5', keep=1., paint=3, paint2=2, roof=dict(kind='eaves', rise=3.9, dormers=[(.28, 'flat'), (.72, 'flat')], chimney=.12, eaves='brick'), corners='stones', band=True,
   up=[F(1.15, 1.6, .75, 'segment', 'sash', 'stones')], age=['bricks washed pale under one sill', 'a crack mended with mortar, stepping up along the joints'], lean=-.02),
 45.6: dict(word='whitewashed, board shutters, moss on the tiles', wall='wall2', keep=.58, paint=2, paint2=2, roof=dict(kind='eaves', rise=3.4, dormers=[(.30, 'peak'), (.70, 'peak')], chimney=.9, eaves='cornice'), corners='plain', band=True,
   up=[F(1.0, 1.7, .8, 'flat', 'sash', 'plain', 'boards', lost=[(2, 1)]), F(.9, 1.2, .9, 'flat', 'sash', 'plain')], home=dict(case='hood', leaf='planks', steps=3, window='sash', frame='stones', shutters='boards', wall='wall2', keep=.58, grate=2), age=['the coat fallen off along the foot', 'a grey patch where it was mended'], lean=.02),
 53.2: dict(word='low, one great gable window in the middle of the roof', wall='wall4', keep=.72, paint=0, paint2=3, roof=dict(kind='eaves', rise=4.2, dormers=[(.5, 'great')], chimney=.15, eaves='rafters'), corners='stones', band=False,
   up=[F(1.05, 1.55, .8, 'flat', 'casement', 'stones', 'slats')], age=['the board over the shop bleached', 'three tiles of another colour'], lean=-.03),
 64.4: dict(word='the best house of the row: four windows wide, low wall before the roof', wall='wall1', keep=.86, paint=3, paint2=0, roof=dict(kind='parapet', rise=3.2, dormers=[(.32, 'round'), (.68, 'round')], chimney=.5, eaves='parapet'), corners='stones', band=True,
   up=[F(1.05, 1.9, .65, 'hood', 'sash', 'moulded'), F(1.05, 1.4, .85, 'flat', 'sash', 'moulded')], home=dict(case='pillars', leaf='pair', steps=2, door_w=1.35, bays=4, window='sash', frame='moulded', shutters='', wall='wall1', keep=.86, grate=3, scraper=True), age=['green in the joints of the low wall', 'one stone of the door case newer than the rest'], lean=.0)}
def row():
    out = []
    for h in rows():
        if h['row'] != 'far': continue
        d = HOUSES[round(h['z'], 1)]; r = random.Random(int(h['z'] * 100) + 7 * h['s']); bays = max(2, round(h['L'] / 2.5)); door = r.randrange(bays); e = {**{k: h[k] for k in ('row', 's', 'x', 'z', 'L', 'floors', 'fh', 'deep', 'shop', 'k')}, 'z': round(h['z'], 3), 'L': round(h['L'], 3), 'tiles': h['roof'], 'bays': bays, 'door': door, 'G': 3.55, **d}
        if h['shop']: e['sign_u'] = round((door + .5) * h['L'] / bays + .9, 3); e.pop('home', None)
        else: e['home'] = {'G': 3.55, 'bays': bays, 'door': door, 'fine': 1, 'lit': .3, **d['home']}
        assert h['wall'] == d['wall'] and len(d['up']) == h['floors'] - 1 and 1 not in (d['paint'], d['paint2']); out.append(e)
    for a, b in itertools.pairwise(out):  # no two neighbours alike
        A, B = [(x['wall'], x['tiles'], x['up'][0]['head'], (x['up'][0]['window'], x['up'][0]['frame'], x['up'][0]['shutters']), x['paint'], (x['roof']['kind'], x['roof']['rise'], tuple(k for _, k in x['roof']['dormers'])), x['floors'], x['corners']) for x in (a, b)]; same = sum(p == q for p, q in zip(A, B)); assert same <= 3, (a['z'], b['z'], A, B)
    return out
def draw(R, out):
    from PIL import Image, ImageDraw, ImageFont
    S = 34; X0 = 60; H = 16.; im = Image.new('RGB', (int(81 * S) + 2 * X0, int((H + 4.6) * S)), (244, 240, 231)); d = ImageDraw.Draw(im); f = lambda n, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{b}.ttf', n); ink = (52, 46, 40)
    wall = dict(wall0=(206, 190, 165), wall1=(203, 184, 152), wall2=(228, 220, 205), wall3=(222, 200, 160), wall4=(212, 206, 188), wall5=(171, 118, 92)); tile = dict(roof0=(150, 112, 90), roof1=(178, 134, 104), roof2=(140, 104, 84), roof3=(112, 116, 126)); pa = {0: (92, 126, 114), 2: (92, 112, 142), 3: (134, 108, 78)}
    P = lambda z, v: (X0 + (z + 7) * S, (H - v) * S); box = lambda z0, z1, v0, v1, c, w=1: d.rectangle([*P(z0, v1), *P(z1, v0)], fill=c, outline=ink, width=w); poly = lambda ps, c: d.polygon([P(*p) for p in ps], fill=c, outline=ink)
    d.line([P(-8, 0), P(74.4, 0)], fill=ink, width=3); box(9.3, 16.3, 0, 6.8, (236, 232, 222)); d.text(P(11.4, 3.8), 'bakery\n(stands)', font=f(22), fill=ink)
    for h in R:
        z, L, G = h['z'], h['L'], h['G']; top = G + (h['floors'] - 1) * h['fh'] + .35; ro = h['roof']; stone = (196, 184, 162); T = tile[h['tiles']]
        c = z + L * ro['chimney']; box(c - .5, c + .5, top + (0 if ro['kind'] == 'gable' else ro['rise'] - 1.2), top + ro['rise'] + .9, wall['wall5']); [box(c + e - .1, c + e + .1, top + ro['rise'] + .9, top + ro['rise'] + 1.4, tile['roof0']) for e in (-.3, 0, .3)]
        if ro['kind'] == 'gable':
            n = 6; s = [(z, top)] + [p for i in range(n) for p in ((z + L * i / 2 / (n + .5), top + ro['rise'] * (i + 1) / n), (z + L * (i + 1) / 2 / (n + .5), top + ro['rise'] * (i + 1) / n))]; poly(s + [(2 * z + L - a, b) for a, b in s[::-1]], wall[h['wall']]); m = z + L / 2; box(m - .5, m + .5, top + .3, top + 1.8, pa[h['paint2']]); box(m - .08, m + .08, top + 2.2, top + 2.4, ink)
        else:
            sag = .25 if 'sags' in ' '.join(h['age']) else .08; poly([(z - .25, top), (z + L + .25, top), (z + L + .25, top + ro['rise']), (z + L / 2, top + ro['rise'] - sag), (z - .25, top + ro['rise'])], T)
            for t, k in ro['dormers']:
                m = z + L * t; w, b, hh = (1.5, top - .1, 1.9) if k == 'great' else (.5, top + .75, 1.2); box(m - w, m + w, b, b + hh, wall[h['wall']] if k == 'great' else stone); [box(m + e - .42, m + e + .42, b + .25, b + hh - .1, (86, 96, 104)) for e in ((-.6, .6) if k == 'great' else (0,))]
                if k == 'round': d.pieslice([*P(m - .7, b + hh + .5), *P(m + .7, b + hh - .5)], 180, 360, fill=T, outline=ink)
                elif k == 'flat': box(m - .7, m + .7, b + hh, b + hh + .15, stone)
                else: poly([(m - w - .25, b + hh), (m + w + .25, b + hh), (m, b + hh + (1.6 if k == 'great' else .6))], T)
        box(z, z + L, 0, top, wall[h['wall']], 2)
        if ro['kind'] == 'parapet': box(z - .05, z + L + .05, top, top + .85, stone); [box(z + L * i / 4 - .2, z + L * i / 4 + .2, top, top + 1.0, stone) for i in range(5)]
        if h['corners'] == 'stones': [box(*((z, z + w) if e == 0 else (z + L - w, z + L)), v, v + .4, stone) for e in (0, 1) for i in range(int((top - .7) / .42)) for v, w in [(.6 + i * .42, .52 if i % 2 else .32)]]
        if ro['kind'] != 'gable': box(z - .1, z + L + .1, top - .3, top + .05, stone if ro['eaves'] == 'cornice' else (120, 92, 66) if ro['eaves'] == 'rafters' else wall['wall5'] if ro['eaves'] == 'brick' else stone)
        if h['band']: box(z, z + L, G, G + .2, stone)
        def win(cu, v, o, i):
            w, hh = o['w'], o['h']; z0, z1 = z + cu - w / 2, z + cu + w / 2
            if o['shutters']:
                for e, a, b in ((-1, z0 - .5, z0), (1, z1, z1 + .5)):
                    if [i, e] in [list(x) for x in o.get('lost', ())]: continue
                    box(a, b, v, v + hh, pa[h['paint2']]); [d.line([P(a, v + hh * k / 9), P(b, v + hh * k / 9)], fill=ink) for k in range(1, 9)] if o['shutters'] == 'slats' else [d.line([P(a, v + hh * k), P(b, v + hh * k)], fill=ink, width=3) for k in (.2, .8)]
            m = .14 if o['frame'] in ('moulded', 'stones') else .06; box(z0 - m, z1 + m, v - .1, v + hh + m, stone)
            if o['head'] == 'hood': box(z0 - .3, z1 + .3, v + hh + .3, v + hh + .48, stone)
            if o['head'] == 'segment': d.pieslice([*P(z0 - .1, v + hh + .45), *P(z1 + .1, v + hh - .25)], 180, 360, fill=stone, outline=ink)
            if o['head'] == 'timber': box(z0 - .25, z1 + .25, v + hh, v + hh + .22, (120, 92, 66))
            box(z0 - .2, z1 + .2, v - .14, v, stone); blind = i in o.get('blind', ()); box(z0, z1, v, v + hh, (186, 134, 106) if blind else (86, 96, 104))
            if not blind: ys = (.5,) if o['window'] == 'sash' else (.36, .69); d.line([P((z0 + z1) / 2, v), P((z0 + z1) / 2, v + hh)], fill=(230, 226, 214), width=2 if o['window'] == 'sash' else 4); [d.line([P(z0, v + hh * y), P(z1, v + hh * y)], fill=(230, 226, 214), width=4 if o['window'] == 'sash' else 2) for y in ys]
        for q, o in enumerate(h['up']): [win(L * (i + .5) / h['bays'], G + q * h['fh'] + o['v'], o, i) for i in range(h['bays'])]
        if h['shop']:
            box(z + .3, z + L - .3, .12, 3.4, pa[h['paint']]); box(z + .3, z + L - .3, 2.8, 3.25, tuple(int(x * .8) for x in pa[h['paint']])); u = z + (h['door'] + .5) * L / h['bays']; box(u - .55, u + .55, .15, 2.65, (70, 62, 54)); [box(a, b, .75, 2.65, (150, 146, 120)) for a, b in ((z + .5, u - .75), (u + .75, z + L - .5)) if b - a > .6]; box(z + h['sign_u'] - .3, z + h['sign_u'] + .3, 2.6, 3.1, (214, 190, 120))
        else:
            o = h['home']; box(z, z + L, 0, .62, stone); u = z + (o['door'] + .5) * L / h['bays']; w = o.get('door_w', 1.12) / 2; b = .12 + .15 * o['steps']; box(u - w - .28, u + w + .28, 0, b + 2.6, stone)
            if o['case'] == 'arch': d.pieslice([*P(u - w, b + 2.16 + w), *P(u + w, b + 2.16 - w)], 180, 360, fill=(86, 96, 104), outline=ink)
            else: box(u - w - (.36 if o['case'] == 'pillars' else .3), u + w + (.36 if o['case'] == 'pillars' else .3), b + 2.85, b + 3.05, stone); box(u - w, u + w, b + 2.1, b + 2.58, (86, 96, 104))
            box(u - w, u + w, b, b + 2.12, pa[h['paint']]); [box(u - w - .2, u + w + .2, .12 + .15 * i, .27 + .15 * i, stone) for i in range(o['steps'])]; d.line([P(u, b), P(u, b + 2.1)], fill=ink, width=2) if o['leaf'] == 'pair' else None
            [win(L * (i + .5) / h['bays'], 1.1, dict(w=1.04, h=1.72, head='flat', window=o['window'], frame=o['frame'], shutters=o['shutters']), i) for i in range(h['bays']) if i != o['door']]
        txt = f"{h['z']:g} to {h['z'] + L:.1f} m, {'shop' if h['shop'] else 'home'}"; d.text((P(z, 0)[0], P(z, 0)[1] + 12), txt, font=f(19, '-Bold'), fill=ink); y = P(z, 0)[1] + 38; line = ''
        for w in (h['word'] + '. ' + '; '.join(h['age'])).split() + [None]:
            if w is None or d.textlength(line + ' ' + (w or ''), font=f(15)) > L * S - 16: d.text((P(z, 0)[0], y), line, font=f(15), fill=ink); y += 19; line = w or ''
            else: line = (line + ' ' + w).strip()
    im.save(out)
if __name__ == '__main__': R = row(); o = sys.argv[1]; json.dump(R, open(o + '/far_row.json', 'w'), indent=1); draw(R, o + '/far_row.png'); [print(h['z'], h['L'], 'shop' if h['shop'] else 'home', 'bays', h['bays'], 'door', h['door'], h.get('sign_u')) for h in R]
