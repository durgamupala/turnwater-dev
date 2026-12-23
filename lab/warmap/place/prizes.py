"""python prizes.py <out folder> : the two prize pictures the battle kit has no weapon for: a searchlight and the bakery's bread"""
import bpy, math, sys, random
from mathutils import Vector, noise
O = sys.argv[1] + '/'
def mat(n, c, m=0, r=.5, e=0, bump=0, sc=8):
    k = bpy.data.materials.new(n); k.use_nodes = True; t = k.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Metallic'].default_value = m; b.inputs['Roughness'].default_value = r
    if e: b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e
    if bump: ns = t.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = sc; ns.inputs['Detail'].default_value = 8; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; t.links.new(ns.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    return k
def new(m, *a): o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth_by_angle(angle=.6); return o
def cyl(r, h, at, rot, m, r2=None):
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=h, location=at, rotation=rot, vertices=64); o = new(m); b = o.modifiers.new('b', 'BEVEL'); b.width = .02; b.segments = 3; b.limit_method = 'ANGLE'; return o
def stage(look, at, lens=60):
    s = bpy.context.scene; c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.location = at; c.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    for p, e, col, z in (((-3, -3, 4), 420, (1, .86, .66), 1.6), ((4, -1, 2.5), 200, (.6, .78, 1), 2), ((0, 4, 3), 380, (1, .9, .75), 1.5)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = col; l.size = z; o = bpy.data.objects.new('l', l); s.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(look) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    s.render.engine = 'CYCLES'; s.cycles.samples = 64; s.cycles.use_denoising = True; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = 320; s.view_settings.look = 'AgX - Medium High Contrast'
def wipe(): bpy.ops.wm.read_factory_settings(use_empty=True); w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .4, .5, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .5
wipe(); st = mat('steel', (.09, .12, .13), .7, .38, bump=.08); br = mat('brass', (.72, .46, .16), 1, .25); gl = mat('glass', (1, .93, .72), 0, .2, 1.6); dk = mat('dark', (.03, .035, .04), .6, .5)
T = math.radians(72); d = Vector((math.sin(math.radians(28)) * math.sin(T), -math.cos(math.radians(28)) * math.sin(T), math.cos(T))); q = d.to_track_quat('Z', 'Y').to_euler(); C = Vector((0, 0, 1.25)); P = lambda k: C + d * k
cyl(.62, .95, P(0), q, st); cyl(.66, .10, P(.47), q, br); cyl(.57, .06, P(.505), q, gl); cyl(.62, .30, P(-.60), q, st, .34) ; bpy.context.object.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler(); cyl(.14, .22, C + Vector((0, 0, .72)), (0, 0, 0), dk)
for i in range(6): o = cyl(.012, 1.1, P(.545) + (q.to_matrix() @ Vector((-.45 + i * .18, 0, 0))), q, dk); o.rotation_euler = (q.to_matrix() @ Vector((0, 1, 0))).to_track_quat('Z', 'X').to_euler(); o.scale[2] = math.sqrt(max(.05, 1 - ((-.45 + i * .18) / .57) ** 2))
sd = q.to_matrix() @ Vector((1, 0, 0))
for k in (-1, 1): cyl(.10, .12, C + sd * .70 * k, sd.to_track_quat('Z', 'Y').to_euler(), br); o = cyl(.06, 1.0, C + sd * .74 * k + Vector((0, 0, -.5)), (0, 0, 0), dk)
o = cyl(.07, 1.55, C + Vector((0, 0, -1.0)), sd.to_track_quat('Z', 'Y').to_euler(), dk); cyl(.12, .3, (0, 0, .12), (0, 0, 0), dk); cyl(.62, .12, (0, 0, -.06), (0, 0, 0), st); stage((0, 0, .82), (1.2, -5.2, 2.0), 62); bpy.context.scene.render.filepath = O + 'light.png'; bpy.ops.render.render(write_still=True)
wipe(); cr = mat('crust', (.26, .085, .02), 0, .62, bump=.5, sc=14); fl = mat('flour', (.60, .33, .13), 0, .9, bump=.5, sc=20); wo = mat('wood', (.16, .075, .03), 0, .6, bump=.3, sc=5); random.seed(3)
def loaf(at, rot, L=1.0, R=.36):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=96, location=at, rotation=rot); o = new(cr); o.data.materials.append(fl)
    for v in o.data.vertices:
        p = v.co.copy(); x = p.x; cut = max(0, 1 - abs(((x * 2.6 + p.y * .5 + .5) % 1) - .5) / .17) * (1 if p.z > .35 and abs(x) < .8 else 0); n = noise.noise(p * 2.5) * .06; k = 1 + n - .10 * cut; v.co = Vector((p.x * L * k, p.y * R * k * 1.05, (p.z if p.z > -.5 else -.5 + (p.z + .5) * .3) * R * k))
    for f in o.data.polygons:
        c = f.center; x = c.x / L; y = c.y / R; f.material_index = 1 if c.z > .33 * R and abs(x) < .8 and abs(((x * 2.6 + y * .5 + .5) % 1) - .5) < .13 else 0
loaf((-.15, .25, .28), (0, 0, .25)); loaf((.25, -.42, .28), (0, 0, -.12)); loaf((.05, -.05, .74), (0, .03, .62), .95, .35)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .02)); o = new(wo); o.scale = (2.3, 1.7, .1); b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 3
stage((0, 0, .36), (1.5, -4.2, 3.0), 58); bpy.context.scene.render.filepath = O + 'bread.png'; bpy.ops.render.render(write_still=True)
