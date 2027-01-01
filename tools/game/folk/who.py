"""Who is made, from which parts of the finished person, with how many triangles each (near; middle; far) and which dye.
slot 15 keeps its own colours, 8 is dyed with the person's coat colour, 9 with the second colour (game/src/next/crowd.ts)"""
WHO = {
 'adam': dict(parts={0: ('hand', 900, 15, .0), 1: ('head', 2700, 15, .0), 2: ('eyes', 260, 15, 0), 4: ('bits', 500, 15, 0), 6: ('cloth', 3000, 15, 0), 7: ('cloth', 1000, 8, 0), 8: ('boot', 500, 15, 0), 9: ('cloth', 1100, 9, 0), 10: ('cloth', 60, 9, 0), 12: ('hair', 1700, 15, 0)}),
 'victor': dict(parts={0: ('hand', 700, 15, 0), 1: ('head', 2700, 15, 0), 2: ('eyes', 260, 15, 0), 6: ('cloth', 1100, 15, 0), 7: ('cloth', 140, 9, 0), 8: ('cloth', 1300, 8, 0), 9: ('cloth', 3000, 8, 0), 10: ('boot', 400, 15, 0), 12: ('hair', 1700, 15, 0)}),
 'senior': dict(parts={0: ('cloth', 9000, 15, 0), 1: ('head', 3000, 15, 0), 2: ('hair', 1400, 15, 0)}),
 'tove': dict(parts={0: ('head', 2700, 15, 0), 1: ('hair', 1000, 15, 0), 4: ('hand', 1500, 15, 0), 5: ('cloth', 4600, 8, 0)}),
 'rosa': dict(parts={0: ('cloth', 4300, 8, 0), 1: ('hand', 900, 15, 0), 2: ('head', 2700, 15, 0), 3: ('head', 250, 15, 0), 4: ('eyes', 260, 15, 0), 8: ('hair', 2200, 15, 0)}),
}
FINE = {'head': 2.6, 'eyes': 3.0, 'hand': 1.5, 'hair': 1.5, 'cloth': 1.0, 'boot': .8, 'bits': 1.2}   # how much more of the sheet a hand's breadth of it gets
