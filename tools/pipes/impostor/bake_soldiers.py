"""bake_soldiers.py out man part parts [res spp frames views]   (PPL = folder of unpacked tribe glbs). View rows: elevation 20 and 42."""
import sys, os, math, time; sys.path[:0] = [os.environ.get('PYX', ''), os.path.dirname(os.path.abspath(__file__))]
import bpy, bake_views, soldier
out, man, part, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); res = int(sys.argv[5]) if len(sys.argv) > 5 else 72; spp = int(sys.argv[6]) if len(sys.argv) > 6 else 64
frames = eval(sys.argv[7]) if len(sys.argv) > 7 else range(soldier.FRAMES); views = eval(sys.argv[8]) if len(sys.argv) > 8 else [(e, k) for e in (20, 42) for k in range(12)]
SCALE, CZ, A = 2.3, 1.05, 12; os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; piv, cam = bake_views.setup(S, res, spp, SCALE); piv.location = (0, 0, CZ); D = SCALE * 3; t0 = time.time(); n = 0
for f in [f for i, f in enumerate(frames) if i % parts == part]:
    todo = [(e, k) for e, k in views if not os.path.exists(f'{out}/m{man}_f{f:02d}_e{e}_a{k:02d}.exr')]
    if not todo: continue
    if time.time() - t0 > float(os.environ.get('BUDGET', 400)): print('BUDGET'); sys.exit(3)
    soldier.build(man, f, os.environ['PPL'])
    for e, k in todo:
        r = math.radians(e); cam.location = (0, -math.cos(r) * D, math.sin(r) * D); cam.rotation_euler = (math.pi / 2 - r, 0, 0); piv.rotation_euler[2] = 2 * math.pi * k / A; p = f'{out}/m{man}_f{f:02d}_e{e}_a{k:02d}.exr'
        S.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.exr', p); n += 1
    print(man, f, f'{time.time() - t0:.0f}s', n, flush=True)
print('DONE')
