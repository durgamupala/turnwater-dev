#!/usr/bin/env python3
"""Era I round-2 gate (factory review 22 Dec: hide_tent poles ran down the OUTSIDE of its cover and the shell was one
fused remesh; offering_stone was a squared box; era1_dugout_oak carried a sawn block and a pole floating on the gunwale).
  python3 qa/era1_r2_gate.py A.glb [B.glb ...]          exit 1 if any glb FAILs     (bpy module: system python)

  poles    an item with a cover/hide material and a pole material (names): every pole vertex between 5 cm and the cover
           top is inside the cover: a ray from the cone axis at the vertex height hits the cover farther out than the
           vertex (3 mm tolerance). Tips above the cover top are free. FAIL.
  fused    a building/tent LOD0 that is ONE material and one connected welded shell of > 5k faces: parts (poles, stones,
           cover) fused into a remeshed soup cannot be fixed or checked part by part. WARN.
  boxy     natural stone items (id/type offering/altar/boulder/stone, material named stone/boulder/rock): share of the
           LOD0 surface lying in large planar patches (connected faces within 6 deg of one normal, patch > 4 % of the
           area) <= 35 %. A squared block is ~100 %, a weathered boulder with a few split faces < 25 %. FAIL.
  float    every connected piece of LOD0 (after welding at 1 mm) touches the ground (lowest point within 2 cm of the
           glb's ground) or another piece (nearest vertex within 6 mm): a block or pole lying above a gunwale with a gap
           under it floats. FAIL.
"""
import sys, os, json, math
import numpy as np
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.append('/tmp/w1/tools/pipes/qa')
try:
  import glb_audit; unpack = glb_audit.unpack_if_needed
except Exception: unpack = lambda p: None

def load(path):
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=unpack(path) or path)
  obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.endswith(('LOD1', 'LOD2'))]
  bm = bmesh.new(); mats = []
  for o in obs:
    t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world)
    base = len(mats); mats += [m.name if m else '' for m in o.data.materials] or ['']
    for f in t.faces: f.material_index += base
    me = bpy.data.meshes.new('t'); t.to_mesh(me); bm.from_mesh(me); t.free()
  bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
  return bm, mats, obs

def components(bm):
  lab = -np.ones(len(bm.faces), int); k = 0
  for f in bm.faces:
    if lab[f.index] >= 0: continue
    st = [f]; lab[f.index] = k
    while st:
      x = st.pop()
      for e in x.edges:
        for g in e.link_faces:
          if lab[g.index] < 0: lab[g.index] = k; st.append(g)
    k += 1
  return lab, k

def check(path):
  bm, mats, obs = load(path); name = os.path.basename(path).lower(); res = {'file': path, 'fails': [], 'warns': [], 'info': {}}
  ground = min(v.co.z for v in bm.verts)
  # ---- poles inside the cover
  ci = [i for i, m in enumerate(mats) if 'cover' in m.lower()]; pi = [i for i, m in enumerate(mats) if 'pole' in m.lower()]
  if ci and pi:
    cb = bmesh.new(); vm = {}
    for f in bm.faces:
      if f.material_index in ci:
        vs = []
        for v in f.verts:
          if v.index not in vm: vm[v.index] = cb.verts.new(v.co)
          vs.append(vm[v.index])
        try: cb.faces.new(vs)
        except ValueError: pass
    T = BVHTree.FromBMesh(cb); ztop = max(v.co.z for v in cb.verts); bad = 0; n = 0
    for v in {v for f in bm.faces if f.material_index in pi for v in f.verts}:
      p = v.co
      if p.z < ground + 0.05 or p.z > ztop - 0.05: continue
      d = Vector((p.x, p.y, 0)); r = d.length
      if r < 1e-4: continue
      h = T.ray_cast(Vector((0, 0, p.z)), d / r, 10.0); n += 1
      if h[0] is not None and r > (h[0] - Vector((0, 0, p.z))).length + 0.003: bad += 1
    res['info']['poles_checked'] = n
    if bad: res['fails'].append('poles: %d pole vertices outside the cover' % bad)
  # ---- fused single shell (weld the importer's UV-seam splits first)
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
  lab, k = components(bm)
  if len(mats) == 1 and k == 1 and len(bm.faces) > 5000 and ('tent' in name or 'building' in name):
    res['warns'].append('fused: one material, one welded shell of %d faces' % len(bm.faces))
  # ---- boxy natural stone
  if any(w in name for w in ('offering', 'altar', 'boulder', 'stone')):
    si = [i for i, m in enumerate(mats) if any(w in m.lower() for w in ('stone', 'boulder', 'rock'))] or list(range(len(mats)))
    faces = [f for f in bm.faces if f.material_index in si]; area = sum(f.calc_area() for f in faces) or 1
    seen = set(); flat = 0
    for f in faces:
      if f.index in seen: continue
      n0 = f.normal.copy(); st = [f]; seen.add(f.index); patch = 0
      while st:
        x = st.pop(); patch += x.calc_area()
        for e in x.edges:
          for g in e.link_faces:
            if g.index not in seen and g.material_index in si and g.normal.angle(n0, 1) < math.radians(6): seen.add(g.index); st.append(g)
      if patch > 0.04 * area: flat += patch
    res['info']['flat_share'] = round(flat / area, 3)
    if flat / area > 0.35: res['fails'].append('boxy: %.0f %% of the stone surface lies in large flat faces' % (100 * flat / area))
  # ---- floating pieces
  if k > 1:
    pts = [np.array([v.co[:] for v in {v for f in bm.faces if lab[f.index] == c for v in f.verts}]) for c in range(k)]
    trees = []
    for c in range(k):
      cb = bmesh.new(); vm = {}
      for f in bm.faces:
        if lab[f.index] != c: continue
        vs = []
        for v in f.verts:
          if v.index not in vm: vm[v.index] = cb.verts.new(v.co)
          vs.append(vm[v.index])
        try: cb.faces.new(vs)
        except ValueError: pass
      trees.append(BVHTree.FromBMesh(cb))
    floats = []
    for c in range(k):
      if pts[c][:, 2].min() <= ground + 0.02: continue
      sp = pts[c][::max(1, len(pts[c]) // 400)]
      near = min((min((trees[o].find_nearest(Vector(q))[3] or 9) for q in sp) for o in range(k) if o != c), default=9)
      if near > 0.006: floats.append((c, round(float(pts[c][:, 2].min()), 3), round(float(near), 3), len(pts[c])))
    res['info']['pieces'] = k
    if floats: res['fails'].append('float: %d pieces neither on the ground nor touching another piece %s' % (len(floats), floats[:4]))
  res['verdict'] = 'FAIL' if res['fails'] else 'PASS'
  return res

if __name__ == '__main__':
  a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; bad = 0
  for p in a:
    r = check(p); bad += r['verdict'] != 'PASS'
    print('ERA1_R2_GATE', r['verdict'], p, '; '.join(r['fails'] + r['warns']), json.dumps(r['info']))
  sys.exit(1 if bad else 0)
