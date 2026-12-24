"""Puts things into a building made with shell.py: free scans and models (Poly Haven, CC0), baked loaves, cloth sacks.

Every thing gets `tw_group` (the room it is drawn with) and `tw_tris` (how light the phone copy may become).
"""
import glob, json, math, os, random
import bpy
from mathutils import Matrix, Vector, noise


CALM = {'painted_wooden_chair_01', 'wooden_bowl_02', 'wooden_table_02', 'round_wooden_table_01'}


class Furnish:
    def __init__(self, models, sacks, root, kit):
        self.models, self.sacks, self.root, self.kit, self.src, self.n = models, sacks, root, kit, {}, 0

    # ---- one source mesh per thing, origin at the middle of its foot
    def _join(self, objs, name):
        bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); ms = [o for o in objs if o.type == 'MESH']
        for o in ms: o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); o.select_set(True)
        bpy.context.view_layer.objects.active = ms[0]
        if len(ms) > 1: bpy.ops.object.join()
        o = ms[0]; me = o.data; P = [v.co for v in me.vertices]; lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
        me.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))); me.name = name; bpy.data.objects.remove(o)
        for x in objs:
            try: bpy.data.objects.remove(x)
            except ReferenceError: pass
        me['size'] = [hi[i] - lo[i] for i in range(3)]; return me

    def model(self, a, parts=None):
        k = a + (('_' + parts) if parts else '')
        if k not in self.src:
            before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{self.models}/{a}/{a}.gltf'); new = [o for o in bpy.data.objects if o not in before]
            if parts:
                for o in list(new):
                    if o.type == 'MESH' and parts not in o.name: new.remove(o); bpy.data.objects.remove(o)
            self.src[k] = self._join(new, k)
            for m in self.src[k].materials if a in CALM else ():   # red belongs to the kite: this one was orange
                nt = m.node_tree; i = nt.nodes['Principled BSDF'].inputs['Base Color']; h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = .52; h.inputs['Saturation'].default_value = .5; h.inputs['Value'].default_value = 2.2 if a.startswith('round') else getattr(self, 'white', .6); nt.links.new(i.links[0].from_socket, h.inputs['Color']); nt.links.new(h.outputs[0], i)
        return self.src[k]

    def put(self, me, at, turn=0, group='ground', tris=1000, scale=1, tilt=(0, 0), name=None):
        """turn in degrees about z; tilt = (about x, about y) in degrees, applied first"""
        if isinstance(me, str): me = self.model(me)
        self.n += 1; o = bpy.data.objects.new(f'{name or me.name}_{self.n:03}', me); bpy.context.collection.objects.link(o); o.parent = self.root
        s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y') @ Matrix.Diagonal((*s, 1))
        o['tw_group'] = group; o['tw_tris'] = tris; return o

    # ---- bread
    def crust(self):
        if 'crust' in bpy.data.materials: return bpy.data.materials['crust']
        m = bpy.data.materials.new('crust'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; b = N['Principled BSDF']
        def noise_(sc, d=6, r=.6): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; L.new(tc.outputs['Object'], n.inputs[0]); return n.outputs[0]
        def ramp(src, *st):
            r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
            while len(e) < len(st): e.new(.5)
            for x, (p, c) in zip(e, st): x.position = p; x.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
            L.new(src, r.inputs[0]); return r.outputs[0]
        def mix(a, b_, f, kind='MIX'):
            x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = kind
            for s, i in ((f, 0), (a, 6), (b_, 7)):
                if hasattr(s, 'node'): L.new(s, x.inputs[i])
                elif i: x.inputs[i].default_value = (*s, 1)
                else: x.inputs[i].default_value = s
            return x.outputs[2]
        def math_(op, a, b_):
            x = N.new('ShaderNodeMath'); x.operation = op; x.use_clamp = True
            for i, s in enumerate((a, b_)):
                if hasattr(s, 'node'): L.new(s, x.inputs[i])
                else: x.inputs[i].default_value = s
            return x.outputs[0]
        tc = N.new('ShaderNodeTexCoord'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'loaf'; sp = N.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sp.inputs[0]); cut, dark, flour = sp.outputs[0], sp.outputs[1], sp.outputs[2]
        oi = N.new('ShaderNodeObjectInfo')
        t = math_('ADD', math_('MULTIPLY', dark, .75), math_('MULTIPLY', math_('SUBTRACT', noise_(16), .3), .7))
        col = ramp(t, (.05, (.40, .20, .065)), (.35, (.27, .105, .028)), (.65, (.13, .042, .012)), (.95, (.045, .016, .007)))
        col = mix(col, ramp(noise_(70), (.3, (.42, .23, .085)), (.7, (.60, .40, .19))), cut)
        dust = math_('MULTIPLY', flour, ramp(noise_(48, 10, .75), (.44, 0.), (.60, .85))); col = mix(col, (.62, .55, .45), dust)
        L.new(col, b.inputs['Base Color']); L.new(ramp(dust, (0, .48), (1, .92)), b.inputs['Roughness'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0025; L.new(noise_(95, 8, .7), bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
        return m

    def loaf(self, kind, seed=0):
        k = f'loaf_{kind}_{seed}'
        if k in self.src: return self.src[k]
        L, W, H, e, cuts = dict(boule=(.25, .25, .125, 1.0, 'cross'), batard=(.35, .165, .11, .85, 'long'), tin=(.27, .125, .15, .42, 'top'), baguette=(.56, .075, .058, .7, 'many'), roll=(.095, .085, .052, .95, 'none'))[kind]
        r = random.Random(seed * 31 + len(kind)); off = Vector((r.random() * 50, r.random() * 50, 3)); nu, nv = 112, 56; V = []; C = []; F = []
        sg = lambda c, p: math.copysign(abs(c) ** p, c)
        for j in range(nv + 1):
            ph = -math.pi / 2 + math.pi * j / nv
            for i in range(nu):
                th = 2 * math.pi * i / nu; x = L / 2 * sg(math.cos(ph), e if kind != 'boule' else 1) * sg(math.cos(th), e); y = W / 2 * sg(math.cos(ph), e if kind != 'boule' else 1) * sg(math.sin(th), e); z = math.sin(ph); up = max(0, z)
                z = H * (.36 + .64 * up ** (.9 if kind != 'tin' else .6)) if z > 0 else H * (.36 - .36 * (-z) ** .55)   # flat foot, domed top
                if kind == 'tin' and z > H * .62: q = 1 + .10 * math.sin(min(1, (z / H - .62) / .2) * math.pi) ; x *= q * .99; y *= q   # the crown swells over the tin's edge
                z = max(z, H * .11) - H * .11              # it has sat on the oven's floor
                p = Vector((x, y, z)); w = noise.noise(p * 11 + off) * .045 + noise.noise(p * 30 + off) * .014; p.x *= 1 + w; p.y *= 1 + w; p.z *= 1 + w * 1.2
                u, v = x / (L / 2), y / (W / 2); wob = noise.noise(Vector((x * 14, y * 14, seed))) * .06
                if cuts == 'cross': d = min(abs(u + wob), abs(v + wob)) * W / 2; m = max(0, 1 - max(abs(u), abs(v)) / .72)
                elif cuts == 'long': d = abs(v + .22 * u + wob) * W / 2; m = max(0, 1 - abs(u) / .78)
                elif cuts == 'top': d = abs(v + wob) * W / 2; m = max(0, 1 - abs(u) / .82)
                elif cuts == 'many': t = u * 2.5 + 2.5; c = (t % 1) - .5; d = abs(c * .55 + v * .28 + wob * .5) * L / 5; m = max(0, 1 - abs(v) / .8) * (abs(u) < .94)
                else: d, m = 1, 0
                m = min(1, m * 3.5) * (up > .15); wd = dict(cross=.016, long=.024, top=.013, many=.012).get(cuts, .01); cut = m * math.exp(-(d / wd) ** 2); lip = m * math.exp(-((d - wd * 1.5) / (wd * .5)) ** 2)
                p.z += -.010 * cut * (H / .12) + .007 * lip * (H / .12)
                V.append(p); C.append((min(1, cut * 1.35), min(1, .25 + .55 * up ** 2 + .5 * lip + .30 * noise.noise(p * 7 + off) + (.18 if j < 3 else 0)), min(1, (.75 if kind in ('boule', 'batard') else .30) * up ** .5 * (1 - cut)), 1))
        for j in range(nv):
            for i in range(nu): a, b = j * nu + i, j * nu + (i + 1) % nu; F.append((a, b, b + nu, a + nu))
        me = bpy.data.meshes.new(k); me.from_pydata(V, [], F); me.validate(); at = me.color_attributes.new('loaf', 'FLOAT_COLOR', 'POINT')
        if len(me.vertices) == len(C): at.data.foreach_set('color', [c for q in C for c in q])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(self.crust()); me['grid'] = [nu, 14 if kind == 'roll' else 16, 8, 16, 24, 32, 39, 46, 51, 56] if kind != 'roll' else [nu, 14, 8, 20, 32, 42, 50, 56]; self.src[k] = me; return me

    # ---- flour sacks: real cloth shapes, worn hessian
    def sack(self, i, mat):
        k = f'sack_{i}'
        if k not in self.src:
            import numpy as np
            d = np.load(self.sacks); V, F, U = d[f'v{i}'], d[f'f{i}'], d[f'u{i}']; F = [list(dict.fromkeys(f)) for f in F.tolist()]; F = [f for f in F if len(f) > 2]
            me = bpy.data.meshes.new(k); me.from_pydata(V.tolist(), [], F); uv = me.uv_layers.new(name='UVMap'); s = mat.get('tile', .3)
            for l in me.loops: uv.data[l.index].uv = U[l.vertex_index] / s
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat); self.src[k] = me
        return self.src[k]

    def stack(self, at, turn, layers, across, mat, group, tris=420, seed=0):
        """sacks two to a course lengthwise, laid like bricks"""
        r = random.Random(seed); R = Matrix.Rotation(math.radians(turn), 3, 'Z'); z = 0
        for l in range(layers):
            n = across - (l % 2)
            for i in range(n):
                p = R @ Vector(((i - (n - 1) / 2) * .70, r.uniform(-.025, .025), z)); self.put(self.sack(r.randrange(8), mat), Vector(at) + p, turn + r.uniform(-4, 4), group, tris, (1, 1, r.uniform(.95, 1.05)))
            z += .142

    def cloth(self, name, w, h, mat, group, at, turn=0, tris=300, wave=.03, fold=0, flat=False, peg=0):
        """a hung or laid cloth with soft folds; peg = how far it is gathered at the top, where it hangs from one peg (0 .. 1)"""
        nx, ny = 40, 40; V = []; F = []; s = mat.get('tile', .3); U = []
        for j in range(ny + 1):
            for i in range(nx + 1):
                a, b = i / nx - .5, j / ny; q = noise.noise(Vector((a * 7, b * 2.2, fold))) * wave * (.35 + b)
                t = min(1, b / .55); g = 1 - peg * (1 - t * t * (3 - 2 * t)) ; V.append((a * w * (1 - .05 * b) * g, q * (1 + 1.6 * peg * (1 - t)) + .004 + peg * .02 * math.cos(a * 38 + fold) * (1.2 - t), -b * h - peg * abs(a) * w * .5 * (1 - t) ) if not flat else (a * w, (b - .5) * h, q * .4 + .004)); U.append((a * w / s, b * h / s))
        for j in range(ny):
            for i in range(nx): k = j * (nx + 1) + i; F.append((k, k + 1, k + nx + 2, k + nx + 1)[::1 if flat else -1])
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap')
        for l in me.loops: uv.data[l.index].uv = U[l.vertex_index]
        me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(mat); return self.put(me, at, turn, group, tris, name=name)

    def jacket(self, k, mat, dark, L=.78):
        """a workman's jacket hung by its loop on a peg: sloping shoulders, collar, two empty sleeves, buttons; y = 0 is the wall, z = 0 the peg"""
        if k in self.src: return self.src[k]
        nu, V, F, mi = 36, [], [], []
        rows = [(.045, .035, -.02), (.062, .045, -.05), (.075, .05, -.075), (.150, .056, -.115), (.205, .06, -.165), (.215, .064, -.25), (.21, .066, -.40), (.218, .072, -.58), (.232, .08, -L), (.225, .074, -L - .004), (.20, .06, -L + .03)]
        for j, (a, b, z) in enumerate(rows):
            for i in range(nu): t = math.tau * i / nu; f = max(0, -z - .2) * .05 * math.sin(t * 7 + 1.3 * math.sin(z * 5)) ; V.append((a * math.copysign(abs(math.cos(t)) ** .8, math.cos(t)) * (1 + f), .075 + (b + f * .35) * math.sin(t), z + .012 * math.sin(t * 3) * (z < -.5)))
        for j in range(len(rows) - 1):
            for i in range(nu): q = (i + 1) % nu; F.append((j * nu + i, (j + 1) * nu + i, (j + 1) * nu + q, j * nu + q)); mi.append(1 if j < 2 else 0)
        for s in (-1, 1):
            c = [(.17, .075, -.16, .062), (.215, .08, -.24, .064), (.235, .085, -.40, .056), (.232, .095, -.56, .050), (.236, .105, -.67, .047), (.236, .105, -.66, .036)]; b = len(V); m = 14
            for x, y, z, r in c: V.extend((s * x + r * .8 * math.cos(math.tau * i / m), y + r * .75 * math.sin(math.tau * i / m), z + .1 * r * math.sin(math.tau * i / m)) for i in range(m))
            for j in range(len(c) - 1):
                for i in range(m): q = (i + 1) % m; F.append((b + j * m + i, b + (j + 1) * m + i, b + (j + 1) * m + q, b + j * m + q)); mi.append(1 if j == 4 else 0)
        for z in (-.22, -.35, -.48, -.61):          # buttons down the front, which looks away from the wall
            b = len(V); V.extend((.02 + .011 * math.cos(math.tau * i / 8), y, z + .011 * math.sin(math.tau * i / 8)) for y in (.150, .158) for i in range(8)); F.extend((b + i, b + (i + 1) % 8, b + 8 + (i + 1) % 8, b + 8 + i) for i in range(8)); F.append(tuple(b + 8 + i for i in range(8))); mi += [1] * 9
        s = mat.get('tile', .3); me = self._mesh(k, V, F, [mat, dark], mi, uvs=lambda c, n: ((c.x + c.y * .5) / s, c.z / s)); bm = __import__('bmesh').new(); bm.from_mesh(me); __import__('bmesh').ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me

    def coat(self, k, mat, lining, dark, L=1.06, two=False, seed=0):
        """a good long coat with collar, lapels, pocket flaps and buttons, hung by its loop (or, `two`, with its shoulders over two hooks); y = 0 is the wall, z = 0 the hook.
        Body and sleeves melt into one skin; collar, lapels and front edge are cloth of their own laid on it"""
        if k in self.src: return self.src[k]
        import bmesh
        from mathutils.bvhtree import BVHTree
        nu, V, F = 72, [], []; sg = lambda c, p: math.copysign(abs(c) ** p, c); N = lambda *p: noise.noise(Vector(p) + Vector((seed * 5., 1, 2))); up = .085 if two else 0.
        rows = [(.050, .036, -.030), (.066, .046, -.055), (.100, .054, -.080), (.150, .060, -.110), (.188, .064, -.145), (.204, .068, -.20), (.206, .070, -.30), (.200, .070, -.42), (.204, .074, -.56), (.216, .080, -.74), (.230, .088, -.92), (.240, .094, -L)]
        if two: rows = [(.190, .036, -.03), (.204, .046, -.06), (.210, .054, -.09)] + [(a, b, z) for a, b, z in rows[4:]]
        R = []          # rows close together, so that folds can run down
        for (a, b, z), (a2, b2, z2) in zip(rows, rows[1:]): n = max(1, round((z - z2) / .018)); R += [(a + (a2 - a) * i / n, b + (b2 - b) * i / n, z + (z2 - z) * i / n) for i in range(n)]
        R.append(rows[-1])
        for a, b, z in R:
            low = min(1, max(0, (-z - .16) / .7))
            for i in range(nu):
                t = math.tau * i / nu; c, d = math.cos(t), math.sin(t); f = low * (.032 * math.sin(t * 5 + .8 + 2.2 * N(c, d, z * 1.1)) + .013 * math.sin(t * 11 + 3 * N(d, z * 1.7, 4))) + .007 * N(c * 2.4, d * 2.4, z * 6); x = sg(c, .82) * (a + f)
                sag = .085 * max(0, 1 - (x / .16) ** 2) * max(0, 1 - (-z - .03) / .30) if two else 0
                V.append((x, max(.004, .078 + (b + f) * d), z - sag - .006 * math.sin(t * 3 + 1) * low))
        m = len(R); F = [(j * nu + i, (j + 1) * nu + i, (j + 1) * nu + (i + 1) % nu, j * nu + (i + 1) % nu) for j in range(m - 1) for i in range(nu)] + [tuple(range(nu)), tuple((m - 1) * nu + i for i in range(nu))[::-1]]
        for s in (-1, 1):          # sleeves: full at the shoulder, bent a little, creased at the elbow
            P = [(.155, .078, -.150, .062), (.194, .080, -.195, .068), (.212, .084, -.27, .070), (.224, .088, -.38, .066), (.230, .094, -.48, .061), (.232, .103, -.58, .056), (.236, .112, -.70, .050), (.232, .116, -.755, .050)]; P = [(x, y, z + up * .55, r) for x, y, z, r in P]; Q = []; w = 24
            for p, q in zip(P, P[1:]): n = max(2, round(abs(p[2] - q[2]) / .014)); Q += [[p[e] + (q[e] - p[e]) * i / n for e in range(4)] for i in range(n)]
            Q.append(list(P[-1])); b = len(V)
            for x, y, z, r in Q:
                bend = math.exp(-((z - up * .55 + .47) / .09) ** 2)
                for i in range(w): t = math.tau * i / w; c, d = math.cos(t), math.sin(t); g = r * (1 + .07 * N(c * 1.5, d * 1.5, z * 7 + s * 9) + .09 * bend * math.sin(z * 150 + 2 * c)); V.append((s * x + g * .82 * c, max(.004, y + g * d), z + .16 * r * c * s))
            F += [(b + j * w + i, b + (j + 1) * w + i, b + (j + 1) * w + (i + 1) % w, b + j * w + (i + 1) % w) for j in range(len(Q) - 1) for i in range(w)] + [tuple(b + i for i in range(w)), tuple(b + (len(Q) - 1) * w + i for i in range(w))[::-1]]
        raw = bpy.data.meshes.new(k + '_raw'); raw.from_pydata(V, [], F); bm = bmesh.new(); bm.from_mesh(raw); bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(raw); bm.free()
        o = bpy.data.objects.new('coat_tmp', raw); bpy.context.collection.objects.link(o); q = o.modifiers.new('r', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = .0065; q = o.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = 7; bpy.context.view_layer.update()
        w = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); V = [tuple(v.co) for v in w.vertices]; F = [tuple(p.vertices) for p in w.polygons]; z0 = -.115 if two else -.075; vee = lambda c, n: n.y > .3 and z0 - .275 < c.z and abs(c.x) < (.074 if not two else .13) * min(1, (c.z - z0 + .285) / .24) or n.z > .55 and abs(c.x) < (.07 if not two else .13) and c.z > z0 - .06; mi = [1 if p.normal.z < -.8 or vee(p.center, p.normal) else 0 for p in w.polygons]; T = BVHTree.FromPolygons(V, F)
        def front(x, z): h = T.ray_cast(Vector((x, .5, z)), Vector((0, -1, 0)))[0]; return h.y if h else .10
        def plate(edge_l, edge_r, n, t, mt=0, c=5):          # cloth laid on the front between two lines from top to bottom, with a thickness and a turned edge
            b = len(V); at = lambda E, u: (lambda j, f: (E[j][0] + (E[j + 1][0] - E[j][0]) * f, E[j][1] + (E[j + 1][1] - E[j][1]) * f))(min(int(u * (len(E) - 1)), len(E) - 2), u * (len(E) - 1) - min(int(u * (len(E) - 1)), len(E) - 2)); W = c + 3
            for j in range(n + 1):
                p, q = at(edge_l, j / n), at(edge_r, j / n)
                for i in range(W): f = min(1, max(0, (i - 1) / c)); x, z = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f; V.append((x, front(x, z) + (-.004 if i in (0, W - 1) else t * (1 + .35 * math.sin(math.pi * f))), z))
            for j in range(n):
                for i in range(W - 1): v = b + j * W + i; F.append((v, v + 1, v + W + 1, v + W)); mi.append(mt)
            F.append(tuple(b + i for i in range(W))[::-1]); F.append(tuple(b + n * W + i for i in range(W))); mi.extend((mt, mt))
        nk = .060
        plate([(.000, z0 - .27), (.002, -L + .012)], [(.030, z0 - .27), (.032, -L + .012)], 40, .006, 0, 3)          # the front edge laps over
        for s in (-1, 1):
            plate(*[[(s * x, z) for x, z in e] for e in ([(nk, z0 + .010), (nk + .010, z0 - .05), (.034, z0 - .16), (.010, z0 - .285)], [(nk + .012, z0 + .004), (.118, z0 - .062), (.088, z0 - .17), (.020, z0 - .292)])][::s], 18, .010, 0)          # lapels
            plate(*[[(s * x, z) for x, z in e] for e in ([(.085, -.60), (.085, -.648)], [(.178, -.592), (.178, -.640)])][::s], 3, .013, 0)          # pocket flaps
        b = len(V); A = [math.radians(-128 + 256 * i / 30) for i in range(31)]; prof = [(-.004, -.035), (-.002, .004), (.004, .026), (.014, .030), (.026, .016), (.040, -.018), (.046, -.036), (.040, -.037), (.024, -.012)]; ax, ay = (.150, .052) if two else (nk + .004, .046)          # the collar: up round the neck and turned down; a = 0 is the back
        for a in A:
            e = abs(a) / A[-1]; dx, dy = math.sin(a), -math.cos(a); tip = 1 + .30 * max(0, e - .6) / .4
            for r, z in prof: x = dx * (ax + r * tip); V.append((x, max(.003, .078 + dy * (ay + r * tip * .9) + .006), z0 + .045 - .030 * e ** 2 + z * (1 + .2 * e) - (.06 * max(0, 1 - (x / .16) ** 2) - .05 if two else 0)))
        n = len(prof); F += [(b + j * n + i, b + j * n + i + 1, b + (j + 1) * n + i + 1, b + (j + 1) * n + i) for j in range(30) for i in range(n - 1)] + [(b + j * n + n - 1, b + j * n, b + (j + 1) * n, b + (j + 1) * n + n - 1) for j in range(30)] + [tuple(b + i for i in range(n))[::-1], tuple(b + 30 * n + i for i in range(n))]; mi += [0] * (30 * n + 2)
        for z in [z0 - .30 - .125 * i for i in range(4)]:
            b = len(V); y = max(front(.016 + a, z + b_) for a in (-.012, 0, .012) for b_ in (-.012, 0, .012)) + .003
            for g, d in ((.0145, 0), (.0145, .004), (.0115, .0055), (.0085, .004)): V.extend((.016 + g * math.cos(math.tau * i / 12), y + d, z + g * math.sin(math.tau * i / 12)) for i in range(12))
            F += [(b + g * 12 + i, b + g * 12 + 12 + i, b + g * 12 + 12 + (i + 1) % 12, b + g * 12 + (i + 1) % 12) for g in range(3) for i in range(12)] + [tuple(b + 36 + i for i in range(12))]; mi += [2] * 37
        t = mat.get('tile', .3); me = self._mesh(k, V, F, [mat, lining, dark], mi, uvs=lambda c, n: ((c.x + (c.y if abs(n.x) > .6 else 0)) / t, c.z / t)); nb = len(w.polygons)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.index >= nb]); bm.to_mesh(me); bm.free(); return me

    def axe(self, wood, steel):
        """a felling axe, hanging head up; its blade looks along +x, y = 0 is the board behind it"""
        if 'axe' in self.src: return self.src['axe']
        V = []; F = []; mi = []; n = 12
        H = [(-.016, .0, .013, .019), (-.004, .08, .012, .016), (.004, .20, .0115, .0145), (.003, .34, .011, .014), (-.002, .47, .011, .0145), (.0, .56, .0105, .016), (.0, .62, .010, .015)]          # bend, height, half thick, half wide
        for x, z, a, b in H: V.extend((x + b * math.cos(math.tau * i / n), .028 + a * math.sin(math.tau * i / n), z) for i in range(n))
        F += [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(len(H) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(H) - 1) * n + i for i in range(n))]; mi += [0] * len(F); b = len(V)
        S = [(-.045, .022, .021, .555), (-.020, .024, .024, .555), (.022, .021, .026, .556), (.060, .011, .032, .553), (.098, .006, .044, .546), (.122, .0008, .054, .541)]          # poll to edge: x, half thick, half high, middle
        for x, t, h, z in S: V.extend(((x - (.012 if x > .11 else 0) * (abs(u) > .9), .028 + t * v, z + h * u) for u, v in ((-1, -1), (0, -1.0), (1, -1), (1, 1), (0, 1.0), (-1, 1))))
        F += [(b + j * 6 + i, b + j * 6 + (i + 1) % 6, b + j * 6 + 6 + (i + 1) % 6, b + j * 6 + 6 + i) for j in range(len(S) - 1) for i in range(6)] + [tuple(b + i for i in range(6))[::-1], tuple(b + (len(S) - 1) * 6 + i for i in range(6))]; mi += [1] * (len(F) - len(mi)); s = wood.get('tile', 1)
        me = self._mesh('axe', V, F, [wood, steel], mi, uvs=lambda c, nn: (c.z / s, (c.x + c.y) / s)); me.set_sharp_from_angle(angle=.7); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me

    # ---- small made things
    def _mesh(self, k, V, F, mats, mi=None, smooth=True, uvs=None):
        me = bpy.data.meshes.new(k); me.from_pydata(V, [], F); uv = me.uv_layers.new(name='UVMap'); [me.materials.append(m) for m in mats]
        for i, p in enumerate(me.polygons):
            p.material_index = mi[i] if mi else 0; p.use_smooth = smooth and len(p.vertices) < 5
            for l in p.loop_indices: uv.data[l].uv = uvs(me.vertices[me.loops[l].vertex_index].co, p.normal)
        self.src[k] = me; return me

    def dough(self, i, mat):
        k = f'dough_{i}'
        if k in self.src: return self.src[k]
        V = []; F = []; nu, nv = 40, 18; off = Vector((i * 9, 2, 5))
        for j in range(nv + 1):
            ph = math.pi * j / nv - math.pi / 2
            for a in range(nu):
                t = 2 * math.pi * a / nu; z = math.sin(ph); p = Vector((.098 * math.cos(ph) ** .5 * math.cos(t) if abs(ph) < 1.57 else 0, .092 * math.cos(ph) ** .5 * math.sin(t) if abs(ph) < 1.57 else 0, .062 * (.3 + .7 * z if z > 0 else .3 - .3 * (-z) ** .5))); V.append(p * (1 + .07 * noise.noise(p * 13 + off)))
        for j in range(nv):
            for a in range(nu): b = (a + 1) % nu; F.append((j * nu + a, j * nu + b, (j + 1) * nu + b, (j + 1) * nu + a))
        me = self._mesh(k, V, F, [mat], uvs=lambda c, n: (c.x, c.y)); me['grid'] = [nu, 20, 4, 6, 9, 12, 15, 18]; return me

    def dust(self, like):
        """a thin drift of flour on the table: noise-edged, see-through"""
        if 'flour_dust' in self.src: return self.src['flour_dust']
        m = bpy.data.materials.new('flour_dust'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.72, .68, .6, 1); b.inputs['Roughness'].default_value = .95
        tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .72; g = nt.nodes.new('ShaderNodeVectorMath'); g.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], g.inputs[0]); nt.links.new(tc.outputs['Object'], n.inputs[0])
        a = nt.nodes.new('ShaderNodeMapRange'); a.inputs[1].default_value = .16; a.inputs[2].default_value = .56; a.inputs[3].default_value = .32; a.inputs[4].default_value = -.35; nt.links.new(g.outputs['Value'], a.inputs[0]); q = nt.nodes.new('ShaderNodeMath'); q.operation = 'ADD'; nt.links.new(a.outputs[0], q.inputs[0]); nt.links.new(n.outputs[0], q.inputs[1])
        e = nt.nodes.new('ShaderNodeMapRange'); e.inputs[1].default_value = .5; e.inputs[2].default_value = .85; e.inputs[4].default_value = .8; nt.links.new(q.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], b.inputs['Alpha'])
        return self._mesh('flour_dust', [(-.7, -.38, 0), (.7, -.38, 0), (.7, .36, 0), (-.7, .36, 0)], [(0, 1, 2, 3)], [m], uvs=lambda c, n: (c.x, c.y))

    def log(self, i, bark, wood):
        k = f'log_{i}'
        if k in self.src: return self.src[k]
        V = []; F = []; mi = []; n = 20; L = .42; st = 8; tb, tw = bark.get('tile', 1), wood.get('tile', 1)
        for j in range(st + 1):
            for a in range(n): t = 2 * math.pi * a / n; q = .05 * (1 + .16 * noise.noise(Vector((math.cos(t) * 1.3, math.sin(t) * 1.3, i * 7 + j * .2)))); V.append(((j / st - .5) * L, q * math.cos(t), q * math.sin(t)))
        for j in range(st):
            for a in range(n): b = (a + 1) % n; F.append((j * n + a, j * n + b, (j + 1) * n + b, (j + 1) * n + a)); mi.append(0)
        F += [tuple(range(n))[::-1], tuple(st * n + a for a in range(n))]; mi += [1, 1]
        return self._mesh(k, V, F, [bark, wood], mi, uvs=lambda c, nn: (c.y / tw, c.z / tw) if abs(nn.x) > .9 else (c.x / tb, math.atan2(c.z, c.y) * .05 / tb))

    def peel(self, at, wood):
        """the long wooden shovel for the oven, leaning on its side"""
        s = wood.get('tile', 1); V = []; F = []
        def bar(x0, x1, y0, y1, z0, z1):
            k = len(V); V.extend((x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))); F.extend(tuple(k + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
        m_ = 10
        for z0, z1, q0, q1 in ((0, 1.0, .015, .016), (1.0, 1.62, .016, .013)):
            k = len(V); V.extend((q * math.cos(math.tau * i / m_), q * math.sin(math.tau * i / m_), z) for q, z in ((q0, z0), (q1, z1)) for i in range(m_)); F.extend((k + i, k + (i + 1) % m_, k + m_ + (i + 1) % m_, k + m_ + i) for i in range(m_)); F.append(tuple(k + i for i in range(m_))[::-1])
        O = [(.018, 1.50), (.06, 1.53), (.115, 1.58), (.135, 1.65), (.135, 1.90), (.12, 1.98), (.08, 2.03), (.0, 2.05)]; O = O + [(-a, b) for a, b in O[-2::-1]]; k = len(V); q = len(O)          # one thin board with round shoulders
        V.extend((a, y, b) for y in (-.009, .009) for a, b in O); F.append(tuple(k + i for i in range(q))); F.append(tuple(k + q + i for i in range(q))[::-1]); F.extend((k + (i + 1) % q, k + i, k + q + i, k + q + (i + 1) % q) for i in range(q))
        me = self._mesh('peel', V, F, [wood], smooth=False, uvs=lambda c, n: (c.z / s, (c.x + c.y) / s)); return self.put(me, at, 0, 'ground', 120, 1, (7, 0))

    def bed(self, at, linen, wool):
        """mattress, a blanket that hangs over the sides, and a dented pillow; the bed runs along y, head toward -y"""
        x, y, z = at; s = linen.get('tile', .3)
        def pad(k, w, l, h, top, mat, sag, crush, tris, zz, yy):
            V = []; F = []; nx, ny = 36, 60; t = mat.get('tile', .3)
            for side in (1, -1):
                for j in range(ny + 1):
                    for i in range(nx + 1):
                        a, b = i / nx * 2 - 1, j / ny * 2 - 1; r = (max(0, 1 - abs(a) ** top) * max(0, 1 - abs(b) ** top)) ** .5; q = noise.noise(Vector((a * 3, b * 5, zz))) * crush * r + noise.noise(Vector((a * 9, b * 13, zz))) * crush * .35 * r
                        V.append((a * w / 2, b * l / 2, side * h / 2 * r + (q - sag * math.exp(-(a * a + b * b) * 2.5) if side > 0 else 0)))
            m = (nx + 1) * (ny + 1)
            for j in range(ny):
                for i in range(nx): c = j * (nx + 1) + i; F.append((c, c + 1, c + nx + 2, c + nx + 1)); F.append((m + c + nx + 1, m + c + nx + 2, m + c + 1, m + c))
            return self.put(self._mesh(k, V, F, [mat], uvs=lambda c, n: (c.x / t, c.y / t)), (x, y + yy, z + zz), 0, 'upper', tris)
        pad('mattress', .84, 1.86, .15, 14, linen, .01, .006, 460, .53, 0); pad('pillow', .60, .38, .15, 3.2, linen, .035, .02, 760, .67, -.68)
        V = []; F = []; nx, ny = 48, 60; t = wool.get('tile', .3); W, D = .88, .26
        for j in range(ny + 1):
            for i in range(nx + 1):
                a = (i / nx - .5) * (W + 2 * D); b = j / ny; over = max(0, abs(a) - W / 2); q = noise.noise(Vector((a * 4, b * 6, 3))) * .016 + noise.noise(Vector((a * 11, b * 15, 8))) * .006
                fold = .022 * math.sin(b * 31 + 2 * noise.noise(Vector((b * 5, 1, 1)))) * min(1, over / .2)
                V.append((math.copysign(min(abs(a), W / 2 + min(.03, over * .4)) + fold, a) if over else a, -.36 + b * 1.24, .625 - max(0, over - .02) + q * (1 if not over else .5)))
        for j in range(ny):
            for i in range(nx): c = j * (nx + 1) + i; F.append((c, c + 1, c + nx + 2, c + nx + 1))
        self.put(self._mesh('blanket', V, F, [wool], uvs=lambda c, n: ((c.x + (c.z if abs(n.x) > .6 else 0)) / t, c.y / t)), (x, y, z), 0, 'upper', 900)

    def lathe(self, k, prof, mats, n=28, mi=None, extra=()):
        """turned on a wheel: prof = [(radius, height)], mi = material per ring; extra = [(points, radius, material)] handles and bars"""
        if k in self.src: return self.src[k]
        V = [(r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z) for r, z in prof for i in range(n)]; F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(prof) - 1) for i in range(n)]
        q = [mi[j] if mi else 0 for j in range(len(prof) - 1) for i in range(n)]
        if extra: h = self.tubes(k + '_x', extra, mats, 8); b = len(V); V += [v.co[:] for v in h.vertices]; F += [tuple(b + i for i in p.vertices) for p in h.polygons]; q += [p.material_index for p in h.polygons]
        return self._mesh(k, V, F, mats, q, uvs=lambda c, nn: (math.atan2(c.y, c.x) * .1, c.z))

    def broom(self, wood, straw, iron):
        """a birch pole and a bound head of broom straw; the phone gets a plain wedge that carries the straws as a picture"""
        if 'broom' in self.src: return self.src['broom']
        r = random.Random(3); R = [([(0, 0, .36), (.003, 0, .8), (-.002, .002, 1.2), (0, 0, 1.42)], .0135, 0)]
        for i in range(420):
            a = r.uniform(-1, 1); b = r.uniform(-1, 1); R.append(([(a * .034, b * .022, .43), (a * .062, b * .030, .30), (a * .115 + r.uniform(-.006, .006), b * .034, .16), (a * .145 + r.uniform(-.01, .01), b * .036, r.uniform(0, .03))], .0021, 1))
        for z, w in ((.40, .042), (.36, .050), (.32, .060)): R.append(([(w * math.cos(t), .034 * math.sin(t), z) for t in [math.tau * i / 16 for i in range(17)]], .0032, 2))
        me = self.tubes('broom', R, [wood, straw, iron], 5); V = []; F = []
        def ring(p): V.extend(p); return len(V) - len(p)
        pole = [ring([(.0135 * math.cos(t) + x, .0135 * math.sin(t), z) for t in [math.tau * i / 8 for i in range(8)]]) for x, z in ((0, .4), (.003, .8), (0, 1.42))]
        head = [ring([(w * c * (1 if abs(s) < .9 else 1), d * s, z) for c, s in ((-1, 0), (-.7, -.8), (0, -1), (.7, -.8), (1, 0), (.7, .8), (0, 1), (-.7, .8))]) for w, d, z in ((.036, .024, .435), (.054, .032, .36), (.070, .034, .28), (.118, .037, .16), (.150, .039, .004))]
        for q in (pole, head):
            for a, b in zip(q, q[1:]):
                for i in range(8): j = (i + 1) % 8; f = (a + i, a + j, b + j, b + i); f = f if q is pole else f[::-1]; F += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]
        for b, s in ((pole[-1], 1), (head[0], 1), (head[-1], -1)): F += [(b, b + i, b + i + 1)[::s] for i in range(1, 7)]
        lo = bpy.data.meshes.new('broom__low'); lo.from_pydata(V, [], F); lo.use_fake_user = True; return me

    def oil_lamp(self, brass, iron):
        """a brass table lamp, 1900s: foot, font, burner with its wick wheel; the glass chimney belongs to the building's glass (kit.cyl)"""
        return self.lathe('oil_lamp', [(.001, 0), (.062, 0), (.064, .008), (.056, .018), (.030, .030), (.017, .045), (.014, .075), (.022, .088), (.052, .102), (.064, .122), (.064, .140), (.052, .160), (.026, .172), (.024, .180), (.036, .184), (.037, .200), (.028, .206), (.012, .216), (.001, .217)], [brass, iron], 26,
                          [0] * 13 + [1, 1, 0, 0, 1], [([(.03, 0, .192), (.058, 0, .192)], .0025, 0), ([(.055, 0, .192), (.060, 0, .192)], .011, 0)])

    def churn(self, enamel, rim, iron):
        """an enamelled milk can with a lid and a side handle"""
        return self.lathe('churn', [(.001, .004), (.088, 0), (.094, .006), (.095, .02), (.095, .235), (.088, .262), (.066, .288), (.060, .30), (.060, .325), (.067, .33), (.069, .336), (.066, .342), (.050, .352), (.020, .358), (.012, .362), (.016, .374), (.010, .382), (.001, .383)], [enamel, rim, iron], 26,
                          [0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 1], [([(.092, 0, .22), (.125, 0, .225), (.137, 0, .19), (.132, 0, .12), (.094, 0, .085)], .0062, 1)])

    def letters(self, text, at, size, mat, group):
        """sign writer's letters, laid flat on a board that faces the street"""
        c = bpy.data.curves.new('sign', 'FONT'); c.body = text; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 5; c.space_character = 1.12; c.font = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf')
        o = bpy.data.objects.new('sign_t', c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        me.name = 'sign'; me.materials.clear(); me.materials.append(mat); return self.put(me, at, 0, group, 99999, 1, (90, 0))   # every stroke stays: never thinned

    def tubes(self, k, runs, mats, sides=7):
        """round bars: runs = [(points, radius, material index)], joined ends mitred"""
        V = []; F = []; mi = []; smooth = True
        for pts, rad, m in runs:
            P = [Vector(p) for p in pts]; s = None; k0 = len(V)
            for i, p in enumerate(P):
                a = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); s = (a.orthogonal() if s is None else s - a * s.dot(a)).normalized(); t = a.cross(s)
                V += [p + (s * math.cos(2 * math.pi * j / sides) + t * math.sin(2 * math.pi * j / sides)) * rad for j in range(sides)]
            for i in range(len(P) - 1):
                for j in range(sides): q = (j + 1) % sides; b = k0 + i * sides; F.append((b + j, b + q, b + sides + q, b + sides + j)); mi.append(m)
            F.append(tuple(k0 + j for j in range(sides))[::-1]); F.append(tuple(k0 + (len(P) - 1) * sides + j for j in range(sides))); mi += [m, m]
        return self._mesh(k, V, F, mats, mi, uvs=lambda c, n: (c.x + c.y, c.z))

    def bedstead(self, at, iron, brass, w=.9, l=1.98):
        """an iron bedstead with brass knobs, head toward -y; stands on its feet at `at`"""
        R = []
        for y, h in ((-l / 2, 1.18), (l / 2, .86)):
            arch = [(-w / 2, y, 0), (-w / 2, y, h - .16)] + [(-w / 2 + .16 - .16 * math.cos(a), y, h - .16 + .16 * math.sin(a)) for a in (.45, .9, 1.25, 1.57)] + [(w / 2 - .16 + .16 * math.sin(a), y, h - .16 + .16 * math.cos(a)) for a in (0, .35, .7, 1.12)] + [(w / 2, y, h - .16), (w / 2, y, 0)]
            R.append((arch, .017, 0)); R.append(([(-w / 2, y, .42), (w / 2, y, .42)], .012, 0)); R.append(([(-w / 2, y, h - .22), (w / 2, y, h - .22)], .010, 0))
            for x in (-.27, -.09, .09, .27): R.append(([(x, y, .42), (x, y, h - .01)], .007, 0)); R.append(([(x, y, h - .245), (x, y, h - .23), (x, y, h - .21), (x, y, h - .195)], .014, 1))
            for x in (-w / 2, w / 2): R.append(([(x, y, h - .175), (x, y, h - .13)], .022, 1)); R.append(([(x, y, 0), (x, y, .05)], .021, 0))
        for x in (-w / 2 + .09, w / 2 - .09): R.append(([(x, -l / 2, .42), (x, l / 2, .42)], .014, 0))
        for i in range(5): y = -l / 2 + .25 + i * .37; R.append(([(-w / 2 + .09, y, .43), (w / 2 - .09, y, .43)], .008, 0))
        me = self.tubes('bedstead', R, [iron, brass]); return self.put(me, at, 0, 'upper', 99999)
