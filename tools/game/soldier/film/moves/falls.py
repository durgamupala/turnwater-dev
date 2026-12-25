"""four ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
def FALLS(A):
    s = lambda n: A[n]['still']
    return dict(
        DownFront=lambda: drop_man(s('B'), 2.2, tones(leg=(.04, .22, .02), back=(.1, .4, .03), head=(.05, .3, .04), arm=(.12, .3, .03)), dict(calf=(25, 0, 0), spine_01=(18, 0, 0), spine_02=(14, 0, 0)), push=(0, 0, .5), rl=.22, rr=.34),
        DownTurn=lambda: drop_man(s('A'), 2.2, tones(leg_r=(.02, .16, .01), leg_l=(.16, .35, .03), back=(.12, .4, .03), head=(.05, .3, .04), arm=(.1, .3, .03)), dict(calf=(22, 0, 0), spine_01=(6, 0, 12), spine_02=(4, 0, 12)), push=(-.75, 0, .15), spin=110, rl=.15, rr=.3),
        DownBack=lambda: drop_man(s('A'), 2.2, tones(leg=(.05, .3, .02), back=(.12, .4, .03), head=(.04, .3, .04), arm=(.1, .3, .03)), dict(calf=(30, 0, 0), thigh=(-14, 0, 0), spine_01=(8, 0, 0)), push=(0, 0, -.9), blow=(0, 0, -14), rl=.14, rr=.3),
        DownSit=lambda: drop_man(s('C'), 2.6, tones(leg=(.05, .5, .02), back=(.3, .7, .04), head=(.2, .5, .05), arm=(.25, .5, .03)), dict(calf=(60, 0, 0), thigh=(-45, 0, 0), spine_01=(16, 0, 4), spine_02=(12, 0, 4)), push=(.1, 0, -.35), rl=.3, rr=.5))
