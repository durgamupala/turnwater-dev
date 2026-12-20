# Eye-check sheet of hair_styles.json presets: a small patch of each style hanging from a bar, rendered with Cycles.
#   blender -b -P style_sheet.py -- OUT.png [--styles a,b,..] [--colours c1,c2,..]
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'fibres'))
from core import ringlets, to_curves, hair_material
J = json.load(open(os.path.join(HERE, 'hair_styles.json')))
ST = opt('--styles', ','.join(k for k in J if not k.startswith('_') and k not in ('colours', 'tribe'))).split(',')
CO = opt('--colours', ','.join(['black'] * len(ST))).split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; GAP = 0.09; rng = np.random.default_rng(1)
for i, (s, c) in enumerate(zip(ST, CO)):
  p = J[s]; L = min(p['len'], 0.25); n = 7 if p.get('braid') != 3 or p['per'] < 100 else 2
  x0 = i * GAP; R = np.c_[x0 + rng.uniform(-0.025, 0.025, n), rng.uniform(-0.01, 0.01, n), np.full(n, 0.27)]
  st, _ = ringlets(R, np.tile([0, -0.2, -1.0], (n, 1)), np.tile([0, -1.0, 0], (n, 1)), np.full(n, L), np.full((n, 3), 0.02),
                   {'seed': i, 'K': 80, 'per': p['per'], 'stiff': 0.8, 'gravity': 0.2, 'coil_r': p['coil_r'], 'coil_period': p['period'],
                    'spread': p['spread'], 'stray': p['stray'], 'braid': p.get('braid', 0), 'root_r': 6e-5})
  cc = J['colours'][c]; m = hair_material('m%d' % i, melanin=cc['mel'], redness=cc['red'], rough=0.3, grey=cc.get('grey', 0)); m.node_tree.nodes['Principled Hair BSDF'].inputs['Random Color'].default_value = cc['rand']
  to_curves(st, 's%d' % i, m)
W = len(ST) * GAP; cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = W; cam.location = ((len(ST) - 1) * GAP / 2, -1, 0.14); cam.rotation_euler = (np.pi / 2, 0, 0)
sc.render.resolution_x = int(opt('--w', '1800')); sc.render.resolution_y = int(sc.render.resolution_x * 0.3 / W)
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--spp', '64')); sc.cycles.use_denoising = False
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = 60; l.data.size = 1.5; l.location = (W / 2, -1.2, 0.9); sc.collection.objects.link(l)
l.rotation_euler = (Vector((W / 2, 0, 0.14)) - l.location).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'AgX'; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('SHEET', OUT, ST)
