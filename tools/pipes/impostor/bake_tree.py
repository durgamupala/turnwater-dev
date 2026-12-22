import sys, os; sys.path[:0] = [os.environ.get('PYX', ''), os.path.dirname(__file__)]
import tree_dense, bake_views
out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])   # out = .../<species>_v<k>
sp, v = os.path.basename(out).rsplit('_', 1); g = dict(oak=(1.75, 1.7, 1.3), alder=(1.7, 1.65, 1.2), birch=(1, .95, .9))[sp]
S, h, r = tree_dense.build(f'{os.environ["TREES"]}/{sp}_tree.glb', f'{sp}_{v}_LOD0', 5, size=0.55, spread=0.33, green=g); sc = max(h, 2 * r) * 1.03
import json; json.dump(dict(scale=sc, cy=sc / 2 - 0.3), open(out + '.meta.json', 'w'))
S.cycles.transparent_max_bounces = 32
bake_views.run(S, out, (0, 0, sc / 2 - 0.3), sc, 16, 3, [0], None, 512, int(os.environ.get('SPP', 40)), part=(part, parts), budget=int(os.environ.get('BUDGET', 400)))
