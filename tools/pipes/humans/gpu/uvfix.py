# Scan meshes carry a few thin faces whose UVs span two atlas islands (photogrammetry seams): they render as streaks of
# whatever lies between the islands (white/blue scratches on the clothes). Give each such face the UV of one corner
# taken from a normal neighbouring face, so it shows its neighbour's colour. fix(mesh, maxext=0.03) -> faces fixed
import bpy, numpy as np


def fix(me, maxext=0.03, layer=None):
  uvl = me.uv_layers[layer] if layer else me.uv_layers.active
  n = len(me.loops); uv = np.empty(n * 2, np.float32); uvl.data.foreach_get('uv', uv); uv = uv.reshape(n, 2)
  vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi)
  ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls)
  lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
  fid = np.repeat(np.arange(len(ls)), lt)
  mn = np.full((len(ls), 2), 9.0); mx = np.full((len(ls), 2), -9.0)
  np.minimum.at(mn, fid, uv); np.maximum.at(mx, fid, uv)
  big = ((mx - mn) > maxext).any(1)
  if not big.any(): return 0
  good = ~big[fid]
  # per vertex: one UV from a good loop
  vuv = np.full((len(me.vertices), 2), np.nan, np.float32); gl = np.nonzero(good)[0]; vuv[vi[gl]] = uv[gl]
  for f in np.nonzero(big)[0]:
    L = np.arange(ls[f], ls[f] + lt[f]); c = vuv[vi[L]]; ok = ~np.isnan(c[:, 0])
    if ok.any(): uv[L] = c[ok][0]
  uvl.data.foreach_set('uv', uv.ravel()); me.update(); return int(big.sum())
