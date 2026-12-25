"""Small building kit for the walkable town: walls with real openings, steps, beams, doors on hinges, collision boxes.

Blender metres, z up; the street is toward -y, so the exported glb (y up) has the street at +z. Every face gets UVs in
metres (box projection), so a brick is a brick. Faces go into named parts (`node`) and one mesh per node; each material is a slot.
"""
import json, math
import bpy
from mathutils import Matrix, Vector


def round_(me):
    """leaves have no edges: between two faces of a material marked `round` the light runs on"""
    ok = [bool(m and m.get('round')) for m in me.materials]; e = me.attributes.get('sharp_edge')
    if not any(ok) or e is None: return
    n = {}
    for p in me.polygons:
        for q in p.edge_keys: n.setdefault(q, []).append(ok[p.material_index])
    for x in me.edges:
        if all(n.get(tuple(sorted(x.vertices)), [0])): e.data[x.index].value = False


class Kit:
    def __init__(self):
        self.q = {}      # node -> [(verts, mat, uvs)]
        self.pivot = {}  # node -> origin
        self.tw = {}     # node -> extras
        self.empties = []
        self.cols = []   # (room, x0, x1, y0, y1, z0, z1, rot)
        self.mats = {}
        self.round = {}  # material -> how far its edges are rounded off, in metres

    # ---- faces
    def face(self, node, vs, mat, uv=None, soft=False):
        vs = [Vector(v) for v in vs]
        n = (vs[1] - vs[0]).cross(vs[2] - vs[0])
        if n.length < 1e-10: return
        if uv is None:
            a = max(range(3), key=lambda i: abs(n[i]))
            uv = [((v.y, v.z) if a == 0 else (v.x, v.z) if a == 1 else (v.x, v.y)) for v in vs]
        self.q.setdefault(node, []).append((vs, mat, uv, soft))

    def box(self, node, x0, x1, y0, y1, z0, z1, mat, skip='', grain=None, xf=None):
        """grain: axis ('x','y','z') the wood grain follows; texture u runs along it"""
        P = lambda x, y, z: Vector((x, y, z))
        F = {'-x': [P(x0, y1, z0), P(x0, y0, z0), P(x0, y0, z1), P(x0, y1, z1)], '+x': [P(x1, y0, z0), P(x1, y1, z0), P(x1, y1, z1), P(x1, y0, z1)],
             '-y': [P(x0, y0, z0), P(x1, y0, z0), P(x1, y0, z1), P(x0, y0, z1)], '+y': [P(x1, y1, z0), P(x0, y1, z0), P(x0, y1, z1), P(x1, y1, z1)],
             '-z': [P(x0, y1, z0), P(x1, y1, z0), P(x1, y0, z0), P(x0, y0, z0)], '+z': [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]}
        off = (x0 * 1.7 + y0 * 2.3 + z0 * 3.1) % 1.0
        def flat(k, vs):          # uv of a point as seen on face k
            if not grain: a = 'xyz'.index(k[1]); return [((v.y, v.z) if a == 0 else (v.x, v.z) if a == 1 else (v.x, v.y)) for v in vs]
            gi = 'xyz'.index(grain); fi = 'xyz'.index(k[1]); o = [i for i in range(3) if i != fi]
            if gi in o: b = [i for i in o if i != gi][0]; return [(v[gi] + off, v[b] + off * 3) for v in vs]
            return [(v[o[0]] + off, v[o[1]] + off) for v in vs]
        gone = skip.split(); size = (x1 - x0, y1 - y0, z1 - z0); a = max(range(3), key=lambda i: size[i]); b, c = [(a + 1) % 3, (a + 2) % 3]
        r = min(self.round.get(mat, 0), .24 * min(size[b], size[c]))
        if r >= .0035 and size[a] >= .22 and min(size[b], size[c]) >= .03:          # the four long edges are rounded off: nothing old has a knife edge
            lo = (x0, y0, z0); hi = (x1, y1, z1); ax = 'xyz'; side = [f'-{ax[c]}', f'+{ax[b]}', f'+{ax[c]}', f'-{ax[b]}']; Q = []
            for i, (u, w) in enumerate(((lo[b], lo[c]), (hi[b], lo[c]), (hi[b], hi[c]), (lo[b], hi[c]))):
                su = 1 if i in (0, 3) else -1; sw = 1 if i < 2 else -1; cut = side[i - 1] not in gone and side[i] not in gone
                Q.append(([(u, w + sw * r), (u + su * r, w)] if i in (0, 2) else [(u + su * r, w), (u, w + sw * r)]) if cut else [(u, w)])
            def pt(t, q): v = [0, 0, 0]; v[a], v[b], v[c] = t, q[0], q[1]; return Vector(v)
            def put(k, vs, soft=False): uv = flat(k, vs); self.face(node, [xf @ v for v in vs] if xf else vs, mat, uv, soft)
            for i in range(4):
                p, q = Q[i][-1], Q[(i + 1) % 4][0]
                if side[i] not in gone: put(side[i], [pt(lo[a], p), pt(lo[a], q), pt(hi[a], q), pt(hi[a], p)])
                if len(Q[i]) == 2: put(side[i] if size[b if i in (0, 2) else c] > size[c if i in (0, 2) else b] else side[i - 1], [pt(lo[a], Q[i][0]), pt(lo[a], Q[i][1]), pt(hi[a], Q[i][1]), pt(hi[a], Q[i][0])], True)
            ring = [q for z in Q for q in z]
            if f'+{ax[a]}' not in gone: put(f'+{ax[a]}', [pt(hi[a], q) for q in ring])
            if f'-{ax[a]}' not in gone: put(f'-{ax[a]}', [pt(lo[a], q) for q in ring[::-1]])
            return
        for k, vs in F.items():
            if k in skip.split(): continue
            uv = None
            if grain:
                gi = 'xyz'.index(grain); fi = 'xyz'.index(k[1])
                o = [i for i in range(3) if i != fi]
                if gi in o: b = [i for i in o if i != gi][0]; uv = [(v[gi] + off, v[b] + off * 3) for v in vs]
                else: uv = [(v[o[0]] + off, v[o[1]] + off) for v in vs]
            self.face(node, [xf @ v for v in vs] if xf else vs, mat, uv)

    def wall(self, node, axis, c0, c1, a0, a1, z0, z1, m0, m1, holes=(), reveal=None, ends='', top=None, skip_reveal=False):
        """wall along `axis` ('x' or 'y') between planes c0 (material m0) and c1 (m1), with rectangular holes (a, b, lo, hi)"""
        reveal = reveal or m0
        def V(a, c, z): return (a, c, z) if axis == 'x' else (c, a, z)
        As = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]}); Zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        As = [a for a in As if a0 <= a <= a1]; Zs = [z for z in Zs if z0 <= z <= z1]
        inside = lambda a, z: any(h[0] < a < h[1] and h[2] < z < h[3] for h in holes)
        # column strips, merged in z where nothing interrupts
        for a, b in zip(As, As[1:]):
            run = None; runs = []
            for lo, hi in zip(Zs, Zs[1:]):
                if inside((a + b) / 2, (lo + hi) / 2):
                    if run: runs.append(run)
                    run = None
                else: run = [run[0], hi] if run else [lo, hi]
            if run: runs.append(run)
            for lo, hi in runs:
                f0 = [V(a, c0, lo), V(b, c0, lo), V(b, c0, hi), V(a, c0, hi)]; f1 = [V(b, c1, lo), V(a, c1, lo), V(a, c1, hi), V(b, c1, hi)]
                if axis == 'y': f0.reverse(); f1.reverse()
                if m0: self.face(node, f0, m0)
                if m1: self.face(node, f1, m1)
        for a, b, lo, hi in (holes if not skip_reveal else ()):
            r = [[V(a, c0, lo), V(a, c0, hi), V(a, c1, hi), V(a, c1, lo)], [V(b, c1, lo), V(b, c1, hi), V(b, c0, hi), V(b, c0, lo)], [V(a, c0, hi), V(b, c0, hi), V(b, c1, hi), V(a, c1, hi)]]
            if lo > z0 + 1e-6: r.append([V(b, c0, lo), V(a, c0, lo), V(a, c1, lo), V(b, c1, lo)])
            for vs in r: self.face(node, vs if axis == 'y' else vs[::-1], reveal)
        if '0' in ends: vs = [V(a0, c1, z0), V(a0, c0, z0), V(a0, c0, z1), V(a0, c1, z1)]; self.face(node, vs[::-1] if axis == 'y' else vs, reveal)
        if '1' in ends: vs = [V(a1, c0, z0), V(a1, c1, z0), V(a1, c1, z1), V(a1, c0, z1)]; self.face(node, vs[::-1] if axis == 'y' else vs, reveal)
        for a, b in zip(As, As[1:]) if top else ():          # no ledge across a doorway
            if any(h[0] < (a + b) / 2 < h[1] and h[2] < z1 < h[3] for h in holes): continue
            vs = [V(a, c0, z1), V(b, c0, z1), V(b, c1, z1), V(a, c1, z1)]; self.face(node, vs[::-1] if axis == 'y' else vs, top)

    def slab(self, node, x0, x1, y0, y1, z, mat, holes=(), up=True, grain='x'):
        xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]}); ys = sorted({y0, y1, *[h[2] for h in holes], *[h[3] for h in holes]})
        xs = [x for x in xs if x0 <= x <= x1]; ys = [y for y in ys if y0 <= y <= y1]
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                if any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes): continue
                vs = [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]
                self.face(node, vs if up else vs[::-1], mat, [(v[0], v[1]) if grain == 'x' else (v[1], v[0]) for v in (vs if up else vs[::-1])])

    def cyl(self, node, p0, p1, r, mat, n=8, r1=None, caps=True, smooth=True):
        p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0); L = d.length; d.normalize(); r1 = r if r1 is None else r1
        s = d.orthogonal().normalized(); t = d.cross(s)
        ring = lambda p, q: [p + (s * math.cos(2 * math.pi * i / n) + t * math.sin(2 * math.pi * i / n)) * q for i in range(n)]
        A, B = ring(p0, r), ring(p1, r1); w = 2 * math.pi * r / n
        for i in range(n):
            j = (i + 1) % n; self.face(node, [A[i], A[j], B[j], B[i]], mat, [(0, i * w), (0, (i + 1) * w), (L, (i + 1) * w), (L, i * w)])
        if caps: self.face(node, A[::-1], mat); self.face(node, B, mat)

    # ---- things the game reads
    def node(self, name, pivot, tw): self.pivot[name] = Vector(pivot); self.tw[name] = tw
    def use(self, name, at, stand, face, verbs, **kw):
        """use point: where the hand goes, where the feet stand, which way you look (street frame, glb axes)"""
        g = lambda p: [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]
        self.empties.append((name, at, dict(use=verbs[0], verbs=verbs, stand=g(stand), look=g(face), **kw)))
    def col(self, room, x0, x1, y0, y1, z0, z1): self.cols.append((room, x0, x1, y0, y1, z0, z1))
    def ramp(self, room, x0, x1, y0, z0, y1, z1, t=.25): self.cols.append((room, x0, x1, (y0, z0), (y1, z1), t, None))

    # ---- to Blender
    def build(self, material):
        root = bpy.data.objects.new('building', None); bpy.context.collection.objects.link(root); made = {}
        for node, fs in self.q.items():
            o0 = self.pivot.get(node, Vector((0, 0, 0))); me = bpy.data.meshes.new(node); vi = {}; V = []; F = []; U = []; MI = []; ms = []; SO = []
            for vs, m, uv, soft in fs:
                if m not in ms: ms.append(m)
                ix = []
                for v in vs:
                    k = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
                    if k not in vi: vi[k] = len(V); V.append(v - o0)
                    ix.append(vi[k])
                if len(set(ix)) < 3: continue
                SO.append(int(soft)); F.append(ix); U.append(uv); MI.append(ms.index(m))
            me.from_pydata(V, [], F); me.uv_layers.new(name='UVMap'); L = me.uv_layers[0].data
            for p, uv, mi in zip(me.polygons, U, MI):
                p.material_index = mi
                m = material(ms[mi]); s = m.get('tile', 1.0)
                for li, t in zip(p.loop_indices, uv): L[li].uv = (t[1] / s, t[0] / s) if m.get('turn') else (t[0] / s, t[1] / s)
            for m in ms: me.materials.append(material(m))
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=.62); round_(me); me.attributes.new('soft', 'INT', 'FACE').data.foreach_set('value', SO)   # round things round, corners sharp
            o = bpy.data.objects.new(node, me); bpy.context.collection.objects.link(o); o.parent = root; o.location = o0; made[node] = o
            if node in self.tw: o['tw'] = json.dumps(self.tw[node])
        for n, at, tw in self.empties:
            e = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(e); e.parent = root; e.location = at; e['tw'] = json.dumps(tw)
        # collision: plain boxes and stair ramps, one mesh per room
        rooms = {}
        for c in self.cols:
            V, F = rooms.setdefault(c[0], ([], [])); k = len(V)
            if c[6] is not None: x0, x1, y0, y1, z0, z1 = c[1:]; V += [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            else: x0, x1, (y0, z0), (y1, z1), t = c[1:6]; V += [(x0, y0, z0 - t), (x1, y0, z0 - t), (x1, y1, z1 - t), (x0, y1, z1 - t), (x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
            F += [[k + i for i in f] for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
        for r, (V, F) in rooms.items():
            me = bpy.data.meshes.new('col_' + r); me.from_pydata(V, [], F); o = bpy.data.objects.new('col_' + r, me); bpy.context.collection.objects.link(o); o.parent = root; o['tw'] = json.dumps(dict(use='collision', room=r, **({'parent': r} if r in self.pivot else {}))); me.materials.append(material('col')); made['col_' + r] = o
        return root, made


# floor pictures whose boards all end on one line, with the rows (of 1024) where a board begins: each row is slid along by its own amount
STAGGER = {'wood_planks': [0, 139, 256, 380, 484, 589, 713, 817, 922, 1024]}


def stagger(path, rows):
    import os
    from PIL import Image
    if os.path.exists(path + '.slid'): return
    im = Image.open(path); im.load(); w, h = im.size; out = im.copy()
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        a, b = a * h // 1024, b * h // 1024; d = int(w * ((i * .382) % 1)); r = im.crop((0, a, w, b)); out.paste(r, (d, a)); out.paste(r, (d - w, a))
    out.save(path, quality=95); open(path + '.slid', 'w').close()


def scan_materials(tex, table, res='1k', grey=False):
    """name -> material maker. table: name -> dict(ph=Poly Haven id, tint, rough, metal, rgb)"""
    import os, sys, urllib.request
    done = {}; UA = {'User-Agent': 'asset-fetch-client/1.0'}
    def api(p): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + p, headers=UA), timeout=60).read())
    def make(name):
        if name in done: return done[name]
        s = table.get(name, {}); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; done[name] = m
        if s.get('turn'): m['turn'] = 1
        if s.get('round'): m['round'] = 1
        b.inputs['Base Color'].default_value = (*s.get('rgb', (.5, .48, .45)), 1); b.inputs['Roughness'].default_value = s.get('rough', .8); b.inputs['Metallic'].default_value = s.get('metal', 0)
        if s.get('alpha'): b.inputs['Alpha'].default_value = s['alpha']
        if grey or 'ph' not in s: m['tile'] = 1.0; return m
        a = s['ph']; d = os.path.join(tex, a); os.makedirs(d, exist_ok=True); j = os.path.join(d, 'm.json')
        if not os.path.exists(j): json.dump(dict(f=api('files/' + a), i=api('info/' + a)), open(j, 'w'))
        J = json.load(open(j)); m['tile'] = s.get('tile') or (J['i'].get('dimensions') or [2000])[0] / 1000
        for key, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
            if key not in J['f']: continue
            p = os.path.join(d, f'{key}_{res}.jpg')
            if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(J['f'][key][res]['jpg']['url'], headers=UA), timeout=300).read())
            if a in STAGGER: stagger(p, STAGGER[a])
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); out = t.outputs[0]
            if key != 'Diffuse': t.image.colorspace_settings.name = 'Non-Color'
            if key == 'nor_gl': n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = s.get('bump', 1); nt.links.new(out, n.inputs[1]); out = n.outputs[0]
            if key == 'Diffuse' and 'mute' in s:      # less colour, same light and dark
                g = nt.nodes.new('ShaderNodeRGBToBW'); x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[0].default_value = s['mute']; nt.links.new(out, g.inputs[0]); nt.links.new(out, x.inputs[6]); nt.links.new(g.outputs[0], x.inputs[7]); out = x.outputs[2]
            if key == 'Diffuse' and 'tint' in s:
                x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; nt.links.new(out, x.inputs[6]); x.inputs[7].default_value = (*s['tint'], 1); out = x.outputs[2]
            nt.links.new(out, b.inputs[sock])
        return m
    return make
