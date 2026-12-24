"""The Marshal's land-ship (day 7), painted in pieces: every piece is path-traced from the spot where the player stands, on its own, with its own see-through edge, and the game lays them over each other.
   MODELS=<unpacked town models> python landship.py part=hull|open|wreck|back|foot|arm|fore|claw|heart out=/tmp/x [px=60 pixels a metre] [spp=] -> out.npz (linear colour + alpha) + out.json (where it lies, in metres)
   x to the right, z up, the front of the ship at y = 0, the player 44 m before it with the eye 3 m above the street. The street behind is landstreet.py, with the same sun."""
import os, sys, math, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
exec(src[:src.index('# ---------- always there')]); PART = A.get('part', 'hull'); R = random.Random(11)
# ---------- iron that has walked through rain
def iron(name, base, rust=.5, rough=.55, metal=.55, scale=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes['Principled BSDF']; g = nt.nodes.new('ShaderNodeNewGeometry'); b.inputs['Metallic'].default_value = metal
    def noise(s, d, stretch=(1, 1, 1)): mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L.new(g.outputs['Position'], mp.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s * scale; n.inputs['Detail'].default_value = d; L.new(mp.outputs[0], n.inputs[0]); return n.outputs[0]
    def ramp(v, lo, hi): r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; L.new(v, r.inputs[0]); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; return r.outputs[0]
    def mix(f, a, c, mode='MIX'):
        n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode; (L.new(f, n.inputs[0]) if hasattr(f, 'is_output') else setattr(n.inputs[0], 'default_value', f))
        for i, v in ((6, a), (7, c)): (L.new(v, n.inputs[i]) if hasattr(v, 'is_output') else setattr(n.inputs[i], 'default_value', (*v, 1)))
        return n.outputs[2]
    def times(a, k): n = nt.nodes.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; L.new(a, n.inputs[0]); n.inputs[1].default_value = k; return n.outputs[0]
    fine, streak, big = noise(4, 11), noise(2.4, 8, (4.2, 4.2, .20)), noise(.8, 6); c = mix(ramp(big, .40, .60), base, tuple(v * 1.7 for v in base)); c = mix(times(ramp(streak, .47, .60), rust), c, (.13, .040, .012)); c = mix(times(ramp(noise(3.1, 7, (5, 5, .16)), .50, .60), .75), c, (.006, .006, .007)); c = mix(times(ramp(fine, .53, .63), rust * .8), c, (.20, .070, .020))
    p = nt.nodes.new('ShaderNodeNewGeometry'); edge = ramp(p.outputs['Pointiness'], .52, .60); c = mix(times(edge, .6), c, (.26, .24, .215)); ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .9; ao.samples = 6; c = mix(1, c, mix(ramp(ao.outputs['AO'], .25, .95), (.30, .26, .22), (1, 1, 1)), 'MULTIPLY'); L.new(c, b.inputs['Base Color'])
    r = nt.nodes.new('ShaderNodeMapRange'); L.new(fine, r.inputs[0]); r.inputs[3].default_value = rough - .12; r.inputs[4].default_value = rough + .3; L.new(r.outputs[0], b.inputs['Roughness']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .02; bp.inputs['Strength'].default_value = .5; L.new(fine, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m
PLATE = [iron('p0', (.030, .030, .031)), iron('p1', (.042, .038, .034), .8), iron('p2', (.020, .021, .024), .4)]; DARK = iron('dark', (.012, .012, .013), .25, .5); STEEL = iron('steel', (.20, .19, .175), .3, .32, .9); SOOTY = iron('sooty', (.022, .02, .019), .12, .8, .2); COPPER = iron('copper', (.22, .085, .032), .35, .35, .9)
BLOOD = mat('banner', col=(.014, .012, .014), rough=.95); RUST_ = mat('sign', col=(.42, .035, .015), rough=.95); BONE = mat('bone', col=(.66, .58, .44), rough=.95); LIT = mat('slit', col=(1, .6, .2), emit=((1, .42, .10), 7)); VOID = mat('void', col=(.004, .004, .004), rough=1)
RX = Matrix.Rotation(math.pi / 2, 4, 'X'); RY = Matrix.Rotation(math.pi / 2, 4, 'Y')
def tube(x, y0, y1, z, r, m, r2=None, n=40): return cyl(x, (y0 + y1) / 2, z, r2 if r2 is not None else r, abs(y1 - y0), m, r, rot=RX, n=n)   # lies along y: r at the front
def hole(x, y0, y1, z, r, wall, m):   # an open pipe seen from the front
    n = 40; v = []; 
    for y, q in ((y0, r + wall), (y0, r), (y1, r)): v += [(x + q * math.cos(i * math.tau / n), y, z + q * math.sin(i * math.tau / n)) for i in range(n)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]; o = mesh(v, f, m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; return o
RV, RF = [], []
def rivet(x, y, z, r=.075):
    i = len(RV); RV.extend([(x + r * math.cos(a * math.tau / 8), y, z + r * math.sin(a * math.tau / 8)) for a in range(8)] + [(x + r * .6 * math.cos(a * math.tau / 8), y - r * .7, z + r * .6 * math.sin(a * math.tau / 8)) for a in range(8)]); RF.extend([(i + a, i + (a + 1) % 8, i + 8 + (a + 1) % 8, i + 8 + a) for a in range(8)] + [tuple(range(i + 8, i + 16))])
def rivets(): 
    if RV: o = mesh(list(RV), [tuple(q) for q in RF], PLATE[1]); RV.clear(); RF.clear(); return o
def plate(x, z, w, h, y=0, m=None, t=.12, skew=0):
    """one riveted plate of the front, a little out of true"""
    o = box(x, y + R.uniform(-.035, .035), z, w - .035, t, h - .035, m or R.choice(PLATE), 0, Matrix.Rotation(R.uniform(-.006, .006) + skew, 4, 'Y') @ Matrix.Rotation(R.uniform(-.012, .012), 4, 'X'), .03); q = y - t / 2 - .03
    for a in (-1, 1):
        n = max(2, round(h / .23)); [rivet(x + a * (w / 2 - .09), q, z - h / 2 + .09 + i * (h - .18) / (n - 1), .034) for i in range(n)]; n = max(2, round(w / .23)); [rivet(x - w / 2 + .09 + i * (w - .18) / (n - 1), q, z + a * (h / 2 - .09), .034) for i in range(1, n - 1)]
def ring(x, y, z, r, m, t=.16, n=20, bolts=0):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=64, minor_segments=14, location=(x, y, z), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    for i in range(bolts): a = i * math.tau / bolts; rivet(x + r * math.cos(a), y - t, z + r * math.sin(a), .10)
def pipe(pts, r, m):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 5; s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1)
    for q, p in zip(s.bezier_points, pts): q.co = p; q.handle_left_type = q.handle_right_type = 'AUTO'
    cu.materials.append(m); o = bpy.data.objects.new('c', cu); sc.collection.objects.link(o)
def chain(a, b, sag, r=.05):
    a, b = Vector(a), Vector(b); n = int((b - a).length / .2)
    for i in range(n): t = (i + .5) / n; p = a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))); bpy.ops.mesh.primitive_torus_add(major_radius=.13, minor_radius=.035, major_segments=12, minor_segments=6, location=p, rotation=(R.uniform(0, 3), (i % 2) * math.pi / 2, 0)); bpy.context.object.data.materials.append(DARK)
def banner(x, y, z1, z0, w):
    n = 26; v, f = [], []
    for i in range(n + 1):
        t = i / n; z = z1 + (z0 - z1) * t
        for j in range(7): u = j / 6 - .5; v.append((x + u * w * (1 - .06 * t), y - .12 - .10 * math.sin(u * 9 + t * 3) * (.3 + t), z - (.28 * abs(u) if i == n else 0) + (.0 if i < n else -.12 * R.random())))
    for i in range(n):
        for j in range(6): a = i * 7 + j; f.append((a, a + 1, a + 8, a + 7))
    o = mesh(v, f, BLOOD); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; zc = z1 + (z0 - z1) * .42; r_ = w * .28   # his sign: an hourglass, red on black
    q = r_ * 1.5; mesh([(x + a * q * .62, y - .31, zc + b * q) for a, b in ((-1, 1), (1, 1), (.16, 0), (1, -1), (-1, -1), (-.16, 0))], [(0, 1, 2, 5), (5, 2, 3, 4)], RUST_); [box(x, y - .32, zc + e_ * q * 1.12, q * 1.6, .03, .13, RUST_, bev=0) for e_ in (-1, 1)]
# ---------- the pieces
def back():
    """behind the hull: the rest of the ship, the funnels"""
    box(0, 9, 8.2, 12.4, 8, 6.4, PLATE[2], bev=.2); box(0, 8.5, 12.2, 8.6, 6, 2.0, PLATE[0], bev=.15)
    for x, h, r in ((-3.0, 26.5, .95), (3.0, 26.5, .95), (0, 23.5, .72)):
        cyl(x, 8, (h + 11) / 2, r, h - 11, SOOTY, r * .92, n=48); [cyl(x, 8, z, r * 1.05, .16, DARK, n=48) for z in (14.5, 17.5, 20.5, 22.4)]; cyl(x, 8, h - .15, r * 1.14, .5, PLATE[0], r * 1.18, n=48); cyl(x, 8, h + .12, r * .9, .06, VOID, n=48)
        for a in (-1, 1): beam((x + a * r, 7.6, 16.5), (x + a * 2.1, 6, 13), .045, DARK)
    for s in (-1, 1): cyl(s * 5.0, 7, 3.4, .75, 5.0, STEEL, n=40); box(s * 5.0, 7, .5, 3.0, 3.2, 1.0, PLATE[1], bev=.15); beam((s * 5.2, 6, 14), (s * 5.2, 6, 18.4), .10, DARK); beam((s * 5.2, 6, 18.2), (0, 7.8, 17.8), .03, DARK); mesh([(s * 5.2, 5.95, 18.3), (s * 5.2 + s * 1.9, 5.8, 18.0), (s * 5.2 + s * 1.7, 5.9, 17.2), (s * 5.2, 5.95, 17.1)], [(0, 1, 2, 3)], BLOOD)
def hull(open_=False):
    W2 = 5.5; box(0, 2.6, 7.6, 2 * W2 - .3, 4.6, 8.6, DARK, bev=.1) if not open_ else [box(s * 4.0, 2.6, 7.6, 2.8, 4.6, 8.6, DARK) for s in (-1, 1)] + [box(0, 2.6, 10.1, 5.6, 4.6, 3.6, DARK), box(0, 4.7, 5.3, 5.6, .3, 6.2, SOOTY), box(0, 2.6, 3.2, 5.6, 4.4, .3, DARK)]
    for x, w in ((-4.72, 1.5), (-3.35, 1.25), (3.35, 1.25), (4.72, 1.5)):
        z = 3.2
        for h in (.95, .8, 1.05, .8, .95, .7, .75): [plate(x + (e_ - .5) * w / 2 if n_ else x, z + h / 2, w / (1 + n_), h, 0) for n_ in [R.randrange(2)] for e_ in range(1 + n_)]; z += h
    for i in range(10): plate(-4.95 + i * 1.1, 11.5, 1.1, .8, .15); plate(-4.95 + i * 1.1, 10.72, 1.1, .74, .11); plate(-4.95 + i * 1.1, 9.9, 1.1, .88, .02)
    plate(0, 8.75, 5.4, .9, -.02)
    for x in (-5.5, -2.72, 2.72, 5.5): box(x, -.14, 7.4, .28, .26, 8.4, PLATE[2], bev=.04); [rivet(x + e_, -.30, 3.35 + i * .25, .05) for i in range(34) for e_ in (-.07, .07)]
    for z in (3.15, 11.95): box(0, -.16, z, 11.4, .34, .34, PLATE[2], bev=.05); [rivet(-5.5 + i * .25, -.36, z + e_, .05) for i in range(45) for e_ in (-.08, .08)]
    for z, n_ in ((10.72, 9),):   # small lit holes: men live in there
        for i in range(n_): x = -4.4 + i * 1.1; tube(x, .02, .2, z, .13, LIT if R.random() < .7 else VOID); ring(x, .03, z, .15, PLATE[2], .035)
    for i in range(17): beam((3.05, -.12, 9.5 + i * .15), (3.38, -.12, 9.5 + i * .15), .035, DARK)
    for x in (3.05, 3.38): beam((x, -.12, 9.4), (x, -.12, 12), .045, DARK)
    # four small guns behind hoods
    for x in (-4.3, -1.9, 1.9, 4.3):
        ring(x, -.12, 9, .66, PLATE[2], .13, bolts=12); tube(x, -.1, .2, 9, .62, VOID); hole(x, -1.35, .1, 9, .20, .11, STEEL); tube(x, -.75, .1, 9, .40, PLATE[0]); tube(x, -1.28, -1.0, 9, .195, VOID); box(x, -.42, 9.72, 1.6, .8, .10, PLATE[1], 0, Matrix.Rotation(.22, 4, 'X'))
    # the bridge: a long lit slit under a heavy brow, a rail before it
    box(0, 2.6, 13.2, 6.4, 3.4, 2.9, PLATE[2], bev=.25); [plate(-2.2 + i * 1.1, 14.05, 1.1, 1.0, .82) for i in range(5)]; [plate(-2.2 + i * 1.1, 12.35, 1.1, .75, .82) for i in range(5)]; box(0, .95, 13.12, 5.3, .10, .46, LIT, bev=0); [box(-2.65 + i * .53, .86, 13.12, .07, .12, .5, DARK) for i in range(11)]
    [mesh([(x_ - .16, .4, 14.8), (x_ + .16, .4, 14.8), (x_, -.1, 15.75 - .16 * abs(x_))], [(0, 1, 2)], STEEL).modifiers.new('s', 'SOLIDIFY').__setattr__('thickness', .12) for x_ in (-2.8, -1.9, -.95, 0, .95, 1.9, 2.8)]; box(0, .55, 14.72, 7.0, 1.6, .28, PLATE[0], 0, Matrix.Rotation(.16, 4, 'X'), .06); box(0, 2.4, 15.1, 4.2, 2.2, .7, PLATE[1], bev=.2); cyl(0, 2.2, 15.7, .8, .6, DARK, .62)
    box(0, -.35, 11.98, 7.2, 1.7, .16, PLATE[1], bev=.03)
    for i in range(13): x = -3.5 + i * 7 / 12; beam((x, -1.12, 12.0), (x, -1.12, 12.9), .045, DARK) if abs(x) > .9 else None
    for z in (12.5, 12.9): [beam((s * .95, -1.12, z), (s * 3.55, -1.12, z), .05, DARK) for s in (-1, 1)]
    for s in (-1, 1):
        # searchlights on the shoulders of the bridge
        beam((s * 4.3, .4, 12), (s * 4.3, .4, 13.2), .14, DARK); tube(s * 4.3, -.35, .9, 13.5, .52, PLATE[0], .3); ring(s * 4.3, -.36, 13.5, .5, STEEL, .06); tube(s * 4.3, -.37, -.33, 13.5, .45, mat('beam', col=(1, .8, .5), emit=((1, .72, .36), 3.5)))
        # leg housings and the shoulders the arms hang from
        cyl(s * 5.6, -.2, 7.2, 1.0, 4.4, PLATE[1], n=48); [cyl(s * 5.6, -.2, z, 1.09, .26, PLATE[2], n=48) for z in (5.1, 6.6, 9.3)]; [rivet(s * 5.6 + .85 * math.sin(a), -.2 - 1.12 * math.cos(a), z, .07) for z in (5.1, 6.6, 9.3) for a in np.linspace(-1.2, 1.2, 9)]; cyl(s * 5.6, -.2, 4.92, .8, .2, VOID, n=40)
        box(s * 6.5, .6, 9.0, 1.7, 2.2, 1.5, PLATE[0], bev=.16); ring(s * 6.6, -.62, 9.0, .62, STEEL, .14, bolts=10); tube(s * 6.6, -.7, .4, 9.0, .5, DARK)
        pipe([(s * 4.0, -.2, 11.7), (s * 4.05, -.55, 10.9), (s * 5.0, -.5, 10.4), (s * 5.3, -.3, 9.6)], .10, COPPER); pipe([(s * 2.95, -.2, 8.2), (s * 2.98, -.42, 7.2), (s * 3.02, -.42, 5.2), (s * 3.0, -.2, 3.6)], .085, COPPER); pipe([(s * 3.3, -.2, 4.2), (s * 3.6, -.4, 4.0), (s * 4.4, -.4, 3.9), (s * 4.7, -.2, 4.1)], .06, STEEL)
        banner(s * 3.95, -.28, 8.2, 4.4, 1.5); chain((s * 2.5, -.4, 11.8), (s * 5.4, -.5, 11.8), .8)
        for z in (6.0, 10.6): ring(s * 4.72, -.12, z, .24, STEEL, .06); tube(s * 4.72, -.14, 0, z, .22, LIT)
        for i in range(9): z = 3.6 + i * .5; beam((s * 2.95, -.34, z), (s * 3.3, -.34, z), .045, DARK) if z > 9.4 or z < 4.3 else None
        mesh([(s * 5.4, 0, 11.9), (s * 7.6, .4, 9.8), (s * 7.6, 2.2, 9.8), (s * 5.4, 2.2, 11.9)], [(0, 1, 2, 3)], PLATE[1]).modifiers.new('s', 'SOLIDIFY').thickness = .16; beam((s * 5.4, -.05, 11.85), (s * 7.6, .35, 9.75), .22, PLATE[2]); beam((s * 7.55, .3, 9.8), (s * 7.55, .3, 8.2), .2, PLATE[2])
        # the ram: teeth along the bottom edge
    for i in range(12): x = -5.0 + i * 10 / 11; mesh([(x - .36, -.1, 3.05), (x + .36, -.1, 3.05), (x + .3, .5, 3.05), (x - .3, .5, 3.05), (x, -.75, 2.05)], [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], STEEL if i % 3 else PLATE[1])
    if not open_:   # the great gun in its two doors
        for s in (-1, 1): plate(s * 1.36, 4.55, 2.68, 2.5, -.02, PLATE[0], .2); plate(s * 1.36, 7.1, 2.68, 2.5, -.02, PLATE[0], .2); [box(s * 2.5, -.28, z, .5, .3, .5, STEEL) for z in (4.2, 7.6)]; box(s * .08, -.18, 5.9, .10, .1, 5.0, DARK)
        ring(0, -.3, 6.2, 1.95, PLATE[2], .30, bolts=18); ring(0, -.42, 6.2, 1.45, STEEL, .14); tube(0, -1.3, 0, 6.2, 1.35, PLATE[1], 1.5, 56); tube(0, -2.6, -1.2, 6.2, 1.06, DARK, 1.16, 56); ring(0, -2.6, 6.2, 1.0, STEEL, .17); hole(0, -2.8, -2.62, 6.2, .78, .24, STEEL); tube(0, -2.64, -2.5, 6.2, .8, VOID)
        for i in range(6): a = i * math.tau / 6; tube(1.6 * math.cos(a), -1.25, -.2, 6.2 + 1.6 * math.sin(a), .13, COPPER)
    else:   # torn open: the furnace that is its heart hangs in there on pipes
        for i in range(30):   # torn lips of plate round the hole
            a = i * math.tau / 30 + R.uniform(-.06, .06); r0 = (2.55 + .25 * abs(math.sin(2 * a))) ; r1 = r0 - R.uniform(.25, .75); c, q = math.cos(a), math.sin(a) * 1.06; d = .16; mesh([(r0 * math.cos(a - d), -.1, 5.6 + r0 * 1.06 * math.sin(a - d)), (r0 * math.cos(a + d), -.1, 5.6 + r0 * 1.06 * math.sin(a + d)), (r1 * c, -R.uniform(.2, 1.1), 5.6 + r1 * q)], [(0, 1, 2)], R.choice(PLATE)).modifiers.new('s', 'SOLIDIFY').thickness = .09
        for x, z in ((-2.4, 8.0), (2.4, 8.0), (-2.4, 3.4), (2.4, 3.4)): plate(x, z, .7, .8, 0)
        for i in range(9): a = i * math.tau / 9 + .2; pipe([(2.7 * math.cos(a), 3.6, 5.2 + 2.6 * math.sin(a)), (1.9 * math.cos(a + .3), 2.4, 5.2 + 1.9 * math.sin(a + .3)), (1.0 * math.cos(a), 1.7, 5.2 + 1.0 * math.sin(a))], .11 if i % 2 else .17, COPPER if i % 2 else STEEL)
        ring(0, 1.35, 5.2, 1.25, STEEL, .17, bolts=14); ring(0, 1.5, 5.2, 1.6, COPPER, .10); glow(0, .9, 5.2, 900, (1, .36, .08), .7); glow(0, 3.2, 5.2, 500, (1, .30, .06), .8)
def foot():
    """one leg's moving part, the knee at z = 4.4: x = 0, sole at 1.9"""
    cyl(0, 0, 5.6, .66, 6.2, STEEL, n=48); [cyl(0, 0, z, .74, .16, DARK, n=48) for z in (3.4, 3.7, 4.0)]; cyl(0, -.05, 3.05, .95, .7, PLATE[2], .8, n=40); box(0, -.4, 2.3, 2.9, 3.4, .8, PLATE[1], bev=.14); box(0, -.5, 1.98, 3.3, 3.9, .28, PLATE[2], bev=.06); [rivet(-1.2 + i * .4, -2.12, 2.4, .08) for i in range(7)]
    for i in range(4): x = -1.2 + i * .8; mesh([(x - .3, -2.3, 2.12), (x + .3, -2.3, 2.12), (x + .3, -2.0, 1.86), (x - .3, -2.0, 1.86), (x, -3.0, 1.84)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], STEEL)
    for s in (-1, 1): pipe([(s * .95, -.5, 4.6), (s * 1.15, -.7, 3.8), (s * .95, -.8, 2.8)], .08, COPPER); beam((s * .75, -.3, 3.0), (s * 1.2, -1.2, 2.6), .2, STEEL)
def boom(l, w0, w1):
    """a riveted crane beam from (0, 0) to (l, 0) along x"""
    for y in (-.32, .32): mesh([(0, y, -w0), (l, y, -w1), (l, y, w1), (0, y, w0)], [(0, 1, 2, 3)], PLATE[1]).modifiers.new('s', 'SOLIDIFY').thickness = .07
    for s in (-1, 1): beam((0, 0, s * w0), (l, 0, s * w1), .15, PLATE[2]); box(l / 2, 0, s * (w0 + w1) / 2, l * .98, .8, .09, PLATE[0], 0, Matrix.Rotation(-s * math.atan2(w1 - w0, l), 4, 'Y')); [rivet(l * (i + .5) / 13, -.38, s * (w0 + (w1 - w0) * (i + .5) / 13 - .13), .055) for i in range(13)]
    for i in range(3): x = l * (.28 + .22 * i); hole(x, -.42, -.30, 0, .24, .09, DARK); tube(x, -.39, -.33, 0, .24, VOID)
    for x, r_ in ((0, w0 + .22), (l, w1 + .2)): tube(x, -.55, .55, 0, r_, PLATE[2]); ring(x, -.56, 0, r_ * .72, STEEL, .08); tube(x, -.64, 0, 0, r_ * .34, STEEL)
    tube_ = beam((l * .12, -.62, w0 + .22), (l * .74, -.62, w1 + .16), .17, STEEL); beam((l * .12, -.62, w0 + .22), (l * .45, -.62, (w0 + w1) / 2 + .2), .27, DARK)
def claw():
    """an iron hand, wrist at 0, 0, reaching down: big enough to stop a shell"""
    tube(0, -.6, .6, 0, .62, PLATE[2]); ring(0, -.62, 0, .46, STEEL, .09); box(0, 0, -.55, 1.9, 1.1, .8, PLATE[1], bev=.14); [rivet(-.7 + i * .35, -.6, -.4, .07) for i in range(5)]
    for x, k in ((-.95, -1), (0, 0), (.95, 1)):
        a = [(x, 0, -.8), (x + k * .38, -.1, -1.45), (x + k * .10, -.25, -2.25)]; [beam(p, q, w, m_) for p, q, w, m_ in ((a[0], a[1], .46, PLATE[0]), (a[1], a[2], .36, STEEL))]; tube(a[1][0], -.45, .3, a[1][2], .27, DARK); mesh([(a[2][0] - .2, -.45, -2.2), (a[2][0] + .2, -.45, -2.2), (a[2][0] + .2, 0, -2.2), (a[2][0] - .2, 0, -2.2), (a[2][0] - k * .3, -.3, -2.85)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], STEEL)
def heart():
    m = bpy.data.materials.new('core'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; g = nt.nodes.new('ShaderNodeNewGeometry'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5.5; n.inputs['Detail'].default_value = 10; nt.links.new(g.outputs['Position'], n.inputs[0]); c = nt.nodes.new('ShaderNodeValToRGB'); c.color_ramp.elements[0].position = .36; c.color_ramp.elements[0].color = (.55, .06, .006, 1); c.color_ramp.elements[1].position = .60; c.color_ramp.elements[1].color = (1, .36, .06, 1); nt.links.new(n.outputs[0], c.inputs[0]); nt.links.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 5; b.inputs['Base Color'].default_value = (.03, .02, .02, 1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.98, location=(0, 0, 0)); o = bpy.context.object; o.data.materials.append(m); [setattr(p, 'use_smooth', True) for p in o.data.polygons]
    for i in range(6): a = i * math.pi / 6; bpy.ops.mesh.primitive_torus_add(major_radius=1.04, minor_radius=.055, major_segments=56, rotation=(math.pi / 2, 0, a + .2) if i % 2 else (.35 * (i - 2), 0, 0)); bpy.context.object.data.materials.append(DARK)
BOX = {'back': (-9, 9, 0, 24), 'hull': (-8.4, 8.4, 1.8, 16.4), 'open': (-8.4, 8.4, 1.8, 16.4), 'wreck': (-13, 13, -.6, 20), 'foot': (-2.2, 2.2, 1.5, 8.9), 'arm': (-1.3, 6.1, -1.4, 1.4), 'fore': (-1.2, 5.9, -1.2, 1.2), 'claw': (-1.9, 1.9, -3.1, .9), 'heart': (-1.3, 1.3, -1.3, 1.3)}[PART]; D0 = 44; EYE = 3.0
if PART == 'wreck':   # down on one side, its doors gone, its funnels broken
    back(); rivets(); b1 = set(sc.collection.objects); hull(True); rivets(); bpy.context.view_layer.update(); T = Matrix.Translation((.6, 0, -3.1)) @ Matrix.Rotation(math.radians(11), 4, 'Y') @ Matrix.Rotation(math.radians(-5), 4, 'X')
    for o in set(sc.collection.objects): o.matrix_world = T @ o.matrix_world
    b2 = set(sc.collection.objects)
    for i in range(60): x = R.uniform(-11, 11); s = R.uniform(.25, 1.5); box(x, R.uniform(-4, 1), .12 + s * .1, s, s * R.uniform(.4, 1), .09, R.choice(PLATE), R.uniform(0, 180), Matrix.Rotation(R.uniform(-.5, .5), 4, 'X') @ Matrix.Rotation(R.uniform(-.7, .7), 4, 'Y') @ Matrix.Rotation(R.uniform(0, 3), 4, 'Z'))
    q = set(sc.collection.objects); foot(); rivets(); bpy.context.view_layer.update()
    for o in set(sc.collection.objects) - q: o.matrix_world = Matrix.Translation((-7.6, -1.5, .9)) @ Matrix.Rotation(math.radians(-82), 4, 'Y') @ Matrix.Translation((0, 0, -3)) @ o.matrix_world
else: {'back': back, 'hull': hull, 'open': lambda: hull(True), 'foot': foot, 'arm': lambda: boom(4.8, .62, .46), 'fore': lambda: boom(4.6, .46, .34), 'claw': claw, 'heart': heart}[PART](); rivets()
off = {'foot': (5.6, 0, 0), 'arm': (1, 0, 9), 'fore': (1, 0, 8), 'claw': (0, 0, 7), 'heart': (0, 0, 5.2)}.get(PART)
# the same sun as the street: low, from the left and a little behind you
az, el = float(A.get('az', 232)), float(A.get('el', 24)); S = bpy.data.lights.new('sun', 'SUN'); S.energy = float(A.get('sun', 9.0)); S.angle = math.radians(1.2); S.color = (1, .69, .42); so = bpy.data.objects.new('sun', S); sc.collection.objects.link(so)
D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(REPO + '/lab/public/sky/' + A.get('env', 'env_dusk.hdr')); nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = float(A.get('sky', .42))
# the street under it gives some light back, but is not in the picture
bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -.02 if PART in ('hull', 'open', 'back', 'wreck', 'foot') else -8)); g = bpy.context.object; g.data.materials.append(mat('st', col=(.16, .13, .11), rough=.9)); g.visible_camera = False
x0, x1, z0, z1 = BOX; ox, oy, oz = off or (0, 0, 0); eye = Vector((-ox, -D0, EYE - oz)); wx, wz = x1 - x0, z1 - z0; cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.location = eye; co.rotation_euler = (math.pi / 2, 0, 0); cam.sensor_fit = 'HORIZONTAL'; cam.angle_x = 2 * math.atan(wx / 2 / D0); cam.shift_x = ((x0 + x1) / 2 - eye.x) / wx; cam.shift_y = ((z0 + z1) / 2 - eye.z) / wx
px = float(A.get('px', 60)); r = sc.render; r.engine = 'CYCLES'; r.film_transparent = True; r.resolution_x, r.resolution_y = round(wx * px), round(wz * px); c = sc.cycles; c.samples = int(A.get('spp', 24)); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.seed = 1; r.threads_mode = 'FIXED'; r.threads = 4
import OpenEXR; out = A['out']; f = r.image_settings; f.file_format = 'OPEN_EXR'; f.color_mode = 'RGBA'; f.color_depth = '32'; r.filepath = out + '.exr'; bpy.ops.render.render(write_still=True); d = {}
for p in OpenEXR.File(out + '.exr').parts:
    for n, q in p.channels.items(): d[n] = q.pixels
os.remove(out + '.exr'); v = next((q for q in d.values() if q.ndim == 3), None); v = v if v is not None else np.stack([d[k] for k in 'RGBA'], -1)
np.savez(out + '.npz', c=v.astype('f4')); json.dump({'box': BOX}, open(out + '.json', 'w'))
