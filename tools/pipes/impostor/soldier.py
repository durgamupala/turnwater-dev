"""Four field-battle soldiers in thick wool, built from numbers so every garment follows every pose. Heads are the project's own
generated people (public/people/tribe). Man faces -y, left hand is +x, metres, z up. Original dress: no real army's uniform.
The coat is baked in a key green; the game turns it into either side's cloth (litarmy.ts)."""
import bpy, math, numpy as np
V = lambda *a: np.array(a, float); nrm = lambda v: v / (np.linalg.norm(v) + 1e-9); mix = lambda a, b, t: a + (b - a) * t
def rot(axis, a): x, y, z = nrm(V(*axis)); c, s = math.cos(a), math.sin(a); C = 1 - c; return np.array([[x*x*C+c, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, y*y*C+c, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, z*z*C+c]])
RX = lambda a: rot((1, 0, 0), a); RY = lambda a: rot((0, 1, 0), a); RZ = lambda a: rot((0, 0, 1), a)

MEN = [
 dict(head='man3', h=1.76, w=1.16, coat='great', hat='brim', trousers=(.10, .085, .07), kit=('pack', 'roll', 'pouch'), carry='shoulder', skin=(.42, .25, .17), waist=(.30, .25, .17)),
 dict(head='man4', h=1.80, w=.93, coat='jacket', hat='shako', trousers=(.42, .37, .28), kit=('belts', 'satchel'), carry='port', skin=(.45, .29, .19), waist=(.35, .3, .22)),
 dict(head='man1', h=1.85, w=1.02, coat='open', hat='band', trousers=(.17, .15, .13), kit=('blanket', 'pouch'), carry='shoulder', skin=(.085, .042, .027), waist=(.55, .49, .37)),
 dict(head='man6', h=1.67, w=1.0, coat='cape', hat='cap', trousers=(.20, .14, .085), kit=('satchel', 'canteen', 'roll'), carry='port', skin=(.45, .29, .2), waist=(.3, .25, .2)),
]
FRAMES = 24
LIFT = [0] * 20 + [.35, .5, .6, .6]      # low bodies are baked higher in the tile, and men with a levelled gun further back; the game puts them right again
BACK = [0] * 11 + [.36, .36, .36] + [0] * 10

# ---------- materials ----------
MATS = {}
def mat(name, col, rough=.9, metal=0., sheen=0., dirt=0., var=.35, scale=9.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); MATS[name] = m
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Specular IOR Level'].default_value = .25 if metal < .5 else .5
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6; g = N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Position'], n.inputs['Vector'])
    r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .7; r.inputs['To Min'].default_value = 1 - var; r.inputs['To Max'].default_value = 1 + var; L.new(n.outputs[0], r.inputs['Value'])
    s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; s.inputs[0].default_value = col[:3]; L.new(r.outputs[0], s.inputs['Scale']); out = s.outputs[0]
    if dirt:   # mud climbs from the hem
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sp.inputs[0]); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L.new(n.outputs[0], a.inputs[0]); a.inputs[1].default_value = -.9; L.new(sp.outputs['Z'], a.inputs[2])
        q = N.new('ShaderNodeMapRange'); q.inputs['From Min'].default_value = -.35; q.inputs['From Max'].default_value = -.35 + dirt; q.inputs['To Min'].default_value = .85; q.inputs['To Max'].default_value = 0; L.new(a.outputs[0], q.inputs['Value'])
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(q.outputs[0], x.inputs[0]); L.new(out, x.inputs[6]); x.inputs[7].default_value = (.13, .095, .06, 1); out = x.outputs[2]
    L.new(out, b.inputs['Base Color']); return m
KEY = (.045, .50, .045)
def coatm(): return mat('coat', KEY, .95, sheen=.06, dirt=.45, var=.30, scale=7)
leather = lambda: mat('leather', (.075, .042, .024), .55, var=.4); black = lambda: mat('black', (.022, .019, .017), .5, var=.4, dirt=.3); canvas = lambda: mat('canvas', (.33, .27, .175), .95, sheen=.2, var=.3); strap = lambda: mat('strap', (.52, .47, .36), .8, var=.2); wood = lambda: mat('wood', (.13, .06, .028), .5, var=.4); steel = lambda: mat('steel', (.55, .55, .55), .32, 1.); brass = lambda: mat('brass', (.6, .4, .13), .35, 1.)

# ---------- shapes ----------
def mesh(name, P, F, m, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P).tolist(), [], F); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); BAG.append(o); return o
BAG = []
def spline(P, n):
    P = np.asarray(P, float); k = len(P); t = np.linspace(0, k - 1, n); i = np.minimum(t.astype(int), k - 2); f = (t - i)[:, None]; a = P[np.maximum(i - 1, 0)]; b = P[i]; c = P[i + 1]; d = P[np.minimum(i + 2, k - 1)]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
def loft(rings, cap=True, close=True):
    R = np.asarray(rings); n, s = R.shape[:2]; P = R.reshape(-1, 3).tolist(); F = []
    for i in range(n - 1):
        for j in range(s if close else s - 1): k = (j + 1) % s; F.append((i * s + j, i * s + k, (i + 1) * s + k, (i + 1) * s + j))
    if cap: P += [R[0].mean(0).tolist(), R[-1].mean(0).tolist()]; F += [((j + 1) % s, j, n * s) for j in range(s)] + [((n - 1) * s + j, (n - 1) * s + (j + 1) % s, n * s + 1) for j in range(s)]
    return P, F
def tube(P, r, n=28, s=22, side=(1, 0, 0), flat=1., fold=None):
    """round thing along P; r = radii at the same points; fold(u, th) = radial change in metres"""
    C = spline(P, n); rr = spline(np.asarray(r, float)[:, None], n)[:, 0]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); x = V(*side); R = []
    for i in range(n):
        x = nrm(x - T[i] * x.dot(T[i])); y = np.cross(T[i], x); th = np.linspace(0, 2 * math.pi, s, endpoint=False); q = rr[i] + (fold(i / (n - 1), th) if fold else 0) * np.ones(s); R.append(C[i] + np.outer(np.cos(th) * q, x) + np.outer(np.sin(th) * q * flat, y))
    return loft(R)
def blob(c, r, M=np.eye(3), n=12, s=18, pw=1.):
    a = np.linspace(0, math.pi, n); R = [[V(*c) + M @ (V(*r) * V(np.sign(math.sin(A) * math.cos(t)) * abs(math.sin(A) * math.cos(t)) ** pw, np.sign(math.sin(A) * math.sin(t)) * abs(math.sin(A) * math.sin(t)) ** pw, np.sign(math.cos(A)) * abs(math.cos(A)) ** pw)) for t in np.linspace(0, 2 * math.pi, s, endpoint=False)] for A in a]; return loft(R)
def boxy(c, r, M=np.eye(3), pw=.45): return blob(c, r, M, 14, 24, pw)
def join(parts):
    P, F = [], []
    for p, f in parts: k = len(P); P += list(map(list, p)); F += [tuple(i + k for i in q) for q in f]
    return P, F
def cloth(name, parts, m, vox=.011, smooth=3, crease=.013, seed=0, z=None):
    """pieces fused into one thick garment, then creased"""
    P, F = join(parts); o = mesh(name, P, F, m); a = o.modifiers.new('r', 'REMESH'); a.mode = 'VOXEL'; a.voxel_size = vox; a.use_smooth_shade = True; b = o.modifiers.new('s', 'SMOOTH'); b.factor = .5; b.iterations = smooth
    t = bpy.data.textures.new('cr', 'CLOUDS'); t.noise_scale = .085; t.noise_depth = 1; d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = crease * 3; d.mid_level = .5; d.texture_coords = 'OBJECT'
    e = bpy.data.objects.get('texo') or bpy.data.objects.new('texo', None)
    if not e.users_collection: bpy.context.scene.collection.objects.link(e)
    e.scale = (1, 1, 2.2); e.location = (seed * 1.7, 0, 0); d.texture_coords_object = e; return o
def ik(a, b, l1, l2, pole):
    d = b - a; L = np.linalg.norm(d); L2 = min(L, (l1 + l2) * .999); u = d / (L + 1e-9); b = a + u * L2; x = (l1 * l1 - l2 * l2 + L2 * L2) / (2 * L2); h = math.sqrt(max(l1 * l1 - x * x, 0)); p = pole - u * pole.dot(u); return a + u * x + nrm(p) * h, b

# ---------- poses ----------
def pose(man, f):
    """joints in a man-sized frame (scaled by height later). r = the whole body's turn when it falls"""
    H = 1.0; p = dict(pel=V(0, .0, .93), py=0., lean=.03, side=0., cy=0., head=(0., 0.), fl=V(.11, .02, .08), fr=V(-.11, .02, .08), pl=0., pr=0., hl=None, hr=None, gun=None, el=V(.6, .5, -1), er=V(-.6, .5, -1), whole=None, kl=V(.12, -1, 0), kr=V(-.12, -1, 0))
    m = MEN[man]
    if f < 8:
        t = f / 8; st = .33
        def foot(t): t %= 1; return (V(0, mix(-st, st, t / .55), .08), .0 if t < .4 else (t - .4) / .15 * .5) if t < .55 else (V(0, mix(st, -st, (1 - math.cos((t - .55) / .45 * math.pi)) / 2), .08 + .13 * math.sin((t - .55) / .45 * math.pi)), mix(.7, -.25, (t - .55) / .45))
        (a, pa), (b, pb) = foot(t), foot(t + .5); p.update(fl=a + V(.09, 0, 0), fr=b + V(-.09, 0, 0), pl=pa, pr=pb, pel=V(0, 0, .905 + .022 * math.cos(4 * math.pi * (t - .27))), py=.12 * math.cos(2 * math.pi * t), lean=.09, cy=-.14 * math.cos(2 * math.pi * t), head=(.05 * math.sin(6.28 * t), .06)); sw = math.cos(2 * math.pi * t)
        if m['carry'] == 'shoulder': p.update(gun=(V(.20, -.20, .86), nrm(V(-.02, .52, 1))), hl=.04, el=V(.7, .6, -.6), hr=V(-.27, .06 - .30 * sw * -1, .90 + .05 * abs(sw)))
        else: p.update(gun=(V(-.27, -.13, .84), nrm(V(.62, -.16, .80))), hr=.33, hl=.70)
    elif f == 8: p.update(pel=V(.03, 0, .925), side=.05, fl=V(.17, -.10, .08), gun=(V(-.27, -.16, .03), nrm(V(.03, .03, 1))), hr=1.0, hl=V(.29, .02, .80), head=(.25, .05))
    elif f == 9: p.update(pel=V(-.02, .06, .92), lean=.16, fl=V(.16, .05, .08), fr=V(-.13, -.06, .08), gun=(V(.0, -.36, .03), nrm(V(0, .08, 1))), hr=1.08, hl=1.02, head=(-.6, -.05))
    elif f == 10: p.update(fl=V(.15, -.12, .08), fr=V(-.15, .14, .08), gun=(V(-.24, -.15, .88), nrm(V(.75, -.28, .50))), hr=.33, hl=.70, head=(.35, .0), cy=.1)
    elif f in (11, 12):
        p.update(fl=V(.10, -.26, .08), fr=V(-.14, .22, .08), kl=V(.3, -1, 0), kr=V(-.9, -.6, 0), py=-.75, cy=-.95, pel=V(0, .0, .89), lean=.05, gun=(V(-.09, -.13, 1.42), nrm(V(.02, -1, .0))), hr=.36, hl=.72, head=(-.08, .12), er=V(-1, .3, -.25), el=V(.35, 0, -1))
        if f == 12: p.update(lean=-.09, gun=(V(-.10, -.06, 1.40), nrm(V(.02, -1, .20))), pel=V(0, .05, .89))
    elif f == 13: p.update(pel=V(0, .10, .50), fl=V(.12, -.34, .08), fr=V(-.12, .50, .10), pr=1.1, kr=V(-.1, -.6, -1), cy=-.8, py=-.5, lean=.08, gun=(V(-.09, -.04, 1.00), nrm(V(.02, -1, .03))), hr=.36, hl=.72, head=(-.08, .12), er=V(-1, .3, -.3), el=V(.2, -.2, -1))
    elif f in (14, 15): p.update(fl=V(.16, -.10, .08), fr=V(-.14, .10, .08), lean=.10, gun=(V(.15, -.30, .04), nrm(V(-.05, -.10, 1))), hl=.92, hr=V(-.02, -.42, 1.86 if f == 14 else 1.52), head=(.1, .25 if f == 15 else -.1), rod=V(-.02, -.42, 1.86 if f == 14 else 1.52), er=V(-1, .1, -.2))
    elif f == 16: p.update(fl=V(.15, -.12, .08), fr=V(-.15, .12, .08), cy=-.5, gun=(V(-.20, .02, 1.02), nrm(V(.42, -.9, .18))), hl=.70, hr=V(-.08, -.26, 1.14), head=(-.1, .5), er=V(-1, .2, -.4))
    elif f == 17: p.update(fl=V(.14, -.05, .08), fr=V(-.16, .10, .08), cy=-.2, gun=(V(.10, -.24, .52), nrm(V(.10, -.42, 1))), hl=.55, hr=V(-.05, -.20, 1.50), head=(-.1, .15), er=V(-1, -.1, -.3))
    elif f == 18: p.update(lean=-.38, pel=V(0, -.06, .88), fl=V(.17, -.22, .08), fr=V(-.18, .20, .08), hl=V(.62, .10, 1.45), hr=V(-.60, -.05, 1.60), head=(.4, -.5), gun=(V(-.75, -.35, 1.25), nrm(V(.55, -.5, .5))), el=V(0, .5, -1), er=V(0, .5, -1))
    elif f == 19: p.update(lean=.45, side=.12, pel=V(.03, .10, .55), fl=V(.17, .14, .08), fr=V(-.14, .48, .10), pr=1.1, kr=V(-.2, -.6, -1), hl=V(.10, -.36, .85), hr=V(-.42, -.42, .42), head=(.2, .5), gun=(V(-.62, -.15, .05), nrm(V(.35, -1, .02))))
    elif f == 20: p.update(lean=-.15, pel=V(0, .06, .84), fl=V(.17, -.14, .08), fr=V(-.12, .20, .12), hl=V(.55, -.15, 1.30), hr=V(-.55, -.10, 1.05), head=(-.3, -.2), whole=RX(-.80), wo=V(0, -.45, .0))
    elif f == 21: p.update(lean=.1, side=-.1, pel=V(0, .0, .86), fl=V(.18, -.20, .10), fr=V(-.12, .05, .10), kl=V(.4, -1, 0), hl=V(.45, -.30, 1.05), hr=V(-.52, .05, 1.2), head=(.5, .1), whole=RX(-1.32), wo=V(0, -.85, .10))
    elif f == 22: p.update(lean=-.02, side=.12, pel=V(0, .0, .88), fl=V(.24, -.16, .26), fr=V(-.16, .0, .08), pl=.5, pr=.5, kl=V(.9, -.8, 0), hl=V(.62, .05, 1.25), hr=V(-.22, -.18, 1.08), head=(.8, .0), whole=RX(-1.57), wo=V(0, -.88, .13), gun=(V(-.62, -.55, .04), nrm(V(.25, 1, .0))), floor=1)
    elif f == 23: p.update(lean=.05, side=-.15, pel=V(0, .0, .88), fl=V(.16, .05, .08), fr=V(-.20, -.18, .24), pl=.9, pr=.6, kr=V(-.9, -.8, 0), hl=V(.34, -.10, 1.72), hr=V(-.42, -.02, .95), head=(-.9, .1), whole=RZ(2.2) @ RX(1.50), wo=V(-.62, -.42, .14), gun=(V(.50, -.45, .04), nrm(V(-.8, .7, .0))), floor=1)
    if p['pel'][2] > .8: p['pel'][2] += .045
    # nobody stands quite like the next man
    k = [0, .04, -.05, .07][man]; p['head'] = (p['head'][0] + k * 3, p['head'][1] + k); p['side'] += k * .5
    return p

# ---------- one man in one pose ----------
HEADS = {}
def load_head(name, ppl):
    if name in HEADS: return HEADS[name]
    a = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{ppl}/{name}.glb'); new = set(bpy.data.objects) - a; ob = max((o for o in new if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); rig = next(o for o in new if o.type == 'ARMATURE'); me = ob.data
    c = np.array(rig.data.bones['neck_01'].head_local); n = len(me.vertices); v = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); ok = (v[:, 2] > c[2] - .035) & (np.abs(v[:, 0]) < .17)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(~ok)[0]], context='VERTS'); bm.to_mesh(me); bm.free(); me = me.copy(); v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) - c; me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()
    for o in new: bpy.data.objects.remove(o)
    top = v[:, 2].max(); HEADS[name] = (me, v.astype(float), top); return HEADS[name]
def build(man, f, ppl):
    """returns nothing; the scene holds the man (BAG)"""
    for o in BAG:
        d = o.data; bpy.data.objects.remove(o)
        if d and d.users == 0 and not d.name.startswith('HEAD'): bpy.data.meshes.remove(d)
    BAG.clear()
    for t in list(bpy.data.textures): bpy.data.textures.remove(t)
    m = MEN[man]; p = pose(man, f); s = m['h'] / 1.83; w = m['w']; rng = np.random.default_rng(man * 31 + 5); wl = (f / 8 if f < 8 else 0)
    A = RZ(p['py']); C = RZ(p['cy']) @ RX(p['lean']) @ RY(p['side']); pel = p['pel']; ch = pel + RX(p['lean']) @ RY(p['side']) @ V(0, .01, .46); nk = ch + C @ V(0, .015, .13); Hd = C @ RZ(p['head'][0]) @ RX(p['head'][1] + (-p['lean'] * .7 if f < 18 else 0))
    J = {}
    for sd, S in (('l', 1), ('r', -1)):
        hip = pel + A @ V(.095 * S, 0, -.03); ft = p['f' + sd]; kn, an = ik(hip, ft + V(0, .03, 0), .44, .43, p['k' + sd]); J['hip' + sd], J['kn' + sd], J['an' + sd] = hip, kn, an
        sh = ch + C @ V(.185 * w * S, .01, .055); h = p['h' + sd]; g = p['gun']
        if h is None: h = sh + V(.10 * S, -.02, -.52)
        elif not isinstance(h, np.ndarray): h = g[0] + g[1] * h + V(.02 * S, 0, 0)
        el, hd = ik(sh, h, .285, .27, C @ p['e' + sd]); J['sh' + sd], J['el' + sd], J['hd' + sd] = sh, el, hd
    out = []   # (name, parts, material, kind)
    cm = coatm(); tm = mat(f'trousers{man}', m['trousers'], .95, sheen=.2, dirt=.6, var=.25); sk = mat(f'skin{man}', m['skin'], .55, var=.15); wm = mat(f'waist{man}', m['waist'], .9, sheen=.15, var=.2)
    ph = rng.random(9) * 6.28
    def sleeve(u, th): return .010 * np.sin(u * 34 + 2 * np.sin(th + ph[0])) * (.35 + math.exp(-((u - .52) / .16) ** 2)) + .010 * math.exp(-((u - .9) / .05) ** 2)
    def leg(u, th): return .010 * np.sin(u * 30 + 1.7 * np.sin(th + ph[1])) * (.3 + math.exp(-((u - .5) / .14) ** 2) + math.exp(-((u - .95) / .1) ** 2)) + .004 * np.cos(4 * th + ph[2])
    # torso
    k = m['coat']; tw = w * (1.06 if k in ('great', 'cape') else 1.0); rows = [(0, -.06, .165, .125), (0, .08, .158, .118), (0, .20, .160, .120), (0, .32, .180, .132), (0, .42, .190, .130), (0, .50, .165, .112), (0, .565, .085, .078)]
    def torso(grow=0., lo=0, z0=None):
        R = []
        for i, (x0, z, rx, ry) in enumerate(rows[lo:]):
            t = min(1, max(0, z / .46)); c = mix(pel, ch, z / .46) if z <= .46 else ch + C @ V(0, .005, z - .46); a = mix(p['py'], p['cy'], t); M = RZ(a) @ RX(p['lean'] * t); th = np.linspace(0, 6.283, 40, endpoint=False); q = 1 + .025 * np.cos(5 * th + ph[3] + z * 9) + .018 * np.sin(9 * th + z * 23)
            pwx = np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .85; pwy = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .85; R.append([c + M @ V((rx * tw + grow) * pwx[j] * q[j], (ry * (.6 + .4 * w) + grow) * pwy[j] * q[j], 0) for j in range(40)])
        n = len(R); RR = np.array(R).transpose(1, 0, 2); return loft(np.array([spline(r, 26) for r in RR]).transpose(1, 0, 2))
    skirt_h = dict(great=.36, jacket=.80, open=.52, cape=.50)[k] - (.0 if pel[2] > .7 else .22)
    def skirt(z1, flare, thick=.012, gap=.0, back=.10):
        """cloth hanging from the belt round both legs: at each height the hull of the two legs, eased and rippled"""
        zt = pel[2] + .02; n = 26; S = 96; th = np.linspace(-math.pi / 2, 1.5 * math.pi, S + 1)[:S]; Rg = []
        # how far each leg reaches in every direction at height z
        for i in range(n):
            u = i / (n - 1); z = mix(zt, z1, u); pts = [(pel[0] + (ch[0] - pel[0]) * max(0, (z - pel[2]) / .46), pel[1], .150 * w * mix(1, .55, u))]
            for sd in 'lr':
                h, kn, an = J['hip' + sd], J['kn' + sd], J['an' + sd]
                if z > kn[2]: q = (h[2] - z) / max(h[2] - kn[2], .05); c = mix(h, kn, min(max(q, 0), 1)); r = mix(.105, .075, min(max(q, 0), 1)) * (.5 + .5 * w)
                else: q = (kn[2] - z) / max(kn[2] - an[2], .05); c = mix(kn, an, min(q, 1)); r = .07
                pts.append((c[0], c[1], r))
            d = np.stack([np.cos(th), np.sin(th)], 1); sup = np.max([c0 * d[:, 0] + c1 * d[:, 1] + r for c0, c1, r in pts], 0); cx = np.mean([q[0] for q in pts]); cy = np.mean([q[1] for q in pts]); rad = sup - (cx * d[:, 0] + cy * d[:, 1])
            K = np.exp(-(np.minimum(np.arange(S), S - np.arange(S)) / (S * .035)) ** 2); K /= K.sum(); rad = np.real(np.fft.ifft(np.fft.fft(rad) * np.fft.fft(K)))
            rip = u ** 1.2 * (.020 * np.sin(9 * th + ph[4] + 1.2 * u + wl * 6.28) + .013 * np.sin(15 * th + ph[5] - u * 2) + .008 * np.sin(23 * th + ph[6]))
            rad = rad + .022 + flare * u + rip; Rg.append((cx, cy, z + .012 * u * np.sin(3 * th + ph[7]), rad))
        O, I = [], []
        for cx, cy, z, rad in Rg: O.append(np.stack([cx + np.cos(th) * rad, cy + np.sin(th) * rad, z * np.ones(S)], 1)); I.append(np.stack([cx + np.cos(th) * (rad - thick), cy + np.sin(th) * (rad - thick), z * np.ones(S)], 1))
        P, F = [], []; O = np.array(O); I = np.array(I); P = np.concatenate([O.reshape(-1, 3), I.reshape(-1, 3)]); nn = n * S
        def cut(j, u):   # open in front (gap) and split behind
            a = (j + .5) / S * 360; front = min(a, 360 - a); return front < gap * (.3 + u) or abs(a - 180) < back * 60 * max(0, u - .35)
        q = lambda i, j, o: o * nn + i * S + j % S
        for j in range(S):
            for i in range(n - 1):
                u = i / (n - 1)
                if cut(j, u): continue
                F.append((q(i, j, 0), q(i, j + 1, 0), q(i + 1, j + 1, 0), q(i + 1, j, 0))); F.append((q(i, j + 1, 1), q(i, j, 1), q(i + 1, j, 1), q(i + 1, j + 1, 1)))
                if i == n - 2: F.append((q(n - 1, j, 0), q(n - 1, j + 1, 0), q(n - 1, j + 1, 1), q(n - 1, j, 1)))
                for jj, e in ((j - 1, j), (j + 1, j + 1)):
                    if cut(jj % S, u): F.append((q(i, e, 0), q(i + 1, e, 0), q(i + 1, e, 1), q(i, e, 1)))
        return P.tolist(), F
    upper = [torso(.010 if k != 'open' else .006)]
    for sd, S in (('l', 1), ('r', -1)):
        a, b, c = J['sh' + sd], J['el' + sd], J['hd' + sd]; c2 = c - nrm(c - b) * .035; fat = 1.12 if k == 'great' else .94 if k == 'jacket' else 1.0; upper.append(tube([mix(ch, a, .55) + V(0, 0, .02), a, mix(a, b, .5), b, mix(b, c2, .5), c2], np.array([.075, .078, .066, .060, .053, .050]) * fat, 60, 24, fold=sleeve))
        upper.append(blob(a, (.078 * fat, .075, .07)))
    upper.append(tube([nk + C @ V(0, .012, -.07), nk + C @ V(0, .006, .01)], [.092, .082], 8, 24))   # collar
    out.append(cloth('coat', upper, cm, seed=man))
    if k != 'jacket': P, F = skirt(skirt_h, .055 if k == 'great' else .04, gap={'great': 3, 'open': 22, 'cape': 8}[k], back=.12); out.append(mesh('skirt', P, F, cm))
    else: P, F = skirt(pel[2] - .13, .018, gap=5, back=.2); out.append(mesh('skirt', P, F, cm))
    if k == 'open':   # pale waistcoat and shirt in the open front
        M = RZ(mix(p['py'], p['cy'], .6)) @ RX(p['lean']); out.append(mesh('front', *boxy(mix(pel, ch, .50) + M @ V(0, -.075, .02), (.075, .075, .27), M, .7), wm)); out.append(mesh('neck', *tube([nk + C @ V(0, -.01, -.06), nk + C @ V(0, -.01, .03)], [.075, .068], 8, 20), strap()))
        for S in (1, -1): out.append(mesh('lapel', *boxy(mix(pel, ch, .85) + M @ V(.088 * S, -.128 * (.6 + .4 * w), .03), (.034, .012, .15), M @ RY(-.18 * S)), cm))
    if k == 'cape':
        R = []
        for i in range(16):
            u = i / 15; th = np.linspace(0, 6.283, 72, endpoint=False); r = .085 + .165 * math.sin(min(u * 1.5, 1) * 1.57) + .035 * u; z = .10 - .36 * u ** 1.35; R.append([ch + C @ V(math.cos(t) * r * (1.0 + .10 * w) * 1.02, math.sin(t) * r * .86 + .01, z + .02 * u * math.sin(2 * t)) * 1 + C @ V(math.cos(t), math.sin(t), 0) * u * (.013 * math.sin(11 * t + ph[8]) + .008 * math.sin(19 * t)) for t in th])
        o = mesh('cape', *loft(R, cap=False), cm); q = o.modifiers.new('t', 'SOLIDIFY'); q.thickness = .012; out.append(o)
    # legs, boots
    legs = []; gait = man == 1
    for sd, S in (('l', 1), ('r', -1)):
        h, kn, an = J['hip' + sd], J['kn' + sd], J['an' + sd]; legs.append(tube([h + V(0, 0, .05), mix(h, kn, .5), kn, mix(kn, an, .45), an + V(0, 0, .03)], np.array([.105, .090, .068, .066, .052]) * (.45 + .55 * w), 46, 22, fold=leg))
        R_ = RZ(.18 * S) @ RX(-p['p' + sd] * -1); c = an + V(0, -.03, -.03); dn = nrm(an - kn); boot = [tube([mix(kn, an, .42 if not gait else .30), mix(kn, an, .75), an], [.069, .058, .050], 14, 20), boxy(c + R_ @ V(0, -.055, -.012), (.047, .135, .042), R_, .7), blob(an + V(0, .005, -.02), (.047, .055, .055))]; P, F = join(boot); out.append(mesh('boot', P, F, black()))
        if gait: out.append(mesh('gaiter', *tube([mix(kn, an, .22), mix(kn, an, .6), mix(kn, an, .99)], [.074, .068, .057], 14, 20), canvas()))
        hd = J['hd' + sd]; d = nrm(hd - J['el' + sd]); u = nrm(np.cross(d, V(0, 0, 1)) + 1e-3); M = np.stack([u, np.cross(d, u), d], 1); out.append(mesh('hand', *blob(hd + d * .02, (.036, .030, .058), M), sk))
        out.append(mesh('cuff', *tube([hd - d * .10, hd - d * .045], [.060, .062], 6, 20), {0: black, 1: strap, 2: leather, 3: canvas}[man]() if man != 0 else cm))
    out.append(cloth('trousers', legs, tm, seed=man + 9, crease=.005))
    # belt and kit
    MB = RZ(mix(p['py'], p['cy'], .5)) @ RX(p['lean'] * .8); back = lambda x, y, z: mix(pel, ch, .5) + MB @ V(x, y, z)
    out.append(mesh('belt', *tube([mix(pel, ch, .05), mix(pel, ch, .16)], [.166 * tw, .165 * tw], 5, 40, flat=(.6 + .4 * w) * .76), leather()))
    def sash(m_, r, S=1, grow=.012, lo=-.20):   # a band over one shoulder and under the other arm
        P = []
        for t in np.linspace(0, 6.283, 40, endpoint=False): x = math.cos(t) * .172 * tw; z = .02 + S * x * 1.18; y = math.sin(t) * (.126 * (.6 + .4 * w) + grow + r * .4) * (1 if z < .2 else .8); P.append(back(x * (1 + grow), y, z))
        P.append(P[0]); return mesh('sash', *tube(P, [r] * len(P), 90, 10), m_)
    K = m['kit']
    if 'pack' in K: out += [mesh('pack', *boxy(back(0, .225, .10), (.165, .085, .19), MB @ RX(-.05), .42), leather()), mesh('flap', *boxy(back(0, .245, .20), (.168, .080, .10), MB, .42), canvas())]
    if 'roll' in K: z = .335 if 'pack' in K else .16; y = .20 if 'pack' in K else .19; out.append(mesh('roll', *tube([back(-.21, y, z), back(0, y, z + .01), back(.21, y, z)], [.066, .070, .066], 20, 20, side=(0, 1, 0), fold=lambda u, th: .004 * np.sin(u * 60)), canvas()))
    if 'blanket' in K: out.append(sash(canvas(), .046, 1, .02))
    if 'belts' in K: out += [sash(strap(), .017, 1), sash(strap(), .017, -1)]
    if 'satchel' in K: out += [sash(leather() if 'belts' not in K else strap(), .012, -1), mesh('bag', *boxy(pel + A @ V(-.20 * w, .10, -.10), (.050, .115, .095), A @ RZ(.3), .5), canvas())]
    if 'canteen' in K: out.append(mesh('canteen', *blob(pel + A @ V(.20 * w, .11, -.10), (.045, .085, .085), A @ RZ(-.4)), wood()))
    if 'pouch' in K: out.append(mesh('pouch', *boxy(pel + A @ V(.17 * w, -.08, -.05), (.06, .045, .055), A, .5), black()))
    # head and hat
    me, hv, top = load_head(m['head'], ppl); hc = nk + Hd @ V(0, 0, .0); o = bpy.data.objects.new('head', me); me.name = 'HEAD' + m['head']; bpy.context.scene.collection.objects.link(o); BAG.append(o); from mathutils import Matrix; o.matrix_world = Matrix.Translation(hc) @ Matrix(Hd.tolist()).to_4x4() @ Matrix.Scale(1.04, 4); out.append(o)
    out.append(mesh('nk', *tube([nk + C @ V(0, 0, -.06), nk + Hd @ V(0, -.012, .07)], [.066, .058], 8, 18), sk)); T = lambda x, y, z: hc + Hd @ V(x, y, z); zt = min(top, .30) * 1.04; hat = m['hat']; by = -.035
    def disc(z, r0, r1, m_, dip=0., fr=0.): return mesh('brim', *loft([[T(math.cos(t) * r, by + math.sin(t) * r * 1.08, z + q * (dip * math.cos(2 * t) + fr * -math.sin(t))) for t in np.linspace(0, 6.283, 48, endpoint=False)] for q, r, z in [(0, r0, z), (.5, (r0 + r1) / 2, z + .004), (1, r1, z), (1, r1, z - .008), (0, r0, z - .012)]], cap=False), m_)
    felt = lambda: mat('felt', (.055, .042, .032), .95, sheen=.3, var=.3)
    if hat == 'brim': out += [disc(zt - .115, .09, .205, felt(), .035, -.01), mesh('crown', *tube([T(0, by, zt - .125), T(0, by, zt - .02), T(0, by + .01, zt + .025)], [.108, .098, .075], 16, 28, side=Hd @ V(1, 0, 0)), felt()), mesh('hb', *tube([T(0, by, zt - .118), T(0, by, zt - .092)], [.111, .109], 5, 28), strap())]
    if hat == 'shako': out += [mesh('sh', *tube([T(0, by, zt - .125), T(0, by + .005, zt - .02), T(0, by + .015, zt + .085)], [.106, .104, .112], 16, 28), felt()), mesh('top', *tube([T(0, by + .015, zt + .080), T(0, by + .016, zt + .092)], [.116, .113], 5, 28), black()), mesh('peak', *boxy(T(0, by - .125, zt - .125), (.085, .06, .008), Hd @ RX(.45), .8), black()), mesh('plate', *blob(T(0, by - .108, zt - .03), (.024, .008, .03), Hd), brass()), mesh('tuft', *blob(T(0, by - .09, zt + .13), (.022, .022, .05), Hd), strap())]
    if hat == 'band': out.append(mesh('band', *tube([T(0, by + .01, zt - .115), T(0, by + .015, zt - .075)], [.108, .106], 6, 28), strap()))
    if hat == 'cap': out += [mesh('cap', *blob(T(0, by + .02, zt - .055), (.120, .130, .062), Hd @ RX(-.12)), cm), mesh('capb', *tube([T(0, by, zt - .115), T(0, by, zt - .075)], [.107, .108], 6, 28), black()), mesh('peak', *boxy(T(0, by - .115, zt - .115), (.075, .05, .008), Hd @ RX(.35), .8), black())]
    # firearm: half as thick again as life, or it is thinner than a pixel at drone height
    if p['gun'] is not None:
        g0, d = p['gun']; u = nrm(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(0, 1, 0))); dn = nrm(np.cross(d, u)); dn = -dn if dn[2] > 0 and abs(d[2]) < .9 else dn; G = lambda a, b=0.: g0 + d * a + dn * b
        gun = [mesh('stock', *tube([G(0, .055), G(.18, .035), G(.32, .012), G(.45, .008), G(.80, .008), G(.90, .006)], [.044, .040, .033, .034, .030, .024], 24, 12), wood()), mesh('barrel', *tube([G(.40, -.012), G(1.06, -.012)], [.021, .018], 6, 10), steel()), mesh('bay', *tube([G(1.02, .008), G(1.12, .010), G(1.36, .004)], [.013, .016, .007], 8, 8), steel()), mesh('lock', *boxy(G(.43, -.01), (.018, .018, .018)), steel()), mesh('bands', *tube([G(.70, 0), G(.73, 0)], [.024, .024], 4, 10), brass())]
        if man in (1, 3): bpy.data.objects.remove(BAG.pop(BAG.index(gun[2]))); del gun[2]
        out += gun
        if 'rod' in p: out.append(mesh('rod', *tube([p['rod'] + V(0, 0, .03), g0 + d * 1.06 + V(0, 0, -.15)], [.006, .006], 4, 6), steel()))
    from mathutils import Matrix as X
    W = np.eye(4); W[:3, :3] *= s
    if p['whole'] is not None: Q = np.eye(4); Q[:3, :3] = p['whole']; Q[:3, 3] = p['wo']; W = W @ Q
    W2 = np.eye(4); W2[:3, :3] *= s; lift = np.eye(4); lift[2, 3] = LIFT[f]; lift[1, 3] = BACK[f]; floor = p.get('floor'); guns = set(o.name for o in gun) if p['gun'] is not None and floor else set()
    for o in BAG: o.matrix_world = X((lift @ (W2 if o.name in guns else W)).tolist()) @ o.matrix_world
