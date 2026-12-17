"""Bump scale gate (16 Dec, Duet b3, BUMP_SCALE_FIX). Blender's Bump node multiplies Height by Distance; the baked-detail
helpers write heights in metres, so at the old Distance (0.002-0.004) a 1 mm relief baked to a flat normal map.
This bakes a real normal map through bakedetail._detail: a 1 mm sine of 10 mm wavelength on a plane must tilt the
normal by close to its true slope (0.63) with the fix, and by almost nothing with BUMP_SCALE_FIX=0 (the old build).
  python3 -m unittest discover -s tools/pipes/vehicles/tests -p test_bump_scale.py      (skipped without bpy)"""
import math, os, unittest
try:
  import bpy, bmesh
  from mathutils import Vector as V3
except ImportError:
  bpy = None
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _baked_tilt(fix):
  """bake one 64 px tangent-free (object space) normal map of a 10 cm plane carrying a 1 mm, 10 mm sine through
  _detail; return the largest x tilt of the baked normal"""
  bpy.ops.wm.read_factory_settings(use_empty=True)
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
  bpy.ops.mesh.primitive_plane_add(size=0.1); o = bpy.context.object
  m = bpy.data.materials.new('relief'); m.use_nodes = True; o.data.materials.append(m)
  old = os.environ.get('BUMP_SCALE_FIX'); os.environ['BUMP_SCALE_FIX'] = '1' if fix else '0'
  ns = {'bpy': bpy, 'bmesh': bmesh, 'math': math, 'os': os, 'V3': V3, 'M': {'relief': m}}
  try: exec(open(os.path.join(HERE, 'bakedetail.py')).read(), ns)
  finally:
    if old is None: os.environ.pop('BUMP_SCALE_FIX', None)
    else: os.environ['BUMP_SCALE_FIX'] = old
  def h_(n, L, uv):
    g, X, Y, Z = ns['_geo'](n, L)
    return ns['_mth'](n, L, 'MULTIPLY', ns['_mth'](n, L, 'SINE', ns['_mth'](n, L, 'MULTIPLY', X, 2 * math.pi / 0.01)), 0.001)
  ns['_detail']('relief', h_, strength=1.0, dist=0.002)
  im = bpy.data.images.new('nrm', 64, 64); n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = im; n.active = t
  sc.render.bake.normal_space = 'OBJECT'; bpy.ops.object.bake(type='NORMAL')
  px = list(im.pixels); return max(abs(px[i] * 2 - 1) for i in range(0, len(px), 4))


@unittest.skipIf(bpy is None, 'needs bpy')
class BumpScale(unittest.TestCase):
  def test_metre_heights_reach_the_normal_map(self):
    tilt = _baked_tilt(True)
    self.assertGreater(tilt, 0.3, 'a 1 mm, 10 mm sine baked to a tilt of %.3f (true ~0.53): the Bump Distance is shrinking metre heights' % tilt)

  def test_old_build_is_flat(self):   # documents the bug the flag keeps for BUMP_SCALE_FIX=0
    self.assertLess(_baked_tilt(False), 0.02)


if __name__ == '__main__':
  unittest.main()
