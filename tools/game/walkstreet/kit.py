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
_a0 = _s.index("[g.face([(u-w/2+w*i/8,.1,3.0)"); _a1 = _s.index("\n", _a0); _s = _s[:_a0] + "awning(g,u,w,c)" + _s[_a1:]  # awnings that hang like cloth
def awning(g, u, w, c, n=8, m=4):
    r = random.Random(int(u * 100)); sag = [0 if i % 4 == 0 else .05 + .03 * r.random() for i in range(n * 2 + 1)]; lip = [r.uniform(-.025, .025) for _ in range(n * 2 + 1)]
    def at(i, k): f = k / m; x = u - w / 2 + w * i / (n * 2); return (x, .1 + 1.25 * f, 3.075 - .62 * f - math.sin(PI * f) * (.07 + sag[i]) - sag[i] * f * .6)
    def edge(i): x, y, z = at(i, m); return (x, y + .012 + lip[i], z - .2 - (.014 if i % 2 else 0))
    def both(q, off, col):  # cloth is seen from above and from below: two sheets a finger apart, each looking its own way
        q = [Vector(p) for p in q]; o = Vector(off); out = newell([g.X @ p for p in q]).dot(g.X.to_3x3() @ -o) > 0; flip = g.X.determinant() < 0
        for ps, ok in ((q, out), ([p + o for p in q], not out)): g.__dict__.setdefault('sure', set()).add(len(g.f)); _face(g, ps if ok != flip else ps[:1] + ps[:0:-1], col)  # turned round about the same corner: both sheets fold along one diagonal and never cross
    for i in range(n * 2):
        col = c if i // 2 % 2 else 'cloth1'
        for k in range(m): both([at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)], (0, .004, -.012), col)
        both([at(i, m), at(i + 1, m), edge(i + 1), edge(i)], (0, -.012, 0), col)
_w = "w=min(1.05,L/bays*.45);h=1.62 if f else 1.7;"; assert _w in _s; _s = _s.replace(_w, "w=min(1.05,L/bays*.45)*VAR['w'];h=(1.62 if f else 1.7)*VAR['h'];")
VAR = dict(w=1., h=1., style=0); BOXES = []  # how a house differs from its neighbour (town.py dwelling), and where its window boxes hang: world places for the page's own plants
exec(_s[:_s.index("# ---------- a house: u along")] + _s[_s.index("# ---------- a house: u along"):_s.index("FX=float(")] + _s[_s.index("def church("):_s.index("if P=='street':\n    church(")] + _s[_s.index("# ---------- ground: real stones"):_s.index("GW=15 if")]); sys.argv = _a
for _i in range(4): _m = MA[f'paint{_i}'].copy(); _m.name = f'slat{_i}'; MA[f'slat{_i}'] = _m; SIZE_SLAT = .88
bpy.data.materials.remove(MA['trim']); MA['trim'] = surf('trim', 'worn_rock_natural_01', 1.7, (.62, .62, .64), .6); MA['kerb'] = surf('kerb', 'worn_rock_natural_01', 1.3, (.50, .52, .56), .5); MA['step'] = surf('step', 'worn_rock_natural_01', 1.2, (.62, .61, .60), .35)
for _i, _c in enumerate(((1.05, 1.08, 1.18), (1.35, 1.32, 1.32), (.85, .92, 1.05))): MA[f'slab{_i}'] = surf(f'slab{_i}', 'scuffed_cement', 1.5, _c, .4)
MA['ashlar'] = surf('ashlar', 'scuffed_cement', 1.5, (1.62, 1.60, 1.56), .10)  # dressed grey stone round windows and at corners
OWN = ('slab', 'kerb', 'step', 'trim', 'ashlar')  # every stone is cut from another place of the photo
for _i in range(1, 9): MA[f'ware{_i}'] = MA['glass'].copy(); MA[f'ware{_i}'].name = f'ware{_i}'  # a shop's window: what stands behind it
MA['brass'] = plain('brass', (.30, .20, .08), .4)
from mathutils.bvhtree import BVHTree
_window = window
def window(g, u, v, w, h, shut, lit, col, arch=False, shop=False):
    """a house window as people leave it. style 0 stone sill and lintel, shutters; 1 brick round the opening under a flat arch, shutters; 2 a plain moulding, no shutters, flowers; 3 stone, an iron rail before it.
    Now and then one leaf is shut, both are shut, one is lost, one hangs from a single hinge, two boards are nailed across, or the opening was bricked up long ago"""
    st, r = VAR['style'], random.Random(int(u * 977 + v * 3571 + VAR['w'] * 9973 + VAR.get('seed', 0) * 131))
    if VAR.get('calm'): return _window(g, u, v, w, h, shut, lit, col, arch, shop)
    if shut: R.choice((0, 1, 2, 3, 4)); R.choice((0, 1, 2, 3, 4))  # the draws st.py's own shutters would have taken: everything built after this window stays as it was
    if shop: return _window(g, u, v, w, h, False, lit, col, arch, shop)
    what = r.random(); D = .24; up = v > 2.5
    if st < 4 and up and what < .055:  # bricked up
        g.box((u, -.12, v + h / 2), (w, .1, h), 'wall5'); g.box((u, .05, v - .06), (w + .3, .26, .11), 'trim'); g.box((u, .04, v + h + .1), (w + .3, .12, .2), 'trim'); return
    g.box((u, -D - .02, v + h / 2), (w, .03, h), 'lit' if lit else 'glass')
    for e in (-1, 1): g.box((u + e * (w / 2 - .035), -D + .03, v + h / 2), (.07, .07, h), 'frame')
    bars = {0: (.68,), 1: (.36, .68), 2: (.5,), 3: (.27, .74)}[st]
    for y in (.035, h - .035, *(h * q for q in bars)): g.box((u, -D + .03, v + y), (w, .07, .07 if y in (.035, h - .035) else .05), 'frame')
    g.box((u, -D + .035, v + h / 2), (.07 if st != 2 else .045, .08, h), 'frame')
    if st == 1:
        g.box((u, .05, v - .05), (w + .2, .24, .1), 'trim')
        for i in range(7): t = (i - 3) / 3; g.box((u + t * (w / 2 + .06), .03, v + h + .16 - .02 * abs(t)), ((w + .3) / 7 - .012, .09, .34), 'wall5' if i != 3 else 'trim', Matrix.Rotation(t * .22, 3, 'Y'))
        for e in (-1, 1):
            for i in range(int(h / .27)): q = .26 if i % 2 else .16; g.box((u + e * (w / 2 + q / 2), .015, v + .14 + i * .27), (q, .06, .25), 'wall5')
    elif st == 2:
        g.box((u, .06, v - .05), (w + .26, .24, .09), 'trim')
        for e in (-1, 1): g.box((u + e * (w / 2 + .055), .015, v + h / 2), (.11, .05, h), 'pale')
        g.box((u, .02, v + h + .07), (w + .22, .06, .14), 'pale'); g.box((u, .05, v + h + .165), (w + .32, .13, .05), 'pale')
    else: g.box((u, .05, v - .06), (w + .36, .30, .12), 'trim'); g.box((u, .045, v + h + .11), (w + .34, .13, .22), 'trim'); g.box((u, .08, v + h + .25), (w + .5, .22, .07), 'trim')
    if st == 3 and up:
        for y in (.06, .42): g.box((u, .2, v + y), (w + .1, .02, .02), 'iron')
        for i in range(9): g.box((u + (i / 8 - .5) * (w + .06), .2, v + .24), (.014, .014, .38), 'iron')
        for e in (-1, 1): g.box((u + e * (w / 2 + .05), .1, v + .42), (.02, .22, .02), 'iron')
    if (st == 2 and what > .35) or (st == 0 and what > .9):
        g.box((u, .24, v + .02), (w * .92, .2, .17), 'wood'); BOXES.append([*(g.X @ Vector((u, .24, v + .1))), w * .8])
    if .06 < what < .10 and not up: [g.box((u + r.uniform(-.05, .05), .06, v + h * q), (w + .34, .03, .17), 'wood', Matrix.Rotation(r.uniform(-.16, .16), 3, 'Y')) for q in (.3, .62)]
    if not shut or st == 2: return
    both = .10 < what < .19; sw = w / 2 + .02
    for e in (-1, 1):
        k = r.random()
        if k < .05: continue
        if both or k < .13: g.box((u + e * w / 4, .015, v + h / 2), (w / 2 - .012, .045, h - .02), col.replace('paint', 'slat')); continue
        a = r.choice((0, 0, .06, .14, .3, .75, 1.1)) * e; c = Matrix.Rotation(a, 3, 'Z'); drop = r.uniform(.05, .11) * e if k > .93 else r.uniform(-.012, .012); c = c @ Matrix.Rotation(drop, 3, 'Y')
        g.box(Vector((u + e * w / 2, .05, v + h / 2 - (.05 if k > .93 else 0))) + c @ Vector((e * sw / 2, 0, 0)), (sw, .045, h), col.replace('paint', 'slat'), c)
LAYERS = ['flat', 'large_sandstone_blocks', 'rough_plaster_broken', 'damaged_plaster', 'worn_plaster_wall', 'castle_brick_07', 'clay_roof_tiles_02', 'roof_tiles_14', 'clay_roof_tiles_03', 'roof_slates_02', 'weathered_planks', 'brown_planks_09', 'cobblestone_floor_01', 'leaded', 'brown_mud_leaves_01', 'slats', 'painted', 'worn_rock_natural_01', 'scuffed_cement']
GLASS = len(LAYERS)  # no photo: the game draws a room behind it
SIZE = {}  # material -> (layer, metres a tile, does it carry its own uv)
for i, (t, s, _) in enumerate(PL): SIZE[f'wall{i}'] = (t, s, False)
for i, (t, s, _) in enumerate(RF): SIZE[f'roof{i}'] = (t, s, True)
SIZE.update(ashlar=('scuffed_cement', 1.5, False), stone=('large_sandstone_blocks', 2.6, False), trim=('worn_rock_natural_01', 1.7, False), kerb=('worn_rock_natural_01', 1.3, False), step=('worn_rock_natural_01', 1.2, False), **{f'slab{i}': ('scuffed_cement', 1.5, False) for i in range(3)}, wood=('weathered_planks', 1.4, False), pale=('brown_planks_09', 1.6, False), pdoor=('weathered_planks', 1.1, False), leaded=('leaded', .17 * 6, False), rose=('leaded', .17 * 6, False), ground=('cobblestone_floor_01', 2.7, False), **{f'slat{i}': ('slats', .88, False) for i in range(4)}, **{f'paint{i}': ('painted', 1.2, False) for i in range(4)}, frame=('painted', 1.2, False))
MEAN = json.load(open(WORK + 'mean.json')) if os.path.exists(WORK + 'mean.json') else {}

# a box or a rod knows its outside; only loose faces have to be turned by tidy()
_box, _cyl, _done = MB.box, MB.cyl, MB.done
def _known(f):
    def g(s, *a, **k): b = len(s.f); f(s, *a, **k); s.__dict__.setdefault('sure', set()).update(range(b, len(s.f)))
    return g
def _finish(s, name, bev=0):
    if s.X.determinant() < 0: s.f = [q[::-1] for q in s.f]; s.uv = {i: u[::-1] for i, u in s.uv.items()}
    o = _done(s, name, 0); at = o.data.attributes.new('sure', 'INT', 'FACE'); at.data.foreach_set('value', [2 if i in s.__dict__.get('slope', ()) else int(i in s.__dict__.get('sure', ())) for i in range(len(s.f))]); return o
_nb = [0]
def _worn(s, c, d, mat, rot):
    """a stone with worn edges: every edge is a narrow slope, no two corners alike"""
    r = random.Random(_nb[0]); c, h = Vector(c), Vector(d) / 2; low = min(d); cut = min(.034, low * .22); P = {}
    for i in range(8):
        e = Vector([1 if i >> k & 1 else -1 for k in range(3)]); k = [cut * r.uniform(.45, 1.25) for _ in range(3)]
        for a in range(3):  # the corner's three points, one on each side of the stone it touches
            q = Vector([e[j] * (h[j] - (0 if j == a else k[j])) for j in range(3)]); P[i, a] = rot @ q if rot else q
    b = len(s.v); at = {k: b + n for n, k in enumerate(P)}; s.v += [s.X @ (c + q) for q in P.values()]; m = s.mi(mat); mid = lambda f: sum((P[k] for k in f), Vector()) / len(f)
    def add(f, edge=True):
        n = (P[f[1]] - P[f[0]]).cross(P[f[2]] - P[f[1]]); f = f if n.dot(mid(f)) > 0 else f[::-1]; s.f.append(tuple(at[k] for k in f)); s.m.append(m)
        if edge: s.__dict__.setdefault('slope', set()).add(len(s.f) - 1)
    for a in range(3):
        u, v = (a + 1) % 3, (a + 2) % 3
        for e in (0, 1): i = lambda x, y: e << a | x << u | y << v; add([(i(0, 0), a), (i(1, 0), a), (i(1, 1), a), (i(0, 1), a)], False)
        for x in (0, 1):
            for y in (0, 1): i, j = x << u | y << v, 1 << a | x << u | y << v; add([(i, u), (j, u), (j, v), (i, v)])
    for i in range(8): add([(i, 0), (i, 1), (i, 2)])
def _shutter(s, c, d, mat, rot):
    """the joiner's frame round the slats of a shutter: two uprights, three rails, a finger proud. Only what can be seen from the street; the narrow sides borrow their light from the front"""
    c = Vector(c); W_, H_ = d[0] / 2, d[2] / 2; y0, y1 = d[1] / 2 - .01, d[1] / 2 + .02; m = s.mi(mat); t = .062
    def bar(x0, x1, z0, z1, upright):
        b = len(s.v); s.v += [s.X @ (c + (rot @ Vector(q) if rot else Vector(q))) for y in (y1, y0) for q in ((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1))]
        for f in ((3, 2, 1, 0),) + (((0, 4, 7, 3), (2, 6, 5, 1)) if upright else ((1, 5, 4, 0), (3, 7, 6, 2))):
            s.f.append(tuple(b + k for k in f)); s.m.append(m)
            if f != (3, 2, 1, 0): s.__dict__.setdefault('slope', set()).add(len(s.f) - 1)
    bar(-W_ - .004, -W_ + t, -H_ - .004, H_ + .004, True); bar(W_ - t, W_ + .004, -H_ - .004, H_ + .004, True)
    for z, h in ((-H_ + .055, .055), (H_ - .045, .045)) + (((.04 * H_, .04),) if H_ > .5 else ()): bar(-W_ + t, W_ - t, z - h, z + h, False)
def _box2(s, c, d, mat, rot=None):
    if mat.startswith('slat'): _shutter(s, c, d, mat.replace('slat', 'paint'), rot)
    _nb[0] += 1; e = (_nb[0] % 11) * .0022; d = [q + e for q in d]
    if mat in ('trim', 'ashlar', 'step', 'kerb', 'stone') and min(d) > .05 and (s.X @ Vector(c)).z < 4.2: return _worn(s, c, d, mat, rot)  # where you can walk up to it
    _box(s, c, d, mat, rot)  # no two boxes share a plane: shared planes flicker, and the light finds nothing there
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
        for p in me.polygons: F.append(([X @ me.vertices[i].co for i in p.vertices], me.materials[p.material_index].name + ('|w' if sure[p.index].value == 2 else ''), [tuple(uv[l].uv) for l in p.loop_indices] if uv and any(uv[l].uv.length > 0 for l in p.loop_indices) else None, sure[p.index].value))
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
        if m.startswith('roof') and not sure and abs(n.z) > .2:  # a loose roof face looks up; the lips of tiles and the cheeks of dormers know their own side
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
    if (m in ('glass', 'lit') or m.startswith('ware')) and abs(n.z) < .3:  # metres from the middle and from the lower edge of this pane, seen from outside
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
    v, f, U, Ls, ms, ws = [], [], [], [], [], []; names = []
    for P, m, uv, n in F:
        worn = m.endswith('|w'); m = m[:-2] if worn else m; ws.append(worn); u, l = uv0(P, m, uv, n); b = len(v); v += P; f.append(tuple(range(b, b + len(P)))); U += u; Ls.append(l)
        if m not in names: names.append(m)
        ms.append(names.index(m))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); [me.materials.append(bpy.data.materials[m]) for m in names]; me.polygons.foreach_set('material_index', ms); a = me.uv_layers.new(name='UVMap'); b = me.uv_layers.new(name='light'); a.data.foreach_set('uv', [q for p in U for q in p])
    at = me.attributes.new('layer', 'INT', 'FACE'); at.data.foreach_set('value', Ls); at = me.attributes.new('worn', 'INT', 'FACE'); at.data.foreach_set('value', [int(q) for q in ws]); o = O.new(name, me); sc.collection.objects.link(o); return o

def pack(o, size, dens, weld=1e-4):
    """places in the light picture: dens(face centre, normal) = how much finer than usual this face is drawn"""
    import bmesh as bm_
    me = o.data; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; me.uv_layers.active_index = 1
    b = bm_.new(); b.from_mesh(me); bm_.ops.remove_doubles(b, verts=b.verts, dist=weld); b.to_mesh(me); b.free(); me = o.data; WR = [q.value for q in me.attributes['worn'].data]  # the narrow slopes of worn edges get no place of their own: they borrow the light at the edge of the side they belong to
    for p in me.polygons: p.hide = bool(WR[p.index])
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
    me = o.data; lay = me.uv_layers[1].data; A3 = A2 = 0; own = {}
    for p in me.polygons:
        if WR[p.index]: p.hide = False
        else:
            for l in p.loop_indices: own.setdefault(me.loops[l].vertex_index, {})[p.index] = tuple(lay[l].uv)
    for p in me.polygons:
        if not WR[p.index]: continue
        vs = [me.loops[l].vertex_index for l in p.loop_indices]; sides = {}
        for i, v_ in enumerate(vs):
            for f_, q in own.get(v_, {}).items(): sides.setdefault(f_, {})[i] = q
        best = max(sides.values(), key=len) if sides else {0: (0, 0)}; any_ = next(iter(best.values()))
        for i, l in enumerate(p.loop_indices): lay[l].uv = best.get(i) or (best.get(3 - i) if len(vs) == 4 else None) or any_
    for p in me.polygons:
        if WR[p.index]: continue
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
