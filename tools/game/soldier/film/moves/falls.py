"""four ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
# the best of about 2,000 dropped men, by where they come to lie, how long it takes and how little they curl up (search.py):
# a = the aiming stance he falls from; for each part (when it starts to let go, how long that takes); calf, thigh, sp, sz = degrees his muscles pull knees, hips, back forward and sideways
BEST = dict(
    DownFront={'a': 'B', 'leg_r': (0.051, 0.316), 'leg_l': (0.113, 0.218), 'back': (0.111, 0.273), 'head': (0.019, 0.196), 'arm': (0.05, 0.282), 'calf': 44.229, 'thigh': -1.154, 'sp': -6.496, 'sz': -0.581, 'push': (-0.143, -0.0, 0.69), 'spin': 81.816, 'blow': 13.722, 'rl': 0.448, 'rr': 0.446},
    DownTurn={'a': 'B', 'leg_r': (0.02, 0.3), 'leg_l': (0.06, 0.35), 'back': (0.051, 0.182), 'head': (0.01, 0.277), 'arm': (0.049, 0.149), 'calf': 40.517, 'thigh': -17.3, 'sp': 1.255, 'sz': 8.551, 'push': (-0.06, 0.0, 0.192), 'spin': 158.77, 'blow': -24.439, 'rl': 0.445, 'rr': 0.487},
    DownSit={'a': 'A', 'leg_r': (0.02, 0.3), 'leg_l': (0.06, 0.35), 'back': (0.098, 0.569), 'head': (0.18, 0.349), 'arm': (0.049, 0.279), 'calf': 16.745, 'thigh': -17.162, 'sp': -5.465, 'sz': -27.909, 'push': (-0.65, 0.0, 0.255), 'spin': 86.348, 'blow': -14.523, 'rl': 0.447, 'rr': 0.43},
    DownBack={'a': 'A', 'leg_r': (0.092, 0.488), 'leg_l': (0.052, 0.388), 'back': (0.308, 0.405), 'head': (0.125, 0.518), 'arm': (0.062, 0.258), 'calf': 29.612, 'thigh': -15.465, 'sp': -3.75, 'sz': 5.545, 'push': (0.28, 0.0, -1.293), 'spin': 126.324, 'blow': -47.756, 'rl': 0.553, 'rr': 0.583},
)
def best(S, c, dur=2.2):
    return drop_man(S[c['a']], dur, tones(**{k: (*c[k], .02) for k in ('leg_r', 'leg_l', 'back', 'head', 'arm')}), dict(calf=(c['calf'], 0, 0), thigh=(c['thigh'], 0, 0), spine_01=(c['sp'], 0, c['sz']), spine_02=(c['sp'] * .8, 0, c['sz'])), push=c['push'], spin=c['spin'], blow=(0, 0, c['blow']), rl=c['rl'], rr=c['rr'])
def FALLS(A):
    s = lambda n: A[n]['still']; S = {n: s(n) for n in 'ABC'}
    return dict({n: (lambda c=c: best(S, c)) for n, c in BEST.items()})
