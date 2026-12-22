# Even out big dark blotches in the skirt's baked hide colour (a stain read as a thigh pushing through in Sprint)
import bpy, sys, os, numpy as np
from scipy.ndimage import gaussian_filter
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
K = float(os.environ.get('DS_K', '0.75')); SIG = float(os.environ.get('DS_SIG', '40')); PAT = os.environ.get('DS_IMG', 'hl_hide_coat_skirt_col')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
for im in [i for i in bpy.data.images if i.name in PAT.split(',')]:
  w, h = im.size; px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
  rgb = px[..., :3]; L = rgb.mean(2); med = np.median(L)
  B = gaussian_filter(L, SIG); g = np.clip((med / np.maximum(B, 1e-3)) ** K, 0.6, 1.25)
  px[..., :3] = np.clip(rgb * g[..., None], 0, 1)
  p = '/tmp/dv/tx/%s_ds.png' % im.name; im.pixels[:] = px.ravel(); im.filepath_raw = p; im.file_format = 'PNG'; im.save()
  im.filepath = p; im.source = 'FILE'; im.reload(); print('DESTAIN', im.name, round(float(med), 3), round(float(g.min()), 2), round(float(g.max()), 2))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
