# Held-in-hand shot (factory round 2, 22 Dec): proves a held item's use_grip sits right in the player's right hand.
#   python3 qa/held_shot.py ITEM.glb OUT_PREFIX [PLAYER.glb]        (system python, bpy 5.x; meshopt files unpacked
#                                                                    with /tmp/gt/unpack.mjs, GT_DIR to override)
# Puts the item on the player's hand_r exactly the way the game should (HELD_DOC / qa/held_gate.py convention):
#   item.matrix (in hand_r space) = HAND_GRIP * inverse(use_grip matrix in item space)
#   HAND_GRIP = the closed-fist frame in hand_r space of the UE-named skeleton (t_man4): origin (-0.045, 0.10, 0.05) (measured from t_man4 skin: palm = index_01/02 verts y 0.05-0.12, z 0.02-0.09, palm surface x -0.03),
#               grip +Y (item tip) = hand_r +Z (out past the thumb), palm normal (+Z) = hand_r -X
# then poses the right arm down and forward (ready to chop) and renders Cycles CPU shots:
#   OUT_PREFIX_back.jpg   game camera: 3.6 m behind the player, eye 1.75 m, 0.55 m right, fov 60 deg (vertical, portrait 9:16)
#   OUT_PREFIX_near.jpg   ~1 m from the grip, behind-right;  OUT_PREFIX_front.jpg  ~0.9 m in front of the grip
import bpy, sys, os, json, struct, subprocess, tempfile, math
import numpy as np
from mathutils import Matrix, Vector, Euler

A = sys.argv[1:]; ITEM, OUT = A[0], A[1]; PLAYER = A[2] if len(A) > 2 else '/home/user/g6/game/public/people/tribe/t_man4.glb'
GT = os.environ.get('GT_DIR', '/tmp/gt')
HAND_GRIP = np.array([[0, 0, -1, -0.045], [-1, 0, 0, 0.10], [0, 1, 0, 0.05], [0, 0, 0, 1.0]])   # columns: item X, Y, Z in hand_r space

def gjson(p):
  b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n])
def plain(p):
  J = gjson(p)
  if 'EXT_meshopt_compression' not in J.get('extensionsUsed', []): return p
  o = os.path.join(tempfile.mkdtemp(), os.path.basename(p)); subprocess.run(['node', 'unpack.mjs', os.path.abspath(p), o], cwd=GT, check=True, capture_output=True); return o
def qm(q):
  x, y, z, w = q
  return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def local(n):
  if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
  L = np.eye(4); L[:3, :3] = qm(n.get('rotation', [0, 0, 0, 1])) * np.array(n.get('scale', [1, 1, 1]))[None]; L[:3, 3] = n.get('translation', [0, 0, 0]); return L
def worlds(J):
  par = {c: i for i, n in enumerate(J['nodes']) for c in n.get('children', [])}; W = {}
  def w(i):
    if i not in W: W[i] = (w(par[i]) if i in par else np.eye(4)) @ local(J['nodes'][i])
    return W[i]
  return {n.get('name'): w(i) for i, n in enumerate(J['nodes'])}
K = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])   # glTF (y up) -> Blender (z up)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- player
Jp = gjson(PLAYER); Wp = worlds(Jp); bpy.ops.import_scene.gltf(filepath=plain(PLAYER))
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
# ---- item: its root at the hand in the bind pose
Ji = gjson(ITEM); Wi = worlds(Ji); before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=plain(ITEM)); new = [o for o in sc.objects if o not in before]
root = next(o for o in new if o.parent is None)
Gl = Wi['use_grip']                                                     # use_grip in item space (root = identity)
Gl_bl = (K @ Gl)[:3, 3].tolist()                                        # grip origin in the imported item's Blender space
X = Wp['hand_r'] @ HAND_GRIP @ np.linalg.inv(Gl)                         # item root in glTF world (bind pose)
root.matrix_world = Matrix((K @ X @ np.linalg.inv(K)).tolist()) @ root.matrix_world   # on top of the root's own transform (X is in the scene frame)
for o in new:
  if o.name.endswith(('_LOD1', '_LOD2')): o.hide_render = True
bpy.context.view_layer.update()
# follows the hand bone rigidly: item = pose_hand * rest_hand^-1 * item_rest (bone parenting hangs on the bone TAIL)
item_rest = root.matrix_world.copy(); hand_rest = arm.matrix_world @ arm.data.bones['hand_r'].matrix_local
# ---- pose: right arm down from the T-pose and the forearm forward, axe ready (rotations about the armature's axes)
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE')
def turn(bone, axis, deg):
  pb = arm.pose.bones[bone]; R = Matrix.Rotation(math.radians(deg), 4, axis)
  M = arm.matrix_world @ pb.matrix; loc = M.to_translation(); M2 = Matrix.Translation(loc) @ R @ Matrix.Translation(-loc) @ M
  pb.matrix = arm.matrix_world.inverted() @ M2; bpy.context.view_layer.update()
POSE = json.loads(os.environ.get('HELD_POSE', '[["upperarm_r","Y",-78],["upperarm_r","Z",8],["lowerarm_r","X",-75]]'))
for b, ax, d in POSE: turn(b, ax, d)
bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.view_layer.update()
root.matrix_world = (arm.matrix_world @ arm.pose.bones['hand_r'].matrix) @ hand_rest.inverted() @ item_rest; bpy.context.view_layer.update()
hand = arm.matrix_world @ arm.pose.bones['hand_r'].matrix; hp = hand.to_translation()
print('HAND_R', [round(v, 3) for v in hp], 'ITEM', [round(v, 3) for v in root.matrix_world.to_translation()])
# ---- world: ground, sky, sun
bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.13, 0.1, 0.07, 1); gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95; g.data.materials.append(gm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(150))); bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(3)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('HELD_SPP', 48)); sc.cycles.use_denoising = True
try: sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
except Exception: pass
sc.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
fwd = Vector((0, -1, 0)); right = Vector((-1, 0, 0))                       # t_man4 faces glTF +Z = Blender -Y; its right = -X
def shoot(pos, look, fov, path, wh):
  cam.location = pos; d = (look - pos).normalized(); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
  cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(fov); sc.render.resolution_x, sc.render.resolution_y = wh
  sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('SHOT', path)
base = Vector((0, 0, 0))
eye = base - fwd * 3.6 + right * 0.55 + Vector((0, 0, 1.75))
shoot(eye, eye + fwd * 10 + Vector((0, 0, -0.9)), 60, OUT + '_back.jpg', (540, 960))
gp = root.matrix_world @ Vector(Gl_bl)
near = gp - fwd * 0.8 + right * 0.55 + Vector((0, 0, 0.3)); shoot(near, gp, 35, OUT + '_near.jpg', (900, 900))
front = gp + fwd * 0.85 + right * 0.35 + Vector((0, 0, 0.1)); shoot(front, gp, 35, OUT + '_front.jpg', (900, 900))
