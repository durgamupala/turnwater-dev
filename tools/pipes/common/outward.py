"""Flip inside-out closed shells in a bmesh (18 Dec, qa/inverted.py): recalc_face_normals after verts moved reads stale
normals unless normal_update() runs first, and heavy decimation can turn small closed shells inside-out (sledge LOD2,
Highward lobed keel LOD). Every CLOSED connected shell with negative signed volume is reversed; open shells are left.
  import outward; outward.bm(bm)            outward.mesh(me)  (bpy mesh data, in place)  -> number of shells flipped"""
import bmesh
from mathutils import Vector

def bm(b):
  b.normal_update(); b.faces.ensure_lookup_table(); seen = set(); flipped = 0
  for f0 in b.faces:
    if f0.index in seen: continue
    st = [f0]; comp = []; seen.add(f0.index); closed = True
    while st:
      f = st.pop(); comp.append(f)
      for e in f.edges:
        lf = e.link_faces
        if len(lf) != 2: closed = False
        for g in lf:
          if g.index not in seen: seen.add(g.index); st.append(g)
    if not closed: continue
    n = sum(len(f.verts) for f in comp); c = sum((v.co for f in comp for v in f.verts), Vector()) / max(1, n); vol = 0.0
    for f in comp:
      vs = [v.co - c for v in f.verts]
      for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1]))
    if vol < 0: bmesh.ops.reverse_faces(b, faces=comp); flipped += 1
  b.normal_update(); return flipped

def mesh(me):
  b = bmesh.new(); b.from_mesh(me); k = bm(b); b.to_mesh(me); b.free(); me.update(); return k
