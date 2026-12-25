"""four ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
# the best of about 2,000 dropped men, by where they come to lie, how long it takes and how little they curl up (search.py):
# fx, fy, fh = how far his back arches, twists and his head is thrown when he is struck. a = the aiming stance he falls from; for each part (when it starts to let go, how long that takes); calf, thigh, sp, sz = degrees his muscles pull knees, hips, back forward and sideways
BEST = dict(
    DownFront={'a': 'B', 'leg_r': (0.103, 0.163), 'leg_l': (0.056, 0.358), 'back': (0.209, 0.47), 'head': (0.135, 0.192), 'arm': (0.01, 0.257), 'calf': 11.947, 'thigh': -13.294, 'sz': -8.667, 'spin': 86.356, 'rl': 0.237, 'rr': 0.148, 'blow': -21.971, 'fx': -22.336, 'fy': 29.954, 'fh': -25.68, 'sp': 8.582, 'push': (-0.166, -0.0, 0.386)},
    DownTurn={'a': 'B', 'leg_r': (0.083, 0.47), 'leg_l': (0.106, 0.218), 'back': (0.274, 0.682), 'head': (0.327, 0.199), 'arm': (0.04, 0.204), 'calf': 28.014, 'thigh': 7.031, 'sz': -1.745, 'spin': 141.854, 'rl': 0.158, 'rr': 0.182, 'blow': -64.36, 'fx': -9.578, 'fy': 20.422, 'fh': -19.845, 'sp': 7.672, 'push': (0.648, 0.0, -0.36)},
    DownSit={'a': 'C', 'leg_r': (0.194, 0.168), 'leg_l': (0.103, 0.355), 'back': (0.309, 0.193), 'head': (0.165, 0.16), 'arm': (0.01, 0.125), 'calf': 24.477, 'thigh': -45.926, 'sz': 9.442, 'spin': 37.399, 'rl': 0.205, 'rr': 0.22, 'blow': -72.553, 'fx': -16.05, 'fy': 24.885, 'fh': -20.914, 'sp': 16.672, 'push': (-0.201, -0.0, 0.035)},
    DownBack={'a': 'B', 'leg_r': (0.143, 0.335), 'leg_l': (0.167, 0.152), 'back': (0.296, 0.359), 'head': (0.196, 0.407), 'arm': (0.011, 0.207), 'calf': 26.248, 'thigh': -17.409, 'sz': -2.665, 'spin': 90.518, 'rl': 0.1, 'rr': 0.24, 'blow': -55.83, 'fx': -14.018, 'fy': -15.867, 'fh': -29.52, 'sp': -4.474, 'push': (-0.1, 0.0, -0.486)},
)
def best(S, c, dur=2.2):
    """he is struck: for a sixth of a second his back arches or twists and his head is thrown, his hands open, and then his legs go"""
    fl = dict(spine_01=(c['fx'], c['fy'], 0), spine_02=(c['fx'], c['fy'], 0), spine_03=(c['fx'] * .6, c['fy'] * .6, 0), neck_01=(c['fh'], 0, 0), Head=(c['fh'], 0, 0))
    return drop_man(S[c['a']], dur, tones(**{k: (*c[k], .02) for k in ('leg_r', 'leg_l', 'back', 'head', 'arm')}), dict(calf=(c['calf'], 0, 0), thigh=(c['thigh'], 0, 0), spine_01=(c['sp'], 0, c['sz']), spine_02=(c['sp'] * .8, 0, c['sz'])), push=c['push'], spin=c['spin'], blow=(0, 0, c['blow']), rl=c['rl'], rr=c['rr'], flinch=fl)
def FALLS(A):
    s = lambda n: A[n]['still']; S = {n: s(n) for n in 'ABC'}
    return dict({n: (lambda c=c: best(S, c)) for n, c in BEST.items()})
