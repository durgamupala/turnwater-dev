"""four ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
# the best of about 2,000 dropped men, by where they come to lie, how long it takes and how little they curl up (search.py):
# fx, fy, fh = how far his back arches, twists and his head is thrown when he is struck. a = the aiming stance he falls from; for each part (when it starts to let go, how long that takes); calf, thigh, sp, sz = degrees his muscles pull knees, hips, back forward and sideways
BEST = dict(
    DownFront={'a': 'B', 'leg_r': (0.103, 0.163), 'leg_l': (0.056, 0.358), 'back': (0.209, 0.47), 'head': (0.135, 0.192), 'arm': (0.01, 0.257), 'calf': 11.947, 'thigh': -13.294, 'sz': -8.667, 'spin': 86.356, 'rl': 0.237, 'rr': 0.148, 'blow': -21.971, 'fx': -22.336, 'fy': 29.954, 'fh': -11.556, 'sp': 8.582, 'push': (-0.166, -0.0, 0.386)},
    DownTurn={'a': 'B', 'leg_r': (0.085, 0.487), 'leg_l': (0.108, 0.206), 'back': (0.279, 0.695), 'head': (0.324, 0.204), 'arm': (0.042, 0.207), 'calf': 28.062, 'thigh': 7.949, 'sz': -1.901, 'spin': 139.251, 'rl': 0.197, 'rr': 0.212, 'blow': -63.354, 'fx': -9.554, 'fy': 20.247, 'fh': -9.399, 'sp': 6.965, 'push': (0.641, 0.0, -0.367)},
    DownSit={'a': 'C', 'leg_r': (0.184, 0.159), 'leg_l': (0.095, 0.35), 'back': (0.295, 0.191), 'head': (0.159, 0.166), 'arm': (0.016, 0.133), 'calf': 25.766, 'thigh': -46.015, 'sz': 10.887, 'spin': 33.87, 'rl': 0.156, 'rr': 0.231, 'blow': -71.528, 'fx': -16.076, 'fy': 25.749, 'fh': -6.776, 'sp': 17.497, 'push': (-0.209, 0.0, 0.042)},
    DownBack={'a': 'B', 'leg_r': (0.144, 0.328), 'leg_l': (0.165, 0.137), 'back': (0.307, 0.377), 'head': (0.194, 0.42), 'arm': (0.013, 0.202), 'calf': 27.89, 'thigh': -17.931, 'sz': -3.425, 'spin': 92.975, 'rl': 0.11, 'rr': 0.24, 'blow': -55.997, 'fx': -13.691, 'fy': -16.231, 'fh': -8.78, 'sp': -4.79, 'push': (-0.124, 0.0, -0.481)},
)
def best(S, c, dur=2.2):
    """he is struck: for a sixth of a second his back arches or twists and his head is thrown, his hands open, and then his legs go"""
    fl = dict(spine_01=(c['fx'], c['fy'], 0), spine_02=(c['fx'], c['fy'], 0), spine_03=(c['fx'] * .6, c['fy'] * .6, 0), neck_01=(c['fh'], 0, 0), Head=(c['fh'], 0, 0))
    return drop_man(S[c['a']], dur, tones(**{k: (*c[k], .02) for k in ('leg_r', 'leg_l', 'back', 'head', 'arm')}), dict(calf=(c['calf'], 0, 0), thigh=(c['thigh'], 0, 0), spine_01=(c['sp'], 0, c['sz']), spine_02=(c['sp'] * .8, 0, c['sz'])), push=c['push'], spin=c['spin'], blow=(0, 0, c['blow']), rl=c['rl'], rr=c['rr'], flinch=fl)
def FALLS(A):
    s = lambda n: A[n]['still']; S = {n: s(n) for n in 'ABC'}
    return dict({n: (lambda c=c: best(S, c)) for n, c in BEST.items()})
