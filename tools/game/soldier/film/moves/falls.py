"""six ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
# the best of about 2,000 dropped men, by where they come to lie, how long it takes and how little they curl up (search.py):
# kick, toss, rl, rr: how the rifle leaves his hands, so that it never goes through him (gun.py)
# fx, fy, fh = how far his back arches, twists and his head is thrown when he is struck. a = the aiming stance he falls from; for each part (when it starts to let go, how long that takes); calf, thigh, sp, sz = degrees his muscles pull knees, hips, back forward and sideways
BEST = dict(
    DownFront={'a': 'B', 'leg_r': (0.01, 0.1), 'leg_l': (0.01, 0.662), 'back': (0.156, 0.246), 'head': (0.128, 0.383), 'arm': (0.01, 0.181), 'calf': 23.827, 'thigh': -41.924, 'sz': -0.51, 'spin': 46.6, 'rl': 0.143, 'rr': 0.16, 'blow': -14.247, 'fx': -28.255, 'fy': 25.071, 'fh': -17.096, 'sp': -1.342, 'push': (-0.298, -0.0, 0.421), 'kick': (-2.68, -0.05, 3.07), 'toss': (0.18, 0.45, 0.48), 'hot': 0.2},
    DownFrontB={'a': 'B', 'leg_r': (0.074, 0.102), 'leg_l': (0.01, 0.481), 'back': (0.205, 0.197), 'head': (0.063, 0.475), 'arm': (0.039, 0.226), 'calf': 44.074, 'thigh': -38.686, 'sz': -20.971, 'spin': 47.774, 'rl': 0.053, 'rr': 0.221, 'blow': -4.945, 'fx': -22.335, 'fy': 41.372, 'fh': -19.406, 'sp': -15.052, 'push': (-0.364, 0.0, 0.617), 'kick': (-2.84, 3.62, -0.85), 'toss': (-0.73, 0.06, 0.98), 'hot': 0.193},
    DownTurn={'a': 'B', 'leg_r': (0.12, 0.275), 'leg_l': (0.089, 0.442), 'back': (0.339, 0.552), 'head': (0.371, 0.115), 'arm': (0.015, 0.127), 'calf': 14.296, 'thigh': 24.716, 'sz': -1.184, 'spin': 170.196, 'rl': 0.105, 'rr': 0.144, 'blow': -54.902, 'fx': -3.198, 'fy': 23.733, 'fh': -8.833, 'sp': -13.197, 'push': (0.484, 0.0, -0.599), 'kick': (-5.15, -3.49, -2.84), 'toss': (0.27, 0.17, 1.1), 'hot': 0.08},
    DownTurnB={'a': 'B', 'leg_r': (0.01, 0.8), 'leg_l': (0.097, 0.417), 'back': (0.362, 0.484), 'head': (0.398, 0.155), 'arm': (0.07, 0.262), 'calf': 41.416, 'thigh': -17.557, 'sz': 3.582, 'spin': 178.193, 'rl': 0.084, 'rr': 0.17, 'blow': -67.706, 'fx': -17.067, 'fy': 12.628, 'fh': -16.431, 'sp': -6.024, 'push': (0.519, 0.0, -0.838), 'kick': (-1.03, -3.73, 0.11), 'toss': (-0.49, 0.28, 0.42), 'hot': 0.141},
    DownBack={'a': 'B', 'leg_r': (0.14, 0.303), 'leg_l': (0.23, 0.238), 'back': (0.268, 0.643), 'head': (0.319, 0.566), 'arm': (0.01, 0.134), 'calf': 26.736, 'thigh': -25.467, 'sz': 7.279, 'spin': 93.922, 'rl': 0.058, 'rr': 0.138, 'blow': -89.224, 'fx': -25.305, 'fy': -11.326, 'fh': -14.871, 'sp': -7.321, 'push': (-0.133, 0.0, -0.266), 'kick': (-4.46, -0.01, 0.81), 'toss': (-1.13, -0.08, 1.01), 'hot': 0.08},
    DownBackB={'a': 'B', 'leg_r': (0.213, 0.286), 'leg_l': (0.244, 0.192), 'back': (0.292, 0.72), 'head': (0.169, 0.8), 'arm': (0.01, 0.1), 'calf': 23.632, 'thigh': -19.325, 'sz': -0.226, 'spin': 33.554, 'rl': 0.071, 'rr': 0.128, 'blow': -78.733, 'fx': -21.702, 'fy': 0.664, 'fh': -16.679, 'sp': 2.04, 'push': (-0.213, -0.0, -0.612), 'kick': (-2.86, -2.02, 2.51), 'toss': (-0.98, 0.28, 0.77), 'hot': 0.132},
)
def best(S, c, dur=2.2):
    """he is struck: for a sixth of a second his back arches or twists and his head is thrown, his hands open, and then his legs go"""
    fl = dict(spine_01=(c['fx'], c['fy'], 0), spine_02=(c['fx'], c['fy'], 0), spine_03=(c['fx'] * .6, c['fy'] * .6, 0), neck_01=(c['fh'], 0, 0), Head=(c['fh'], 0, 0))
    return drop_man(S[c['a']], dur, tones(**{k: (*c[k], .02) for k in ('leg_r', 'leg_l', 'back', 'head', 'arm')}), dict(calf=(c['calf'], 0, 0), thigh=(c['thigh'], 0, 0), spine_01=(c['sp'], 0, c['sz']), spine_02=(c['sp'] * .8, 0, c['sz'])), push=c['push'], spin=c['spin'], blow=(0, 0, c['blow']), rl=c['rl'], rr=c['rr'], flinch=fl, kick=c.get('kick', (0, 0, 0)), toss=c.get('toss', (0, 0, 0)), hot=c.get('hot', .15))
def FALLS(A):
    s = lambda n: A[n]['still']; S = {n: s(n) for n in 'ABC'}
    return dict({n: (lambda c=c: best(S, c)) for n, c in BEST.items()})
