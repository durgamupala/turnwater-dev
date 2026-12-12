# Put Cycles on the GPU, for real (12 Dec): the old pattern set compute_device_type='OPTIX', called get_devices() (which
# succeeds with no OPTIX card), broke out of the loop and enabled every listed device, i.e. only the CPU, so pod renders
# ran Cycles on CPU at 0% GPU for hours. Here a backend counts only if it lists a device of its own type; only those
# devices are enabled; the choice is printed (CYCLES_DEVICE) so logs show it. REQUIRE_GPU=1 exits 4 when none is found.
import bpy, os, sys
def use_gpu(scene=None):
  sc = scene or bpy.context.scene; sc.render.engine = 'CYCLES'
  try: pr = bpy.context.preferences.addons['cycles'].preferences
  except Exception as e: print('CYCLES_DEVICE CPU (no cycles prefs: %r)' % e); return 'CPU'
  for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
    try:
      pr.compute_device_type = t; pr.refresh_devices() if hasattr(pr, 'refresh_devices') else pr.get_devices()
    except Exception: continue
    gpus = [d for d in pr.devices if d.type == t]
    if gpus:
      for d in pr.devices: d.use = (d.type == t)
      sc.cycles.device = 'GPU'; print('CYCLES_DEVICE', t, [d.name for d in gpus]); return t
  try: pr.compute_device_type = 'NONE'
  except Exception: pass
  sc.cycles.device = 'CPU'; print('CYCLES_DEVICE CPU (no GPU backend lists a device)')
  if os.environ.get('REQUIRE_GPU') == '1': sys.exit(4)
  return 'CPU'
