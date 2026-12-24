"""The walkable street, shared parts: takes the painted street's own materials and builders (lab/gunfights/place/st.py) and turns what they build into light pieces for a phone.
Frame while building: x = w (across, + is the far side from your house), y up, z = s (toward the church). Written out as (s, y, -w), so a piece only has to be moved to (S0, Y, WC) of game/src/foot/town.ts.
A piece is ONE mesh: uv = metres on the tiled photo, uv1 = its place in the light picture, _LAYER = which photo (layers.py)."""
import sys, os, json, math, struct
HERE = os.path.dirname(os.path.abspath(__file__)); BK = '/home/user/bk/'; WORK = os.environ.get('WORK', '/home/user/walk/')
_a = sys.argv; sys.argv = ['st.py', 'p=street', 'seed=5', 'nohands=1']; _s = open(BK + 'st.py').read(); 
_s = _s.replace("(sw,.045,h),col,c)", "(sw,.045,h),col.replace('paint', 'slat'),c)").replace("for k in range(int(h/.11)): g.box(cc+c", "for k in(): g.box(cc+c").replace("(u,-depth,top)][::1 if u else -1],'wall0')", "(u,-depth,top)][::1 if u else -1],GW_[0])").replace("(u,-depth,top),(u,-depth,0)],'wall0')", "(u,-depth,top),(u,-depth,0)],GW_[0])").replace("g.cyl((i*.42,-depth/2,top+rise+.0),(i*.42+.44,-depth/2,top+rise+.02)", "sg=.12*math.sin(PI*min(1,(i*.42+.2)/L));g.cyl((i*.42,-depth/2,top+rise-sg),(i*.42+.44,-depth/2,top+rise+.02-sg)"); GW_ = ['wall0']
_s = _s.replace("[g.box((cu+e*w*.23,-.15,v+k),(w*.34,.05,.7),f'paint{(s+1)%4}') for e in(-1,1) for k in(.55,1.5)]", "[(g.box((cu+e*w*.23,-.155,v+k),(w*.37,.035,.78),f'paint{(s+1)%4}'),g.box((cu+e*w*.23,-.15,v+k),(w*.29,.06,.64),f'paint{(s+1)%4}')) for e in(-1,1) for k in(.55,1.5)];g.box((cu,-.2,v+.09),(w-.04,.11,.18),'iron');g.cyl((cu+w*.44,-.16,v+1.03),(cu+w*.44,-.09,v+1.03),.022,.034,'brass',10);g.box((cu+w*.44,-.157,v+1.0),(.05,.012,.2),'brass')")  # doors to stand before: raised panels in a moulding, a kick plate, a knob
_s = _s.replace("g.box((L/2,.05,.28),(L,.16,.56),'stone')", "dc=(door+.5)*L/bays;[g.box(((x0+x1)/2,.05,.28),(x1-x0,.16,.56),'stone') for x0,x1 in((0,dc-.86),(dc+.86,L)) if x1-x0>.05]")  # the foot of the wall stops at the door
_s = _s.replace("g.box((cu,-.2,v+2.3),(w,.05,.36),'glass')", "g.box((cu,-.2,v+2.28),(w,.05,.42),'glass')")  # no slit between the door and the pane above it
_s = _s.replace("(w+.5,.6,.16),'trim')", "(w+.5,.6,.16),'step')")
exec(_s[:_s.index("# ---------- a house: u along")] + _s[_s.index("# ---------- a house: u along"):_s.index("FX=float(")] + _s[_s.index("def church("):_s.index("if P=='street':\n    church(")] + _s[_s.index("# ---------- ground: real stones"):_s.index("GW=15 if")]); sys.argv = _a
for _i in range(4): _m = MA[f'paint{_i}'].copy(); _m.name = f'slat{_i}'; MA[f'slat{_i}'] = _m; SIZE_SLAT = .88
bpy.data.materials.remove(MA['trim']); MA['trim'] = surf('trim', 'worn_rock_natural_01', 1.7, (.62, .62, .64), .6); MA['kerb'] = surf('kerb', 'worn_rock_natural_01', 1.3, (.50, .52, .56), .5); MA['step'] = surf('step', 'worn_rock_natural_01', 1.2, (.62, .61, .60), .35)
for _i, _c in enumerate(((1.05, 1.08, 1.18), (1.35, 1.32, 1.32), (.85, .92, 1.05))): MA[f'slab{_i}'] = surf(f'slab{_i}', 'scuffed_cement', 1.5, _c, .4)
OWN = ('slab', 'kerb', 'step', 'trim')  # every stone is cut from another place of the photo
MA['brass'] = plain('brass', (.30, .20, .08), .4)
from mathutils.bvhtree import BVHTree
LAYERS = ['flat', 'large_sandstone_blocks', 'rough_plaster_broken', 'damaged_plaster', 'worn_plaster_wall', 'castle_brick_07', 'clay_roof_tiles_02', 'roof_tiles_14', 'clay_roof_tiles_03', 'roof_slates_02', 'weathered_planks', 'brown_planks_09', 'cobblestone_floor_01', 'leaded', 'brown_mud_leaves_01', 'slats', 'painted', 'worn_rock_natural_01', 'scuffed_cement']
GLASS = len(LAYERS)  # no photo: the game draws a room behind it
SIZE = {}  # material -> (layer, metres a tile, does it carry its own uv)
for i, (t, s, _) in enumerate(PL): SIZE[f'wall{i}'] = (t, s, False)
for i, (t, s, _) in enumerate(RF): SIZE[f'roof{i}'] = (t, s, True)
SIZE.update(stone=('large_sandstone_blocks', 2.6, False), trim=('worn_rock_natural_01', 1.7, False), kerb=('worn_rock_natural_01', 1.3, False), step=('worn_rock_natural_01', 1.2, False), **{f'slab{i}': ('scuffed_cement', 1.5, False) for i in range(3)}, wood=('weathered_planks', 1.4, False), pale=('brown_planks_09', 1.6, False), pdoor=('weathered_planks', 1.1, False), leaded=('leaded', .17 * 6, False), rose=('leaded', .17 * 6, False), ground=('cobblestone_floor_01', 2.7, False), **{f'slat{i}': ('slats', .88, False) for i in range(4)}, **{f'paint{i}': ('painted', 1.2, False) for i in range(4)}, frame=('painted', 1.2, False))
MEAN = json.load(open(WORK + 'mean.json')) if os.path.exists(WORK + 'mean.json') else {}

# a box or a rod knows its outside; only loose faces have to be turned by tidy()
_box, _cyl, _done = MB.box, MB.cyl, MB.done
def _known(f):
    def g(s, *a, **k): b = len(s.f); f(s, *a, **k); s.__dict__.setdefault('sure', set()).update(range(b, len(s.f)))
    return g
def _finish(s, name, bev=0):
    if s.X.determinant() < 0: s.f = [q[::-1] for q in s.f]; s.uv = {i: u[::-1] for i, u in s.uv.items()}
    o = _done(s, name, 0); at = o.data.attributes.new('sure', 'INT', 'FACE'); at.data.foreach_set('value', [int(i in s.__dict__.get('sure', ())) for i in range(len(s.f))]); return o
_nb = [0]
def _box2(s, c, d, mat, rot=None): _nb[0] += 1; e = (_nb[0] % 11) * .0022; _box(s, c, [q + e for q in d], mat, rot)  # no two boxes share a plane: shared planes flicker, and the light finds nothing there
_face = MB.face
def _face2(s, ps, mat, uv=None):  # the painted street's house fronts wind every loose face inward: here they look out, and are known to
    if s.__dict__.get('front'): s.__dict__.setdefault('sure', set()).add(len(s.f)); ps = ps[::-1]; uv = uv[::-1] if uv else None
    _face(s, ps, mat, uv)
MB.face = _face2; MB.box, MB.cyl, MB.done = _known(_box2), _known(_cyl), _finish

def plain_photos():
    """for the bake of colour: every photo becomes its own average, so what is left is tint, dirt, streaks and mud; the photo itself comes back in the game"""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        t = m.node_tree
        for n in list(t.nodes):
            if n.type == 'TEX_IMAGE' and n.image and os.path.basename(n.image.filepath).split('_Diffuse_')[0] in MEAN:
                k = os.path.basename(n.image.filepath).split('_Diffuse_')[0]; r = t.nodes.new('ShaderNodeRGB'); r.outputs[0].default_value = (*MEAN[k], 1)
                for l in list(n.outputs[0].links): t.links.new(r.outputs[0], l.to_socket)

def gather(objs):
    """all faces of these objects as polygons: points, material, own uv"""
    F = []
    for o in objs:
        me = o.data; uv = me.uv_layers[0].data if me.uv_layers else None; X = o.matrix_world; sure = me.attributes['sure'].data
        for p in me.polygons: F.append(([X @ me.vertices[i].co for i in p.vertices], me.materials[p.material_index].name, [tuple(uv[l].uv) for l in p.loop_indices] if uv and any(uv[l].uv.length > 0 for l in p.loop_indices) else None, sure[p.index].value))
    return F

def newell(P):
    n = Vector()
    for a, b in zip(P, P[1:] + P[:1]): n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    return n

def tidy(F, eyes, other=(), far=60, must=()):
    """turns every face to the side with more air before it, and leaves out what nobody can see from the places in eyes"""
    V_, T = [], []
    for f in list(F) + list(other): b = len(V_); V_ += f[0]; T.append(tuple(range(b, b + len(f[0]))))
    tree = BVHTree.FromPolygons(V_, T); rr = random.Random(3); dirs = [Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized() for _ in range(16)]
    out = []; turned = hidden = 0
    for at, (P, m, uv, sure) in enumerate(F):
        n = newell(P); ar = n.length / 2
        if ar < 1e-6: continue
        n.normalize(); c = sum(P, Vector()) / len(P); tr = [(P[0], a, b) for a, b in zip(P[1:], P[2:])]; w = [(b - a).cross(d - a).length for a, b, d in tr]; pts = [c] + [c.lerp(p, .93) for p in P]
        for _ in range(min(60, 14 + int(ar * 4))): a, b, d = rr.choices(tr, w)[0]; u, v = rr.random(), rr.random(); u, v = (1 - u, 1 - v) if u + v > 1 else (u, v); pts.append(a + (b - a) * u + (d - a) * v)
        if m.startswith('roof'):
            if n.z < 0: P = P[::-1]; uv = uv[::-1] if uv else None; n = -n
        elif not sure:
            air = [0, 0]
            for p in pts[:1] + pts[len(P) + 1:][:6]:
                for d in dirs:
                    for k, e in enumerate((1, -1)): q = d * (1 if d.dot(n) * e > 0 else -1); h = tree.ray_cast(p + n * e * .004, q, far); air[k] += h[3] if h[0] is not None else far
            if air[1] > air[0] * 1.02: P = P[::-1]; uv = uv[::-1] if uv else None; n = -n; turned += 1
        front = [e for e in eyes if (e - c).dot(n) > 0]; near = sorted(front, key=lambda e: (e - c).length)[:18] + rr.sample(front, min(len(front), 24)); seen = at in must
        for p in pts if not seen else ():
            p = p + n * .006
            for e in near:
                d = e - p
                if d.dot(n) <= .001: continue
                L_ = d.length; h = tree.ray_cast(p, d / L_, L_)
                if h[0] is None: seen = True; break
            if seen: break
        if seen: out.append((P, m, uv, n))
        else: hidden += 1
    print('faces', len(F), 'turned', turned, 'never seen', hidden, 'left', len(out), 'triangles', sum(len(p[0]) - 2 for p in out)); return out

def uv0(P, m, uv, n):
    if m in ('glass', 'lit') and abs(n.z) < .3:  # metres from the middle and from the lower edge of this pane, seen from outside
        right = Vector((0, 0, 1)).cross(n); q = [p.dot(right) for p in P]; mid = (min(q) + max(q)) / 2; low = min(p.z for p in P); return [(a - mid, p.z - low) for a, p in zip(q, P)], GLASS
    k, s, own = SIZE.get(m, ('flat', 1., False)); L_ = LAYERS.index(k)
    if own and uv: return [(a / s, b / s) for a, b in uv], L_
    if k == 'leaded': return [((p.x + .62 * p.z) / s, (p.x - .62 * p.z) / s) for p in P], L_
    if abs(n.z) > .75: q = [(p.x, p.y) for p in P]
    elif abs(n.x) > abs(n.y): q = [(p.y * (1 if n.x > 0 else -1), p.z) for p in P]
    else: q = [(p.x * (-1 if n.y > 0 else 1), p.z) for p in P]
    if m == 'pdoor': q = [(b / 4, a) for a, b in q]; q = [(b, a) for a, b in q]
    if m.startswith(OWN):
        c = sum(P, Vector()) / len(P); r = random.Random(f'{c.x:.2f} {c.y:.2f} {c.z:.2f}'); du, dv, turn = r.random(), r.random(), r.randrange(4); q = [[(a, b), (-b, a), (-a, -b), (b, -a)][turn] for a, b in q]; return [(a / s + du, b / s + dv) for a, b in q], L_
    return [(a / s, b / s) for a, b in q], L_

def mesh(name, F, smooth=False):
    """one mesh of these faces, welded inside each flat patch, with both uv sets; the light picture's places are packed by Blender"""
    v, f, U, Ls, ms = [], [], [], [], []; names = []
    for P, m, uv, n in F:
        u, l = uv0(P, m, uv, n); b = len(v); v += P; f.append(tuple(range(b, b + len(P)))); U += u; Ls.append(l)
        if m not in names: names.append(m)
        ms.append(names.index(m))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); [me.materials.append(bpy.data.materials[m]) for m in names]; me.polygons.foreach_set('material_index', ms); a = me.uv_layers.new(name='UVMap'); b = me.uv_layers.new(name='light'); a.data.foreach_set('uv', [q for p in U for q in p])
    at = me.attributes.new('layer', 'INT', 'FACE'); at.data.foreach_set('value', Ls); o = O.new(name, me); sc.collection.objects.link(o); return o

def pack(o, size, dens, weld=1e-4):
    """places in the light picture: dens(face centre, normal) = how much finer than usual this face is drawn"""
    import bmesh as bm_
    me = o.data; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; me.uv_layers.active_index = 1
    b = bm_.new(); b.from_mesh(me); bm_.ops.remove_doubles(b, verts=b.verts, dist=weld); b.to_mesh(me); b.free(); me = o.data
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    # patches keep one scale each: the finest any of its faces asks for
    lay = me.uv_layers[1].data; par = list(range(len(me.polygons)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    ed = {}
    for p in me.polygons:
        ls = list(p.loop_indices)
        for i, l in enumerate(ls):
            j = ls[(i + 1) % len(ls)]; a, c = me.loops[l].vertex_index, me.loops[j].vertex_index; key = (min(a, c), max(a, c)); q = (tuple(round(x, 5) for x in lay[l].uv), tuple(round(x, 5) for x in lay[j].uv)); q = q if a < c else q[::-1]
            if key in ed and ed[key][1] == q: par[root(p.index)] = root(ed[key][0])
            else: ed[key] = (p.index, q)
    k = {}
    for p in me.polygons: r_ = root(p.index); k[r_] = max(k.get(r_, 0), dens(p.center, p.normal))
    for p in me.polygons:
        for l in p.loop_indices: lay[l].uv = lay[l].uv * k[root(p.index)]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', margin_method='FRACTION', margin=1.1 / size, shape_method='CONVEX'); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; lay = me.uv_layers[1].data; A3 = A2 = 0
    for p in me.polygons:
        q = [lay[l].uv for l in p.loop_indices]; A2 += abs(sum(a.x * c.y - c.x * a.y for a, c in zip(q, q[1:] + q[:1]))) / 2; A3 += p.area * k[root(p.index)] ** 2
    print('patches', len(k), 'filled %.0f%%' % (A2 * 100), 'usual fineness %.0f dots a metre' % (math.sqrt(A2 / A3) * size)); return math.sqrt(A2 / A3) * size

def sun(az=158, el=33, power=9., col=(1, .87, .68)):
    a, e = math.radians(az), math.radians(el); to = W(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)); L_ = bpy.data.lights.new('sun', 'SUN'); L_.energy = power; L_.angle = .012; L_.color = col; o = O.new('sun', L_); sc.collection.objects.link(o); o.rotation_euler = to.to_track_quat('Z', 'Y').to_euler(); return o, to

def sky(env=1.3, hdr='kloofendal_48d_partly_cloudy_puresky', az=158):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs[1].default_value = env; ev = nt.nodes.new('ShaderNodeTexEnvironment'); ev.image = bpy.data.images.load(f'{BK}hd/{hdr}.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(-124 - az)); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], ev.inputs[0]); cl = nt.nodes.new('ShaderNodeMix'); cl.data_type = 'RGBA'; cl.blend_type = 'DARKEN'; cl.inputs[0].default_value = 1; cl.inputs[7].default_value = (6, 5, 4, 1); nt.links.new(ev.outputs[0], cl.inputs[6]); nt.links.new(cl.outputs[2], bg.inputs[0]); return bg

def bake(o, size, suno, bg, spp=48):
    """three pictures as float arrays: tint (own colour without the photo), light (sky, and all that is thrown back by walls and ground, the sun's share too), sun (0..1, how much of the sun arrives)"""
    me = o.data; me.uv_layers.active_index = 1; me.uv_layers[1].active_render = True; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    im = bpy.data.images.new('bake', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.use_denoising = False; c.max_bounces = 4; c.diffuse_bounces = 3; c.glossy_bounces = 0; c.sample_clamp_indirect = 6; c.use_adaptive_sampling = False; r.bake.margin = 3; r.bake.margin_type = 'EXTEND'; r.bake.use_clear = True
    # materials with an own uv for their photo must keep it while the light picture's uv is the active one
    for m in me.materials:
        for n in m.node_tree.nodes:
            if n.type == 'UVMAP': n.uv_map = 'UVMap'
        n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n
    def go(kind, spp_, **k): c.samples = spp_; bpy.ops.object.bake(type=kind, **k); a = np.empty(size * size * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(size, size, 4).copy()
    tint = go('DIFFUSE', 4, pass_filter={'COLOR'}); e = suno.data.energy
    ind = go('DIFFUSE', spp, pass_filter={'INDIRECT'}); suno.data.energy = 0; sk = go('DIFFUSE', spp, pass_filter={'DIRECT'}); suno.data.energy = e; s = bg.inputs[1].default_value; bg.inputs[1].default_value = 0; dr = go('DIFFUSE', 6, pass_filter={'DIRECT'}); bg.inputs[1].default_value = s
    return tint, ind[..., :3] + sk[..., :3], dr, im

def save(name, o, tint, light, dr, to, fine):
    me = o.data; n = len(me.loops); co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(n, 'i4'); me.loops.foreach_get('vertex_index', vi); me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, 'i4'); me.loop_triangles.foreach_get('loops', T)
    u0, u1 = [np.empty(n * 2, 'f4') for _ in (0, 1)]; me.uv_layers[0].data.foreach_get('uv', u0); me.uv_layers[1].data.foreach_get('uv', u1); nr = np.empty(n * 3, 'f4'); me.corner_normals.foreach_get('vector', nr); L_ = np.empty(len(me.polygons), 'i4'); me.attributes['layer'].data.foreach_get('value', L_); lt = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', lt)
    names = [m.name for m in me.materials]; mi = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('material_index', mi)
    np.savez(WORK + name + '.npz', pos=co[vi], nor=nr.reshape(-1, 3), uv0=u0.reshape(-1, 2), uv1=u1.reshape(-1, 2), layer=np.repeat(L_, lt), mat=np.repeat(mi, lt), mats=np.array(names), tri=T.reshape(-1, 3), tint=tint, light=light, sun=dr, to=np.array(to), fine=fine)
    print('saved', name, 'triangles', len(T) // 3)
