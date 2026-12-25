"""four ways to go down"""
from limp import *
def tones(**k):
    def f(g, t): d, a, b = k.get(g, k.get(g[:-2], k.get('all', (.05, .3, .03)))); return b + (1 - b) * (1 - sm(d, d + a, t))
    return f
# the best of about 2,000 dropped men, by where they come to lie, how long it takes and how little they curl up (search.py):
# fx, fy, fh = how far his back arches, twists and his head is thrown when he is struck. a = the aiming stance he falls from; for each part (when it starts to let go, how long that takes); calf, thigh, sp, sz = degrees his muscles pull knees, hips, back forward and sideways
BEST = dict(
    DownFront={'a': 'B', 'leg_r': (0.049, 0.113), 'leg_l': (0.034, 0.443), 'back': (0.178, 0.468), 'head': (0.144, 0.136), 'arm': (0.044, 0.168), 'calf': 12.068, 'thigh': -9.935, 'sz': -23.23, 'spin': 36.289, 'rl': 0.066, 'rr': 0.12, 'blow': -20.62, 'fx': -21.045, 'fy': 37.026, 'fh': -11.643, 'sp': -17.617, 'push': (-0.109, -0.0, 0.731), 'kick': (7.0, -0.298, -0.777), 'hot': 0.08},
    DownTurn={'a': 'B', 'leg_r': (0.051, 0.784), 'leg_l': (0.11, 0.346), 'back': (0.297, 0.364), 'head': (0.4, 0.164), 'arm': (0.017, 0.261), 'calf': 28.912, 'thigh': 11.52, 'sz': -6.183, 'spin': 152.935, 'rl': 0.056, 'rr': 0.249, 'blow': -58.196, 'fx': -7.036, 'fy': 13.686, 'fh': -11.271, 'sp': 1.592, 'push': (0.594, 0.0, -0.715), 'kick': (1.838, 4.647, -0.429), 'hot': 0.103},
    DownSit={'a': 'C', 'leg_r': (0.221, 0.107), 'leg_l': (0.133, 0.243), 'back': (0.213, 0.27), 'head': (0.163, 0.172), 'arm': (0.029, 0.15), 'calf': 27.489, 'thigh': -65.199, 'sz': -1.01, 'spin': 36.198, 'rl': 0.069, 'rr': 0.305, 'blow': -71.398, 'fx': -17.22, 'fy': 22.419, 'fh': -1.658, 'sp': 24.673, 'push': (0.215, 0.0, -0.385), 'kick': (4.696, 2.715, -1.103), 'hot': 0.1},
    DownBack={'a': 'B', 'leg_r': (0.176, 0.218), 'leg_l': (0.18, 0.203), 'back': (0.352, 0.551), 'head': (0.143, 0.597), 'arm': (0.01, 0.162), 'calf': 32.534, 'thigh': -28.136, 'sz': 0.72, 'spin': 79.755, 'rl': 0.053, 'rr': 0.317, 'blow': -38.657, 'fx': -23.793, 'fy': -20.882, 'fh': -6.872, 'sp': -7.959, 'push': (-0.253, -0.0, -0.938), 'kick': (4.783, 2.932, 3.728), 'hot': 0.08},
)
def best(S, c, dur=2.2):
    """he is struck: for a sixth of a second his back arches or twists and his head is thrown, his hands open, and then his legs go"""
    fl = dict(spine_01=(c['fx'], c['fy'], 0), spine_02=(c['fx'], c['fy'], 0), spine_03=(c['fx'] * .6, c['fy'] * .6, 0), neck_01=(c['fh'], 0, 0), Head=(c['fh'], 0, 0))
    return drop_man(S[c['a']], dur, tones(**{k: (*c[k], .02) for k in ('leg_r', 'leg_l', 'back', 'head', 'arm')}), dict(calf=(c['calf'], 0, 0), thigh=(c['thigh'], 0, 0), spine_01=(c['sp'], 0, c['sz']), spine_02=(c['sp'] * .8, 0, c['sz'])), push=c['push'], spin=c['spin'], blow=(0, 0, c['blow']), rl=c['rl'], rr=c['rr'], flinch=fl, kick=c.get('kick', (0, 0, 0)), hot=c.get('hot', .15))
def FALLS(A):
    s = lambda n: A[n]['still']; S = {n: s(n) for n in 'ABC'}
    return dict({n: (lambda c=c: best(S, c)) for n, c in BEST.items()})
