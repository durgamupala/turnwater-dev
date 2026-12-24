"""The market street under the clock tower, from above: where the planes of day 5 come (src/war/planes). Same kit as the square (tools/game/square/scene.py).
   MODELS=<unpacked town models> python market.py out=/tmp/m [w= h= spp= wide=1 share=1]  -> out.exr-less: out.npz (linear colour, depth, sun share) + out.json"""
import os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); SQ = os.path.abspath(HERE + '/../../../tools/game/square'); src = open(SQ + '/scene.py').read(); __file__ = SQ + '/scene.py'
a, b = src.index('# ---------- always there'), src.index('def hills()'); exec(src[:a])
bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(MUDM); bpy.context.object.location.z = -.03
bpy.ops.mesh.primitive_grid_add(x_subdivisions=2, y_subdivisions=2, size=1); g = bpy.context.object; g.scale = (60, 90, 1); g.location = (0, 12, 0); g.data.materials.append(COB)
X = float(A.get('half', 7.6))
def row(names, x, y0, face):
    for n, w in names: put('town_house_' + n, x, y0 + w / 2, face); y0 += w
row([('d', 11), ('f', 9), ('c', 8.4)], -X - 4.6, -8, 90); row([('c', 9), ('d', 11), ('a', 10)], X + 4.6, -10, -90)
# the church of the square closes this street too: CHURCH=/tmp/church.blend (project files turnwater/town_square)
exec(src[src.index('CK, CX, CY = '):src.index('church(TX, TY, CK)')]); church(3.4, 32.9, 1); sys.path.insert(0, REPO + '/lab/warmap/place'); from arches import proud; [proud(o.data) for o in sc.objects if o.type == 'MESH' and o.name.startswith('church')]
put('town_house_f', -15.5, 40, 0); put('town_house_a', 15.6, 35, 0); put('town_house_e', 4, 56, 0); put('town_house_d', 14, 54, 0); put('town_house_c', -13, 53, 0)
row([('a', 10), ('c', 9), ('f', 9)], -X - 14.5, -8, 90); row([('f', 9), ('a', 10), ('c', 9)], X + 14.5, -8, -90)
SPOT = {}
exec(src[src.index('def hills()'):src.index("# the gun's place")])
for x, y in ((-5.9, 3.5), (5.9, 14.5), (-5.7, 22.5)): lamp(x, y, False)
# the well in the middle: people walk round it
def well(x, y):
    cyl(x, y, .12, 1.75, .24, STONE, 1.7, n=48); cyl(x, y, .62, 1.15, .8, STONE, 1.1, n=40); cyl(x, y, 1.03, .92, .02, mat('water', col=(.02, .035, .04), rough=.08), n=40)
    for e in (-1, 1): box(x + e * 1.02, y, 1.75, .14, .14, 1.9, WOODD)
    cyl(x, y, 2.35, .09, 2.1, WOOD, rot=Matrix.Rotation(math.pi / 2, 4, 'Y')); mesh([(x - 1.35, y - .95, 2.55), (x + 1.35, y - .95, 2.55), (x + 1.35, y, 3.15), (x - 1.35, y, 3.15), (x + 1.35, y + .95, 2.55), (x - 1.35, y + .95, 2.55)], [(0, 1, 2, 3), (3, 2, 4, 5)], SLATE).modifiers.new('s', 'SOLIDIFY').thickness = .07
well(-.6, 12.2)
CRM = mat('crm', col=(.78, .68, .50), rough=.9); STR = [mat('s0', col=(.45, .05, .03), rough=.9), mat('s1', col=(.04, .14, .24), rough=.9), mat('s2', col=(.10, .22, .08), rough=.9)]; GOODS = [mat(f'g{i}', col=c, rough=.6) for i, c in enumerate(((.55, .26, .07), (.52, .07, .03), (.20, .36, .06), (.75, .42, .06)))]
def stall(x, y, yaw, k):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z'); b4 = set(sc.collection.objects); q = 1.0
    for a in (-1.45, 1.45):
        for b in (-.6, .7): beam((a, b, 0), (a, b, 2.35), .09, WOODD)
    box(0, -.45, .47, 2.9, .7, .94, WOODD); box(0, -.5, .97, 3.1, .95, .08, WOOD)
    for i in range(26): bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, location=(-1.35 + (i % 13) * .225, -.72 + (i // 13) * .36, 1.08 + (i // 13) * .08)); o = bpy.context.object; o.scale = (.12, .11, .1); o.data.materials.append(GOODS[(i % 13 // 4 + k) % 4])
    n = 10; w_ = .35
    for i in range(n): a = -1.75 + i * w_; mesh([(a, .85, 2.95), (a + w_, .85, 2.95), (a + w_, -1.15, 2.3), (a, -1.15, 2.3), (a + w_, -1.16, 2.08), (a, -1.16, 2.08)], [(0, 1, 2, 3), (3, 2, 4, 5)], CRM if i % 2 else STR[k]).modifiers.new('s', 'SOLIDIFY').thickness = .02
    bpy.context.view_layer.update()
    for o in set(sc.collection.objects) - b4: o.matrix_world = M @ o.matrix_world
stall(-X + 1.25, 8.4, 90, 0); stall(X - 1.25, 5.2, -90, 1); stall(X - 1.3, 20.2, -90, 2)
crate(-6.3, 11.0, 0, .62, 20); crate(-6.0, 11.7, 0, .55, -12); barrel(6.5, 8.0); barrel(6.1, 8.6, 0, .85); barrel(-6.6, 17.2); crate(6.6, 23.6, 0, .7, 14); barrel(-6.2, -1.2)
# the cellar where they are safe: an open hatch with a lamp in it, sandbags round it
CX, CY = 0, -3.6
box(CX, CY, -.68, 2.5, 2.9, 1.4, mat('pit', col=(.03, .022, .016), rough=1), bev=0)
for i in range(8):   # steps going down: each a little darker and smaller than the last
    k = 1 - i / 8; box(CX, CY + 1.28 - i * .36, .025 + .001 * i, 2.16 - i * .05, .20 * (.45 + .55 * k), .02, mat(f'st{i}', col=(.30 * k ** 2.2 + .01, .24 * k ** 2.2 + .007, .17 * k ** 2.4 + .004), rough=.95), bev=0)
for e in (-1, 1): box(CX + e * 1.2, CY, .16, .22, 3.0, .34, STONE); box(CX + e * 1.95, CY, .10, 1.25, 2.7, .09, WOOD, 0, Matrix.Rotation(e * -.12, 4, 'Y')); [box(CX + e * 1.95, CY + d, .17, 1.2, .12, .05, IRON, 0, Matrix.Rotation(e * -.12, 4, 'Y')) for d in (-.9, .9)]
bags([(CX - 3.2, CY - 1.2), (CX - 3.0, CY + 1.9)], 3); bags([(CX + 3.2, CY - 1.2), (CX + 3.0, CY + 1.9)], 3); glow(CX, CY - 1.5, .3, 70, (1, .50, .18), .06)
# ---------- light: noon past, the sun over the left roofs
az, el = float(A.get('az', 236)), float(A.get('el', 46)); S = bpy.data.lights.new('sun', 'SUN'); S.energy = float(A.get('sun', 6.0)); S.angle = math.radians(.9); S.color = tuple(float(v) for v in A.get('sc', '1,.80,.58').split(',')); so = bpy.data.objects.new('sun', S); sc.collection.objects.link(so)
D = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el)))); so.rotation_euler = D.to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; e = nt.nodes.new('ShaderNodeTexEnvironment'); HDR = REPO + '/lab/public/sky/' + A.get('env', 'env_late_afternoon.hdr'); e.image = bpy.data.images.load(HDR); nt.links.new(e.outputs[0], bg.inputs[0]); SKY = float(A.get('sky', 1.0)); bg.inputs[1].default_value = SKY
FOV = float(A.get('fov', 54)); eye = [float(v) for v in A.get('eye', '0,-18.2,21.6').split(',')]; at = [float(v) for v in A.get('at', '0,9.9,0').split(',')]
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; W, HH = int(A.get('w', 390)), int(A.get('h', 844)); cam.sensor_fit = 'VERTICAL'; cam.angle_y = math.radians(FOV); co.location = eye; co.rotation_euler = (Vector(at) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = W, HH; c = sc.cycles; c.samples = int(A.get('spp', 16)); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.max_bounces = 5; c.seed = 1; r.threads_mode = 'FIXED'; r.threads = 4; bpy.context.view_layer.use_pass_z = True
import OpenEXR
def shoot(out):
    f = r.image_settings; f.media_type = 'MULTI_LAYER_IMAGE'; f.file_format = 'OPEN_EXR_MULTILAYER'; f.color_depth = '32'; r.filepath = out + '.exr'; bpy.ops.render.render(write_still=True); d = {}
    for p in OpenEXR.File(out + '.exr').parts:
        for n, q in p.channels.items(): d[n] = q.pixels
    os.remove(out + '.exr'); col = next((v for n, v in d.items() if 'Combined' in n and v.ndim == 3), None)
    if col is None: col = np.stack([next(v for n, v in d.items() if n.endswith('Combined.' + k)) for k in 'RGB'], -1)
    z = next(v for n, v in d.items() if 'Depth' in n); return col[..., :3].astype('f4'), (z if z.ndim == 2 else z[..., 0]).astype('f4')
out = A['out']; col, z = shoot(out); share = None
if 'share' in A: S.energy = 0; c.samples = max(12, c.samples // 2); r.resolution_percentage = 50; share = shoot(out)[0]
np.savez(out + '.npz', c=col, z=z, **({'s': share} if share is not None else {}))
# the game looks along -z: x stays, y up, z = -y
json.dump({'sun': [D.x, D.z, -D.y], 'ex_': eye[0], 'ey': eye[2], 'ez': -eye[1], 'lx': at[0], 'ly': at[2], 'lz': -at[1], 'fov': FOV, 'asp': W / HH, 'sunE': S.energy or float(A.get('sun', 6.0)), 'sunC': list(S.color), 'env': SKY, 'hdr': HDR}, open(out + '.json', 'w'))
