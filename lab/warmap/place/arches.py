"""The church's arches (turnwater/town_square/church.blend): the stones round its doors and windows overlap in one plane, which paints black. proud(mesh) moves every second one 15 mm forward."""
import bmesh
def proud(me):
    bm = bmesh.new(); bm.from_mesh(me); seen, k = set(), 0; tr = me.materials.find('trim')
    for f in bm.faces:
        if f.material_index != tr or f.verts[0] in seen: continue
        part, todo = {f.verts[0]}, [f.verts[0]]
        while todo:
            for e in todo.pop().link_edges:
                for v in e.verts:
                    if v not in part: part.add(v); todo.append(v)
        seen |= part; k += 1
        if k % 2 and max(v.co.x for v in part) - min(v.co.x for v in part) < 1.5:
            for v in part: v.co.y += .015
    bm.to_mesh(me); bm.free(); return k
