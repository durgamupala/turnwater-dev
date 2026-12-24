# Old Tove's street, early morning: python3 tove.py out=/tmp/tv/bg [w= h= spp=] draws the street without people; actor=<name> draws that person's whole film on nothing, one small picture a frame, exactly where they stand in the street
import sys, math, os, json, numpy as np
import scene as s; from scene import *; import folk
for o in list(sc.objects): bpy.data.objects.remove(o)
R = s.R; A = s.A; R.seed(4); rng = np.random.RandomState(4); ACT = A.get('actor'); FX = 2.6   # the house fronts stand on x = FX and look towards -x
WARM = (1, .56, .22); PAPER = mat('paper', col=(.80, .76, .64), rough=.9); GRASS = mat('grass', col=(.085, .14, .035), rough=.7); GREEN = mat('green', col=(.022, .075, .055), rough=.5); STRAW = mat('straw', col=(.42, .30, .12), rough=1); LEATHER = mat('leather', col=(.16, .075, .03), rough=.6)
def plane(x0, x1, y0, y1, z, m): return mesh([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m)
def grass(n, x0, x1, y0, y1):
    x = rng.uniform(x0, x1, n); y = rng.uniform(y0, y1, n); k = np.sin(x * 1.7 + 1) * np.cos(y * 1.3) * .5 + np.sin(x * .6 - y * .9) * .5; h = (.16 + .12 * k + rng.uniform(0, .14, n)).clip(.05); a = rng.uniform(0, 6.28, n); b = rng.uniform(.1, .6, n) * h; w = rng.uniform(.009, .02, n); c, d = np.cos(a), np.sin(a); e = rng.uniform(0, 6.28, n); lx, ly = np.cos(e) * b, np.sin(e) * b
    v = np.stack([np.c_[x - c * w, y - d * w, 0 * x], np.c_[x + c * w, y + d * w, 0 * x], np.c_[x + lx, y + ly, h]], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 3; me = bpy.data.meshes.new('g'); me.from_pydata(v.tolist(), [], (i + [0, 1, 2]).tolist()); me.materials.append(GRASS); o = bpy.data.objects.new('g', me); sc.collection.objects.link(o)
def bounds(n): r = put(n, 0, 0); bpy.context.view_layer.update(); q = [o.matrix_world @ Vector(c) for o in r for c in o.bound_box]; [bpy.data.objects.remove(o) for o in r]; return [(round(min(p[i] for p in q), 2), round(max(p[i] for p in q), 2)) for i in range(3)]
if 'info' in A: print({n: bounds('town_house_' + n) for n in 'abcdef'}); sys.exit()
GAP = (7.4, 14.6)   # where nothing stands
if not ACT:
    plane(-80, 80, -40, 160, -.03, MUDM); plane(-9, FX - 1.0, -14, 90, 0, COB)
    [box(FX - 1.0, y * .9, .03, .22, .86, .2, STONE, R.uniform(-1.5, 1.5)) for y in range(-6, 60)]; plane(FX - .95, FX + .6, -10, GAP[0], .05, STONE); plane(FX - .95, FX + .6, GAP[1], 60, .05, STONE)
    def house(n, y0, w, d, side=1): put('town_house_' + n, side * (FX + d) if side > 0 else -d - 8.6, y0 + w / 2, -90 * side)
    H_ = json.loads(A.get('houses', '[["f",-1.6,1],["d",14.6,1],["b",25.5,1],["c",31.5,1],["a",41,1],["a",12,-1],["f",23,-1],["c",33,-1]]'))
    for n, y0, side in H_: b = bounds('town_house_' + n); w = b[0][1] - b[0][0]; print(n, b, y0, y0 + w); put('town_house_' + n, FX - b[1][0] if side > 0 else -8.4 + b[1][0], y0 - b[0][0], -90 * side)
    put('town_clock_tower', -3.4, 74, 0); s.hills(); grass(90000, FX - .8, FX + 14, *GAP); [lamp(-7.4, y, False) for y in (6, 24)]
    [beam((FX + 11, y, 0), (FX + 11, y, 1.1), .09, WOOD) for y in np.arange(GAP[0], GAP[1], 1.1)]; [beam((FX + 11, GAP[0], z), (FX + 11, GAP[1], z), .07, WOOD) for z in (.45, .9)]
    for i in range(11): box(FX - .35 + R.uniform(-.45, .5), 10.9 + R.uniform(-.55, .55), .10 + .012 * i, .26, .17, .012, PAPER, R.uniform(0, 180), None, .001)   # letters nobody ever took in
# ---------- people: stops along a way, (seconds, x, y, yaw, what he does); yaw 0 looks at us, 90 at the houses. Between two stops at different places they walk
CAST = {
    # day 3: he ducks where a lamp used to hang. day 4: she waves at a window that is not there, and somebody inside waves back
    'duck': ('m_heavy', (.10, .13, .07), [(0, 1.15, 25, 0, 'Stand'), (13, 1.3, 11.1, 0, 'duck'), (15.8, 1.3, 8.9, 0, 'Stand'), (18.4, 1.3, 8.9, 0, 'Stand'), (26, .2, 1.4, 0, 'Stand')], 10),
    'boy': ('m_young', (.20, .11, .05), [(0, -1.5, 27, 0, 'Stand'), (13, -4.4, 5, 0, 'Stand')], 10),
    'wave': ('w_old', (.13, .13, .14), [(0, -1.9, 27, 0, 'Stand'), (14, .55, 11.2, 0, 'wave'), (19, .55, 11.2, 0, 'Stand'), (32, -1.9, 27, 0, 'Stand')], 8),
    'fenn': ('m_young', (.15, .14, .10), [(0, .2, 13.6, 35, 'Stand'), (6, .2, 13.6, 35, 'Stand')], 8),   # the chair for a passenger who never comes
    'wick': ('m_heavy', (.07, .08, .10), [(0, .6, 20, 25, 'light'), (9, .6, 20, 25, 'light')], 8),   # lights a lamp that has no post
    'inside': ('m_young', (.13, .13, .14), [(0, 2.92, 10.5, -78, 'answer'), (3, 2.92, 10.5, -78, 'answer')], 8),
    'tove': ('w_old', (.17, .05, .055), [(0, -2.05, 3.1, 40, 'Stand'), (6, -2.05, 3.1, 40, 'Stand')], 8),
    'post': ('m_young', (.030, .055, .17), [(0, 1.0, 29, 0, 'Stand'), (7.5, 1.0, 20.9, 0, 'give'), (10.5, 1.0, 20.9, 0, 'Stand'), (20.5, 1.3, 9.9, 0, 'give'), (25.5, 1.3, 9.9, 0, 'Stand'), (33.5, .2, 1.4, 0, 'Stand')], 10),
    'sweep': ('w_young', (.10, .17, .16), [(0, 1.95, 16.4, 20, 'sweep'), (4, 1.95, 16.4, 20, 'sweep')], 10),
    'crate': ('m_heavy', (.17, .12, .065), [(0, -1.0, 7.5, 180, 'Stand'), (17, -1.6, 26, 180, 'Stand')], 10),
    'sister': ('w_old', (.13, .13, .14), [(0, -1.9, 27, 0, 'Stand'), (9, -.4, 17.6, 0, 'wave'), (14, -.4, 17.6, 0, 'Stand'), (23, -1.9, 27, 0, 'Stand')], 8)}
def bare(kind):   # the boy at home: the faces of his cap and his bag, which are loose pieces of the one mesh
    m = folk.load(kind); v = folk.body(kind, 'Stand', 0)[0]; f = m['F']; _, j = np.unique(np.round(v, 4), axis=0, return_inverse=True); j = j.ravel(); p = np.arange(j.max() + 1)
    while True:
        q = p.copy(); lo = q[j[f]].min(1); [np.minimum.at(q, j[f][:, k], lo) for k in range(3)]; q = q[q]
        if (q == p).all(): break
        p = q
    c = p[j]; off = [k for k in np.unique(c) for w in [v[c == k]] if (w[:, 2].min() > 1.6) or (w[:, 1].min() > .2 and w[:, 2].min() > 1.05) or (w[:, 2].min() > 1.1 and w[:, 0].max() - w[:, 0].min() < .3)]; return ~np.isin(c[f[:, 0]], off)
STEP = 1.05   # one walking circle covers 1.16 m: this many seconds
def film(n):
    kind, coat, way, fps = CAST[n]; T = way[-1][0]; N = int(T * fps); r = sc.render; r.film_transparent = True; r.use_persistent_data = True; sc.world.cycles.sampling_method = 'MANUAL'; sc.world.cycles.sample_map_resolution = 256; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; o = None; kit = []; meta = []; from bpy_extras.object_utils import world_to_camera_view as wv; from PIL import Image
    pick = [int(k) for k in A['only'].split(',')] if 'only' in A else range(N); os.makedirs(A['out'], exist_ok=True); foot = 0.; last = None
    for i in range(N):
        t = i / fps; j = max(k for k in range(len(way)) if way[k][0] <= t); a = way[j]; b = way[min(j + 1, len(way) - 1)]; k = (t - a[0]) / max(1e-6, b[0] - a[0]); go = math.hypot(b[1] - a[1], b[2] - a[2]) > .05; x, y = a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k; yaw = a[3]; clip, ct = a[4], t
        if last: foot += math.hypot(x - last[0], y - last[1])
        last = (x, y); q = t - a[0]; L = b[0] - a[0]
        low = 0
        if clip == 'duck': low = .8 * min(1, q / .5, (L - q) / .5); clip, ct = 'Walk', (foot / 1.16) % 1 * 2.83; yaw = 0
        elif go: clip, ct = 'Walk', (foot / 1.16) % 1 * 2.83; yaw = math.degrees(math.atan2(b[1] - a[1], -(b[2] - a[2])))
        elif clip == 'give': e = min(1, q / .6, (L - q) / .6); yaw = 82 * e; clip, ct = 'Wave', .62 * max(0, min(1, (q - .5) / .7, (L - .6 - q) / .5))
        elif clip == 'wave': yaw = 70 * min(1, q / .6, (L - q) / .6); clip, ct = 'Wave', min(1.69, max(0, q - 1))
        elif clip == 'light': clip, ct = 'Wave', .5 * max(0, min(1, (q - 1) / .8, (L - 1.2 - q) / .8))
        elif clip == 'answer': clip, ct = 'Wave', min(1.69, max(0, t - .5))
        elif clip == 'sweep': ct = t; yaw += 13 * math.sin(t * math.tau / 2)
        if i not in pick: continue
        o = man(kind, x, y, yaw, clip if clip != 'sweep' else 'Stand', ct, coat, z=3.36 if n == 'inside' else 0, s=.68 if n == 'inside' else 1, o=o)
        if n == 'inside':   # a child's head is big for his body
            c_ = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c_); c_ = c_.reshape(-1, 3); hz = folk.body(kind, 'Stand', 0)[0][:, 2]; up = np.clip((hz - 1.5) / .06, 0, 1)[:, None]; hc = c_[(hz > 1.5) & (hz < 1.56)].mean(0); c_ = c_ + (c_ - hc) * .42 * up; o.data.vertices.foreach_set('co', c_.astype(np.float32).reshape(-1)); o.data.update()
        if n == 'inside': import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); keep = globals().setdefault('_bare', bare(kind)); bmesh.ops.delete(bm, geom=[bm.faces[k] for k in np.flatnonzero(~keep)], context='FACES'); bm.to_mesh(o.data); bm.free()
        if low:   # he goes under something: the walk, bent towards the crouch
            c_ = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c_); o.data.vertices.foreach_set('co', c_ * (1 - low) + folk.body(kind, 'Duck', 1.)[0].astype(np.float32).reshape(-1) * low); o.data.update()
        [bpy.data.objects.remove(z) for z in kit]; kit = []; F = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); P3 = lambda *v: F @ Vector(v)
        if n == 'post':
            kit.append(box(*P3(.27, .06, .92), .11, .34, .27, LEATHER, yaw)); kit.append(beam(P3(.27, .06, 1.04), P3(-.14, -.02, 1.47), .035, LEATHER))
            if a[4] == 'give' and .7 < q < L - (1.4 if j == 3 else .9): v = min((v.co for v in o.data.vertices), key=lambda c: c.y); kit.append(box(*P3(v.x, v.y - .03, v.z), .20, .02, .13, PAPER, yaw))
        if n == 'sweep': g = math.sin(t * math.tau / 2) * .22; kit += [beam(P3(.12, -.22, 1.25), P3(.05 + g, -.75, .10), .03, WOOD), box(*P3(.05 + g, -.77, .09), .34, .10, .2, STRAW, yaw)]
        if n == 'fenn': kit += [box(*P3(.62, -.25, .45), .42, .42, .05, WOODD, yaw), box(*P3(.62, -.05, .74), .40, .04, .5, WOODD, yaw)] + [beam(P3(.62 + a, -.25 + b, 0), P3(.62 + a, -.25 + b, .45), .045, WOODD) for a in (-.18, .18) for b in (-.18, .18)]
        if n == 'wick': v = min((v.co for v in o.data.vertices if v.co.z > .98), key=lambda c: c.y).copy(); up = min(1, max(0, min((q - 1) / .8, (L - 1.2 - q) / .8))); tip = P3(v.x, v.y - .15 - .35 * (1 - up), v.z + 1.0 + .75 * up); kit += [beam(P3(v.x, v.y + .02, v.z - .55), tip, .032, WOOD), cyl(*tip, .035, .09, LAMP, .01)]
        if n == 'boy': kit += [box(*P3(.27, .02, .92), .10, .36, .28, SACK, yaw), box(*P3(-.25, -.12, .98), .05, .30, .22, PAPER, yaw)]
        if n == 'crate': kit += [box(*P3(0, -.38, 1.05), .55, .36, .34, WOOD, yaw)]
        if n == 'tove': v = max((v.co for v in o.data.vertices if .7 < v.co.z < 1.0), key=lambda c: c.x).copy(); hand = P3(v.x, v.y - .02, v.z - .08); kit += [] and [cyl(*P3(v.x, v.y - .02, v.z - .10), .012, .15, BRASS), cyl(*P3(v.x, v.y - .02, v.z), .035, .015, BRASS, rot=Matrix.Rotation(1.57, 4, 'X')), box(*P3(v.x - .03, v.y - .02, v.z - .16), .05, .012, .035, BRASS, yaw)]
        bpy.context.view_layer.update(); pts = [wv(sc, co, z.matrix_world @ Vector(c)) for z in [o, *kit] for c in z.bound_box]; x0, x1, y0, y1 = [min(max(v, 0), 1) for v in (min(p.x for p in pts) - .006, max(p.x for p in pts) + .006, min(p.y for p in pts) - .004, max(p.y for p in pts) + .004)]
        if x1 - x0 < .004 or y1 - y0 < .004: continue
        r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1; r.filepath = f"{A['out']}/{i:03d}.png"; os.path.exists(r.filepath) or bpy.ops.render.render(write_still=True); f = wv(sc, co, Vector((x, y, 0))); hand_ = wv(sc, co, hand) if n == 'tove' else None; meta.append([i, round(x0, 4), round(1 - y1, 4), round(x1 - x0, 4), round(y1 - y0, 4), round(f.x, 4), round(1 - f.y, 4), *([round(hand_.x, 4), round(1 - hand_.y, 4)] if n == 'tove' else [])])
    json.dump({'fps': fps, 'n': N, 'f': meta}, open(A['out'] + '/meta.json', 'w'))
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = float(A.get('sun', 4)); sun.angle = .06; sun.color = (1, .74, .50); so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = Vector((-.62, .35, .52)).to_track_quat('Z', 'Y').to_euler()
nt = sc.world.node_tree; [setattr(n, 'image', bpy.data.images.load(s.REPO + '/lab/public/sky/' + A.get('env', 'env_sunrise.hdr'))) for n in nt.nodes if n.type == 'TEX_ENVIRONMENT']; nt.nodes['Background'].inputs['Strength'].default_value = float(A.get('sky', 1))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(float(A.get('fov', 56))); V3 = lambda k, d: Vector([float(v) for v in A.get(k, d).split(',')]); eye = V3('eye', '-3.0,-2.0,2.55'); at = V3('at', '.75,10,1.55'); co.location = eye; co.rotation_euler = (at - eye).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.exposure = float(A.get('ev', .6))
if 'spots' in A:   # day 3: the lamp over the door; day 4: the window above it, bottom left first, going round
    from bpy_extras.object_utils import world_to_camera_view as wv; bpy.context.view_layer.update(); q = lambda P: [[round(c.x, 4), round(1 - c.y, 4)] for c in (wv(sc, co, Vector(p)) for p in P)]; json.dump({'lamp': q([(FX - .75, 9.9, 2.05), (FX, 9.9, 2.75)]), 'window': q([(FX, 10.55, 3.55), (FX, 10.55, 5.0), (FX, 9.25, 5.0), (FX, 9.25, 3.55)])}, open(A['spots'], 'w')); sys.exit()
if 'door' in A:   # where the door stood: its four corners on the picture, bottom left first, going round
    from bpy_extras.object_utils import world_to_camera_view as wv; bpy.context.view_layer.update(); json.dump([[round(c.x, 4), round(1 - c.y, 4)] for c in (wv(sc, co, Vector(p)) for p in ((FX, 10.5, .05), (FX, 10.5, 2.3), (FX, 9.35, 2.3), (FX, 9.35, .05)))], open(A['door'], 'w')); sys.exit()
if __name__ == '__main__' and not ACT: s.shoot(A['out']); print('DONE')
elif __name__ == '__main__': film(ACT); print('DONE')
