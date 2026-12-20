# Buildings pipeline, era I camp structures (launch lead 20 Dec: the ch1 camp of three hide tents read empty and
# unlived-in at phone size). Built from parts like the tents, under ~15k triangles each, Poly Haven CC0 scans plus
# small baked images for the things no scan covers (dried meat, smoked fish skin):
#   windbreak_brush  ~3 m arc of brush: stakes driven in along a bowed line, a rail lashed across their tops, dead
#                    hazel/birch branches pushed butt-down into the ground and leant through the rail, more laid
#                    along the foot, drifts of dry leaves caught in the brush
#   windbreak_hide   the same frame with less brush and two hides hung over the rail (hair side out to the weather),
#                    their feet held by stones
#   drying_rack      two forked posts ~2 m apart with a peeled pole in the forks: a hide folded over it, strips of
#                    meat drying on a lower pole
#   drying_rack_fish the same rack hung with split fish and meat strips, and a hide laced into a pole stretching
#                    frame leant against it
#   python camp.py -- OUT.glb TEX_DIR KIND [SEED]
# Coordinates: z up, ground z = 0, front (the camp side) faces -y, metres.
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit, uvfix
import form as FM
A_ = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX, KIND = A_[0], A_[1], A_[2]; SEED = int(A_[3]) if len(A_) > 3 else 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); rnd = K.rnd; UP = Vector((0, 0, 1))
root = bpy.data.objects.new(KIND, None); sc.collection.objects.link(root); K.root = root

def img_mat(name, col, rough, h=None, bump=1.0, tile=0.25):
  """material from a baked numpy image (linear rgb HxWx3) + roughness; h -> a normal map from the height"""
  n = col.shape[0]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def mkimg(nm, arr, srgb):
    im = bpy.data.images.new(nm, n, n, alpha=True)
    a = np.ones((n, n, 4), np.float32); a[..., :3] = arr
    if srgb: a[..., :3] = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * np.clip(arr, 0, 1) ** (1 / 2.4) - 0.055)
    im.pixels.foreach_set(a[::-1].ravel()); im.file_format = 'PNG'; im.pack()
    if not srgb: im.colorspace_settings.name = 'Non-Color'
    return im
  tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = mkimg(name + '_d', np.clip(col, 0, 1), True); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
  tr = nt.nodes.new('ShaderNodeTexImage'); tr.image = mkimg(name + '_r', np.repeat(rough[..., None], 3, 2), False); nt.links.new(tr.outputs['Color'], bs.inputs['Roughness'])
  if h is not None:
    gy, gx = np.gradient(h.astype(np.float32)); nx, ny = -gx * bump, gy * bump; nz = np.ones_like(nx); L = np.sqrt(nx ** 2 + ny ** 2 + 1)
    nm_ = np.stack((nx / L * 0.5 + 0.5, ny / L * 0.5 + 0.5, nz / L * 0.5 + 0.5), -1)
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = mkimg(name + '_n', nm_, False); nmap = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(tn.outputs['Color'], nmap.inputs['Color']); nt.links.new(nmap.outputs['Normal'], bs.inputs['Normal'])
  try: bs.inputs['Specular IOR Level'].default_value = 0.2   # glTF specularFactor 0.4: dry natural sheen (glb_audit cap 0.5)
  except Exception: pass
  return m

def fbm(n, seed, oct_=5, base=4):
  g = np.random.default_rng(seed); out = np.zeros((n, n), np.float32); amp = 1.0; tot = 0
  for o in range(oct_):
    k = base * 2 ** o; c = g.standard_normal((k + 1, k + 1)).astype(np.float32); c[-1] = c[0]; c[:, -1] = c[:, 0]
    x = np.linspace(0, k, n, endpoint=False); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f)
    a = c[i][:, i] * (1 - f)[None, :] + c[i][:, i + 1] * f[None, :]; b = c[i + 1][:, i] * (1 - f)[None, :] + c[i + 1][:, i + 1] * f[None, :]
    out += amp * (a * (1 - f)[:, None] + b * f[:, None]); tot += amp; amp *= 0.5
  return out / tot

def m_meat():
  n = 512; f = fbm(n, 11 + SEED); y = np.mgrid[0:n, 0:n][0] / n; x = np.mgrid[0:n, 0:n][1] / n
  fib = 0.5 + 0.5 * np.sin(2 * math.pi * (y * 90 + 3 * fbm(n, 12, 3, 2)))   # muscle grain along the strip
  fat = np.clip(fbm(n, 13, 4, 3) * 3 - 1.1, 0, 1)                            # dried fat streaks, waxy pale
  col = np.array((0.06, 0.028, 0.017))[None, None] * (0.75 + 0.45 * f[..., None] + 0.04 * fib[..., None])
  col = col * (1 - 0.5 * fat[..., None]) + np.array((0.12, 0.07, 0.04))[None, None] * 0.5 * fat[..., None]
  return img_mat('dried meat', col, 0.55 - 0.15 * fat + 0.05 * f, h=fib * 0.1 + f * 0.8, bump=2.0)

def m_fish():
  # skin of a split, hot-smoked fish (uv unit per half: u across, 0 = back edge; v along, 0 = tail): smoke-darkened
  # bronze to near black at the back, a dull gold flank, fine scale lattice, soot streaks along the length
  n = 512; f = fbm(n, 21 + SEED); y, x = np.mgrid[0:n, 0:n] / n
  scale = np.abs(np.sin(math.pi * (x * 40 + y * 60))) * np.abs(np.sin(math.pi * (x * 40 - y * 60)))
  back = np.clip(1 - x / 0.45, 0, 1) ** 1.2; streak = np.clip(fbm(n, 24, 4, 2)[:, :] * 2, -1, 1)
  base = np.array((0.11, 0.075, 0.035))[None, None] * (1 - back[..., None]) + np.array((0.03, 0.022, 0.014))[None, None] * back[..., None]
  col = base * (0.8 + 0.35 * f[..., None]) * (0.85 + 0.25 * scale[..., None]) * (0.85 + 0.2 * streak[..., None])
  return img_mat('smoked fish skin', col, 0.4 + 0.12 * f, h=scale * 0.5 + f * 0.3, bump=1.2)

def m_flesh():
  # the cut face after a few days over the smudge: smoke-browned, glazed where the fat came up, muscle blocks only just
  # showing through (uneven, warped), darkest in the middle where it is thickest, thin edges amber and see-through-looking
  n = 512; f = fbm(n, 31 + SEED); g = fbm(n, 33, 5, 6); y, x = np.mgrid[0:n, 0:n] / n
  chev = y * 9 + 0.8 * np.abs(x - 0.5) + 0.6 * fbm(n, 32, 4, 3)
  fat = np.exp(-((chev - np.round(chev)) / 0.07) ** 2) * (0.5 + 0.5 * np.clip(fbm(n, 34, 3, 4) * 2 + 0.5, 0, 1))
  spine = np.exp(-((x - 0.5) / 0.035) ** 2); edge = np.clip(1 - np.minimum(x, 1 - x) / 0.14, 0, 1) ** 1.3
  core = np.array((0.085, 0.04, 0.017))[None, None]; rim = np.array((0.30, 0.15, 0.045))[None, None]
  col = core * (1 - edge[..., None]) + rim * edge[..., None]
  col = col * (0.75 + 0.45 * f[..., None] + 0.15 * g[..., None]) * (1 + 0.35 * fat[..., None]) * (1 - 0.35 * spine[..., None])
  return img_mat('smoked fish flesh', col, 0.38 + 0.12 * f - 0.1 * fat, h=g * 0.8 - spine * 0.6 + fat * 0.15, bump=2.2)

def fish_half(x, side, top, L, wmax, seed, lean, twist):
  """one half of a split fish hanging from the pole: tail wrist at the top, blunt shoulder cut at the bottom. A closed
  shell: flat-ish cut face (flesh) out, skin face rounded toward the pole. Returns (bm_flesh, bm_skin)."""
  NU, NV = 7, 14; out = []
  def W(s): return 0.045 + (wmax - 0.045) * math.sin(math.pi / 2 * min(1, s / 0.6)) ** 1.2 * (1 - 0.25 * max(0, (s - 0.75) / 0.25))
  def T(s): return 0.006 + 0.02 * math.sin(math.pi * min(1, s / 0.95) * 0.85)
  ys = Vector((0, side, 0)); xs = Vector((math.cos(twist), math.sin(twist) * 0.3, 0)).normalized()
  def P(i, j, face):
    s = j / NV; u = i / NU; w = W(s); xx = (u - 0.5) * w
    xx += 0.009 * noise.noise(Vector((u * 3, s * 6, seed))) * abs(2 * u - 1)   # ragged, shrunken edges
    th = T(s) * math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2))
    curl = (0.03 + 0.015 * noise.noise(Vector((s * 3, seed, 4)))) * (2 * u - 1) ** 2   # thin edges curl back as they dry
    wr = 0.006 * noise.noise(Vector((u * 5, s * 14, seed + 7))) + 0.0035 * math.sin(s * 55 + 3 * noise.noise(Vector((u * 2, s * 3, seed))))   # shrink wrinkles
    base = top + xs * xx + ys * (lean * s * L + 0.01 * math.sin(math.pi * s) + 0.01 * noise.noise(Vector((s * 2, seed, 1)))) - Vector((0, 0, s * L))
    return base + ys * (curl + wr + (0.0 if face == 0 else -th))
  for face in (0, 1):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = {}
    for j in range(NV + 1):
      for i in range(NU + 1):
        if face == 1 and i in (0, NU): continue
        V[i, j] = bm.verts.new(P(i, j, face))
    out.append((bm, uv, V))
  (bf, uvf, VF), (bs, uvs, VS) = out
  for j in range(NV + 1):   # skin shares the edge rows with the flesh: make them in the skin mesh too (same positions)
    for i in (0, NU): VS[i, j] = bs.verts.new(VF[i, j].co.copy())
  for j in range(NV):
    for i in range(NU):
      q = [VF[i, j], VF[i + 1, j], VF[i + 1, j + 1], VF[i, j + 1]]
      if side < 0: q = q[::-1]
      f = bf.faces.new(q)
      for l in f.loops:
        k = [kk for kk, vv in VF.items() if vv is l.vert][0]; l[uvf].uv = (k[0] / NU, k[1] / NV)
      q = [VS[i, j], VS[i + 1, j], VS[i + 1, j + 1], VS[i, j + 1]]
      if side > 0: q = q[::-1]
      f = bs.faces.new(q)
      for l in f.loops:
        k = [kk for kk, vv in VS.items() if vv is l.vert][0]; l[uvs].uv = (k[0] / NU, k[1] / NV)
  # head-end cut: close the bottom between the two faces with skin (a short band)
  for i in range(NU):
    q = [VS[i, NV], VS[i + 1, NV], bs.verts.new(VF[i + 1, NV].co.copy()), bs.verts.new(VF[i, NV].co.copy())]
    if side > 0: q = q[::-1]
    f = bs.faces.new(q)
    for l, c in zip(f.loops, ((i / NU, 1), ((i + 1) / NU, 1), ((i + 1) / NU, 0.98), (i / NU, 0.98))): l[uvs].uv = c
  return bf, bs

def m_rawhide():
  # the flesh side of a fresh hide laced out to dry (uv = the whole hide): cream to amber membrane, darker translucent
  # patches where it is thin, a branching net of blood vessels, scraps of fat and meat the scraper missed
  n = 1024; f = fbm(n, 81); g = fbm(n, 82, 5, 3); y, x = np.mgrid[0:n, 0:n] / n
  r1 = 1 - np.abs(fbm(n, 83, 5, 3)); r2 = 1 - np.abs(fbm(n, 84, 5, 6)); vein = 0.5 * np.clip((r1 - 0.96) / 0.04, 0, 1) ** 2 + 0.3 * np.clip((r2 - 0.97) / 0.03, 0, 1) ** 2
  thin = np.clip(g * 2.2 - 0.3, 0, 1); scrap = np.clip(fbm(n, 85, 4, 24) * 3 - 2.0, 0, 1)
  col = np.array((0.25, 0.16, 0.07))[None, None] * (0.75 + 0.4 * f[..., None] + 0.15 * g[..., None])
  col = col * (1 - 0.45 * thin[..., None]) + np.array((0.13, 0.065, 0.025))[None, None] * 0.45 * thin[..., None]
  col = col * (1 - 0.5 * vein[..., None]) + np.array((0.1, 0.035, 0.02))[None, None] * 0.5 * vein[..., None]
  col = col * (1 - 0.6 * scrap[..., None]) + np.array((0.12, 0.06, 0.03))[None, None] * 0.6 * scrap[..., None]
  return img_mat('rawhide flesh side', col, 0.5 - 0.15 * thin + 0.1 * scrap, h=f * 0.4 + vein * 0.5 + scrap * 0.8, bump=2.0)

def m_leaf():
  # one dead oak/hazel leaf filling the image: brown blade, paler midrib and veins, darker curled edge
  n = 256; y, x = np.mgrid[0:n, 0:n] / n; f = fbm(n, 51)
  rib = np.exp(-((x - 0.5) / 0.012) ** 2); vein = np.exp(-(np.abs(np.sin(math.pi * (y * 7 - np.abs(x - 0.5) * 5))) / 0.08) ** 2) * (np.abs(x - 0.5) < 0.42)
  edge = np.clip((np.abs(x - 0.5) * 2 + np.abs(y - 0.5) * 2 - 0.75) * 3, 0, 1)
  col = np.array((0.17, 0.085, 0.032))[None, None] * (0.85 + 0.35 * f[..., None]) * (1 - 0.35 * edge[..., None]) + (0.1 * rib + 0.04 * vein)[..., None] * np.array((0.6, 0.45, 0.3))
  return img_mat('dead leaf', col, 0.62 + 0.1 * f, h=rib * 0.6 + vein * 0.3 + f * 0.2, bump=1.0)

def m_thong():
  n = 128; f = fbm(n, 41)
  return img_mat('rawhide thong', np.array((0.15, 0.1, 0.06))[None, None] * (0.85 + 0.3 * f[..., None]), 0.7 + 0.1 * f)

M = {'bark': K.tint(K.mat('bark', 'bark_brown_01'), (0.5, 0.46, 0.42)), 'willow': K.mat('willow', 'bark_willow'),
     'peeled': K.tint(K.mat('peeled', 'rough_wood'), (0.95, 0.85, 0.7)),
     'stone': K.tint(K.mat('stone', 'rock_05'), (0.9, 0.88, 0.85)),
     'hide_flesh': FM.vc_mat(K.tint(K.mat('hide_flesh', 'leather_white', breakup=True), (0.58, 0.45, 0.31))),
     'hide_hair': FM.vc_mat(K.tint(K.mat('hide_hair', 'curly_teddy_natural', breakup=True), (0.24, 0.18, 0.125)))}

# ---------------------------------------------------------------- helpers
def obj(name, bm, mat, parent=None):
  return K.obj(name, bm, mat, parent or root)
def merge(dst, src):
  src.to_mesh(me := bpy.data.meshes.new('_t')); src.free(); dst.from_mesh(me); bpy.data.meshes.remove(me)
def curve_pts(p0, p1, bend, n, seed):
  """a branch from p0 to p1 bowed sideways by bend (vector) with a little wander"""
  out = []
  for i in range(n + 1):
    t = i / n; p = p0.lerp(p1, t) + bend * math.sin(math.pi * t)
    p += Vector((noise.noise(Vector((t * 3, seed, 1))), noise.noise(Vector((t * 3, seed, 2))), 0)) * 0.025 * math.sin(math.pi * t)
    out.append(p)
  return out
def taper_tube(A, pts, r0, r1, nsec, seed, side=None):
  """FM.tube with a tapering radius (scale the section per ring after the sweep)"""
  ra = 0.5 * (r0 + r1)   # UVs laid in metres for the mean girth
  rows = FM.tube(A, pts, FM.sec_round(ra, nsec), side or Vector((0.3, 0.2, 0.9)).normalized(), seed=seed, cap=True, uscale=2.0)
  for i, row in enumerate(rows):
    t = i / (len(rows) - 1); r = r0 + (r1 - r0) * t; c = pts[i]
    for v in row: v.co = c + (v.co - c) * (r / ra)
  return rows

def fork_post(base, top_z, r, seed, lean=Vector()):
  """a forked post driven 35 cm in: the stem to the crotch, two short arms either side of the rail (rail along x)"""
  A = FM.Acc(); crotch = base + lean + UP * top_z
  taper_tube(A, FM.line(base - UP * 0.35, crotch, 5), r, r * 0.85, 8, seed, Vector((1, 0, 0)))
  for s_ in (-1, 1):
    tip = crotch + Vector((0, s_ * 0.09, 0.2))
    taper_tube(A, FM.line(crotch - UP * 0.04 + Vector((0, s_ * 0.005, 0)), tip, 2), r * 0.7, r * 0.45, 7, seed + 5 + s_, Vector((1, 0, 0)))
  return A

def drape(x0, w, zp, rp, la, lb, shape, nu, nv, seed, lean=0.04, fold=0.05, t=0.006, yc=0.0, mottle=0.0):
  """a sheet of width w (x0..x0+w along x) hung over a pole (axis x, centre (yc, zp), radius rp): la down the front
  (-y), lb down the back. shape(v) -> (u0, u1): the sheet's extent across (0..1) on each row v (0 = front tip,
  1 = back tip), so outlines are smooth curves, not stepped cells. Two layers t apart: returns (outer, inner);
  outer faces out on both falls. mottle > 0 writes a 'Col' vertex colour (tone patches, darker edges)."""
  L = la + lb; R_ = rp + t; arc = math.pi * R_
  out = []
  for layer in (0, 1):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); col = bm.loops.layers.color.new('Col') if mottle else None; V = {}; E = {}
    off = 0.0 if layer == 0 else -t
    for j in range(nv + 1):
      v = j / nv; u0, u1 = shape(v)
      for i in range(nu + 1):
        u = u0 + (u1 - u0) * i / nu; s = v * (L + arc) - la   # s < 0: front fall, 0..arc: round the pole, > arc: back fall
        x = x0 + u * w
        f_ = fold * math.sin(2 * math.pi * (u * w / 0.35 + 0.3 * noise.noise(Vector((u * 3, v * 2, seed))))) * min(1, abs(s - arc / 2) / 0.25)
        f_ += 0.02 * noise.noise(Vector((u * 7, v * 9, seed + 3))) * min(1, abs(s - arc / 2) / 0.15)
        RR = R_ + off
        if s < 0:
          d = -s; y = yc - RR - lean * d - f_; z = zp - d
        elif s > arc:
          d = s - arc; y = yc + RR + lean * d + f_; z = zp - d
        else:
          a = s / R_; y = yc - RR * math.cos(a); z = zp + RR * math.sin(a)
        V[i, j] = bm.verts.new(Vector((x, y, z))); E[i, j] = (u, v, min(i, nu - i) / nu, min(j, nv - j) / nv)
    for j in range(nv):
      for i in range(nu):
        q = (V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]); ij = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
        f = bm.faces.new(q if layer == 0 else q[::-1])
        for l, k in zip(f.loops, ij if layer == 0 else ij[::-1]):
          u, v, eu, ev = E[k]; l[uv].uv = (u * w / 0.6, v * (L + arc) / 0.6)
          if col:
            m = 1 + mottle * (0.6 * noise.noise(Vector((u * 2.5, v * 2.5, seed + 11))) + 0.35 * noise.noise(Vector((u * 9, v * 9, seed + 12))))
            m *= 1 - 0.3 * mottle * math.exp(-min(eu, ev) / 0.05)   # dried, darker rim
            m = min(1.0, 0.85 * m); l[col] = (m, m * 0.97, m * 0.92, 1.0)
    out.append(bm)   # layer 0 faces out (u x v), layer 1 was built reversed: faces in
  return out

def hide_outline(seed):
  """a whole deer hide as rows: body widest mid-back, leg flaps out at shoulders and haunches, narrow neck at v=1,
  a ragged edge (v along the spine)"""
  def shape(v):
    body = 0.36 * math.sqrt(max(0.0, 1 - ((v - 0.5) / 0.5) ** 2)) ** 0.7
    legs = 0.14 * math.exp(-((v - 0.2) / 0.05) ** 2) + 0.13 * math.exp(-((v - 0.82) / 0.045) ** 2)
    hw = max(0.05, body + legs + 0.025 * noise.noise(Vector((v * 9, seed, 1))))
    if v > 0.9: hw = min(hw, 0.08 + 0.2 * (1 - v) * 3)
    c = 0.5 + 0.02 * noise.noise(Vector((v * 3, seed, 2)))
    return c - hw, c + hw
  return shape

def stones_at(pts, name, rmin=0.06, rmax=0.13):
  bm = bmesh.new()
  for k, c in enumerate(pts):
    r_ = rnd.uniform(rmin, rmax); g_ = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r_)
    sx, sy, sz = rnd.uniform(1.0, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.55, 0.75)
    for v in g_['verts']: v.co = Vector((c.x, c.y, r_ * sz * 0.75)) + Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) + Vector((noise.noise(v.co * 9 + Vector((k, 0, 0))) * 0.012, 0, 0))
  uv = bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x * 3 + l.vert.co.z * 2, l.vert.co.y * 3 + l.vert.co.z * 2)
  return obj(name, bm, M['stone'])

TW = {'kind': 'item', 'era': 'I', 'sources': 'Poly Haven CC0 scans + baked images; forms from Mesolithic camp reconstructions'}

# ---------------------------------------------------------------- windbreaks
if KIND.startswith('windbreak'):
  HIDE = KIND == 'windbreak_hide'
  LEN = 3.0 + rnd.uniform(-0.15, 0.2); BOW = 0.35; H = 1.3 + rnd.uniform(-0.05, 0.1)
  def P(t):   # t -1..1 along the line; the ends curve toward the camp (-y), the lee side
    x = t * LEN / 2; return Vector((x, -BOW * t * t, 0))
  def T(t):
    d = Vector((LEN / 2, -2 * BOW * t, 0)); return d.normalized()
  def N(t):   # windward normal (+y side)
    d = T(t); return Vector((-d.y, d.x, 0))
  # stakes: forked at each end, straight between, driven in 30 cm; their tops dip toward the ends
  NS = 6; tops = []
  ST = FM.Acc()
  for k in range(NS):
    t = -0.95 + 1.9 * k / (NS - 1); p = P(t); hz = H * (1 - 0.18 * t * t) + rnd.uniform(-0.04, 0.04)
    lean = N(t) * rnd.uniform(-0.04, 0.02)
    taper_tube(ST, FM.line(p - UP * 0.3, p + lean + UP * (hz + 0.08), 4), 0.032, 0.024, 7, SEED + k, T(t)); tops.append(p + lean + UP * hz)
  ST.done(obj, 'stakes', M['bark'], root)
  # rail lashed across the stake tops on the windward side (two lengths overlapping at the middle)
  RL = FM.Acc()
  for half_, (a, b) in enumerate(((0, NS // 2 + 1), (NS // 2 - 1, NS))):
    pts = [tops[i] + N(-0.95 + 1.9 * i / (NS - 1)) * 0.055 + UP * (0.006 * half_) for i in range(a, b)]
    ext = [pts[0] - (pts[1] - pts[0]).normalized() * 0.18] + pts + [pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.18]
    dense = []
    for i in range(len(ext) - 1): dense += [ext[i].lerp(ext[i + 1], s / 3) for s in range(3)]
    dense.append(ext[-1]); taper_tube(RL, dense, 0.026, 0.02, 7, SEED + 40 + half_, UP)
  RL.done(obj, 'rail', M['willow'], root)
  # lashings: rawhide thong wraps where rail meets stake
  LS = FM.Acc()
  for i, tp in enumerate(tops):
    n_ = N(-0.95 + 1.9 * i / (NS - 1)); c = tp + n_ * 0.028 + UP * 0.005; tt = T(-0.95 + 1.9 * i / (NS - 1))
    for w_ in range(3):
      cc = c + tt * (w_ - 1) * 0.014
      ring = [cc + (n_ * math.cos(a) * 0.06 + UP * math.sin(a) * 0.04) for a in np.linspace(0, 2 * math.pi, 9)]
      FM.tube(LS, ring, FM.sec_round(0.005, 4), tt, seed=SEED + 60 + i * 3 + w_, cap=False)
  thong = m_thong(); LS.done(obj, 'lashings', thong, root)
  # brush: branches pushed butt-down into the ground on both sides of the line, leant through the rail
  BR = FM.Acc(); TW_ = FM.Acc(); LV = FM.Acc(colour=True)
  nb = 40 if HIDE else 70
  def leaf_clump(c, r, nleaf, seed):
    for k in range(nleaf):
      p = c + Vector((rnd.uniform(-r, r), rnd.uniform(-r, r) * 0.6, rnd.uniform(-r, r) * 0.8))
      a = rnd.uniform(0, 2 * math.pi); b = rnd.uniform(-1.2, 1.2); L_ = rnd.uniform(0.06, 0.1); W_ = L_ * 0.5
      d1 = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); d2 = d1.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 1)).normalized()).normalized()
      vs = [LV.bm.verts.new(p - d1 * L_ / 2), LV.bm.verts.new(p + d2 * W_ / 2 + d1 * 0.05 * L_), LV.bm.verts.new(p + d1 * L_ / 2), LV.bm.verts.new(p - d2 * W_ / 2 - d1 * 0.03 * L_)]
      ox, oy = rnd.random(), rnd.random(); k_ = rnd.uniform(0.7, 1.15); cc_ = (k_, k_ * rnd.uniform(0.88, 0.98), k_ * rnd.uniform(0.7, 0.9), 1.0)
      for q in (vs,):   # one face: the glTF material is double-sided
        f = LV.bm.faces.new(q)
        for l, uu in zip(f.loops, ((0.5, 0.0), (1.0, 0.5), (0.5, 1.0), (0.0, 0.5))):
          l[LV.uv].uv = uu; l[LV.col] = cc_
  for b in range(nb):
    # each branch stands butt-down on one side of the line and leans across it and along it, so neighbours cross
    # in X's (real brush walls are a tangle, not a fence); the crown splays out above the rail
    t = rnd.uniform(-1.0, 1.0); p = P(t); side = rnd.choice((-1, 1)); n_ = N(t)
    foot = p + n_ * side * rnd.uniform(0.06, 0.28)
    hz = H * (1 - 0.18 * t * t) * rnd.uniform(0.7, 1.25)
    along = T(t) * rnd.choice((-1, 1)) * rnd.uniform(0.15, 0.7)
    tip = p + n_ * (-side * rnd.uniform(0.1, 0.35)) + along + UP * hz
    r0 = rnd.uniform(0.012, 0.028)
    pts = curve_pts(foot - UP * 0.06, tip, n_ * side * rnd.uniform(0.02, 0.1) + UP * rnd.uniform(-0.05, 0.08), 4, SEED * 100 + b)
    taper_tube(BR, pts, r0, r0 * 0.3, 4, SEED * 100 + b, T(t))
    for s in range(rnd.randint(3, 5)):   # side twigs from the upper part, each with a few twiglets and its dead leaves
      tt_ = rnd.uniform(0.35, 0.95); i0 = min(int(tt_ * (len(pts) - 1)), len(pts) - 2); c = pts[i0].lerp(pts[i0 + 1], rnd.random())
      d = (T(t) * rnd.uniform(-1, 1) + n_ * rnd.uniform(-0.8, 0.8) + UP * rnd.uniform(0.1, 1.0)).normalized(); L_ = rnd.uniform(0.15, 0.45)
      tw_pts = curve_pts(c, c + d * L_, Vector((0, 0, -0.04)), 2, b * 10 + s)
      taper_tube(TW_, tw_pts, r0 * 0.45, 0.0025, 3, b * 10 + s, d.cross(UP) if abs(d.z) < 0.95 else Vector((1, 0, 0)))
      for q_ in range(rnd.randint(0, 2)):
        c2 = tw_pts[1]; d2 = (d + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.2, 0.6)))).normalized(); e2 = c2 + d2 * L_ * rnd.uniform(0.3, 0.6)
        taper_tube(TW_, [c2, e2], 0.003, 0.0015, 3, b * 31 + s * 7 + q_, d2.cross(UP) if abs(d2.z) < 0.95 else Vector((1, 0, 0)))
        if rnd.random() < (0.3 if HIDE else 0.5): leaf_clump(e2, 0.05, rnd.randint(3, 6), b * 10 + s)
      if rnd.random() < (0.35 if HIDE else 0.6): leaf_clump(tw_pts[-1], 0.06, rnd.randint(4, 7), b * 10 + s)
  # branches laid along the foot, both sides
  for b in range(16 if HIDE else 24):
    t = rnd.uniform(-1.0, 1.0); side = rnd.choice((-1, 1)); n_ = N(t); p = P(t) + n_ * side * rnd.uniform(0.12, 0.35)
    L_ = rnd.uniform(0.6, 1.2); d = (T(t) + n_ * rnd.uniform(-0.25, 0.25)).normalized()
    r0 = rnd.uniform(0.012, 0.028); z0 = r0 + rnd.uniform(0.0, 0.12)
    a, b_ = p - d * L_ / 2 + UP * z0, p + d * L_ / 2 + UP * (z0 + rnd.uniform(0.0, 0.15))
    taper_tube(BR, curve_pts(a, b_, UP * rnd.uniform(0.01, 0.05), 3, 900 + b), r0, r0 * 0.4, 5, 900 + b, UP)
    if rnd.random() < 0.6: leaf_clump(b_, 0.08, rnd.randint(5, 10), 900 + b)
  # dry leaves drifted against the foot on the windward side
  for b in range(25):
    t = rnd.uniform(-1.0, 1.0); c = P(t) + N(t) * rnd.uniform(0.15, 0.4) + UP * 0.05; leaf_clump(c, 0.12, 8, 2000 + b)
  BR.done(obj, 'brush_branches', M['bark'], root); TW_.done(obj, 'brush_twigs', M['bark'], root)
  lv = LV.done(obj, 'dry_leaves', FM.vc_mat(m_leaf()), root)
  stone_pts = []
  if HIDE:
    for hk, (t0, t1) in enumerate(((-0.92, -0.05), (0.08, 0.9))):
      xa, xb = P(t0).x, P(t1).x; w = xb - xa
      inside = hide_outline(SEED * 10 + hk)
      # hung over the rail: mostly down the windward (+y) side, the neck and forelegs over onto the lee side
      zr = min(tops[i].z for i in range(NS)) + 0.02
      bo, bi = drape(xa, w, zr, 0.04, 0.35, 1.25, inside, 16, 32, SEED + hk, lean=0.06, fold=0.05, yc=0.1, mottle=0.35)
      # bow the sheet with the windbreak's line (y follows P(t))
      for bm_ in (bo, bi):
        for v in bm_.verts:
          t_ = max(-1, min(1, v.co.x / (LEN / 2))); v.co.y += -BOW * t_ * t_
          if v.co.z < 0.015: v.co.z = 0.015 + 0.01 * noise.noise(v.co * 10)
      obj('hide_%d_hair' % hk, bo, M['hide_hair']); obj('hide_%d_flesh' % hk, bi, M['hide_flesh'])
      for x_ in np.linspace(xa + 0.15, xb - 0.15, 4):
        t_ = x_ / (LEN / 2); stone_pts.append(Vector((x_, 0.1 + 0.04 + 1.25 * 0.06 + 0.12 - BOW * t_ * t_, 0)))
  else:
    for k in range(5):
      t = rnd.uniform(-0.9, 0.9); stone_pts.append(P(t) + N(t) * rnd.uniform(0.3, 0.45))
  stones_at(stone_pts, 'weight_stones')
  # use points: the lee side is where people sit out of the wind
  for k, t in enumerate((-0.5, 0.0, 0.5)):
    K.marker('use_shelter_%d' % k, P(t) - N(t) * 0.7, 'shelter', {'from_wind': [0, 1], 'height': round(H, 2)})
  TW.update(type='windbreak', variant='hide' if HIDE else 'brush', length_m=round(LEN, 2), height_m=round(H, 2), front=[0, -1],
            planted_m=0.3, bedded_m=0.3, area_m=[round(LEN + 0.4, 2), 1.2], materials=['bark_brown_01', 'bark_willow', 'forest_ground_04', 'rock_05'] + (['leather_white', 'curly_teddy_natural'] if HIDE else []))

# ---------------------------------------------------------------- drying racks
if KIND.startswith('drying_rack'):
  FISH = KIND == 'drying_rack_fish'
  SPAN = 2.0 + rnd.uniform(-0.1, 0.1); HZ = 1.65 + rnd.uniform(-0.05, 0.08); RP = 0.03
  posts = FM.Acc()
  for s_ in (-1, 1):
    a = fork_post(Vector((s_ * SPAN / 2, 0, 0)), HZ, 0.045, SEED + 3 + s_, Vector((s_ * 0.03, rnd.uniform(-0.02, 0.02), 0)))
    merge(posts.bm, a.bm)
  posts.done(obj, 'posts', M['bark'], root)
  zt = HZ + RP - 0.01
  poles = FM.Acc()
  taper_tube(poles, curve_pts(Vector((-SPAN / 2 - 0.3, 0, zt)), Vector((SPAN / 2 + 0.25, 0, zt + 0.01)), Vector((0, 0, -0.015)), 8, SEED + 7), RP, RP * 0.8, 9, SEED + 7, UP)
  # lower pole: lashed across the posts at 1.05 m on the front (-y) side
  zl = 1.05; yl = -0.05 - 0.022
  taper_tube(poles, FM.line(Vector((-SPAN / 2 - 0.15, yl, zl)), Vector((SPAN / 2 + 0.15, yl, zl)), 6), 0.022, 0.019, 8, SEED + 8, UP)
  poles.done(obj, 'poles', M['peeled'], root)
  LS = FM.Acc()
  for s_ in (-1, 1):
    c = Vector((s_ * (SPAN / 2 + s_ * 0.03 * (zl / HZ)), -0.035, zl))
    for w_ in range(3):
      cc = c + Vector((0, 0, (w_ - 1) * 0.013))
      ring = [cc + Vector((math.cos(a) * 0.07, math.sin(a) * 0.055, 0)) for a in np.linspace(0, 2 * math.pi, 9)]
      FM.tube(LS, ring, FM.sec_round(0.005, 4), UP, seed=SEED + 70 + w_ + s_ * 5, cap=False)
  thong = m_thong(); LS.done(obj, 'lashings', thong, root)
  meat = m_meat()
  def strips(x0, x1, n, zp, rp, yc, name, mat, wmin=0.035, wmax=0.055):
    bms = bmesh.new()
    for i in range(n):
      x = x0 + (x1 - x0) * (i + 0.5) / n + rnd.uniform(-0.02, 0.02); w = rnd.uniform(wmin, wmax)
      la, lb = rnd.uniform(0.2, 0.38), rnd.uniform(0.18, 0.38)
      tp = rnd.uniform(0.2, 0.4)
      shape = lambda v, tp=tp: (tp * max(0, 1 - min(v, 1 - v) / 0.06), 1 - tp * max(0, 1 - min(v, 1 - v) / 0.06))   # torn, narrowing ends
      o_, i_ = drape(x - w / 2, w, zp, rp, la, lb, shape, 2, 14, SEED * 31 + i, lean=0.05, fold=0.008, t=0.005, yc=yc)
      for b_ in (o_, i_):
        rz = rnd.uniform(-0.1, 0.1)
        for v in b_.verts:
          v.co.x = x + (v.co.x - x) * math.cos(rz)
        merge(bms, b_)
    return obj(name, bms, mat)
  if not FISH:
    # a hide folded over the top pole, hair side out on the front fall
    inside = hide_outline(SEED * 7); w = 1.25; x0 = -0.95 + rnd.uniform(-0.05, 0.05)
    bo, bi = drape(x0, w, zt, RP, 0.85, 0.75, inside, 16, 32, SEED + 1, lean=0.03, fold=0.045, mottle=0.35)
    obj('hide_hair', bo, M['hide_hair']); obj('hide_flesh', bi, M['hide_flesh'])
    strips(x0 + w + 0.08, SPAN / 2 - 0.08, 4, zt, RP, 0.0, 'meat_strips_top', meat)
    strips(-SPAN / 2 + 0.1, SPAN / 2 - 0.1, 11, zl, 0.022, yl, 'meat_strips', meat)
  else:
    fs, ff = m_fish(), m_flesh()
    # split fish hung by the tail over the top pole: each fish opened along the back into two halves joined at the
    # tail, the tail laid over the pole, a half hanging each side with its cut face out and its skin to the pole
    FO, FI = bmesh.new(), bmesh.new()
    for i in range(6):
      x = -SPAN / 2 + 0.22 + i * (SPAN - 0.44) / 5 + rnd.uniform(-0.03, 0.03); k_ = rnd.uniform(0.8, 1.15)
      L = 0.4 * k_ * rnd.uniform(0.85, 1.15); wmax = 0.11 * k_ * rnd.uniform(0.75, 1.25); tw_ = rnd.uniform(-0.25, 0.25)
      def tail(v):   # forked tail fin over the pole, widest at the pole top
        d = abs(v - 0.5) * 2; hw = 0.5 - 0.3 * d - 0.12 * math.exp(-((v - 0.5) / 0.08) ** 2)
        return 0.5 - hw, 0.5 + hw
      to, ti = drape(x - 0.07 * k_, 0.14 * k_, zt, RP, 0.03, 0.03, tail, 4, 8, SEED * 53 + i, lean=0.0, fold=0.004, t=0.004)
      merge(FI, to); merge(FI, ti)
      for side in (-1, 1):
        top = Vector((x, side * (RP + 0.006), zt - 0.03))
        bf, bs = fish_half(x, side, top, L * rnd.uniform(0.95, 1.05), wmax, SEED * 61 + i * 2 + side, rnd.uniform(0.02, 0.08), tw_ + rnd.uniform(-0.1, 0.1))
        merge(FO, bf); merge(FI, bs)
    obj('fish_flesh', FO, ff); obj('fish_skin', FI, fs)
    strips(-SPAN / 2 + 0.1, SPAN / 2 - 0.1, 10, zl, 0.022, yl, 'meat_strips', meat)
    # a stretching frame: four poles lashed in a square, a hide laced in with thongs, leant on the rack's back
    FR = FM.Acc(); S_ = 1.45; lean_a = math.radians(18)
    def fp(u, v):   # frame plane: u along x, v up the lean (leans back onto the top pole at +y)
      return Vector((0.15 + (u - 0.5) * S_, 0.12 + 0.03 + math.sin(lean_a) * v * S_, math.cos(lean_a) * v * S_ + 0.02))
    corners = [fp(0, 0), fp(1, 0), fp(1, 1), fp(0, 1)]
    for k in range(4):
      a, b = corners[k], corners[(k + 1) % 4]; d = (b - a).normalized()
      taper_tube(FR, FM.line(a - d * 0.12 + UP * (0.02 * (k % 2)), b + d * 0.12 + UP * (0.02 * (k % 2)), 5), 0.024, 0.02, 7, SEED + 90 + k, (b - a).cross(UP).normalized() if k % 2 == 0 else Vector((1, 0, 0)))
    FR.done(obj, 'stretch_frame', M['willow'], root)
    shape = hide_outline(SEED * 13); HO, HI, HR = bmesh.new(), bmesh.new(), bmesh.new(); nu, nv = 28, 34; m_ = 0.14; nrm = Vector((0, -math.cos(lean_a), math.sin(lean_a)))
    EDGE = []; rawhide = FM.vc_mat(m_rawhide()); uvr = HR.loops.layers.uv.new('UVMap'); clr = HR.loops.layers.color.new('Col')
    def hp(i, j, off):
      v = j / nv; u0, u1 = shape(v); u = u0 + (u1 - u0) * i / nu; U, Vv = m_ + (1 - 2 * m_) * u, m_ + (1 - 2 * m_) * v
      e = min(min(i, nu - i) / nu * (u1 - u0) / 0.7, min(j, nv - j) / nv)   # distance to the edge (fraction of the hide)
      sag = 0.02 * math.sin(math.pi * i / nu) * math.sin(math.pi * j / nv)
      wr = 0.01 * noise.noise(Vector((u * 9, v * 9, SEED + 31))) + 0.004 * noise.noise(Vector((u * 25, v * 25, SEED + 32)))   # stretched skin buckles
      curl = 0.05 * math.exp(-e / 0.025) * (0.6 + 0.4 * noise.noise(Vector((u * 6, v * 6, SEED + 33))))   # the free edge curls back, hair out
      return fp(U, Vv) + nrm * (0.03 + off - sag + wr - curl), (u, v, e, U, Vv)
    for bm_, off in ((HO, 0.0), (HI, -0.006)):
      uvl = bm_.loops.layers.uv.new('UVMap'); cl = bm_.loops.layers.color.new('Col'); V = {}; E = {}
      for j in range(nv + 1):
        for i in range(nu + 1):
          co, E[i, j] = hp(i, j, off); V[i, j] = bm_.verts.new(co)
          if off == 0 and (i in (0, nu)) and j % 5 == 2: EDGE.append((E[i, j][3], E[i, j][4], i == 0))
      for j in range(nv):
        for i in range(nu):
          ij = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); ec = min(E[k][2] for k in ij)
          rim = off == 0 and ec < 0.012   # the curled lip shows its hair: those faces take the hair-side material
          tgt, tuv, tcl = (HR, uvr, clr) if rim else (bm_, uvl, cl)
          vs = [V[k] for k in ij] if not rim else [HR.verts.new(V[k].co.copy()) for k in ij]
          f = tgt.faces.new(vs if off == 0 else vs[::-1])
          for l, k in zip(f.loops, ij if off == 0 else ij[::-1]):
            u, v, e, U, Vv = E[k]; l[tuv].uv = (u, v) if not rim and off == 0 else (U / 0.5, Vv / 0.5)
            mm = 1 + 0.35 * noise.noise(Vector((u * 3, v * 3, SEED + 21))); mm *= 1 - 0.4 * math.exp(-e / 0.04); mm = min(1.0, max(0.25, 0.85 * mm)); l[tcl] = (mm, mm * 0.96, mm * 0.9, 1.0)
    obj('stretched_hide_flesh', HO, rawhide); obj('stretched_hide_hair', HI, M['hide_hair']); obj('stretched_hide_rim', HR, M['hide_hair'])
    # lacing: thongs from the hide's edge out round the frame poles
    LC = FM.Acc()
    for k_, (U, Vv, left) in enumerate(EDGE):
      a = fp(U, Vv) + nrm * 0.03; b = fp(0.0 if left else 1.0, Vv + (0.05 if k_ % 2 else -0.05)) + nrm * 0.03
      FM.tube(LC, FM.line(a, b, 2), FM.sec_round(0.004, 4), nrm, seed=SEED + k_, cap=True)
    for j_, Uc in enumerate((0.3, 0.5, 0.7)):   # top and bottom: laced at the neck and rump
      for top_ in (0, 1):
        Vv = m_ + (1 - 2 * m_) * (0.02 if top_ == 0 else 0.98); a = fp(Uc if top_ == 0 else 0.5 + (Uc - 0.5) * 0.3, Vv) + nrm * 0.03; b = fp(Uc, float(top_)) + nrm * 0.03
        FM.tube(LC, FM.line(a, b, 2), FM.sec_round(0.004, 4), Vector((1, 0, 0)), seed=SEED + 50 + j_ + 3 * top_, cap=True)
    LC.done(obj, 'lacing', thong, root)
  K.marker('use_hang', Vector((0, 0, zt + 0.03)), 'hang', {'bar_m': round(SPAN, 2), 'load_kg': 25})
  K.marker('use_hang_low', Vector((0, yl, zl + 0.03)), 'hang', {'bar_m': round(SPAN, 2), 'load_kg': 15})
  TW.update(type='drying_rack', variant='fish' if FISH else 'hide', span_m=round(SPAN, 2), height_m=round(HZ, 2), front=[0, -1],
            planted_m=0.35, bedded_m=0.35, area_m=[round(SPAN + 0.6, 2), 1.4 if FISH else 0.9],
            contents=['split smoked fish', 'dried meat strips', 'deer hide (stretching)'] if FISH else ['deer hide', 'dried meat strips'],
            materials=['bark_brown_01', 'bark_willow', 'rough_wood', 'leather_white', 'curly_teddy_natural'])

# ---------------------------------------------------------------- cold hearth (the campfire effect does not pass yet:
# the camp's hearth is between fires: raked ash, charcoal, burnt-back log ends, a ring of sooted cobbles on scorched earth)
if KIND == 'hearth_cold':
  def m_ash():
    n = 512; f = fbm(n, 61); g = fbm(n, 62, 4, 16)
    fleck = np.clip(fbm(n, 63, 3, 40) * 4 - 2.3, 0, 1)                      # charcoal crumbs through the ash
    col = np.array((0.06, 0.058, 0.055))[None, None] * (0.75 + 0.35 * f[..., None] + 0.2 * g[..., None])
    col = col * (1 - 0.6 * fleck[..., None])
    return img_mat('wood ash', col, 0.92 - 0.05 * fleck, h=g * 0.5 + f * 0.5 - fleck * 0.3, bump=1.5)
  def m_char():
    n = 256; f = fbm(n, 71); y, x = np.mgrid[0:n, 0:n] / n
    crack = np.exp(-(np.abs(np.sin(math.pi * (x * 18 + 0.6 * fbm(n, 72, 3, 3)))) / 0.12) ** 2) + np.exp(-(np.abs(np.sin(math.pi * (y * 9 + 0.5 * fbm(n, 73, 3, 3)))) / 0.1) ** 2)
    col = np.array((0.028, 0.026, 0.025))[None, None] * (0.8 + 0.4 * f[..., None]) * (1 - 0.6 * np.clip(crack, 0, 1)[..., None]) + np.array((0.03, 0.03, 0.03))[None, None] * np.clip(fbm(n, 74, 3, 8) * 3 - 1.2, 0, 1)[..., None]
    return img_mat('charcoal', col, 0.75 + 0.1 * f, h=-np.clip(crack, 0, 1) + 0.3 * f, bump=2.5)
  ash, char = m_ash(), m_char()
  scorch = FM.vc_mat(K.mat('scorched_ground', 'burned_ground_01'))
  RA, RR = 0.38, 0.56
  # scorched earth: a disc out to ~0.9 m, darkest at the ring, its rim dipping under the terrain on a ragged line
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.color.new('Col'); NA, NRr = 48, 8; V = {}
  for i in range(NA):
    a = 2 * math.pi * i / NA; rim = 0.64 + 0.08 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, SEED + 1)))
    for j in range(NRr + 1):
      r = rim * (j / NRr) ** 0.9; zz = 0.004 - 0.02 * (j / NRr) ** 3 + 0.003 * noise.noise(Vector((math.cos(a) * r * 6, math.sin(a) * r * 6, SEED)))
      V[i, j] = bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, max(zz, -0.016) if j else 0.004)))
  for i in range(NA):
    for j in range(NRr):
      q = (V[i, j], V[(i + 1) % NA, j], V[(i + 1) % NA, j + 1], V[i, j + 1])
      if j == 0: q = (V[i, 0], V[(i + 1) % NA, 1], V[i, 1])
      try: f = bm.faces.new(q)
      except ValueError: continue
      for l in f.loops:
        co = l.vert.co; r = co.xy.length; l[uv].uv = (co.x / 1.5, co.y / 1.5)
        k = 0.32 + 0.4 * min(1, max(0, (r - RR) / 0.25)) + 0.1 * noise.noise(co * 4); k = min(0.8, max(0.25, k)); l[cl] = (k, k * 0.97, k * 0.94, 1.0)
  bm.normal_update()
  if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
  og = obj('scorched_ground', bm, scorch); og['tw_ground'] = 1
  # ash bed: a low mound, raked out unevenly, thickest at the heart
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = {}; NA2, NR2 = 40, 6
  ctr = bm.verts.new(Vector((0, 0, 0.042)))
  for i in range(NA2):
    a = 2 * math.pi * i / NA2; rim = RA * (1 + 0.1 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, SEED + 5))))
    for j in range(1, NR2 + 1):
      t = j / NR2; r = rim * t; zz = 0.006 + 0.036 * (1 - t ** 1.6) + 0.012 * noise.noise(Vector((math.cos(a) * r * 5, math.sin(a) * r * 5, SEED + 16))) + 0.005 * noise.noise(Vector((math.cos(a) * r * 14, math.sin(a) * r * 14, SEED + 6)))
      V[i, j] = bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, zz if j < NR2 else 0.003)))
  for i in range(NA2):
    bm.faces.new((ctr, V[i, 1], V[(i + 1) % NA2, 1]))
    for j in range(1, NR2): bm.faces.new((V[i, j], V[i, j + 1], V[(i + 1) % NA2, j + 1], V[(i + 1) % NA2, j]))
  bm.normal_update()
  if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.5, l.vert.co.y / 0.5)
  def ash_z(x, y): r = math.hypot(x, y) / RA; return 0.006 + 0.036 * max(0.0, 1 - min(1.0, r) ** 1.6)
  obj('ash_bed', bm, ash)
  # ring: cobbles of mixed size bedded 2 cm, the faces toward the fire sooted (vertex colour)
  bm = bmesh.new(); NS_ = 26; tops = []   # many fist-to-head size cobbles (real rings: 20-30 stones)
  for k in range(NS_):
    a = 2 * math.pi * (k + 0.35 * rnd.uniform(-1, 1)) / NS_; r_ = rnd.uniform(0.045, 0.11); c = Vector((math.cos(a) * (RR + rnd.uniform(-0.04, 0.04)), math.sin(a) * (RR + rnd.uniform(-0.04, 0.04)), 0))
    g_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_); sx, sy, sz = rnd.uniform(0.9, 1.7), rnd.uniform(0.7, 1.15), rnd.uniform(0.45, 0.85)
    rot = Matrix.Rotation(a + math.pi / 2 + rnd.uniform(-0.6, 0.6), 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.35, 0.35), 3, 'X')
    bur = 0.0
    for v in g_['verts']:
      d = v.co.normalized(); q = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) * (1 + 0.3 * noise.noise(d * 1.6 + Vector((k, SEED, 0))) + 0.1 * noise.noise(d * 4 + Vector((k, 0, SEED))) + 0.03 * noise.noise(d * 12 + Vector((SEED, k, 0))))
      bur = rnd.uniform(0.0, 0.3) if v is g_['verts'][0] else bur; v.co = c + rot @ q + Vector((0, 0, r_ * sz * (0.72 - bur) - 0.02))
    tops.append((c, r_ * sz * (1.72 - bur) - 0.02))
  uvs_ = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.color.new('Col'); bm.normal_update()
  for f in bm.faces:
    for l in f.loops:
      v = l.vert; cc = v.co; inward = -Vector((cc.x, cc.y, 0)).normalized(); sooty = max(0.0, v.normal.dot(inward)) * min(1, max(0, (cc.z + 0.02) / 0.1))
      k = (1 - 0.8 * min(1.0, sooty * 1.6 + 0.12 * noise.noise(cc * 25))) * (0.45 + 0.35 * (0.5 + 0.5 * noise.noise(Vector((round(cc.x * 4), round(cc.y * 4), SEED + 9)))))
      l[uvs_].uv = (cc.x * 6 + cc.z * 4, cc.y * 6 + cc.z * 4); l[cl] = (k, k, k * 0.98, 1.0)
  obj('ring_stones', bm, FM.vc_mat(K.tint(K.mat('ring_stone', 'rock_boulder_dry'), (0.5, 0.48, 0.45))))
  # burnt-back log ends: three logs pushed in from outside the ring, their inner ends burnt to charcoal
  LB, LC = FM.Acc(), FM.Acc()
  for j in range(3):
    a = 2 * math.pi * j / 3 + rnd.uniform(-0.3, 0.3) + 0.4; d = Vector((math.cos(a), math.sin(a), 0)); rl = rnd.uniform(0.045, 0.06)
    r_in = rnd.uniform(0.08, 0.16); r_out = RR + rnd.uniform(0.25, 0.45)
    ring_top = max((t for c, t in tops if (c.xy - d.xy * RR).length < 0.16), default=0.1)
    z_in = ash_z(d.x * r_in, d.y * r_in) + rl * 0.8; z_out = rl - 0.005
    z_ring = ring_top + rl + 0.004
    pts = [d * r_in + Vector((0, 0, z_in)), d * (RR - 0.02) + Vector((0, 0, max(z_ring, z_in))), d * r_out + Vector((0, 0, z_out))]
    # straight log resting on the ash and the ring stone: lift the outer end so the log stays straight
    pts[2].z = pts[1].z + (pts[1].z - pts[0].z) * ((r_out - RR) / max(0.05, RR - r_in)) * 0.2
    pts[2].z = max(pts[2].z, rl - 0.005)
    burn = 0.2 + rnd.uniform(0, 0.1)
    p_b = pts[0] + (pts[1] - pts[0]).normalized() * burn
    taper_tube(LC, FM.line(pts[0], p_b + (pts[1] - pts[0]).normalized() * 0.01, 3), rl * 0.7, rl * 0.98, 9, SEED + 200 + j, UP)
    taper_tube(LB, FM.line(p_b, pts[1], 3) + [pts[2]], rl * 0.97, rl, 9, SEED + 200 + j, UP)
  LB.done(obj, 'log_ends', K.tint(K.mat('log_bark', 'bark_willow'), (0.55, 0.53, 0.5)), root)
  # charcoal crumbs on the ash
  for i in range(55):
    a = rnd.uniform(0, 2 * math.pi); r = 0.26 * math.sqrt(rnd.random()); s_ = rnd.uniform(0.008, 0.022) * (1.8 if r < 0.12 else 1.0)
    g_ = bmesh.ops.create_icosphere(LC.bm, subdivisions=1, radius=0.5)
    rot = Matrix.Rotation(rnd.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.4, 0.4), 3, 'X')
    for v in g_['verts']:
      q = Vector((v.co.x * s_ * rnd.uniform(1.2, 2.2), v.co.y * s_, v.co.z * s_ * 0.7)); v.co = Vector((math.cos(a) * r, math.sin(a) * r, ash_z(math.cos(a) * r, math.sin(a) * r) + s_ * 0.15)) + rot @ q
    for f in g_['geom'] if 'geom' in g_ else []: pass
  FM.uv_rescue(LC.bm, LC.uv, 4.0)
  bmesh.ops.recalc_face_normals(LC.bm, faces=LC.bm.faces)
  seen = set()   # any closed shell still inside-out (signed volume < 0) is flipped (qa/inverted.py)
  for f0 in LC.bm.faces:
    if f0 in seen: continue
    shell, st = [], [f0]; seen.add(f0)
    while st:
      f = st.pop(); shell.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g not in seen: seen.add(g); st.append(g)
    vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in shell for i in range(1, len(f.verts) - 1))
    if vol < 0: bmesh.ops.reverse_faces(LC.bm, faces=shell)
  obj('charcoal', LC.bm, char)   # not Acc.done: its normal recalc would undo the shell fix above
  stick = FM.Acc(); a = rnd.uniform(0, 6.28); d = Vector((math.cos(a), math.sin(a), 0)); side_ = Vector((-d.y, d.x, 0))
  p0 = d * (RR + 0.25) + side_ * 0.25; taper_tube(stick, FM.line(p0 + Vector((0, 0, 0.015)), p0 + side_ * 0.9 + Vector((0, 0, 0.015)), 3), 0.016, 0.012, 7, SEED + 300, UP)
  stick.done(obj, 'fire_stick', M['willow'], root)
  K.marker('use_light', Vector((0, 0, 0.06)), 'switch', {'press': 'strike', 'how': ['fire drill', 'ember carried from another fire'], 'lights': 'hearth fire (effect)'})
  K.marker('use_cook', Vector((0, 0, 0.22)), 'cook', {'heat': 'none until lit'})
  K.marker('use_warm', Vector((0, -1.0, 0)), 'warm', {'radius_m': 2.2, 'when': 'lit'})
  TW.update(type='hearth', state='cold: raked ash, charcoal, burnt-back log ends, no flame', ring_radius_m=RR, front=[0, -1], bedded_m=0.07, area_m=[1.8, 1.8],
            materials=['burned_ground_01', 'rock_05', 'bark_brown_01', 'bark_willow'])

root['tw'] = json.dumps(TW)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH')
print('CAMP_DONE', OUT, json.dumps({'kind': KIND, 'tris': tris}))
