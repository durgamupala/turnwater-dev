# Works rig, the maths (plain Python, no Blender): how one moving part drives the next, and the glb writer that puts the
# rig's clips into the shipped model. works/rig.py (Blender) poses and checks with these; works/tests/test_rig.py tests
# them without Blender. Vectors are 3-tuples, quaternions (w, x, y, z), angles in radians unless a name says deg.
import math, json, struct

# ---------------------------------------------------------------- vectors and quaternions
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): return math.sqrt(dot(a, a))
def unit(a):
  n = norm(a); return mul(a, 1.0 / n) if n > 1e-12 else (0.0, 0.0, 1.0)

def quat_axis(axis, ang):
  u = unit(axis); s = math.sin(ang / 2); return (math.cos(ang / 2), u[0] * s, u[1] * s, u[2] * s)
def quat_mul(p, q):
  w1, x1, y1, z1 = p; w2, x2, y2, z2 = q
  return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
          w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)
def quat_rot(q, v):
  w, x, y, z = q; u = (x, y, z); t = mul(cross(u, v), 2.0)
  return add(add(v, mul(t, w)), cross(u, t))
def quat_between(a, b):
  """shortest-arc rotation taking direction a onto direction b"""
  a, b = unit(a), unit(b); c = dot(a, b)
  if c < -0.999999:   # opposite: any axis square to a
    ax = cross(a, (1.0, 0.0, 0.0)); ax = ax if norm(ax) > 1e-6 else cross(a, (0.0, 1.0, 0.0)); return quat_axis(ax, math.pi)
  ax = cross(a, b); w = 1.0 + c; n = math.sqrt(w * w + dot(ax, ax)); return (w / n, ax[0] / n, ax[1] / n, ax[2] / n)
def rot_about(p, centre, axis, ang):
  """p turned by ang about the line through centre along axis"""
  return add(centre, quat_rot(quat_axis(axis, ang), sub(p, centre)))
def angle_of(q):
  return 2 * math.acos(max(-1.0, min(1.0, abs(q[0]))))

# ---------------------------------------------------------------- couplings (one part drives the next)
def surface_velocity(axis, centre, p, omega=1.0):
  """velocity of point p on a part turning at omega rad/s about axis through centre"""
  return mul(cross(unit(axis), sub(p, centre)), omega)

def gear_sense(axis1, c1, axis2, c2, p):
  """+1 or -1: the follower's turning sense (about its own axis) for a +1 turn of the driver, so both pitch surfaces move
  the same way where they mesh (p). Lantern and face wheel, pinion and wheel: the cogs push the staves along."""
  v1 = surface_velocity(axis1, c1, p); v2 = surface_velocity(axis2, c2, p)
  d = dot(v1, v2)
  if abs(d) < 1e-9 * max(1e-9, norm(v1) * norm(v2)): raise ValueError('gear mesh point gives no common direction (axes or mesh point wrong)')
  return 1 if d > 0 else -1

def rope_sense(axis, centre, leave_at, toward_at):
  """+1 if turning the drum the + way pays rope out (its surface at leave_at moves toward the load), else -1"""
  return 1 if dot(surface_velocity(axis, centre, leave_at), sub(toward_at, leave_at)) > 0 else -1

def slider_crank(axis, centre, pin0, x0, u, phi):
  """crosshead travel s along unit u when the crank pin pin0 (at crank angle 0) has turned phi about axis through centre;
  x0 is the crosshead pin at phi 0 and the rod keeps the length |x0 - pin0| (exact: the root continuous with s(0) = 0)"""
  L = norm(sub(x0, pin0)); u = unit(u); pin = rot_about(pin0, centre, axis, phi); d = sub(x0, pin); du = dot(d, u)
  disc = du * du - dot(d, d) + L * L
  if disc < 0: raise ValueError('rod too short for the crank: crosshead cannot reach')
  sg = 1.0 if dot(sub(x0, pin0), u) >= 0 else -1.0
  return -du + sg * math.sqrt(disc)

def lever(axis, centre, at, u, theta):
  """rod travel along u when the point at on a handle turns theta about its pin; also the sideways miss (the eye's slot)"""
  p = rot_about(at, centre, axis, theta); d = sub(p, at); s = dot(d, unit(u)); return s, norm(sub(d, mul(unit(u), s)))

def rocker(axis, centre, pin0, pivot, at0, phi):
  """four-bar crank-rocker: the angle (rad, about axis) a rocker pivoted at pivot turns when the crank pin pin0 (crank
  angle 0) has turned phi about axis through centre; the coupler keeps the length |at0 - pin0| (at0: the rocker's pin
  at angle 0). Both axes parallel; solved in the plane square to the axis, on the branch the rest pose is on."""
  a = unit(axis); L = norm(sub(at0, pin0))
  d0 = sub(at0, pivot); d0 = sub(d0, mul(a, dot(d0, a))); rB = norm(d0); e1 = unit(d0); e2 = cross(a, e1)
  dz = dot(sub(pin0, at0), a); Lp = math.sqrt(max(0.0, L * L - dz * dz))   # in-plane coupler length (pins offset along the axis)
  def cands(ph):
    P = rot_about(pin0, centre, a, ph); w = sub(P, pivot); px, py = dot(w, e1), dot(w, e2); d = math.hypot(px, py)
    if d > rB + Lp + 1e-9 or d < abs(rB - Lp) - 1e-9: raise ValueError('coupler cannot reach the rocker pin')
    aa = (rB * rB - Lp * Lp + d * d) / (2 * d); h = math.sqrt(max(0.0, rB * rB - aa * aa)); bx, by = aa * px / d, aa * py / d
    return [math.atan2(by + sg * h * px / d, bx - sg * h * py / d) for sg in (1, -1)]
  k = min((0, 1), key=lambda i: abs(cands(0.0)[i]))   # the branch the rest pose is on
  return cands(phi)[k]

def loop_turns(ratios, kmax=12, tol=1e-6):
  """fewest whole driver turns after which every follower (turns per driver turn = ratio) is back to a whole turn too"""
  for k in range(1, kmax + 1):
    if all(abs(k * r - round(k * r)) < tol for r in ratios): return k
  return None

# ---------------------------------------------------------------- clips: piecewise-linear keys, optional ease
def track(keys, t, ease=False):
  """value of [[t, v], ...] at time t (held before the first and after the last key)"""
  if t <= keys[0][0]: return keys[0][1]
  for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
    if t <= t1:
      a = (t - t0) / max(1e-9, t1 - t0)
      if ease: a = a * a * (3 - 2 * a)
      return v0 + (v1 - v0) * a
  return keys[-1][1]

# ---------------------------------------------------------------- glb in and out (JSON chunk + BIN chunk)
def glb_read(path):
  with open(path, 'rb') as f: b = f.read()
  assert b[:4] == b'glTF', 'not a glb'
  jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); rest = b[20 + jl:]
  binc = bytearray()
  if len(rest) >= 8:
    bl = struct.unpack('<I', rest[:4])[0]; binc = bytearray(rest[8:8 + bl])
  return j, binc

def glb_write(path, j, binc):
  while len(binc) % 4: binc.append(0)
  if j.get('buffers'): j['buffers'][0]['byteLength'] = len(binc)
  js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
  total = 12 + 8 + len(js) + (8 + len(binc) if binc else 0)
  out = bytearray(b'glTF' + struct.pack('<II', 2, total) + struct.pack('<I', len(js)) + b'JSON' + js)
  if binc: out += struct.pack('<I', len(binc)) + b'BIN\x00' + binc
  with open(path, 'wb') as f: f.write(bytes(out))

def accessor_floats(j, binc, acc_i):
  """read a float VEC/SCALAR accessor (no sparse, no normalisation) as a list of tuples"""
  a = j['accessors'][acc_i]; bv = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
  assert a['componentType'] == 5126, 'only float accessors'
  st = bv.get('byteStride', 4 * n); o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
  return [struct.unpack_from('<%df' % n, binc, o + i * st) for i in range(a['count'])]

def add_accessor(j, binc, rows, typ, minmax=False):
  """append float rows (tuples or floats) to the BIN chunk as a new tight bufferView + accessor; returns its index"""
  n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[typ]; flat = []
  for r in rows: flat.extend(r if n > 1 else [r])
  while len(binc) % 4: binc.append(0)
  off = len(binc); binc.extend(struct.pack('<%df' % len(flat), *flat))
  j.setdefault('bufferViews', []).append({'buffer': 0, 'byteOffset': off, 'byteLength': 4 * len(flat)})
  acc = {'bufferView': len(j['bufferViews']) - 1, 'componentType': 5126, 'count': len(rows), 'type': typ}
  if minmax:
    cols = [[(r if n == 1 else r[k]) for r in rows] for k in range(n)]
    acc['min'] = [min(c) for c in cols]; acc['max'] = [max(c) for c in cols]
  j.setdefault('accessors', []).append(acc); return len(j['accessors']) - 1

def add_animation(j, binc, name, times, channels):
  """channels: [(node index, 'translation'|'rotation'|'scale'|'weights', rows)]; rotation rows (x, y, z, w) as glTF
  wants them; weights rows: one tuple of all morph weights per time (written flat, as the spec lays them out)"""
  ti = add_accessor(j, binc, list(times), 'SCALAR', minmax=True); samplers = []; chans = []
  for node, path, rows in channels:
    if path == 'weights':
      flat = [w for r in rows for w in r]; oi = add_accessor(j, binc, flat, 'SCALAR')
    else:
      oi = add_accessor(j, binc, rows, {'translation': 'VEC3', 'scale': 'VEC3', 'rotation': 'VEC4'}[path])
    samplers.append({'input': ti, 'output': oi, 'interpolation': 'LINEAR'})
    chans.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
  j.setdefault('animations', []).append({'name': name, 'samplers': samplers, 'channels': chans})
  return len(j['animations']) - 1

def sample_animation(j, binc, anim_i, t):
  """{(node, path): value at t} from a written clip (LINEAR; rotation by normalised lerp, close to slerp at clip rates)"""
  an = j['animations'][anim_i]; out = {}
  for ch in an['channels']:
    s = an['samplers'][ch['sampler']]; ts = [r[0] for r in accessor_floats(j, binc, s['input'])]
    vals = accessor_floats(j, binc, s['output']); path = ch['target']['path']
    if path == 'weights':
      k = len(vals) // len(ts); vals = [tuple(v[0] for v in vals[i * k:(i + 1) * k]) for i in range(len(ts))]
    i = max(0, min(len(ts) - 2, next((i for i in range(len(ts) - 1) if t <= ts[i + 1]), len(ts) - 2)))
    a = 0.0 if len(ts) < 2 else max(0.0, min(1.0, (t - ts[i]) / max(1e-9, ts[i + 1] - ts[i])))
    v0, v1 = vals[i], vals[min(i + 1, len(vals) - 1)]
    if path == 'rotation' and sum(x * y for x, y in zip(v0, v1)) < 0: v1 = tuple(-x for x in v1)
    v = tuple(x + (y - x) * a for x, y in zip(v0, v1))
    if path == 'rotation': n = math.sqrt(sum(x * x for x in v)); v = tuple(x / n for x in v)
    out[(ch['target']['node'], path)] = v
  return out

# Blender z-up <-> glTF y-up (the exporter's conversion)
def to_gl(v): return (v[0], v[2], -v[1])
def from_gl(v): return (v[0], -v[2], v[1])
