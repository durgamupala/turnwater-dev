"""What stands where in the walkable street, after game/src/foot/town.ts of the walking page: x = w (across, + = the far side), z = s (along). One list for houses, ground, walls and light."""
HALF = 6.7; END = 76.; PAVE = .12
CUT = ((27., 31.2), (60.4, 64.4)); BACK = (18.4, 22.4); B0, B1 = -5., 66.
BAKERY = (9.3, 16.3, 6.7, 16.7)          # z from, to; x from, to: a piece of its own, made elsewhere, gone on day 5
HOME = (8., 20., -7.4, -17.); PATH = (20.2, 22.6)
PLOT = (23., 35.5)                       # houses 7 and 8 of the back lane: two shut houses on day 1, grass from day 2
GAP = (18., 22.8); YARD = -.6            # the piece of the lane's end wall that a shell can bring down, and how far its floor reaches into the lane; behind it a passage runs back to the street
SHOP = (1., 11.)                         # the brothers' workshop on the back lane, can be entered: made elsewhere, a plain front until then
# far row, near row, back lane: side (+1 = the front looks toward -x), front x, z from, length, floors, floor height, wall, roof, shop, dormers, paint
# what makes every house of your own row itself (deep.py house()): colours are linear; u = metres along its front from the yard's side
LOOKS = {
    ('near', -7): dict(tone=(.98, 1., .95), coat='wall4', wear=.22, bays=2, w=1.0, jamb='plain', top='lintel', sash='sash', corner=None, eaves='rafters', rise=3.4, dorm=[(.5, .24)], hood='gable', chim=.72, lost=(2, 1, -1), sink=.4, trim=(.16, .175, .15), paint=(.115, .075, .04), home=dict(door=1, case='flat', leaf='panels', steps=1, frame='plain', window='sash', shutters='slats', bays=2)),
    ('near', 0): dict(coat=None, bays=3, w=.98, tall=.94, jamb='brick', top='arch', sash='two', corner=None, eaves='rafters', rise=4.1, dorm=[(.27, .2), (.73, .2)], hood='gable', chim=.80, sink=.2, shop='boots', door=1.28, paint=(.085, .052, .030), trim=(.12, .125, .10), tone=(.92, .86, .80), words=[('J. HOLLIS', .56, 72), ('BOOTS & REPAIRS', .84, 40)], box=[(1, 1)]),
    ('near', 23): dict(coat='wall2', wear=.35, shop='provisions', door=4.16, paint=(.046, .129, .133), trim=(.075, .14, .115), tone=(1.04, 1., .92), words=[('PROVISIONS', .16, 46), ('E. MARLOWE', .5, 72), ('TEA & SALT FISH', .84, 42)], hang=[(.98, 0), (1.62, 1), (5.75, 1), (6.35, 0), (7.2, 0)]),
    ('near', 31): dict(tone=(1.30, 1.14, .84), coat='wall0', wear=.18, bays=3, w=.96, tall=.96, jamb='stone', top='lintel', sash='sash', corner='brick', eaves='rafters', rise=3.9, dorm=[(.5, .22)], hood='gable', chim=.16, sink=0., trim=(.050, .085, .115), paint=(.050, .085, .115), box=[(1, 0), (1, 2)], home=dict(door=2, case='pillars', leaf='panels', steps=2, frame='stones', window='sash', shutters='slats', bays=3)),
    ('near', 39): dict(sign_at=8.45, coat=None, bays=4, w=.94, jamb='plain', top='hood', sash='sash', shut=False, corner='stone', eaves='cornice', rise=3.3, dorm=[(.22, .24), (.5, .24), (.78, .24)], chim=.86, sink=0., shop='candles', door=6.7, paint=(.030, .038, .060), trim=(.03, .038, .06), tone=(.86, .80, .76), words=[('CANDLES', .15, 46), ('R. ASHDOWN', .5, 72), ('LAMPS', .85, 46)], hang=[(1.2, 2), (2.0, 2), (4.6, 2)]),
    ('near', 48): dict(tone=(1.16, 1.12, 1.04), coat='wall4', wear=.30, bays=3, w=1.0, jamb='stone', top='arch', sash='two', corner='brick', eaves='rafters', rise=4.4, dorm=[(.5, .2)], hood='gable', chim=.12, sink=0., lost=(2, 0, -1), trim=(.115, .10, .075), paint=(.10, .078, .05), home=dict(door=0, case='arch', leaf='pair', steps=1, frame='stones', window='casement', shutters='slats', bays=3)),
    ('near', 56): dict(coat='wall1', wear=.42, bays=3, w=1.08, tall=.9, jamb='stone', top='lintel', sash='two', corner='stone', eaves='rafters', rise=4.6, dorm=[(.3, .2), (.7, .2)], chim=.5, sink=.0, shop='saddler', door=6.9, paint=(.095, .080, .040), trim=(.10, .085, .05), tone=(.90, .98, .86), words=[('A. FENWICK', .25, 68), ('SADDLER & HARNESS', .77, 46)], hang=[(1.0, 3), (4.9, 3)]),
    ('near', 65): dict(coat='wall2', wear=.25, bays=3, w=1.04, jamb='plain', top='hood', sash='many', corner='stone', eaves='cornice', rise=3.5, dorm=[(.5, .25)], chim=.14, sink=0., shop='tavern', door=2.3, paint=(.034, .060, .042), trim=(.045, .07, .05), tone=(1.18, 1., .74), words=[('ALES & SUPPERS', .17, 46), ('THE FERRYMAN', .53, 72)]),
    # the far row, after far_row.py's sheet: it lies in shade in the morning, so it lives by its outlines
    ('far', -7): dict(coat=None, bays=3, w=1.0, jamb='plain', top='hood', sash='sash', shut=False, blind=[(2, 0)], corner='stone', eaves='cornice', rise=3.3, dorm=[(.5, .25)], chim=.80, sink=0., paint=(.040, .075, .055), trim=(.040, .075, .055), home=dict(door=1, case='pillars', leaf='panels', steps=2, frame='moulded', window='sash', shutters='', bays=3, grate=2)),
    ('far', 1): dict(coat='wall1', wear=.26, bays=3, w=1.08, tall=.84, jamb='plain', top='timber', sash='two', shut='boards', lost=(1, 0, 1), corner=None, eaves='rafters', rise=4.4, dorm=[(.28, .2), (.72, .2)], hood='gable', chim=.06, sink=.35, shop='locks', sign=0, door=1.75, paint=(.10, .070, .038), trim=(.12, .085, .048), name='T. ARKWELL', left='', right='LOCKS & KEYS'),
    ('far', 16): dict(coat='wall0', wear=.16, grain=.24, bays=4, w=1.02, jamb='plain', top='hood', sash='two', corner='stone', eaves='cornice', rise=3.5, dorm=[(.30, .26), (.70, .26)], chim=.45, sink=0., lost=(2, 3, 1), shop='tailor', sign=None, door=6.69, paint=(.045, .060, .095), trim=(.055, .075, .115), name='H. PELLOW', left='TAILOR', right='MENDING'),
    ('far', 31): dict(coat='wall3', wear=.04, grain=.26, bays=3, w=.95, jamb='plain', top='arch', sash='two', lost=(2, 0, -1), corner=None, eaves='gable', rise=4.3, chim=.62, sink=0., ties=[.35, 2.45, 4.95, 7.05], paint=(.060, .100, .080), trim=(.060, .100, .080), home=dict(door=2, case='arch', leaf='pair', steps=1, door_w=1.2, frame='moulded', window='casement', shutters='slats', bays=3)),
    ('far', 39): dict(coat=None, bays=3, w=1.12, tall=.92, jamb='stone', top='arch', sash='sash', shut=False, corner='stone', eaves='brick', rise=3.9, dorm=[(.28, .22), (.72, .22)], hood='flat', chim=.08, sink=0., shop='tavern', sign=2, door=3.5, paint=(.115, .080, .036), trim=(.09, .10, .075), name='M. DUNNE', left='HOT PIES', right='TEA'),
    ('far', 46): dict(coat='wall2', wear=.26, grain=.21, bays=3, w=.96, jamb='plain', top='lintel', sash='sash', shut='boards', lost=(1, 2, 1), corner=None, eaves='cornice', rise=3.4, dorm=[(.30, .25), (.70, .25)], hood='gable', chim=.80, sink=0., paint=(.055, .080, .125), trim=(.055, .080, .125), home=dict(door=1, case='hood', leaf='planks', steps=3, frame='stones', window='sash', shutters='boards', bays=3, grate=2)),
    ('far', 53): dict(coat='wall4', wear=.24, bays=3, w=1.02, tall=.9, jamb='stone', top='lintel', sash='two', lost=(1, 0, -1), corner='stone', eaves='rafters', rise=4.2, dorm=[], great=(.5, 3.0, 1.9), chim=.04, sink=0., shop='clocks', sign=3, door=3.6, paint=(.040, .062, .050), trim=(.13, .105, .065), name='S. ORRIN', left='CLOCKS', right='WATCHES'),
    ('far', 64): dict(coat='wall1', wear=.06, grain=.24, bays=4, w=1.02, jamb='plain', top='hood', sash='sash', shut=False, corner='stone', eaves='cornice', parapet=.8, rise=3.2, dorm=[(.32, .30), (.68, .30)], chim=.44, sink=0., paint=(.075, .050, .030), trim=(.075, .050, .030), home=dict(door=3, case='pillars', leaf='pair', steps=2, door_w=1.35, frame='moulded', window='sash', shutters='', bays=4, grate=3)),
}
def rows():
    F = []
    def row(name, face, x, z0, z1, spec, deep):
        n = sum(s[0] for s in spec); z = z0
        for i, (k, *r) in enumerate(spec): L = (z1 - z0) * k / n; F.append(dict(row=name, s=face, x=x + (.0, .16, .05, .22)[i % 4], z=z, L=L + .004, deep=deep, floors=r[0], fh=r[1], wall=r[2], roof=r[3], shop=r[4], dorm=r[5], k=r[6])); z += L
    row('far', 1, HALF, -7, 9.3, [(8, 3, 3.1, 'wall5', 'roof2', False, 1, 0), (8.3, 2, 3.2, 'wall1', 'roof1', True, 2, 1)], 8.6)
    row('far', 1, HALF, 16.3, 27, [(10.7, 3, 3.05, 'wall0', 'roof0', True, 2, 2)], 8.6)
    row('far', 1, HALF, 31.2, 60.4, [(7.4, 3, 3.15, 'wall3', 'roof3', False, 1, 3), (7., 2, 3.2, 'wall5', 'roof0', True, 2, 0), (7.6, 3, 3.05, 'wall2', 'roof1', False, 2, 1), (7.2, 2, 3.3, 'wall4', 'roof2', True, 1, 2)], 8.6)
    row('far', 1, HALF, 64.4, 73.6, [(9.2, 3, 3.1, 'wall1', 'roof0', False, 2, 3)], 8.6)
    row('near', -1, -HALF, -7, 7.8, [(7., 3, 3.2, 'wall1', 'roof1', False, 1, 2), (7.8, 2, 3.2, 'wall4', 'roof3', True, 2, 1)], 8.6)
    row('near', -1, -HALF, 22.6, 73.6, [(8.6, 3, 3.1, 'wall4', 'roof2', True, 2, 0), (7.6, 2, 3.25, 'wall0', 'roof0', False, 1, 3), (9.2, 3, 3.05, 'wall3', 'roof1', True, 2, 1), (8.2, 3, 3.15, 'wall2', 'roof3', False, 0, 2), (8.8, 2, 3.3, 'wall5', 'roof0', True, 2, 0), (8.6, 3, 3.1, 'wall1', 'roof2', True, 1, 3)], 8.6)
    row('back', 1, BACK[1] + .3, 11, 23, [(12, 2, 3., 'wall2', 'roof1', False, 2, 1)], 7.6)
    row('back', 1, BACK[1] + .3, 35.5, 66, [(10, 2, 3.05, 'wall4', 'roof0', False, 1, 0), (10.3, 2, 3., 'wall0', 'roof2', False, 2, 3), (10.2, 2, 3.1, 'wall5', 'roof1', False, 1, 2)], 7.6)
    row('shop', 1, BACK[1] + .3, *SHOP, [(10, 2, 3.1, 'wall5', 'roof3', False, 0, 1)], 7.6)
    row('shut', 1, BACK[1] + .3, *PLOT, [(6.2, 2, 3., 'wall1', 'roof2', False, 1, 2), (6.3, 2, 3., 'wall3', 'roof0', False, 1, 0)], 7.6)
    for k in LOOKS:
        if k[0] == 'far': LOOKS[k].setdefault('grain', .18); LOOKS[k].setdefault('gaps', .004)  # coarser edges of the plaster, on the side in the shade
    for h in F: h['look'] = LOOKS.get((h['row'], round(h['z'] + .001)), {})
    return F
