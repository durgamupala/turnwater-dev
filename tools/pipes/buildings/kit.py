# Shared parts kit for the buildings pipeline (Poly Haven CC0 scan materials, mesh helpers, poles, use markers).
# Use: import kit; K = kit.Kit(TEX, SEED) ; K.mat(...), K.obj(...), K.pole(...), K.marker(...), K.door(...)
import bpy, bmesh, os, math, json, random, urllib.request
import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import uvfix
from mathutils import Vector, Matrix, noise
class Kit:
  def __init__(self, TEX, SEED):
    self.TEX, self.SEED = TEX, SEED; self.rnd = random.Random(SEED); self.sc = bpy.context.scene; os.makedirs(TEX, exist_ok=True); self.root = None
  def ph(self, asset, res='1k'):
    """Poly Haven CC0 texture set -> local files (diffuse, normal GL, roughness)"""
    out = {}
    f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
    for k, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
      if key not in f: continue
      p = os.path.join(self.TEX, '%s_%s.jpg' % (asset, k)); out[k] = p
      if not os.path.exists(p):
        open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[key][res]['jpg']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=120).read())
    return out
  def mat(self, name, asset, tint=None, breakup=False):
    # breakup: two samples of the scan at different scale/offset blended by low-frequency noise, so a tiled scan
    # (thatch courses, plaster) doesn't show its repeat as bands (same idea as the ground's texture bombing)
    t = self.ph(asset); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    if breakup:
      tc = nt.nodes.new('ShaderNodeTexCoord'); m2 = nt.nodes.new('ShaderNodeMapping')
      m2.inputs['Scale'].default_value = (0.83, 0.79, 1); m2.inputs['Location'].default_value = (0.37, 0.61, 0); m2.inputs['Rotation'].default_value = (0, 0, 0.21)
      nt.links.new(tc.outputs['UV'], m2.inputs['Vector'])
      nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
      nt.links.new(tc.outputs['UV'], nz.inputs['Vector'])
      ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.42; ramp.inputs['From Max'].default_value = 0.58
      nt.links.new(nz.outputs['Fac'], ramp.inputs['Value'])
    for k, sock in (('d', 'Base Color'), ('r', 'Roughness'), ('n', None)):
      if k not in t: continue
      tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(t[k])
      if k != 'd': tx.image.colorspace_settings.name = 'Non-Color'
      out = tx.outputs['Color']
      if breakup:
        tx2 = nt.nodes.new('ShaderNodeTexImage'); tx2.image = tx.image; nt.links.new(m2.outputs['Vector'], tx2.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(ramp.outputs['Result'], mx.inputs['Factor'])
        nt.links.new(tx.outputs['Color'], mx.inputs['A']); nt.links.new(tx2.outputs['Color'], mx.inputs['B']); out = mx.outputs['Result']
      if k == 'n':
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(out, nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
      else: nt.links.new(out, bs.inputs[sock])
    return m
  def tint(self, m, rgb):
    import tintbake; return tintbake.bake(m, rgb)
  def tint_node(self, m, rgb):
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']; l = bs.inputs['Base Color'].links
    if not l: return m
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
    nt.links.new(l[0].from_socket, mix.inputs['A']); mix.inputs['B'].default_value = (*rgb, 1); nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
    return m
  def obj(self, name, bm, material, parent=None):
    uvfix.fix_collapsed(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); self.sc.collection.objects.link(o)
    if parent: o.parent = parent
    for p in me.polygons: p.use_smooth = True
    return o
  def jitter(self, p, amp, f=1.3):
    return p + Vector((noise.noise(p * f + Vector((self.SEED, 0, 0))), noise.noise(p * f + Vector((0, self.SEED, 0))), 0)) * amp


  def pole(self, p0, p1, r, name, material):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); d = (p1 - p0); L = d.length; seg = 10
    q = d.to_track_quat('Z', 'Y'); rows_ = []
    for zz in (0, L):
      rows_.append([bm.verts.new(p0 + q @ Vector((math.cos(2 * math.pi * k / seg) * r * self.rnd.uniform(0.92, 1.06), math.sin(2 * math.pi * k / seg) * r, zz))) for k in range(seg)])
    for k in range(seg):
      f = bm.faces.new((rows_[0][k], rows_[0][(k + 1) % seg], rows_[1][(k + 1) % seg], rows_[1][k]))
      for l, (a, b) in zip(f.loops, ((k, 0), (k + 1, 0), (k + 1, L), (k, L))): l[uv].uv = (a / seg * 2 * math.pi * r * 2, b / 2)
    for cap in (bm.faces.new(rows_[1]), bm.faces.new(rows_[0][::-1])):   # end grain: planar UV at the same scale (unset caps sat at uv 0 = glb_audit uvstretch)
      for l in cap.loops: lc = q.inverted() @ (l.vert.co - p0); l[uv].uv = (lc.x * 2, lc.y * 2)
    return self.obj(name, bm, material, self.root)
  def marker(self, name, p, use, extra=None):
    e = bpy.data.objects.new(name, None); self.sc.collection.objects.link(e); e.parent = self.root; e.location = p
    d = {'use': use}; d.update(extra or {}); e['tw'] = json.dumps(d); return e
  def box(self, name, center, size, rot_z, material, uvs=1.0):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Matrix.Rotation(rot_z, 3, 'Z') @ Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + center
    for f in bm.faces:
      n = f.normal
      for l in f.loops:
        co = l.vert.co
        l[uv].uv = ((co.x + co.y) / uvs, co.z / uvs) if abs(n.z) < 0.7 else (co.x / uvs, co.y / uvs)
    return self.obj(name, bm, material, self.root)
  def door(self, hinge, across, DW, DH, material, extra=None):
    """woven hurdle on its own node: origin ON the hinge line, local +X across the opening, opens inward"""
    door = bpy.data.objects.new('door', None); self.sc.collection.objects.link(door); door.parent = self.root; door.location = hinge
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); W_ = DW - 0.05; H_ = DH - 0.05; t_ = 0.05   # leaf 30 mm narrower: longhouse hinge moved 25 mm clear of the post
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector(((v.co.x + 0.5) * W_, v.co.y * t_, (v.co.z + 0.5) * H_ + 0.02))
    for f in bm.faces:
      for l in f.loops: l[uv].uv = (l.vert.co.x, l.vert.co.z)
    panel = self.obj('door_panel', bm, material); panel.parent = door
    door.rotation_euler = (0, 0, math.atan2(across.y, across.x))
    d = {'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -100, 'width': DW, 'height': DH, 'opens': 'inward', 'mass_kg': 9.0, 'material': 'hazel hurdle'}
    d.update(extra or {}); door['tw'] = json.dumps(d); return door
