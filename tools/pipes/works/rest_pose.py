# Rest pose for hand-held works machines (bow drill, pump drill, fire plough; 12 Dec). They are built and rigged in the
# working pose (spindle upright in its socket, shaft raised to the hands), but nobody holds them up when they are put
# down: let go, the spindle and bow fall over (world_rules stable/settle judge the whole glb as one body, so they passed
# a pose that real tools never hold on their own). The shipped default pose is therefore the tools set down beside their
# board; the rig clips (works/rig.py) key absolute node TRS, so playing a clip still puts every part in its working place.
#
# spec fit.rest = {"held": [mover/link names], "turn": [[ax, ay, az], deg], "clear_m": 0.03, "out": [x, y] optional}
#   or {"groups": [ {...}, {...} ]}: set down one after another, each clearing the fixed parts and the ones before
#   flat: true instead of turn = lay the group's long axis level.
#   held: the nodes a person picks up (their child nodes come with them); turn: the tip-over turn in Blender axes
#   (z up) about the held group's lowest point. The sign that carries the group AWAY from the fixed parts is chosen
#   here; then the group is dropped onto the ground and slid out along the fall until its footprint clears the fixed
#   parts' footprint by clear_m. The working pose is kept on the root as tw.use_pose {held, from_rest: 4x4 per node}.
#
#   python3 rest_pose.py IN_bl.glb OUT_bl.glb SPEC.json      (plain python + numpy: edits node TRS, no Blender round trip)
import json, struct, sys, math
import numpy as np

src, dst, spec = sys.argv[1:4]
R = (json.load(open(spec)).get('fit') or {}).get('rest')
b = open(src, 'rb').read()
if not R:
  open(dst, 'wb').write(b) if dst != src else None; print('REST_POSE skip (no fit.rest)'); sys.exit(0)
n0 = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n0]); rest_ = b[20 + n0:]
n1 = struct.unpack('<I', rest_[0:4])[0]; BIN = rest_[8:8 + n1]
nodes = J['nodes']; parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
CT = {5126: ('f', 4), 5123: ('H', 2), 5125: ('I', 4), 5121: ('B', 1)}

def local(n):
  if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
  t = n.get('translation', [0, 0, 0]); q = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
  x, y, z, w = q
  Rm = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                 [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                 [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
  M = np.eye(4); M[:3, :3] = Rm * np.array(s); M[:3, 3] = t; return M
def world(i):
  M = local(nodes[i])
  while i in parent: i = parent[i]; M = local(nodes[i]) @ M
  return M
def verts(mi):
  out = []
  for p in J['meshes'][mi]['primitives']:
    a = J['accessors'][p['attributes']['POSITION']]; bv = J['bufferViews'][a['bufferView']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 12)
    out.append(np.frombuffer(BIN, dtype='<f4', count=a['count'] * 3, offset=off).reshape(-1, 3).astype(float) if st == 12 else
               np.array([struct.unpack_from('<3f', BIN, off + k * st) for k in range(a['count'])]))
  return np.vstack(out)
def subtree(i):
  yield i
  for c in nodes[i].get('children', []): yield from subtree(c)
def pts(roots):
  P = [(world(k) @ np.c_[verts(nodes[k]['mesh']), np.ones(len(verts(nodes[k]['mesh'])))].T).T[:, :3] for r in roots for k in subtree(r) if 'mesh' in nodes[k]]
  return np.vstack(P) if P else np.zeros((0, 3))

groups = R['groups'] if 'groups' in R else [R]   # several things set down one after another (a bearing stone beside the drill)
held_names = [h for g in groups for h in g['held']]
root_i = J['scenes'][J.get('scene', 0)]['nodes'][0]
lods = [c for c in nodes[root_i].get('children', [])]
def held_in(li, names):
  lname = nodes[li]['name'].rsplit('_', 1)[-1]
  return [c for c in nodes[li].get('children', []) if any(nodes[c]['name'] == '%s_%s_%s' % (nodes[root_i]['name'], h, lname) for h in names)]
def rot(axis, a):
  K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]]); M = np.eye(4)
  M[:3, :3] = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; return M
def about(p, M): T = np.eye(4); T[:3, 3] = p; Ti = np.eye(4); Ti[:3, 3] = -p; return T @ M @ Ti
def mesh_pts(k): v = verts(nodes[k]['mesh']); return (world(k) @ np.c_[v, np.ones(len(v))].T).T[:, :3]
L0n = [li for li in lods if held_in(li, held_names)][0]   # transforms are found on the first LOD and applied to all
allheld = set(k for h in held_in(L0n, held_names) for k in subtree(h))
F_ = np.vstack([mesh_pts(k) for k in subtree(L0n) if 'mesh' in nodes[k] and k not in allheld] or [np.zeros((0, 3))])
use = {}; Gs = []
for g in groups:
  H = pts(held_in(L0n, g['held'])); ax_b, deg = g.get('turn', [[1, 0, 0], 0])
  ax = np.array([ax_b[0], ax_b[2], -ax_b[1]], float); ax /= np.linalg.norm(ax)   # glTF is y up: Blender (x, y, z) -> (x, z, -y)
  piv = H[np.argmin(H[:, 1])]; fc = F_.mean(0) if len(F_) else piv; best = None
  if g.get('flat'):   # lay its long axis level (a shaft raised to the hands comes down flat): turn about the level axis across it
    c_ = H - H.mean(0); u = np.linalg.svd(c_, full_matrices=False)[2][0]; ax = np.cross(u, [0, 1, 0]); ax /= np.linalg.norm(ax)
    deg = math.degrees(math.asin(min(1.0, abs(u[1]))))
  cands = []
  for sg in ((1, -1) if deg else (1,)):
    M = about(piv, rot(ax, sg * math.radians(deg))); cands.append((M, (M @ np.c_[H, np.ones(len(H))].T).T[:, :3]))
  if g.get('flat'): cands = [min(cands, key=lambda c: np.ptp(c[1][:, 1]))]   # the sign that levels it
  for M, Q in cands:   # tip over away from what stays put
    d = np.linalg.norm((Q.mean(0) - fc)[[0, 2]])
    if best is None or d > best[0]: best = (d, M, Q)
  _, M, Q = best
  T = np.eye(4); T[1, 3] = -Q[:, 1].min(); M = T @ M; Q[:, 1] -= Q[:, 1].min()   # onto the ground (y = 0)
  out = np.array([g['out'][0], 0.0, -g['out'][1]], float) if 'out' in g else (Q.mean(0) - fc) * np.array([1, 0, 1])
  out /= max(np.linalg.norm(out), 1e-9); cl = float(g.get('clear_m', 0.03))
  def overlap(Q_):   # footprints (x, z boxes) of the group and what stays put closer than cl
    if not len(F_): return False
    a0, a1 = Q_[:, [0, 2]].min(0), Q_[:, [0, 2]].max(0); b0, b1 = F_[:, [0, 2]].min(0), F_[:, [0, 2]].max(0)
    return bool(np.all(a0 < b1 + cl) and np.all(b0 < a1 + cl))
  s_ = 0.0
  while overlap(Q + out * s_) and s_ < 2.0: s_ += 0.01
  T = np.eye(4); T[:3, 3] = out * s_; G = T @ M; Gs.append((g['held'], G))
  F_ = np.vstack([F_, Q + out * s_])   # the next group clears this one too
  print('REST_POSE %s: turn %.0f deg, slid %.2f m out' % ('+'.join(g['held']), deg, s_))
for li in lods:
  for names, G in Gs:
    for h in held_in(li, names):
      P = world(parent[h]) if h in parent else np.eye(4); L0 = local(nodes[h])
      L = np.linalg.inv(P) @ G @ P @ L0
      sc = np.linalg.norm(L[:3, :3], axis=0); Rm = L[:3, :3] / sc
      w = math.sqrt(max(0.0, 1 + Rm[0, 0] + Rm[1, 1] + Rm[2, 2])) / 2
      if w > 1e-6: q = [(Rm[2, 1] - Rm[1, 2]) / (4 * w), (Rm[0, 2] - Rm[2, 0]) / (4 * w), (Rm[1, 0] - Rm[0, 1]) / (4 * w), w]
      else:
        i_ = int(np.argmax(np.diag(Rm))); j_, k_ = (i_ + 1) % 3, (i_ + 2) % 3; r_ = math.sqrt(1 + Rm[i_, i_] - Rm[j_, j_] - Rm[k_, k_])
        q = [0, 0, 0, (Rm[k_, j_] - Rm[j_, k_]) / (2 * r_)]; q[i_] = r_ / 2; q[j_] = (Rm[j_, i_] + Rm[i_, j_]) / (2 * r_); q[k_] = (Rm[k_, i_] + Rm[i_, k_]) / (2 * r_)
      n = nodes[h]; n.pop('matrix', None); n['translation'] = L[:3, 3].tolist(); n['rotation'] = [float(v) for v in q]; n['scale'] = sc.tolist()
      use[n['name']] = (np.linalg.inv(L) @ L0).T.flatten().round(6).tolist()   # rest -> working, column-major like glTF matrices

ex = nodes[root_i].setdefault('extras', {}); tw = ex.get('tw')
twd = json.loads(tw) if isinstance(tw, str) else (tw or {})
twd['use_pose'] = {'held': held_names, 'from_rest': use, 'note': 'shipped lying where it was put down; apply from_rest (or play a rig clip) to hold it in the working pose'}
ex['tw'] = json.dumps(twd) if isinstance(tw, str) else twd
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
body = struct.pack('<II', len(js), 0x4E4F534A) + js + rest_
open(dst, 'wb').write(b[:8] + struct.pack('<I', 12 + len(body)) + body)
print('REST_POSE DONE', len(use), 'nodes')
