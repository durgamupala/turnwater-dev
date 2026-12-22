import sys, os; sys.path[:0] = [os.environ.get('PYX', ''), os.path.dirname(__file__)]
import goat_groom, bake_views
out, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); F = 12; res, spp = 256, int(os.environ.get('SPP', 64))
S, rig, ob, co, setf, T = goat_groom.build()
bake_views.run(S, out, (0.0, 0.0, 0.82), 1.9, 16, 6, [T * i / F for i in range(F)], setf, res, spp, part=(part, parts), budget=int(os.environ.get('BUDGET', 400)))
