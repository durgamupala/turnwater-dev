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
# GROUND CONTACT (review 21 Dec, BLOCK on every windbreak): the hall view and every non-planted placement stand a glb
# on its LOWEST point. Stakes driven 30 cm in made the whole windbreak hang 30 cm up in the audit, so brush, stones
# and hide feet floated. Rules now: a windbreak goes no deeper than GD (6 cm) anywhere; it stands on a leaf-litter
# strip whose rim dips to -GD (so in the hall the strip rim is the ground and in the world it sinks under the turf);
# branch butts go 5-7 cm under the litter top, stones are bedded 3-4 cm, leaf drifts and hide feet lie ON the litter.
# Gate: qa/grounded.py (world_rules 'grounded').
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

def img_mat(name, col, rough, h=None, bump=1.0, tile=0.25, alpha=None):
  """material from a baked numpy image (linear rgb HxWx3) + roughness; h -> a normal map from the height"""
  n = col.shape[0]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def mkimg(nm, arr, srgb, al=None):
    im = bpy.data.images.new(nm, n, n, alpha=True)
    a = np.ones((n, n, 4), np.float32); a[..., :3] = arr
    if al is not None: a[..., 3] = al
    if srgb: a[..., :3] = np.where(arr <= 0.0031308, arr * 12.92, 1.055 * np.clip(arr, 0, 1) ** (1 / 2.4) - 0.055)
    im.pixels.foreach_set(a[::-1].ravel()); im.file_format = 'PNG'; im.pack()
    if not srgb: im.colorspace_settings.name = 'Non-Color'
    return im
  tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = mkimg(name + '_d', np.clip(col, 0, 1), True, alpha); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
  if alpha is not None:   # cut-out (glTF alphaMode MASK, cutoff 0.5: the exporter reads a Round node on alpha)
    rn = nt.nodes.new('ShaderNodeMath'); rn.operation = 'ROUND'; nt.links.new(tx.outputs['Alpha'], rn.inputs[0]); nt.links.new(rn.outputs[0], bs.inputs['Alpha'])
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

def streaks(n, seed, k=0.08, base=16):
  """fbm stretched along v (rows): hair lie / scraper strokes. Tiles: the m rows used wrap back to row 0."""
  s2 = fbm(n, seed, 4, base); m = max(2, int(round(n * k))); fi = np.arange(n) * m / n; i0 = fi.astype(int) % m; i1 = (i0 + 1) % m; fr = (fi - fi.astype(int))[:, None]
  return s2[i0] * (1 - fr) + s2[i1] * fr
def m_meat(k=0, tone=(0.06, 0.028, 0.017)):
  # dried meat: uneven dark red-brown, irregular fat streaks, faint broken grain (a regular sine grain read as corduroy)
  n = 512; f = fbm(n, 11 + SEED + 7 * k); g = fbm(n, 14 + k, 5, 6)
  fib = streaks(n, 12 + k, 0.04, 64)                                         # muscle grain along the strip, irregular
  fat = np.clip(fbm(n, 13 + 5 * k, 4, 3) * 3 - 1.0, 0, 1) * np.clip(streaks(n, 15 + k, 0.03, 12) * 2 + 0.6, 0, 1)
  col = np.array(tone)[None, None] * (0.7 + 0.45 * f[..., None] + 0.2 * g[..., None] + 0.05 * fib[..., None])
  col = col * (1 - 0.5 * fat[..., None]) + np.array((0.13, 0.08, 0.045))[None, None] * 0.5 * fat[..., None]
  return img_mat('dried meat %d' % k, col, 0.62 - 0.12 * fat + 0.05 * f, h=fib * 0.15 + f * 0.6 + g * 0.3, bump=1.6)

def m_fish():
  # skin of a whole hot-smoked fish (uv: u 0 = the back .. 1 = the belly, v 0 = tail .. 1 = snout): smoke-gold to
  # bronze flank, near-black back, fine scale lattice, soot streaks along the length; head darker with a gill-cover
  # arc and an eye (review 21 Dec round 2: the pale grey-green read as a sausage)
  n = 512; f = fbm(n, 21 + SEED); y, x = np.mgrid[0:n, 0:n] / n   # y = v (rows), x = u
  scale = np.abs(np.sin(math.pi * (x * 40 + y * 60))) * np.abs(np.sin(math.pi * (x * 40 - y * 60)))
  back = np.clip(1 - x / 0.4, 0, 1) ** 1.2; streak = np.clip(fbm(n, 24, 4, 2) * 2, -1, 1)
  flank = np.array((0.2, 0.115, 0.045))[None, None] * (1 - 0.35 * np.clip((x - 0.75) / 0.25, 0, 1)[..., None]) + np.array((0.24, 0.16, 0.07))[None, None] * 0.35 * np.clip((x - 0.75) / 0.25, 0, 1)[..., None]
  base = flank * (1 - back[..., None]) + np.array((0.03, 0.022, 0.016))[None, None] * back[..., None]
  head = np.clip((y - 0.8) / 0.04, 0, 1); gill = np.exp(-((y - 0.8 - 0.05 * np.sin(math.pi * x)) / 0.008) ** 2) * (x > 0.15) * (x < 0.9)
  eye = np.exp(-(((x - 0.33) / 0.05) ** 2 + ((y - 0.93) / 0.012) ** 2))
  col = base * (0.8 + 0.35 * f[..., None]) * (0.85 + 0.25 * scale[..., None]) * (0.85 + 0.2 * streak[..., None])
  col = col * (1 - 0.3 * head[..., None]) * (1 - 0.6 * gill[..., None]) * (1 - 0.85 * eye[..., None])
  return img_mat('smoked fish skin', col, np.clip(0.6 + 0.1 * f + 0.15 * head, 0.55, 0.85), h=scale * 0.5 * (1 - head) + f * 0.3 - gill * 0.8 + eye * 0.5, bump=1.2)

def m_flesh():
  # the cut face after a few days over the smudge: smoke-browned, glazed where the fat came up, muscle blocks only just
  # showing through (uneven, warped), darkest in the middle where it is thickest, thin edges amber and see-through-looking
  n = 512; f = fbm(n, 31 + SEED); g = fbm(n, 33, 5, 6); y, x = np.mgrid[0:n, 0:n] / n
  chev = y * 9 + 0.8 * np.abs(x - 0.5) + 0.6 * fbm(n, 32, 4, 3)
  fat = np.exp(-((chev - np.round(chev)) / 0.07) ** 2) * (0.5 + 0.5 * np.clip(fbm(n, 34, 3, 4) * 2 + 0.5, 0, 1))
  spine = np.exp(-((x - 0.5) / 0.035) ** 2); edge = np.clip(1 - np.minimum(x, 1 - x) / 0.14, 0, 1) ** 1.3
  core = np.array((0.17, 0.07, 0.025))[None, None]; rim = np.array((0.36, 0.17, 0.05))[None, None]   # smoked salmon-trout flesh: amber-orange, darker mid
  col = core * (1 - edge[..., None]) + rim * edge[..., None]
  col = col * (0.75 + 0.45 * f[..., None] + 0.15 * g[..., None]) * (1 + 0.35 * fat[..., None]) * (1 - 0.35 * spine[..., None])
  return img_mat('smoked fish flesh', col, 0.6 + 0.1 * f - 0.08 * fat, h=g * 0.8 - spine * 0.6 + fat * 0.15, bump=2.2)

def fish_half(x, side, top, L, wmax, seed, lean, twist):
  """one half of a split fish hanging from the pole: tail wrist at the top, blunt shoulder cut at the bottom. A closed
  shell: flat-ish cut face (flesh) out, skin face rounded toward the pole. Returns (bm_flesh, bm_skin)."""
  NU, NV = 7, 14; out = []
  # outline (review 21 Dec round 2: rectangular slabs with square-cut ends read as rags): a narrow tail wrist at the
  # pole, the body swelling to the shoulder, then rounding off to a narrow head end (gill cut), belly side fuller
  def W(s):
    w = 0.022 + (wmax - 0.022) * math.sin(math.pi / 2 * min(1, s / 0.55)) ** 1.4
    if s > 0.72: w *= math.sqrt(max(0.0, 1 - ((s - 0.72) / 0.3) ** 2)) * 0.75 + 0.25
    return w
  def T(s): return 0.007 + 0.03 * math.sin(math.pi * min(1, s / 0.62) * 0.5) ** 1.3 * (1 - 0.45 * max(0, (s - 0.7) / 0.3))   # body depth: thick shoulder, thin tail
  ys = Vector((0, side, 0)); xs = Vector((math.cos(twist), math.sin(twist) * 0.3, 0)).normalized()
  def P(i, j, face):
    s = j / NV; u = i / NU; w = W(s); xx = (u - 0.5) * w + 0.14 * w * math.sin(math.pi * s) * u   # belly side fuller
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

def fish_body(top, side, L, Dm, seed, tw, dors=1, hang=None):
  """a whole gutted, smoked fish hanging head down from its tail (review 21 Dec round 2: flat split halves read as
  square-cut rags from the side). Body of revolution with a real fish profile: narrow tail wrist at the top, deepest
  at the shoulder, rounding to the head and snout; flattened sideways (thickness ~0.42 x depth); its flanks face +-y,
  the back toward +x*dors; the slit belly (orange flesh) is the ventral band. Returns (bm_skin, bm_flesh).
  hang(s) -> y offset of the body centre from top (default: tight against the pole, then back to back)."""
  NU, NV = 12, 16; th0 = 0.32 * math.pi
  def D(s):
    d = Dm * (0.26 + 0.74 * math.sin(math.pi / 2 * min(1.0, s / 0.5)) ** 1.5)
    if s > 0.62: q = (s - 0.62) / 0.38; d *= 1 - 0.78 * q ** 1.3   # head: a blunt cone to the snout, not a bulb
    return d
  def Wt(s): return 0.42 * D(s) * (1 - 0.15 * s)
  sk, fl = bmesh.new(), bmesh.new(); us, uf = sk.loops.layers.uv.new('UVMap'), fl.loops.layers.uv.new('UVMap')
  P = {}
  for j in range(NV + 1):
    s = j / NV; d, w = D(s), Wt(s); yc = hang(s) if hang else side * (w / 2 + 0.005)
    a_ = tw * s; ca, sa = math.cos(a_), math.sin(a_)
    for i in range(NU):
      th = 2 * math.pi * i / NU; cx = d / 2 * math.cos(th) * dors; cy = w / 2 * math.sin(th)
      if math.cos(th) < 0: cx += dors * 0.16 * d * math.sin(math.pi * min(1.0, s / 0.8)) * math.cos(th)   # fuller belly
      else: cx *= 0.85   # flatter back
      cx += 0.003 * noise.noise(Vector((th, s * 6, seed)))
      P[i, j] = (top.x + cx * ca - cy * sa, top.y + yc + cx * sa + cy * ca, top.z - s * L + 0.004 * math.sin(th) * s)
  def uvs(i, j):
    th = 2 * math.pi * i / NU; return (min(th, 2 * math.pi - th) / math.pi, j / NV)
  def mk(bm, key, VV):
    if key not in VV: VV[key] = bm.verts.new(P[key])
    return VV[key]
  VS, VF = {}, {}
  for j in range(NV):
    for i in range(NU):
      i2 = (i + 1) % NU; thm = 2 * math.pi * (i + 0.5) / NU; belly = abs(thm - math.pi) < th0 and 0.15 < j / NV < 0.8
      bm, uvl, VV = (fl, uf, VF) if belly else (sk, us, VS)
      q = [mk(bm, (i, j), VV), mk(bm, (i2, j), VV), mk(bm, (i2, j + 1), VV), mk(bm, (i, j + 1), VV)]
      if side * dors < 0: q = q[::-1]
      f = bm.faces.new(q)
      for l, k in zip(f.loops, ((i, j), (i2, j), (i2, j + 1), (i, j + 1)) if side * dors > 0 else ((i, j + 1), (i2, j + 1), (i2, j), (i, j))):
        u, v = uvs(*k)
        if belly: u = (u - (1 - th0 / math.pi)) / (th0 / math.pi) * 0.5 + 0.25
        l[uvl].uv = (u, v)
  for j, sgn in ((0, 1), (NV, -1)):   # close the tail wrist and the snout
    c = sk.verts.new(Vector(P[0, j]) * 0 + Vector(tuple(sum(P[i, j][k] for i in range(NU)) / NU for k in range(3))) + Vector((0, 0, -0.006 if j else 0.004)))
    for i in range(NU):
      q = [mk(sk, (i, j), VS), mk(sk, ((i + 1) % NU, j), VS), c]
      if (sgn * side * dors) > 0: q = q[::-1]
      try:
        f = sk.faces.new(q)
        for l in f.loops: l[us].uv = (0.5, j / NV)
      except ValueError: pass
  return sk, fl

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
  col = np.array((0.135, 0.085, 0.048))[None, None] * (0.85 + 0.35 * f[..., None]) * (1 - 0.35 * edge[..., None])   # muted brown (round 2: orange read as paper) + (0.1 * rib + 0.04 * vein)[..., None] * np.array((0.6, 0.45, 0.3))
  # outline: a lobed oak/hazel leaf on a short stalk (y = 0 stalk end, 1 tip), cut out by alpha (diamond cards read as cards)
  half = 0.44 * np.sin(np.pi * np.clip((y - 0.06) / 0.94, 0, 1)) ** 0.75 * (1 + 0.13 * np.sin(y * np.pi * 9)) + 0.012 * (y < 0.08)
  half = np.minimum(half, 0.49 - np.abs(y - 0.5))   # inside the diamond card (stalk (0.5, 0), tip (0.5, 1)) that folds on its midrib
  half *= 1 - 0.12 * np.clip(fbm(n, 52, 3, 12) * 2, 0, 1) * (y > 0.15)   # nibbled, broken edges
  al = (np.abs(x - 0.5) < half).astype(np.float32)
  return img_mat('dead leaf', col, 0.62 + 0.1 * f, h=rib * 0.6 + vein * 0.3 + f * 0.2, bump=1.0, alpha=al)

def m_thong():
  # twisted rawhide / bast cord (review 21 Dec round 2: the flat mid-brown thong at roughness 0.7 read as brass wire in
  # sun): dark dull brown, a two-ply twist that catches no specular stripe, roughness >= 0.88
  n = 128; f = fbm(n, 41); y, x = np.mgrid[0:n, 0:n] / n
  ply = 0.5 + 0.5 * np.sin(2 * math.pi * (x * 2 + y * 6))   # u round the cord, v along: the plies spiral
  col = np.array((0.062, 0.045, 0.031))[None, None] * (0.8 + 0.25 * f[..., None]) * (0.75 + 0.35 * ply[..., None])
  return img_mat('rawhide thong', col, np.clip(0.9 + 0.05 * f, 0.88, 0.97), h=ply * 0.6 + f * 0.2, bump=1.5)

def m_peeled():
  # peeled sapling pole (review 21 Dec round 2: the tinted rough_wood scan read as a glossy brass curtain rod):
  # weathered grey-tan sapwood with fine split grain along the pole, dark bark strips the knife missed, knots with a
  # dark ring, roughness 0.75-0.95. Tube UVs are 0.5 m round x 2 m along per tile: features are drawn 4x short in v.
  n = 512; y, x = np.mgrid[0:n, 0:n] / n; c4 = lambda a: np.tile(a[::4], (4, 1))
  f = c4(fbm(n, 321, 5, 4)); gr = streaks(n, 322, 0.02, 96); g2 = c4(fbm(n, 323, 4, 3))
  col = np.array((0.115, 0.09, 0.064))[None, None] * (0.75 + 0.3 * f[..., None] + 0.22 * gr[..., None] + 0.1 * g2[..., None])
  bark = np.clip(c4(fbm(n, 324, 4, 3)) * 3.2 - 0.7, 0, 1)   # bark patches left on: long strips along the pole
  bk = np.array((0.055, 0.042, 0.032))[None, None] * (0.8 + 0.4 * c4(fbm(n, 325, 3, 24))[..., None])
  col = col * (1 - bark[..., None]) + bk * bark[..., None]
  kn = np.zeros((n, n), np.float32); g_ = np.random.default_rng(326)
  for _ in range(9):   # knots: round on the pole = 4x wider in u than in v in the image
    cx, cy, r = g_.random(), g_.random(), g_.uniform(0.012, 0.03)
    for oy in (-1, 0, 1):
      for ox in (-1, 0, 1):
        d = np.sqrt(((x - cx - ox) / r) ** 2 + ((y - cy - oy) / (r / 4)) ** 2); kn = np.maximum(kn, np.exp(-d ** 2 * 1.5) + 0.6 * np.exp(-((d - 1.3) / 0.35) ** 2))
  kn = np.clip(kn, 0, 1)
  col = col * (1 - 0.65 * kn[..., None])
  rough = np.clip(0.82 + 0.06 * f + 0.08 * bark + 0.05 * kn, 0.75, 0.97)
  m = img_mat('peeled pole', col, rough, h=0.3 * gr + 0.4 * f + 0.5 * bark + 0.6 * kn, bump=2.5)
  try: m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.1   # dry wood: no sheen stripe along the top
  except Exception: pass
  return m

M = {'bark': K.tint(K.mat('bark', 'bark_brown_01'), (0.36, 0.34, 0.32)), 'willow': K.mat('willow', 'bark_willow'),
     'stone': K.tint(K.mat('stone', 'rock_05'), (0.9, 0.88, 0.85)),
     'hide_flesh': FM.vc_mat(K.tint(K.mat('hide_flesh', 'leather_white', breakup=True), (0.58, 0.45, 0.31))),
     'hide_hair': FM.vc_mat(K.tint(K.mat('hide_hair', 'curly_teddy_natural', breakup=True), (0.24, 0.18, 0.125)))}

def m_fieldstone():
  # weathered field stone, baked: grey-brown, lichen-dull, rough (the tinted rock scans read as pale bread loaves)
  n = 512; f = fbm(n, 301); g = fbm(n, 302, 5, 8); sp = np.clip(fbm(n, 303, 3, 40) * 3 - 1.6, 0, 1); li = np.clip(fbm(n, 304, 4, 4) * 2.5 - 1.2, 0, 1)
  col = np.array((0.105, 0.098, 0.088))[None, None] * (0.7 + 0.45 * f[..., None] + 0.25 * g[..., None])
  col = col * (1 - 0.35 * sp[..., None]) + np.array((0.09, 0.09, 0.07))[None, None] * 0.4 * li[..., None]
  return img_mat('field stone weathered', col, np.clip(0.88 + 0.06 * g, 0.8, 0.97), h=f * 0.5 + g * 0.4 - sp * 0.3, bump=2.5)
def m_litter(path):
  # dead-leaf litter from the Poly Haven dry_decay_leaves scan, half desaturated and darkened (raw it read red-orange)
  from PIL import Image
  a = np.asarray(Image.open(path).convert('RGB').resize((1024, 1024)), np.float32) / 255
  a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4); L = a @ np.array([0.2126, 0.7152, 0.0722])
  col = (a * 0.2 + L[..., None] * np.array((0.82, 0.74, 0.62)) * 0.8) * 0.72   # review 21 Dec round 2: still rust-red: muted to brown-grey
  return img_mat('leaf litter', col, np.clip(0.9 - 0.1 * L, 0.75, 0.95), h=L / max(1e-3, float(L.max())), bump=3.0)
def m_bark():
  # hazel/birch-hazel brush bark, baked: grey-brown, reddish where young, pale lenticel dashes, grey lichen patches.
  # Tube UVs are 0.5 m round x 2 m along per tile, so the image is built 4x finer along v (else the grain streaks 4x).
  n = 512; c4 = lambda a: np.tile(a[::4], (4, 1))
  f = c4(fbm(n, 311, 5, 6)); g = c4(fbm(n, 312, 4, 3)); li = np.clip(c4(fbm(n, 313, 4, 5)) * 2.5 - 1.0, 0, 1)
  le = np.clip(c4(fbm(n, 314, 2, 48)) * 4 - 2.6, 0, 1)   # lenticels: small pale dashes across the stem
  col = np.array((0.07, 0.052, 0.04))[None, None] * (0.75 + 0.4 * f[..., None] + 0.2 * g[..., None])
  col = col * (1 - 0.5 * li[..., None]) + np.array((0.11, 0.105, 0.095))[None, None] * 0.5 * li[..., None]
  col = col * (1 - 0.5 * le[..., None]) + np.array((0.16, 0.13, 0.1))[None, None] * 0.5 * le[..., None]
  return img_mat('hazel bark', col, np.clip(0.8 + 0.1 * f, 0.7, 0.95), h=0.5 * f + 0.3 * g + 0.3 * le, bump=2.0)
M['fieldstone'] = m_fieldstone(); M['bark'] = m_bark(); M['peeled'] = m_peeled()   # the tinted bark_brown_01 scan read yellow with stretched black streaks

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

def nat_pole(A, pts, r0, r1, nsec, seed, side, broken=(True, True), knots=4):
  """a cut/peeled sapling, not a dowel (review 21 Dec round 2): taper_tube + out-of-round girth, knot swellings and
  snapped, splintered ends (each end ring pushed in/out along the pole by up to 0.7 r). pts should be dense (<= 12 cm)."""
  rows = taper_tube(A, pts, r0, r1, nsec, seed, side); rg = random.Random(seed); n = len(rows)
  ks = [(rg.uniform(0.08, 0.92), rg.uniform(0, 2 * math.pi), rg.uniform(0.1, 0.22)) for _ in range(knots)]
  Ltot = sum((pts[i + 1] - pts[i]).length for i in range(n - 1))
  for i, row in enumerate(rows):
    t = i / (n - 1); c = pts[i]; ax = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
    for j, v in enumerate(row):
      d = v.co - c; a = 2 * math.pi * j / len(row)
      k = 1 + 0.05 * noise.noise(Vector((t * 9, a, seed))) + 0.04 * math.cos(2 * a + seed)
      for kt, ka, kh in ks: k += kh * math.exp(-((t - kt) * Ltot / 0.035) ** 2) * max(0.0, math.cos(a - ka)) ** 3
      v.co = c + d * k
    if (i == 0 and broken[0]) or (i == n - 1 and broken[1]):
      out = -ax if i == 0 else ax; r_ = r0 if i == 0 else r1
      for j, v in enumerate(row): v.co = c + (v.co - c) * 0.85 + out * r_ * rg.uniform(-0.5, 0.7)
  return rows

def coil(A, c, ax, r, half, turns, rc, seed, npt=7):
  """tight helical wraps of cord round a member (axis ax, radius r) from c - ax*half to c + ax*half"""
  ax = ax.normalized(); u = ax.cross(Vector((0.3, 0.5, 0.8)).normalized()).normalized(); w = ax.cross(u)
  N = int(turns * npt) + 1; pts = []
  for k in range(N):
    q = k / (N - 1); th = 2 * math.pi * turns * q + seed
    pts.append(c + ax * (-half + 2 * half * q) + (u * math.cos(th) + w * math.sin(th)) * (r + rc * (1.05 + 0.15 * noise.noise(Vector((q * 5, seed, 3))))))
  FM.tube(A, pts, FM.sec_round(rc, 5), ax, seed=seed, cap=True)
def ring_round(A, c, ax, r, rc, seed, npt=10):
  """one closed turn of cord round a member"""
  ax = ax.normalized(); u = ax.cross(Vector((0.3, 0.5, 0.8)).normalized()).normalized(); w = ax.cross(u)
  pts = [c + (u * math.cos(th) + w * math.sin(th)) * (r + rc * 1.1) for th in np.linspace(0, 2 * math.pi, npt + 1)]
  FM.tube(A, pts, FM.sec_round(rc, 5), ax, seed=seed, cap=False)
def lash_cross(A, S, sax, rs, R, rax, rr, seed, rc=0.0042):
  """a rail (centre R, axis rax, radius rr) bound across an upright (axis point S at the rail's height, axis sax, radius
  rs): tight wraps round the rail either side of the upright and a turn round the upright above and below the rail.
  Round dull cord in coils, no crossing chevrons (review 21 Dec round 2: tilted alternating rings read as brass zig-zag)."""
  rax = rax.normalized(); sax = sax.normalized(); a = rs + 2 * rc + 0.006
  for k, sg in enumerate((-1, 1)): coil(A, R + rax * sg * (a + 0.011), rax, rr, 0.01, 2.0, rc, seed + k, npt=6)
  for k, sg in enumerate((-1, 1)): ring_round(A, S + sax * sg * (rr + rc * 1.3), sax, rs, rc, seed + 5 + k, npt=8)

def fork_post(base, top_z, r, seed, lean=Vector()):
  """a forked post driven 35 cm in: the stem to the crotch, two short arms either side of the rail (rail along x)"""
  A = FM.Acc(); crotch = base + lean + UP * top_z
  # a cut sapling, not a sawn post: 12 sides, a slight bow and wander, girth swelling unevenly (review 21 Dec: square/sawn)
  pts = curve_pts(base - UP * 0.35, crotch, Vector((0.012, 0.015, 0)) * (1 if seed % 2 else -1), 8, seed)
  rows = taper_tube(A, pts, r, r * 0.82, 12, seed, Vector((1, 0, 0)))
  for i, row in enumerate(rows):
    for v in row: v.co = pts[i] + (v.co - pts[i]) * (1 + 0.07 * noise.noise(v.co * 7 + Vector((seed, 0, 0))))
  for s_ in (-1, 1):
    tip = crotch + Vector((0, s_ * 0.09, 0.2))
    taper_tube(A, FM.line(crotch - UP * 0.04 + Vector((0, s_ * 0.005, 0)), tip, 3), r * 0.7, r * 0.45, 10, seed + 5 + s_, Vector((1, 0, 0)))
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
        f_ = fold * (0.55 + 0.6 * abs(noise.noise(Vector((u * 1.7, v * 1.3, seed + 9))))) * math.sin(2 * math.pi * (u * w / 0.3 + 0.9 * noise.noise(Vector((u * 2, v * 1.2, seed))))) * min(1, abs(s - arc / 2) / 0.25)   # uneven folds (even ones read as foam tubes)
        f_ += 0.02 * noise.noise(Vector((u * 7, v * 9, seed + 3))) * min(1, abs(s - arc / 2) / 0.15)
        f_ *= min(1.0, min(v, 1 - v) / 0.12)   # the rows close in to the tips: folds there folded the sheet over itself (dark dots)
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
    legs = 0.14 * math.exp(-((v - 0.2) / 0.07) ** 2) + 0.13 * math.exp(-((v - 0.82) / 0.065) ** 2)   # leg flaps over >= 4 rows (narrower ones folded the sheet: dark dots)
    hw = max(0.05, body + legs + 0.025 * noise.noise(Vector((v * 9, seed, 1))))
    if v > 0.9: hw = min(hw, 0.08 + 0.2 * (1 - v) * 3)
    c = 0.5 + 0.02 * noise.noise(Vector((v * 3, seed, 2)))
    return c - hw, c + hw
  return shape

def stones_at(pts, name, rmin=0.06, rmax=0.13, gz=None, bed=0.035):
  """rough field stones; gz(x, y) -> the surface they rest on: each is bedded `bed` into it (its bottom below it)"""
  bm = bmesh.new()
  for k, c in enumerate(pts):
    r_ = rnd.uniform(rmin, rmax); g_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_)
    sx, sy, sz = rnd.uniform(1.0, 1.4), rnd.uniform(0.8, 1.2), rnd.uniform(0.55, 0.75); yaw = Matrix.Rotation(rnd.uniform(0, 6.3), 3, 'Z')
    for v in g_['verts']:
      d = v.co.normalized(); q = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) * (1 + 0.18 * noise.noise(d * 1.5 + Vector((k, SEED, 0))) + 0.06 * noise.noise(d * 4 + Vector((0, k, SEED))))
      v.co = Vector((c.x, c.y, 0)) + yaw @ q
    z0 = (gz(c.x, c.y) if gz else c.z) - bed - min(v.co.z for v in g_['verts'])   # its bottom 'bed' under the surface
    for v in g_['verts']: v.co.z += z0
  uv = bm.loops.layers.uv.new('UVMap'); bm.normal_update()
  for f in bm.faces:   # box mapping by the face's main axis: one planar xy map streaked down the stones' sides
    ax = max(range(3), key=lambda i: abs(f.normal[i]))
    for l in f.loops: c_ = l.vert.co; l[uv].uv = [(c_.y * 2.5, c_.z * 2.5), (c_.x * 2.5, c_.z * 2.5), (c_.x * 2.5, c_.y * 2.5)][ax]
  return obj(name, bm, M['fieldstone'])

TW = {'kind': 'item', 'era': 'I', 'sources': 'Poly Haven CC0 scans + baked images; forms from Mesolithic camp reconstructions'}

# ---------------------------------------------------------------- windbreaks
GD = 0.06   # deepest any windbreak part goes below grade (GROUND CONTACT at the top of this file)
def m_hide_flesh(seed=91):
  # flesh side of a scraped, smoked deer hide: dull tan to grey-brown, darker smoke clouds, scraper strokes, dry edges
  n = 512; f = fbm(n, seed); g = fbm(n, seed + 1, 5, 3); scr = streaks(n, seed + 2, 0.05, 24); sm = np.clip(fbm(n, seed + 3, 4, 2) * 2, 0, 1)
  col = np.array((0.15, 0.115, 0.08))[None, None] * (0.78 + 0.3 * f[..., None] + 0.12 * g[..., None] + 0.08 * scr[..., None])
  col = col * (1 - 0.3 * sm[..., None]) + np.array((0.07, 0.06, 0.05))[None, None] * 0.3 * sm[..., None]
  return img_mat('hide flesh side smoked', col, np.clip(0.82 + 0.06 * f - 0.04 * scr, 0.7, 0.95), h=0.5 * f + 0.25 * scr + 0.3 * g, bump=2.5)
def m_hide_hair(seed=95):
  # hair side of a deer hide: short coarse grey-brown hair lying one way, darker tips in waves, a paler belly tone
  n = 512; f = fbm(n, seed); h1 = streaks(n, seed + 1, 0.035, 48); h2 = streaks(n, seed + 2, 0.06, 96); w = fbm(n, seed + 3, 3, 3)
  col = np.array((0.11, 0.085, 0.062))[None, None] * (0.8 + 0.3 * f[..., None] + 0.04 * h1[..., None] + 0.03 * h2[..., None] + 0.2 * w[..., None])
  return img_mat('deer hide hair side', np.clip(col, 0, 1), np.clip(0.86 + 0.05 * h2, 0.75, 0.97), h=0.08 * h2 + 0.5 * f, bump=1.0)   # strong hair streaks read as wood grain
def m_hide_hair_flow(seed=97):
  # hair side of a whole deer hide hung neck-up (uv: u = (X + 0.15) / 1.6 across, v = Z / 1.6 down from the tie line,
  # spine down u ~ 0.5): the hair lies down and out from the spine and swirls at the shoulders and haunches (flow
  # field, line-integral smear of noise in 8 directions), a dark dorsal stripe, paler belly edges, darker tips in
  # waves (review 21 Dec round 2: uniform vertical streaks read as a burlap curtain)
  n = 512; g = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n] / n
  wn = g.random((n, n)).astype(np.float32); f = fbm(n, seed + 1); w2 = fbm(n, seed + 2, 3, 3)
  ang = 1.1 * np.tanh((x - 0.5) * 3) * np.clip(y * 3, 0.3, 1) + 0.9 * w2 + 0.5 * np.exp(-(((x - 0.5) ** 2 - 0.09) / 0.02) ** 2 - ((y - 0.18) / 0.07) ** 2) - 0.5 * np.exp(-(((x - 0.5) ** 2 - 0.09) / 0.02) ** 2 - ((y - 0.78) / 0.08) ** 2)
  sm = []
  for k in range(8):   # smear along 8 directions (0 = straight down the image)
    a = math.pi * k / 8; acc = np.zeros_like(wn)
    for st in range(-5, 6):
      acc += np.roll(np.roll(wn, int(round(st * 1.6 * math.cos(a))), 0), int(round(st * 1.6 * math.sin(a))), 1)
    sm.append(acc / 11)
  q = (ang % math.pi) / (math.pi / 8); i0 = np.floor(q).astype(int) % 8; i1 = (i0 + 1) % 8; fr = q - np.floor(q)
  S = np.stack(sm); lic = np.take_along_axis(S, i0[None], 0)[0] * (1 - fr) + np.take_along_axis(S, i1[None], 0)[0] * fr
  lic = (lic - lic.mean()) / max(1e-4, lic.std())
  spine = np.exp(-((x - 0.5) / 0.06) ** 2) * np.clip(y * 4, 0, 1); belly = np.clip((np.abs(x - 0.5) - 0.25) / 0.2, 0, 1)
  col = np.array((0.105, 0.08, 0.056))[None, None] * (0.85 + 0.12 * lic[..., None] + 0.25 * f[..., None])
  col = col * (1 - 0.45 * spine[..., None]) + np.array((0.17, 0.14, 0.11))[None, None] * 0.6 * belly[..., None] * (1 - 0.4 * spine[..., None])
  return img_mat('deer hide hair flow', np.clip(col, 0, 1), np.clip(0.88 + 0.04 * lic, 0.8, 0.97), h=0.35 * lic + 0.4 * f, bump=1.6)

def hide_outline_poly(w, Hh, seed):
  """a deer hide laid out neck-up, in metres (X across 0..w, Z down from the tie line): neck at the top middle, foreleg
  lobes out at the upper corners, a waist at the flanks, hind-leg lobes at the lower corners, the tail at the bottom;
  ragged edge. Smoothed closed polygon [(X, Z)]."""
  rg = random.Random(seed); j = lambda a: a + rg.uniform(-0.025, 0.025)
  half = [(0.5, -0.03), (0.42, -0.02), (0.34, 0.03), (0.2, 0.03), (0.08, 0.02), (-0.04, 0.05), (-0.1, 0.11), (-0.07, 0.17), (0.02, 0.17),
          (0.06, 0.3), (0.09, 0.45), (0.07, 0.6), (0.02, 0.72), (-0.07, 0.8), (-0.1, 0.9), (-0.04, 0.95), (0.06, 0.92), (0.18, 0.99), (0.36, 1.02), (0.46, 1.03), (0.5, 1.07)]
  L_ = [(j(a), j(b)) for a, b in half[:-1]]; R_ = [(1 - j(a), j(b)) for a, b in half[1:-1]][::-1]
  pts = [(a * w, b * Hh) for a, b in L_ + [half[-1]] + R_]
  out = []
  for i in range(len(pts)):   # Catmull-Rom, 5 per span
    p0, p1, p2, p3 = (np.array(pts[(i + k) % len(pts)]) for k in (-1, 0, 1, 2))
    for t in np.linspace(0, 1, 5, endpoint=False):
      out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
  P_ = np.array(out); c = P_.mean(0); d = P_ - c; nn = np.linalg.norm(d, axis=1, keepdims=True)
  P_ = P_ + d / nn * np.array([[0.012 * noise.noise(Vector((k * 0.4, seed, 2))) + 0.006 * noise.noise(Vector((k * 1.7, seed, 3)))] for k in range(len(P_))])   # ragged
  return P_

def poly_inside(P_, q):
  x, y = q[..., 0], q[..., 1]; ins = np.zeros(x.shape, bool); n = len(P_)
  for i in range(n):
    (x1, y1), (x2, y2) = P_[i], P_[(i + 1) % n]
    c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / np.where(y2 - y1 == 0, 1e-9, y2 - y1) + x1); ins ^= c
  return ins
def poly_closest(P_, q):
  A = P_; B = np.roll(P_, -1, 0); AB = B - A; t = np.clip(((q[None] - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-12), 0, 1)
  C = A + AB * t[:, None]; k = np.argmin(((C - q[None]) ** 2).sum(1)); return C[k], math.sqrt(((C[k] - q) ** 2).sum())

if KIND.startswith('windbreak'):
  HIDE = KIND == 'windbreak_hide'
  LEN = 3.0 + rnd.uniform(-0.15, 0.2); BOW = 0.35; H = 1.3 + rnd.uniform(-0.05, 0.1)
  def P(t):   # t -1..1 along the line; the ends curve toward the camp (-y), the lee side
    x = t * LEN / 2; return Vector((x, -BOW * t * t, 0))
  def T(t):
    d = Vector((LEN / 2, -2 * BOW * t, 0)); return d.normalized()
  def N(t):   # windward normal (+y side)
    d = T(t); return Vector((-d.y, d.x, 0))
  # leaf-litter strip along the foot: a low heap (2-6 cm) of dead leaves and soil caught by the brush, its rim dipping to
  # -GD. Parametrised by t (x) and o = y - P(t).y so gz(x, y) is exact for everything placed on it.
  T0 = 1.18; HW = {-1: 0.6, 1: 0.95 if HIDE else 0.72}
  def lit_w(t, side): return HW[side] * (1 + 0.16 * noise.noise(Vector((t * 3, side * 2.0, SEED + 5))) + 0.12 * noise.noise(Vector((t * 11, side * 2.0, SEED + 8))))   # ragged: tongues of leaves, not a mat edge
  def lit_z(t, o):
    e = min(o + lit_w(t, -1), lit_w(t, 1) - o, (T0 - abs(t)) * LEN / 2)
    s_ = max(0.0, min(1.0, e / 0.5)); s_ = s_ * s_ * (3 - 2 * s_)   # a long low bank (round 2: 0.34 m still read as a mat edge in the hall)
    top = 0.008 + 0.008 * noise.noise(Vector((t * 5, o * 5, SEED + 6))) + 0.022 * math.exp(-(o / 0.25) ** 2) * (0.7 + 0.3 * noise.noise(Vector((t * 2, 0, SEED + 7))))
    return top * s_ - GD * (1 - s_)
  def gz(x, y):
    t = max(-T0, min(T0, x / (LEN / 2))); return lit_z(t, y - P(t).y)
  LB_ = bmesh.new(); luv = LB_.loops.layers.uv.new('UVMap'); lcl = LB_.loops.layers.color.new('Col'); NT_, NO_ = 46, 12; LV_ = {}
  for i in range(NT_ + 1):
    t = -T0 + 2 * T0 * i / NT_; o0, o1 = -lit_w(t, -1), lit_w(t, 1)
    for j in range(NO_ + 1):
      u = j / NO_; o = o0 + (o1 - o0) * (0.5 - 0.5 * math.cos(math.pi * u)); x = P(t).x; y = P(t).y + o
      LV_[i, j] = LB_.verts.new(Vector((x, y, lit_z(t, o))))
  for i in range(NT_):
    for j in range(NO_):
      f = LB_.faces.new((LV_[i, j], LV_[i + 1, j], LV_[i + 1, j + 1], LV_[i, j + 1]))
      for l in f.loops:
        l[luv].uv = (l.vert.co.x / 0.9, l.vert.co.y / 0.9)   # 1.6 m tiles showed the scan's big repeat (cobble-like)
        e_ = max(0.0, min(1.0, (l.vert.co.z + GD) / (GD + 0.006)))   # rim: ragged outline (lit_w) + sinks under the turf in the world
        k_ = min(1.0, (0.86 + 0.14 * e_) * (1 + 0.1 * noise.noise(l.vert.co * 3))); l[lcl] = (k_, k_ * 0.99, k_ * 0.98, 1.0)   # a dark rim read as a shadowed slab edge: only a little toning
  LB_.normal_update()
  if sum(f.normal.z for f in LB_.faces) < 0: bmesh.ops.reverse_faces(LB_, faces=LB_.faces)
  litter = obj('leaf_litter', LB_, FM.vc_mat(m_litter(K.ph('dry_decay_leaves')['d']))); litter['tw_ground'] = 1
  # stakes: forked at each end, straight between, pushed 5-7 cm through the litter into the soil; tops dip toward the ends
  NS = 6; tops = []
  ST = FM.Acc()
  for k in range(NS):
    t = -0.95 + 1.9 * k / (NS - 1); p = P(t); hz = H * (1 - 0.18 * t * t) + rnd.uniform(-0.04, 0.04)
    lean = N(t) * rnd.uniform(-0.04, 0.02); zb = max(gz(p.x, p.y) - 0.065, -GD + 0.004)
    taper_tube(ST, FM.line(p + UP * zb, p + lean + UP * (hz + 0.08), 5), 0.032, 0.024, 9, SEED + k, T(t)); tops.append(p + lean + UP * hz)
  ST.done(obj, 'stakes', M['bark'], root)
  # rail lashed across the stake tops on the windward side (two lengths overlapping at the middle)
  RL = FM.Acc()
  for half_, (a, b) in enumerate(((0, NS // 2 + 1), (NS // 2 - 1, NS))):
    pts = [tops[i] + N(-0.95 + 1.9 * i / (NS - 1)) * 0.055 + UP * (0.006 * half_) for i in range(a, b)]
    ext = [pts[0] - (pts[1] - pts[0]).normalized() * 0.18] + pts + [pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.18]
    dense = []
    for i in range(len(ext) - 1): dense += [ext[i].lerp(ext[i + 1], s / 3) for s in range(3)]
    dense.append(ext[-1]); taper_tube(RL, dense, 0.026, 0.02, 8, SEED + 40 + half_, UP)
  RL.done(obj, 'rail', M['willow'], root)
  # lashings: dull cord coiled round the rail either side of each stake and a turn round the stake above and below it
  # (review 21 Dec round 2: alternately tilted rings read as bright brass zig-zag bands). Shared with the racks: lash_cross.
  LS = FM.Acc()
  for i, tp in enumerate(tops):
    t_ = -0.95 + 1.9 * i / (NS - 1); n_ = N(t_); tt = T(t_); p0 = P(t_)
    sax = (tp + UP * 0.08) - Vector((p0.x, p0.y, gz(p0.x, p0.y) - 0.065))
    rr_ = (0.0256, 0.0238, 0.029, 0.028, 0.0222, 0.0208)[i] if NS == 6 else 0.026   # the rail's girth there (two lengths overlap at stakes 2-3)
    lash_cross(LS, tp, sax, 0.026, tp + n_ * 0.055 + UP * (0.003 if 2 <= i <= 3 else 0), tt, rr_, SEED + 60 + i * 7)
  thong = m_thong(); LS.done(obj, 'lashings', thong, root)
  # brush: branches pushed butt-down 5-8 cm into the ground, leant through the rail
  BR = FM.Acc(); TW_ = FM.Acc(); LV = FM.Acc(colour=True)
  nb = 34 if HIDE else 55   # 58 -> 55: room for the coiled lashings in the 16k budget
  HSPAN = ((-0.92, -0.05), (0.08, 0.9))
  def on_hide(x, y, z=1.0):   # inside a hide span where the hide hangs (windward fall + flap on the ground, and the neck flap high on the lee side): no brush through it
    t = x / (LEN / 2); dy = y - P(max(-1, min(1, t))).y
    return HIDE and any(a - 0.06 <= t <= b + 0.06 for a, b in HSPAN) and (dy > 0.02 or (dy > -0.12 and z > 0.5))
  def leaf(p, d1, d2, L_, W_, ground=False):
    # a diamond card folded on its midrib (two triangles, stalk -> tip), the halves curled up 15-55 deg, tinted from
    # orange-brown to grey-brown (review 21 Dec round 2: flat hard-edged single-tint cards read as paper cut-outs)
    W_ = W_ * 1.5; nrm = d1.cross(d2).normalized(); fo = rnd.uniform(0.25, 0.95) * W_ / 2
    st, tp_ = LV.bm.verts.new(p - d1 * L_ / 2), LV.bm.verts.new(p + d1 * L_ / 2 + nrm * rnd.uniform(-0.15, 0.25) * L_)
    lf = LV.bm.verts.new(p - d2 * W_ / 2 * 0.9 + nrm * fo); rt = LV.bm.verts.new(p + d2 * W_ / 2 * 0.9 + nrm * fo * rnd.uniform(0.6, 1.2))
    k_ = rnd.uniform(0.6, 1.1); g_ = rnd.random()   # g_: 0 orange-brown .. 1 grey-brown
    cc_ = (k_ * (1 - 0.22 * g_), k_ * (0.9 - 0.12 * g_), k_ * (0.8 + 0.02 * g_), 1.0)   # less red toward grey-brown, never greener
    if ground:   # lying on the litter: settle the folded leaf so its lowest corner touches the surface (qa/grounded)
      dz_ = min(v.co.z - gz(v.co.x, v.co.y) for v in (st, tp_, lf, rt)) - 0.003
      for v in (st, tp_, lf, rt): v.co.z -= dz_
    for tri, uvs_ in (((st, lf, tp_), ((0.5, 0.0), (0.0, 0.5), (0.5, 1.0))), ((st, tp_, rt), ((0.5, 0.0), (0.5, 1.0), (1.0, 0.5)))):
      f = LV.bm.faces.new(tri)   # one face each: the glTF material is double-sided
      for l, uu in zip(f.loops, uvs_): l[LV.uv].uv = uu; l[LV.col] = cc_
  def leaf_clump(c, r, nleaf, seed):
    # dead leaves still on a twig end: each leaf's stalk end AT the twig (they hang from it, not around it)
    if on_hide(c.x, c.y, c.z): return
    for k in range(nleaf):
      a = rnd.uniform(0, 2 * math.pi); b = rnd.uniform(-1.2, 0.6); L_ = rnd.uniform(0.06, 0.1); W_ = L_ * 0.5
      d1 = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); d2 = d1.cross(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 1)).normalized()).normalized()
      leaf(c + d1 * (L_ / 2 - 0.004), d1, d2, L_, W_)   # stalk end inside the twig (the folded card touches it only there)
  def leaf_drift(c, r, nleaf):
    # dead leaves lying on the litter: nearly flat, the lowest corner on the surface, a few stacked
    for k in range(nleaf):
      p = c + Vector((rnd.gauss(0, r), rnd.gauss(0, r * 0.6), 0))
      if on_hide(p.x, p.y): continue
      a = rnd.uniform(0, 2 * math.pi); b = rnd.uniform(-0.25, 0.25); L_ = rnd.uniform(0.06, 0.1); W_ = L_ * 0.5
      d1 = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); d2 = Vector((-math.sin(a), math.cos(a), 0)) * math.cos(rnd.uniform(-0.3, 0.3)) + UP * rnd.uniform(-0.15, 0.15)
      d2 = d2.normalized()
      if d1.cross(d2).z < 0: d2 = -d2   # face up: down-facing stacked leaves read as coplanar overlaps (qa/coincident)
      zc = max(gz(*(p - d1 * L_ / 2).xy), gz(*(p + d1 * L_ / 2).xy), gz(p.x, p.y)) + 0.003 + abs(math.sin(b)) * L_ / 2 + abs(d2.z) * W_ * 0.75 + 0.004 * (k % 4)
      leaf(Vector((p.x, p.y, zc)), d1, d2, L_, W_, ground=True)
  for b in range(nb):
    # each branch stands butt-down on one side of the line and leans across it and along it, so neighbours cross
    # in X's (real brush walls are a tangle, not a fence); the crown splays out above the rail. With hides hung on the
    # windward face, the brush stands on the lee side and leans on the rail from there.
    t = rnd.uniform(-1.0, 1.0); p = P(t); side = -1 if HIDE else rnd.choice((-1, 1)); n_ = N(t)
    foot = p + n_ * side * rnd.uniform(0.06, 0.28)
    hz = H * (1 - 0.18 * t * t) * rnd.uniform(0.7, 1.25)
    along = T(t) * rnd.choice((-1, 1)) * rnd.uniform(0.15, 0.7)
    tip = p + n_ * (rnd.uniform(-0.12, 0.0) if HIDE else -side * rnd.uniform(0.1, 0.35)) + along + UP * hz
    r0 = rnd.uniform(0.012, 0.028)
    fz = max(gz(foot.x, foot.y) - rnd.uniform(0.05, 0.08), -GD + 0.03)   # butt 5-8 cm under the litter top
    pts = curve_pts(Vector((foot.x, foot.y, fz)), tip, n_ * side * rnd.uniform(0.02, 0.1) + UP * rnd.uniform(-0.05, 0.08), 4, SEED * 100 + b)
    taper_tube(BR, pts, r0, r0 * 0.3, 5, SEED * 100 + b, T(t))
    for s in range(rnd.randint(3, 5)):   # side twigs from the upper part, each with a few twiglets and its dead leaves
      tt_ = rnd.uniform(0.35, 0.95); i0 = min(int(tt_ * (len(pts) - 1)), len(pts) - 2); c = pts[i0].lerp(pts[i0 + 1], rnd.random())
      d = (T(t) * rnd.uniform(-1, 1) + n_ * (rnd.uniform(-0.8, -0.1) if HIDE else rnd.uniform(-0.8, 0.8)) + UP * rnd.uniform(0.1, 1.0)).normalized(); L_ = rnd.uniform(0.15, 0.45)
      tw_pts = curve_pts(c, c + d * L_, Vector((0, 0, -0.04)), 2, b * 10 + s)
      if on_hide(tw_pts[-1].x, tw_pts[-1].y + 0.04, tw_pts[-1].z) or on_hide(c.x, c.y + 0.04, c.z): continue
      taper_tube(TW_, tw_pts, r0 * 0.45, 0.0025, 3, b * 10 + s, d.cross(UP) if abs(d.z) < 0.95 else Vector((1, 0, 0)))
      for q_ in range(rnd.randint(0, 2)):
        c2 = tw_pts[1]; d2 = (d + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(-0.2, 0.6)))).normalized(); e2 = c2 + d2 * L_ * rnd.uniform(0.3, 0.6)
        if on_hide(e2.x, e2.y + 0.04, e2.z): continue
        taper_tube(TW_, [c2, e2], 0.003, 0.0015, 3, b * 31 + s * 7 + q_, d2.cross(UP) if abs(d2.z) < 0.95 else Vector((1, 0, 0)))
        if rnd.random() < (0.3 if HIDE else 0.5): leaf_clump(e2, 0.05, rnd.randint(3, 5), b * 10 + s)
      if rnd.random() < (0.35 if HIDE else 0.6): leaf_clump(tw_pts[-1], 0.06, rnd.randint(4, 6), b * 10 + s)
  # branches laid along the foot on the litter (lee side only where hides lie on the windward side)
  for b in range(14 if HIDE else 20):
    t = rnd.uniform(-0.95, 0.95); side = -1 if HIDE else rnd.choice((-1, 1)); n_ = N(t); p = P(t) + n_ * side * rnd.uniform(0.12, 0.3)
    L_ = rnd.uniform(0.6, 1.1); d = (T(t) + n_ * rnd.uniform(-0.2, 0.2)).normalized()
    r0 = rnd.uniform(0.012, 0.026); a, b_ = p - d * L_ / 2, p + d * L_ / 2
    a.z = gz(a.x, a.y) + r0 * 0.5; b_.z = gz(b_.x, b_.y) + r0 * 0.5 + rnd.uniform(0.0, 0.04)   # lying in the litter, one end up on the heap
    mid = (a + b_) / 2; mid.z = max(mid.z, gz(mid.x, mid.y) + r0 * 0.5)
    taper_tube(BR, [a, mid, b_], r0, r0 * 0.4, 5, 900 + b, UP)
    if rnd.random() < 0.5: leaf_clump(b_, 0.08, rnd.randint(4, 7), 900 + b)
  # dry leaves drifted on the litter against the foot, mostly windward
  for b in range(30):
    t = rnd.uniform(-1.0, 1.0); w_ = rnd.random() < 0.7; c = P(t) + Vector((0, (rnd.uniform(0.08, 0.4) if w_ else -rnd.uniform(0.08, 0.3)), 0))
    leaf_drift(c, 0.1, 9)
  BR.done(obj, 'brush_branches', M['bark'], root); TW_.done(obj, 'brush_twigs', M['bark'], root)
  lv = LV.done(obj, 'dry_leaves', FM.vc_mat(m_leaf()), root)
  stone_pts = []; hide_top = None
  if HIDE:
    # whole deer hides hung neck-up on the windward face of the rail, tied through holes at the neck and both
    # shoulders (review 21 Dec round 2: rectangular sheets folded over the rail read as cloth curtains). Real outline
    # (neck, foreleg and hind-leg lobes, waist, tail; ragged) cut from a grid and its rim snapped onto the outline;
    # 9 mm thick with a rim band (thick dried edges), sagging unevenly between the ties, bellied by the wind, uneven
    # vertical folds; the rump and hind legs reach the litter and lie on it, where stones hold them.
    HF = m_hide_flesh(); HH = FM.vc_mat(m_hide_hair_flow()); flat = []; TIES = FM.Acc()
    TX = [tp.x for tp in tops]; TZ = [tp.z for tp in tops]
    def rail_z(x): return float(np.interp(x, TX, TZ))
    for hk, (t0, t1) in enumerate(HSPAN):
      xa, xb = P(t0).x, P(t1).x; w = xb - xa; rg = random.Random(SEED * 10 + hk)
      ztie = rail_z((xa + xb) / 2); Hh = ztie + 0.1   # long enough that rump and hind legs lie ~10 cm onto the litter
      PO = hide_outline_poly(w, Hh, SEED * 10 + hk)
      ties = [w * 0.5 + rg.uniform(-0.03, 0.03), w * 0.18 + rg.uniform(-0.03, 0.03), w * 0.82 + rg.uniform(-0.03, 0.03)]
      sags = {k: rg.uniform(0.03, 0.07) for k in range(4)}
      def sag(X):
        tl = sorted(ties); edges = [PO[:, 0].min()] + tl + [PO[:, 0].max()]
        for k in range(len(edges) - 1):
          a_, b_ = edges[k], edges[k + 1]
          if a_ <= X <= b_:
            u = (X - a_) / max(1e-6, b_ - a_)
            if k == 0: return sags[0] * (1 - u) ** 1.5   # the free corner droops
            if k == len(edges) - 2: return sags[3] * u ** 1.5
            return sags[k] * math.sin(math.pi * u) ** 1.2
        return 0.0
      fph = rg.uniform(0, 6)
      def pos(X, Z, layer):
        x = xa + X; t_ = max(-1, min(1, x / (LEN / 2))); yb = P(t_).y + 0.094 + 0.022 * hk   # the second hide overlaps the first in front (no coplanar overlap)
        sv = sag(X) * max(0.0, 1 - Z / 0.6); z = rail_z(x) - Z - sv
        fz = min(1.0, max(0.0, Z / 0.35))
        fo = (0.028 * math.sin(2 * math.pi * (X / 0.31 + 0.5 * noise.noise(Vector((X * 2, Z * 1.5, fph))))) * (0.4 + 0.6 * abs(noise.noise(Vector((X * 1.3, Z, fph + 3))))) + 0.012 * noise.noise(Vector((X * 6, Z * 5, fph + 5)))) * fz
        bel = 0.035 * math.sin(math.pi * min(1.0, max(0.0, X / w))) * math.sin(math.pi * min(1.0, Z / max(0.3, ztie - 0.1)))
        y = yb + 0.03 * Z + fo + bel - (0.009 if layer else 0.0)
        g = gz(x, y) + 0.016
        if z < g:   # on the litter: what is left lies down outward, rumpled
          ex = g - z; y += ex * 0.95; g = gz(x, y) + 0.016 + 0.008 * (0.5 + 0.5 * noise.noise(Vector((X * 7, Z * 7, fph))))
          z = g - (0.007 if layer else 0.0)
        return Vector((x, y, z))
      st_ = 0.055; xs_ = np.arange(PO[:, 0].min() - st_, PO[:, 0].max() + st_, st_); zs_ = np.arange(PO[:, 1].min() - st_, PO[:, 1].max() + st_, st_)
      NXg, NZg = len(xs_), len(zs_)
      cen = np.stack(np.meshgrid((xs_[:-1] + xs_[1:]) / 2, (zs_[:-1] + zs_[1:]) / 2, indexing='ij'), -1)
      keep = poly_inside(PO, cen)
      use = {}
      for i in range(NXg - 1):
        for j in range(NZg - 1):
          if keep[i, j]:
            for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): use[q] = use.get(q, 0) + 1
      ecount = {}
      for i in range(NXg - 1):
        for j in range(NZg - 1):
          if keep[i, j]:
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            for k in range(4):
              e = tuple(sorted((q[k], q[(k + 1) % 4]))); ecount[e] = ecount.get(e, 0) + 1
      bedges = [e for e, c in ecount.items() if c == 1]; bverts = {v for e in bedges for v in e}
      XZ = {}
      for q in use:
        X, Z = xs_[q[0]], zs_[q[1]]
        if q in bverts:
          c, d = poly_closest(PO, np.array((X, Z)))
          if d < 0.8 * st_: X, Z = float(c[0]), float(c[1])
        XZ[q] = (X, Z)
      dist_e = {q: min(1.0, poly_closest(PO, np.array(XZ[q]))[1] / 0.12) for q in use}   # 0 at the edge .. 1 inside
      bms = []
      for layer in (0, 1):
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); cl_ = bm.loops.layers.color.new('Col'); V = {q: bm.verts.new(pos(*XZ[q], layer)) for q in use}
        for i in range(NXg - 1):
          for j in range(NZg - 1):
            if not keep[i, j]: continue
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if layer: q = q[::-1]
            try: f = bm.faces.new([V[k] for k in q])
            except ValueError: continue
            for l, k in zip(f.loops, q):
              X, Z = XZ[k]; l[uvl].uv = ((X + 0.15) / 1.6, 1 - Z / 1.6)
              m_ = (0.62 + 0.38 * dist_e[k]) * (1 + 0.15 * noise.noise(Vector((X * 2.5, Z * 2.5, fph + 11))))   # dried, darker rim
              m_ = min(1.0, m_); l[cl_] = (m_, m_ * 0.97, m_ * 0.93, 1.0)
        if layer == 0:   # the rim band: the hide's cut edge, 9 mm thick, between the two layers
          for a_, b_ in bedges:
            pa0, pb0, pa1, pb1 = pos(*XZ[a_], 0), pos(*XZ[b_], 0), pos(*XZ[a_], 1), pos(*XZ[b_], 1)
            try: f = bm.faces.new([bm.verts.new(p_) for p_ in (pa0, pb0, pb1, pa1)])
            except ValueError: continue
            for l, (X, Z) in zip(f.loops, (XZ[a_], XZ[b_], XZ[b_], XZ[a_])): l[uvl].uv = ((X + 0.15) / 1.6, 1 - Z / 1.6); l[cl_] = (0.45, 0.42, 0.38, 1.0)
        bm.normal_update(); ny = sum(f.normal.y * f.calc_area() for f in bm.faces)
        if (layer == 0 and ny < 0) or (layer == 1 and ny > 0): bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bms.append(bm)
      for q in use:
        p_ = pos(*XZ[q], 0)
        if p_.z < gz(p_.x, p_.y) + 0.03: flat.append(p_)
      obj('hide_%d_hair' % hk, bms[0], HH); obj('hide_%d_flesh' % hk, bms[1], HF)
      for X in ties:   # rawhide tie through a hole in the hide edge, round the rail
        x = xa + X; t_ = max(-1, min(1, x / (LEN / 2))); yr = P(t_).y + 0.055; zr_ = rail_z(x); yh = P(t_).y + 0.094 + 0.022 * hk; rr_ = 0.027
        cy = (yr + yh) / 2; ay = (yh - yr) / 2 + rr_ + 0.007; az = rr_ + 0.01
        ring = [Vector((x, cy + ay * math.cos(a), zr_ - sag(X) * 0.0 + az * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 13)]
        FM.tube(TIES, ring, FM.sec_round(0.0042, 5), Vector((1, 0, 0)), seed=SEED + 90 + hk * 5, cap=False)
      for x_ in np.linspace(xa + 0.15, xb - 0.15, 4):
        ys = [q.y for q in flat if abs(q.x - x_) < 0.07]
        if ys and rg.random() < 0.85: stone_pts.append(Vector((x_ + rnd.uniform(-0.04, 0.04), (min(ys) + max(ys)) / 2 + 0.02, 0)))
    TIES.done(obj, 'hide_ties', m_thong(), root)
    hide_top = lambda x, y: gz(x, y) + 0.022
  else:
    for k in range(5):
      t = rnd.uniform(-0.9, 0.9); stone_pts.append(P(t) + Vector((0, rnd.uniform(0.28, 0.42), 0)))
  stones_at(stone_pts, 'weight_stones', 0.06, 0.11, gz=hide_top or gz, bed=0.012 if HIDE else 0.035)
  for o in list(root.children):   # nothing deeper than GD below grade, whatever a part's maths did (the litter rim IS -GD)
    if o.type == 'MESH' and o.name != 'leaf_litter':
      for v in o.data.vertices: v.co.z = max(v.co.z, -GD + 0.002)
  # use points: the lee side is where people sit out of the wind
  for k, t in enumerate((-0.5, 0.0, 0.5)):
    K.marker('use_shelter_%d' % k, P(t) - N(t) * 0.7, 'shelter', {'from_wind': [0, 1], 'height': round(H, 2)})
  TW.update(type='windbreak', variant='hide' if HIDE else 'brush', length_m=round(LEN, 2), height_m=round(H, 2), front=[0, -1],
            bedded_m=GD, area_m=[round(LEN + 0.4, 2), 1.2], ground_contact='leaf-litter strip, rim at -%.2f m' % GD,
            materials=['bark_brown_01', 'bark_willow', 'dry_decay_leaves', 'rock_boulder_dry'] + (['hide (baked)'] if HIDE else []))

# ---------------------------------------------------------------- drying racks
if KIND.startswith('drying_rack'):
  FISH = KIND == 'drying_rack_fish'
  SPAN = 2.0 + rnd.uniform(-0.1, 0.1); HZ = 1.65 + rnd.uniform(-0.05, 0.08); RP = 0.03
  posts = FM.Acc(); LEANS = {}
  for s_ in (-1, 1):
    LEANS[s_] = Vector((s_ * 0.03, rnd.uniform(-0.02, 0.02), 0))
    a = fork_post(Vector((s_ * SPAN / 2, 0, 0)), HZ, 0.045, SEED + 3 + s_, LEANS[s_])
    merge(posts.bm, a.bm)
  posts.done(obj, 'posts', M['bark'], root)
  zt = HZ + RP - 0.01
  # the top pole is a peeled sapling (review 21 Dec round 2: a straight glossy pale-gold rod read as a brass curtain
  # rod): bowed ~2.5 cm sideways and sagging ~2 cm between the forks, tapering 1.1 RP -> 0.85 RP, knots, snapped ends.
  # Everything hung on it is built on the straight line (x, 0, zt) and moved onto the real pole after (bend_top).
  PX0, PX1 = -SPAN / 2 - 0.3, SPAN / 2 + 0.25; BY, BZ = 0.035 * rnd.choice((-1, 1)), 0.022
  def top_off(x):
    t = max(0.0, min(1.0, (x - PX0) / (PX1 - PX0))); return Vector((0, BY * math.sin(math.pi * t), -BZ * math.sin(math.pi * t) + 0.004 * noise.noise(Vector((t * 4, SEED, 9)))))
  def top_r(x):
    t = max(0.0, min(1.0, (x - PX0) / (PX1 - PX0))); return RP * (1.1 - 0.25 * t)
  poles = FM.Acc(); NPP = 26
  tpts = [Vector((PX0 + (PX1 - PX0) * k / NPP, 0, zt)) + top_off(PX0 + (PX1 - PX0) * k / NPP) for k in range(NPP + 1)]
  nat_pole(poles, tpts, RP * 1.1, RP * 0.85, 10, SEED + 7, UP, knots=3)
  # lower pole: lashed across the posts at 1.05 m on the front (-y) side; a thinner peeled sapling, its own small bow
  zl = 1.05; yl = -0.05 - 0.022
  lpts = [Vector((-SPAN / 2 - 0.17 + (SPAN + 0.32) * k / 18, yl - 0.008 * math.sin(math.pi * k / 18), zl - 0.008 * math.sin(math.pi * k / 18))) for k in range(19)]
  nat_pole(poles, lpts, 0.023, 0.019, 9, SEED + 8, UP, knots=2)
  poles.done(obj, 'poles', M['peeled'], root)
  LS = FM.Acc()
  for s_ in (-1, 1):   # lashed with cord coils (round dull cord, see lash_cross), not loose loops
    b0 = Vector((s_ * SPAN / 2, 0, -0.35)); cr = Vector((s_ * SPAN / 2, 0, 0)) + LEANS[s_] + UP * HZ; f_ = (zl + 0.35) / (HZ + 0.35)
    S = b0.lerp(cr, f_); xs = S.x; R = Vector((xs, yl - 0.008 * math.sin(math.pi * (xs + SPAN / 2 + 0.17) / (SPAN + 0.32)), zl))
    lash_cross(LS, S, (cr - b0), 0.045 * (1 - 0.18 * f_) * 1.1, R, Vector((1, 0, 0)), 0.022, SEED + 70 + 10 * s_)
  thong = m_thong(); LS.done(obj, 'lashings', thong, root)
  meat = [m_meat(0), m_meat(1, (0.075, 0.03, 0.016)), m_meat(2, (0.05, 0.03, 0.022))]
  def strips(x0, x1, n, zp, rp, yc, name, mat, wmin=0.035, wmax=0.055):
    bms = [bmesh.new() for _ in mat] if isinstance(mat, list) else bmesh.new()
    for i in range(n):
      x = x0 + (x1 - x0) * (i + 0.5) / n + rnd.uniform(-0.02, 0.02); w = rnd.uniform(wmin * 0.8, wmax * 1.3)
      la, lb = rnd.uniform(0.12, 0.4), rnd.uniform(0.1, 0.4)
      tp = rnd.uniform(0.2, 0.4)
      shape = lambda v, tp=tp: (tp * max(0, 1 - min(v, 1 - v) / 0.06), 1 - tp * max(0, 1 - min(v, 1 - v) / 0.06))   # torn, narrowing ends
      o_, i_ = drape(x - w / 2, w, zp, rp, la, lb, shape, 2, 14, SEED * 31 + i, lean=rnd.uniform(0.02, 0.09), fold=rnd.uniform(0.005, 0.015), t=0.005, yc=yc)
      tw_ = rnd.uniform(-0.6, 0.6); ou, ov = rnd.random(), rnd.random(); tgt = bms[i % len(bms)] if isinstance(bms, list) else bms
      for b_ in (o_, i_):
        uvl = b_.loops.layers.uv.active
        for v in b_.verts:   # a twist down each fall (dried strips curl), growing away from the pole
          dz = max(0.0, zp - v.co.z); a_ = tw_ * dz / 0.3; dx_ = v.co.x - x; dy_ = v.co.y - yc
          if dz > 0.02: v.co.x = x + dx_ * math.cos(a_); v.co.y = v.co.y + dx_ * math.sin(a_) * 0.6
        for f_ in b_.faces:
          for l in f_.loops: l[uvl].uv = (l[uvl].uv[0] + ou, l[uvl].uv[1] + ov)   # each strip its own piece of the image
        merge(tgt, b_)
    return [obj(name + ('_%d' % k if k else ''), b, m) for k, (b, m) in enumerate(zip(bms, mat))] if isinstance(bms, list) else obj(name, bms, mat)
  if not FISH:
    # a hide folded over the top pole, hair side out on the front fall
    inside = hide_outline(SEED * 7); w = 1.25; x0 = -0.95 + rnd.uniform(-0.05, 0.05)
    bo, bi = drape(x0, w, zt, RP, 0.85, 0.75, inside, 16, 44, SEED + 1, lean=0.03, fold=0.045, mottle=0.35)   # (22 x 60 folded the sheet over itself: pale squares)
    obj('hide_hair', bo, FM.vc_mat(m_hide_hair())); obj('hide_flesh', bi, FM.vc_mat(m_hide_flesh()))   # baked, seamless (the tinted scan with breakup showed pale seam triangles)
    strips(x0 + w + 0.08, SPAN / 2 - 0.08, 4, zt, RP, 0.0, 'meat_strips_top', meat)
    strips(-SPAN / 2 + 0.1, SPAN / 2 - 0.1, 11, zl, 0.022, yl, 'meat_strips', meat)
  else:
    fs, ff = m_fish(), m_flesh()
    # split fish hung by the tail over the top pole: each fish opened along the back into two halves joined at the
    # tail, the tail laid over the pole, a half hanging each side with its cut face out and its skin to the pole
    FO, FI = bmesh.new(), bmesh.new(); TIE = FM.Acc()
    for i in range(6):
      x = -SPAN / 2 + 0.22 + i * (SPAN - 0.44) / 5 + rnd.uniform(-0.03, 0.03); k_ = rnd.uniform(0.8, 1.15)
      L = 0.4 * k_ * rnd.uniform(0.85, 1.15); wmax = 0.11 * k_ * rnd.uniform(0.75, 1.25); tw_ = rnd.uniform(-0.25, 0.25)
      def tail(v):   # forked tail fin over the pole, widest at the pole top
        d = abs(v - 0.5) * 2; hw = 0.5 - 0.3 * d - 0.12 * math.exp(-((v - 0.5) / 0.08) ** 2)
        return 0.5 - hw, 0.5 + hw
      to, ti = drape(x - 0.022 * k_, 0.044 * k_, zt, RP, 0.035, 0.035, tail, 3, 8, SEED * 53 + i, lean=0.0, fold=0.002, t=0.004)   # the tail wrist only (a 14 cm wrap read as a metal collar)
      merge(FI, to); merge(FI, ti)
      fin = bmesh.new(); fuv = fin.loops.layers.uv.new('UVMap'); zb = zt + RP + 0.003; fw = 0.022 * k_; fh = 0.06 * k_   # the forked tail fin standing up off the pole
      P5 = [(x - fw, zb), (x + fw, zb), (x + 2.1 * fw, zb + fh), (x + 0.15 * fw, zb + fh * 0.55), (x - 1.9 * fw, zb + fh * 0.95)]
      fv = [fin.verts.new(Vector((px, 0.001 * math.sin(px * 90), pz))) for px, pz in P5]
      for q in (fv,):   # one face: exported double-sided
        f = fin.faces.new(q)
        for l in f.loops: l[fuv].uv = ((l.vert.co.x - x) / 0.1 + 0.2, 0.02 + (l.vert.co.z - zb) / 0.4)
      merge(FI, fin)
      for w_ in range(3):   # tied to the pole with twisted grass cord, wrapped over the tail wrist
        xc = x + (w_ - 1) * 0.011 * k_; tl = 0.25 if w_ % 2 else -0.25
        ring = [Vector((xc + math.cos(a) * tl * 0.02, math.sin(a) * (RP + 0.011), zt + math.cos(a) * (RP + 0.011))) for a in np.linspace(0, 2 * math.pi, 11)]
        FM.tube(TIE, ring, FM.sec_round(0.0028, 4), Vector((1, 0, 0)), seed=SEED + 400 + i * 3 + w_, cap=False)
      for side in (-1, 1):   # a pair tied tail to tail over the pole, one each side, hanging back to back below it
        top = Vector((x, 0, zt - 0.03)); Dm = wmax * 0.95
        hang = lambda s_, side=side, Dm=Dm: side * (RP * max(0.0, 1 - s_ * 0.4 / 0.07) * 0.9 + 0.42 * Dm * 0.5 * min(1.0, 0.3 + s_ * 1.6) + 0.006)
        bs, bf = fish_body(top, side, L * rnd.uniform(0.95, 1.05), Dm, SEED * 61 + i * 2 + side, tw_ + rnd.uniform(-0.1, 0.1), rnd.choice((-1, 1)), hang)
        merge(FO, bf); merge(FI, bs)
    obj('fish_flesh', FO, ff); obj('fish_skin', FI, fs)
    TIE.done(obj, 'fish_ties', m_thong(), root)   # same dull cord as the lashings (the pale grass cord read gold: qa/camp_gate)
    strips(-SPAN / 2 + 0.1, SPAN / 2 - 0.1, 10, zl, 0.022, yl, 'meat_strips', meat)
    # (review 21 Dec: the leant hide-stretching frame read as a second ladder with rungs and its foot floated: removed;
    # the fish rack carries fish and meat only)
  for o in list(root.children):   # bend_top: what hangs on the top pole follows its bow, sag and taper
    if o.type == 'MESH' and o.name.startswith(('hide_hair', 'hide_flesh', 'meat_strips_top', 'fish_flesh', 'fish_skin', 'fish_ties')):
      for v in o.data.vertices:
        c = v.co; d = Vector((0, c.y, c.z - zt)); dl = d.length
        if dl < RP + 0.035 and dl > 1e-6: c += d / dl * (top_r(c.x) - RP)
        c += top_off(c.x)
  K.marker('use_hang', Vector((0, 0, zt + 0.03)), 'hang', {'bar_m': round(SPAN, 2), 'load_kg': 25})
  K.marker('use_hang_low', Vector((0, yl, zl + 0.03)), 'hang', {'bar_m': round(SPAN, 2), 'load_kg': 15})
  TW.update(type='drying_rack', variant='fish' if FISH else 'hide', span_m=round(SPAN, 2), height_m=round(HZ, 2), front=[0, -1],
            planted_m=0.35, bedded_m=0.35, area_m=[round(SPAN + 0.6, 2), 0.9],
            contents=['gutted smoked fish', 'dried meat strips'] if FISH else ['deer hide', 'dried meat strips'],
            materials=['bark_brown_01', 'bark_willow', 'rough_wood', 'leather_white', 'curly_teddy_natural'])

# ---------------------------------------------------------------- cold hearth (the campfire effect does not pass yet:
# the camp's hearth is between fires: raked ash, charcoal, burnt-back log ends, a ring of sooted cobbles on scorched earth)
# stone_fire_pit (review 21 Dec): the shipped scan was one ring mesh on a convex earth plug resting on one point, a black
# tyre from the phone. It is now this hearth: individual cobbles of mixed size bedded 3-5 cm, pale wood ash and charcoal
# inside, scorched earth whose rim dips to the stones' depth (so a viewer that stands the glb on its lowest point shows
# no gap). The game must place it like any resting item (no extra sink).
if KIND in ('hearth_cold', 'stone_fire_pit'):
  HD = 0.05   # deepest point below grade: the deepest stone bed; the scorched rim dips to it
  SFP = KIND == 'stone_fire_pit'; RIM0 = 1.1 if SFP else 0.64; DIP0 = 0.45 if SFP else 0.75   # a long low bank (a short one read as a platform)   # the pit's scorched/trodden earth reaches past the log ends (they rest on it)
  def rim_r(a):   # the scorched/trodden patch's edge: ragged (review 21 Dec round 2: a perfect circle read as a pasted mat)
    q = Vector((math.cos(a), math.sin(a), 0))
    if not SFP: return RIM0 + 0.08 * noise.noise(q * 2 + Vector((0, 0, SEED + 1)))
    return RIM0 * (1 + 0.07 * noise.noise(q * 2 + Vector((0, 0, SEED + 1))) + 0.09 * noise.noise(q * 3.5 + Vector((0, 0, SEED + 2))) + 0.04 * noise.noise(q * 8 + Vector((0, 0, SEED + 3))))
  PIT = 0.47   # SFP: the fire was laid in a shallow scoop: the earth inside the ring dishes down to -3 cm (the ash lies IN it)
  def pit_dip(r): t = max(0.0, 1 - r / PIT); return -0.03 * t * t * (3 - 2 * t) if SFP else 0.0
  def scorch_z(x, y):
    a = math.atan2(y, x); rim = rim_r(a); t = min(1.0, math.hypot(x, y) / rim) ** (1 / 0.9)
    return max(0.004 - 0.012 * t ** 3 - (HD - 0.008) * max(0.0, (t - DIP0) / (1 - DIP0)) ** 1.5 + pit_dip(math.hypot(x, y)), -HD)
  def m_ash():
    n = 512; f = fbm(n, 61); g = fbm(n, 62, 4, 16)
    fleck = np.clip(fbm(n, 63, 3, 40) * 4 - (2.0 if SFP else 2.3), 0, 1)   # charcoal crumbs through the ash
    if SFP: fleck = np.maximum(fleck, 0.7 * np.clip(fbm(n, 64, 3, 5) * 3 - 1.4, 0, 1))   # burnt-out patches: one even grey read as a plate
    col = np.array((0.072, 0.068, 0.063))[None, None] * (0.65 + 0.45 * f[..., None] + 0.25 * g[..., None])   # wood ash: mid grey (very dark read as a tyre, pale grey as snow)
    col = col * (1 - 0.55 * fleck[..., None])
    return img_mat('wood ash', col, 0.92 - 0.05 * fleck, h=g * 0.5 + f * 0.5 - fleck * 0.3, bump=1.5)
  def m_char():
    n = 256; f = fbm(n, 71); y, x = np.mgrid[0:n, 0:n] / n
    crack = np.exp(-(np.abs(np.sin(math.pi * (x * 18 + 0.6 * fbm(n, 72, 3, 3)))) / 0.12) ** 2) + np.exp(-(np.abs(np.sin(math.pi * (y * 9 + 0.5 * fbm(n, 73, 3, 3)))) / 0.1) ** 2)
    col = np.array((0.028, 0.026, 0.025))[None, None] * (0.8 + 0.4 * f[..., None]) * (1 - 0.6 * np.clip(crack, 0, 1)[..., None]) + np.array((0.03, 0.03, 0.03))[None, None] * np.clip(fbm(n, 74, 3, 8) * 3 - 1.2, 0, 1)[..., None]
    return img_mat('charcoal', col, 0.75 + 0.1 * f, h=-np.clip(crack, 0, 1) + 0.3 * f, bump=2.5)
  ash, char = m_ash(), m_char()
  scorch = FM.vc_mat(K.mat('scorched_ground', 'burned_ground_01'))
  if KIND == 'stone_fire_pit': scorch = FM.vc_mat(K.tint(K.mat('trodden_soil', 'forest_ground_04'), (0.6, 0.55, 0.5)))   # trodden soil, darkened toward the ring by vertex colour (the burned_ground scan read as a pale plate)
  RA, RR = 0.38, 0.56
  # scorched earth: a disc out to ~0.9 m, darkest at the ring, its rim dipping under the terrain on a ragged line
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.color.new('Col'); NA, NRr = (64, 18) if SFP else (48, 8); V = {}
  for i in range(NA):
    a = 2 * math.pi * i / NA; rim = rim_r(a)
    for j in range(NRr + 1):
      r = rim * (j / NRr) ** 0.9; zz = 0.004 - 0.012 * (j / NRr) ** 3 - (HD - 0.008) * max(0.0, (j / NRr - DIP0) / (1 - DIP0)) ** 1.5 + 0.003 * noise.noise(Vector((math.cos(a) * r * 6, math.sin(a) * r * 6, SEED))) + pit_dip(r)
      V[i, j] = bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, max(zz, -HD) if j else 0.004)))
  for i in range(NA):
    for j in range(NRr):
      q = (V[i, j], V[(i + 1) % NA, j], V[(i + 1) % NA, j + 1], V[i, j + 1])
      if j == 0: q = (V[i, 0], V[(i + 1) % NA, 1], V[i, 1])
      try: f = bm.faces.new(q)
      except ValueError: continue
      for l in f.loops:
        co = l.vert.co; r = co.xy.length; l[uv].uv = (co.x / 1.5, co.y / 1.5)
        k = 0.32 + 0.4 * min(1, max(0, (r - RR) / 0.25)) + 0.1 * noise.noise(co * 4); k = min(0.55 if SFP else 0.8, max(0.25, k))
        if SFP: k = min(0.78, max(0.3, 0.3 + 0.6 * min(1, max(0, (r - RR + 0.05) / 0.45)) + 0.08 * noise.noise(co * 4)))   # sooty at the ring, plain soil by the rim
        l[cl] = (k, k * 0.97, k * 0.94, 1.0)   # no pale band at the rim
  bm.normal_update()
  if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
  og = obj('scorched_ground', bm, scorch); og['tw_ground'] = 1
  if SFP:
    # ash and charcoal IN the scoop (review 21 Dec round 2: a raised flat grey 12-gon read as a slab/lid): the bed's
    # edge is ragged and runs in under the ring stones, it lies 0.5-1 cm on the dished earth at the edge and heaps
    # unevenly to ~3 cm in two raked humps off centre, so its top stays 2-10 cm under the stone tops. Vertex colour
    # darkens it to soot/char toward the edge and in burnt-out patches, so no hard grey outline is left.
    hum = [(Vector((rnd.uniform(-0.12, 0.12), rnd.uniform(-0.12, 0.12), 0)), rnd.uniform(0.12, 0.2), rnd.uniform(0.012, 0.022)) for _ in range(3)]
    def ash_rim(a):
      q = Vector((math.cos(a), math.sin(a), 0)); return 0.44 * (1 + 0.1 * noise.noise(q * 2.2 + Vector((0, 0, SEED + 5))) + 0.06 * noise.noise(q * 6 + Vector((0, 0, SEED + 15))))
    def ash_th(x, y):
      r = math.hypot(x, y); t = min(1.0, r / ash_rim(math.atan2(y, x)))
      th = 0.006 + 0.012 * (1 - t ** 1.5) + sum(h * math.exp(-((Vector((x, y, 0)) - c).length / w) ** 2) for c, w, h in hum)
      th += 0.004 * noise.noise(Vector((x * 9, y * 9, SEED + 16))) + 0.002 * noise.noise(Vector((x * 30, y * 30, SEED + 6)))
      return max(0.003, th * (1 - t ** 6))
    def ash_z(x, y): return scorch_z(x, y) + 0.003 + ash_th(x, y)
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); acl = bm.loops.layers.color.new('Col'); V = {}; NA2, NR2 = 72, 12
    ctr = bm.verts.new(Vector((0, 0, ash_z(0, 0))))
    for i in range(NA2):
      a = 2 * math.pi * i / NA2; rim = ash_rim(a)
      for j in range(1, NR2 + 1):
        r = rim * (j / NR2) ** 0.8; x, y = math.cos(a) * r, math.sin(a) * r
        V[i, j] = bm.verts.new(Vector((x, y, ash_z(x, y) if j < NR2 else scorch_z(x, y) + 0.0035)))
    for i in range(NA2):
      bm.faces.new((ctr, V[i, 1], V[(i + 1) % NA2, 1]))
      for j in range(1, NR2): bm.faces.new((V[i, j], V[i, j + 1], V[(i + 1) % NA2, j + 1], V[(i + 1) % NA2, j]))
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces:
      for l in f.loops:
        co = l.vert.co; l[uv].uv = (co.x / 0.5, co.y / 0.5); r = co.xy.length; t = min(1.0, r / ash_rim(math.atan2(co.y, co.x)))
        k = 1.0 - 0.75 * max(0.0, (t - 0.55) / 0.45) ** 1.2                       # sooty, charcoal-dark toward the edge
        k *= 1 - 0.45 * max(0.0, min(1.0, noise.noise(co * 7 + Vector((SEED, 3, 0))) * 2.5))   # burnt-out patches
        k = max(0.18, min(1.0, k + 0.06 * noise.noise(co * 25))); l[acl] = (k, k * 0.98, k * 0.96, 1.0)
    obj('ash_bed', bm, FM.vc_mat(ash))
  else:
    # ash bed: a low mound, raked out unevenly, thickest at the heart
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); V = {}; NA2, NR2 = (64, 10) if SFP else (40, 6)   # finer: 6 rings shaded as light/dark wedges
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
  LOGA = [a_ + rnd.uniform(-0.1, 0.1) for a_ in (0.17, 2.6, 3.75)] if SFP else []   # uneven spread, none along +-y (end-on from the front/back views a log read as an upright stub)   # SFP: the logs come in through gaps in the ring
  bm = bmesh.new(); NS_ = 26; tops = []   # many fist-to-head size cobbles (real rings: 20-30 stones)
  for k in range(NS_):
    a = 2 * math.pi * (k + 0.35 * rnd.uniform(-1, 1)) / NS_; r_ = rnd.uniform(0.045, 0.11); c = Vector((math.cos(a) * (RR + rnd.uniform(-0.04, 0.04)), math.sin(a) * (RR + rnd.uniform(-0.04, 0.04)), 0))
    if any(abs(math.remainder(a - la, 2 * math.pi)) * RR < 0.14 + r_ * 1.3 for la in LOGA): continue   # a clear gap: a log over a stone stood its burnt end up in the air
    g_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r_); sx, sy, sz = rnd.uniform(0.9, 1.7), rnd.uniform(0.7, 1.15), rnd.uniform(0.45, 0.85)
    rot = Matrix.Rotation(a + math.pi / 2 + rnd.uniform(-0.6, 0.6), 3, 'Z') @ Matrix.Rotation(rnd.uniform(-0.35, 0.35), 3, 'X')
    bur = 0.0
    for v in g_['verts']:
      d = v.co.normalized(); q = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz)) * (1 + 0.3 * noise.noise(d * 1.6 + Vector((k, SEED, 0))) + 0.1 * noise.noise(d * 4 + Vector((k, 0, SEED))) + 0.03 * noise.noise(d * 12 + Vector((SEED, k, 0))))
      bur = rnd.uniform(0.0, 0.3) if v is g_['verts'][0] else bur; v.co = c + rot @ q + Vector((0, 0, r_ * sz * (0.72 - bur) - 0.02))
    if KIND == 'stone_fire_pit':   # bedded 3-5 cm, never deeper than HD (its bottom is what a viewer stands on the ground)
      dz_ = -rnd.uniform(0.03, HD - 0.002) - min(v.co.z for v in g_['verts'])
      for v in g_['verts']: v.co.z += dz_
    tops.append((c, max(v.co.z for v in g_['verts'])))
  uvs_ = bm.loops.layers.uv.new('UVMap'); cl = bm.loops.layers.color.new('Col'); bm.normal_update()
  for f in bm.faces:
    for l in f.loops:
      v = l.vert; cc = v.co; inward = -Vector((cc.x, cc.y, 0)).normalized(); sooty = max(0.0, v.normal.dot(inward)) * min(1, max(0, (cc.z + 0.02) / 0.1))
      k = (1 - (0.45 if KIND == 'stone_fire_pit' else 0.8) * min(1.0, sooty * 1.6 + 0.12 * noise.noise(cc * 25))) * ((0.62 + 0.2 * (0.5 + 0.5 * noise.noise(Vector((round(cc.x * 4), round(cc.y * 4), SEED + 9))))) if KIND == 'stone_fire_pit' else (0.5 + 0.45 * (0.5 + 0.5 * noise.noise(Vector((round(cc.x * 4), round(cc.y * 4), SEED + 9))))))   # stones of different tone, soot only toward the fire
      ax_ = max(range(3), key=lambda i: abs(f.normal[i]))
      l[uvs_].uv = [(cc.y * 4, cc.z * 4), (cc.x * 4, cc.z * 4), (cc.x * 4, cc.y * 4)][ax_] if SFP else (cc.x * 6 + cc.z * 4, cc.y * 6 + cc.z * 4); l[cl] = (k, k, k * 0.98, 1.0)   # box map: the planar map streaked down the sides
  obj('ring_stones', bm, FM.vc_mat(m_fieldstone() if SFP else K.tint(K.mat('ring_stone', 'rock_boulder_dry'), (0.5, 0.48, 0.45))))
  # burnt-back log ends: three logs pushed in from outside the ring, their inner ends burnt to charcoal
  if SFP:
    # crooked branch wood (review 21 Dec round 2: straight sawn cylinders with flat ends and a ring seam read as
    # pipe): each comes in through a gap in the ring, bowed and wandering, tapering to a charred, burnt-thin inner end
    # that lies IN the ash, the outer end snapped off on the earth. One tube per log; the char is vertex colour
    # (no seam ring). The log rests on its highest supports (upper hull of ash/earth/stone heights along it).
    LB, LC = FM.Acc(colour=True), FM.Acc()
    sv = [v.co.copy() for v in bpy.data.objects['ring_stones'].data.vertices]   # ring stone vertices (object at the origin)
    for j in range(3):
      a = LOGA[j]; d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0)); rl = rnd.uniform(0.04, 0.055)
      r_in = rnd.uniform(0.07, 0.15); r_out = RR + rnd.uniform(0.38, 0.5); bend = rnd.uniform(0.025, 0.05) * rnd.choice((-1, 1)); NPT = 16
      xy = []
      for k in range(NPT + 1):
        t = k / NPT; r = r_in + (r_out - r_in) * t
        xy.append(d * r + sd * (bend * math.sin(math.pi * t) + 0.012 * noise.noise(Vector((t * 4, j, SEED + 30)))))
      def rad(t): return rl * (0.68 + 0.32 * min(1.0, t / 0.22)) * (1 - 0.15 * t)   # burnt thinner at the inner end
      need = []
      for k, p in enumerate(xy):
        t = k / NPT; rr_ = rad(t); z = (ash_z(p.x, p.y) if p.length < PIT else scorch_z(p.x, p.y)) + rr_ * 0.9
        for v in sv:
          if (v.xy - p.xy).length < rr_ + 0.004: z = max(z, v.z + rr_ + 0.003)
        need.append((p.length, z))
      hull = []   # upper hull of (r, z)
      for q in need:
        while len(hull) >= 2 and (hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) >= 0: hull.pop()
        hull.append(q)
      def hz(r):   # resting on its supports (upper hull of ash/earth heights along it; the ring is clear where it passes)
        for (r0, z0), (r1, z1) in zip(hull, hull[1:]):
          if r0 <= r <= r1: return z0 + (z1 - z0) * (r - r0) / max(1e-6, r1 - r0)
        return hull[-1][1]
      pts = [Vector((p.x, p.y, hz(p.length))) for p in xy]
      rows = nat_pole(LB, pts, rl, rl * 0.85, 9, SEED + 200 + j, UP, knots=2)
      for k, row in enumerate(rows):
        c = pts[k]; f_ = rad(k / NPT) / (rl * (1 - 0.15 * k / NPT))
        for v in row: v.co = c + (v.co - c) * f_
    for f in LB.bm.faces:
      for l in f.loops:
        r = l.vert.co.xy.length; ch = max(0.0, min(1.0, (RR - 0.06 - r) / 0.14)); ch = ch * ch * (3 - 2 * ch)
        k = 1 - 0.9 * ch + 0.06 * ch * noise.noise(l.vert.co * 40); l[LB.col] = (k, k * 0.97, k * 0.95, 1.0)
    # half-burnt sticks in the ash: thin crooked twigs, one end charred to a point in the heart, the other still barked
    for j in range(7):
      a = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(0.02, 0.12); L_ = rnd.uniform(0.14, 0.3); dd = Vector((math.cos(a + rnd.uniform(-0.6, 0.6)), math.sin(a + rnd.uniform(-0.6, 0.6)), 0))
      p0 = Vector((math.cos(a) * r0, math.sin(a) * r0, 0)); rs = rnd.uniform(0.007, 0.014); NP_ = 6
      pts = []
      for k in range(NP_ + 1):
        t = k / NP_; p = p0 + dd * L_ * t + Vector((-dd.y, dd.x, 0)) * 0.015 * math.sin(math.pi * t) * rnd.choice((-1, 1))
        p.z = ash_z(p.x, p.y) + rs * 0.6; pts.append(p)
      if max(p.xy.length for p in pts) > PIT - 0.05: continue
      before = set(LB.bm.faces); nat_pole(LB, pts, rs * 0.45, rs, 6, SEED + 500 + j, UP, knots=1)
      bt = rnd.uniform(0.35, 0.7)   # charred from the inner end to here
      for f in LB.bm.faces:
        if f in before: continue
        for l in f.loops:
          t = max(0.0, min(1.0, (l.vert.co - p0).dot(dd) / L_)); ch = max(0.0, min(1.0, (bt + 0.08 - t) / 0.16))
          k = 1 - 0.88 * ch; l[LB.col] = (k, k * 0.97, k * 0.95, 1.0)
    LB.done(obj, 'log_ends', FM.vc_mat(K.tint(K.mat('log_bark', 'bark_willow'), (0.5, 0.47, 0.43))), root)   # the willow scan: real fissured bark (the baked hazel bark read smooth orange on logs)
  else:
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
      if SFP:   # pushed in over the ring: outer end ON the trodden earth, resting on the stone, burnt end over the ash (no log end in the air)
        r_out = RR + rnd.uniform(0.4, 0.48); po = d * r_out + Vector((0, 0, scorch_z(d.x * r_out, d.y * r_out) + rl * 0.92)); ps = d * (RR - 0.02) + Vector((0, 0, z_ring))
        u_ = (ps - po).normalized(); pi_ = ps + u_ * ((RR - 0.02 - max(r_in, 0.16)) / max(0.2, u_.xy.length))
        pts = [pi_, ps, po]
      burn = 0.2 + rnd.uniform(0, 0.1)
      p_b = pts[0] + (pts[1] - pts[0]).normalized() * burn
      taper_tube(LC, FM.line(pts[0], p_b + (pts[1] - pts[0]).normalized() * 0.01, 3), rl * 0.7, rl * 0.98, 9, SEED + 200 + j, UP)
      taper_tube(LB, FM.line(p_b, pts[1], 3) + [pts[2]], rl * 0.97, rl, 9, SEED + 200 + j, UP)
    LB.done(obj, 'log_ends', K.tint(K.mat('log_bark', 'bark_willow'), (0.55, 0.53, 0.5)), root)
  # charcoal crumbs on the ash
  for i in range(85 if SFP else 55):
    a = rnd.uniform(0, 2 * math.pi); r = (0.36 if SFP else 0.26) * math.sqrt(rnd.random()); s_ = rnd.uniform(0.008, 0.022) * (1.8 if r < 0.12 else 1.0) * (rnd.choice((1, 1, 1, 1.8)) if SFP else 1)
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
  if KIND == 'stone_fire_pit':   # the poker lies in from the ash over a ring stone (lying on bare grade outside the scorch it hung 5 cm up in the hall)
    ring_top = max((t for c, t in tops if (c.xy - d.xy * RR).length < 0.14), default=0.1); rs = 0.016
    pa = d * 0.12 + Vector((0, 0, ash_z(d.x * 0.12, d.y * 0.12) + rs * 0.8)); pb = d * RR + Vector((0, 0, ring_top + rs))
    pc = pb + Vector((d.x, d.y, 0)) * 0.12   # ends just past the stone: its weight stays on the ash side
    dense = [pa.lerp(pb, k / 8) for k in range(8)] + [pb.lerp(pc, k / 3) for k in range(4)]
    nat_pole(stick, dense, 0.011, rs, 7, SEED + 300, UP, knots=2)   # a crooked stick with snapped ends, not a dowel
  else:
    p0 = d * (RR + 0.25) + side_ * 0.25; taper_tube(stick, FM.line(p0 + Vector((0, 0, 0.015)), p0 + side_ * 0.9 + Vector((0, 0, 0.015)), 3), 0.016, 0.012, 7, SEED + 300, UP)
  stick.done(obj, 'fire_stick', M['willow'], root)
  K.marker('use_light', Vector((0, 0, 0.06)), 'switch', {'press': 'strike', 'how': ['fire drill', 'ember carried from another fire'], 'lights': 'hearth fire (effect)'})
  K.marker('use_cook', Vector((0, 0, 0.22)), 'cook', {'heat': 'none until lit'})
  K.marker('use_warm', Vector((0, -1.0, 0)), 'warm', {'radius_m': 2.2, 'when': 'lit'})
  TW.update(type='hearth', state='cold: raked ash, charcoal, burnt-back log ends, no flame', ring_radius_m=RR, front=[0, -1], bedded_m=0.07, area_m=[1.8, 1.8],
            materials=['burned_ground_01', 'rock_05', 'bark_brown_01', 'bark_willow'])

if KIND == 'knapping_kit':
  # a flint knapper's spot (ch2 lesson): a worn hide lap pad, a worked flint core, the flakes and chips struck off
  # it, and a river-cobble hammerstone (Poly Haven stone_01 scan). Flint: conchoidal scars and flakes with ripple
  # rings spreading from the point of impact, knife-sharp feathered edges that go grey-brown where they are thin.
  def m_flint(name='flint conchoidal', rough=0.58, rip_k=0.4, bump=1.8, tone=1.0):   # waxy semi-matte, not glassy (launch lead: glossy chips)
    n = 1024; f = fbm(n, 201, 5, 3); g = fbm(n, 202, 4, 8); y, x = np.mgrid[0:n, 0:n] / n
    r = np.hypot(x - 0.5, y) + 0.004 * fbm(n, 203, 4, 6)           # uv (0.5, 0) = point of impact, 1 uv = 10 cm
    rip = np.sin(2 * math.pi * (r / 0.06 + 1.2 * fbm(n, 206, 3, 3))) * np.exp(-r / 0.5) * (0.4 + 0.6 * np.clip(g + 0.5, 0, 1))   # faint, uneven ripples
    cloud = np.clip(fbm(n, 204, 5, 2) * 1.6 + 0.2, -1, 1)           # cloudy bands inside the flint
    speck = np.clip(fbm(n, 205, 3, 40) * 4 - 2.6, 0, 1)             # rare chalky specks
    col = tone * np.array((0.17, 0.145, 0.12))[None, None] * (0.8 + 0.25 * cloud[..., None] + 0.08 * f[..., None]) + speck[..., None] * np.array((0.08, 0.07, 0.06))
    col = col * (1 + rip_k * 0.3 * rip[..., None])   # the ripple rings show as soft light/dark bands in the sheen
    return img_mat(name, col, rough + 0.08 * f + 0.2 * speck, h=rip * rip_k + 0.2 * f, bump=bump, tile=0.1)
  def m_cortex():
    n = 512; f = fbm(n, 211, 5, 4); pit = np.clip(fbm(n, 212, 3, 30) * 3 - 1.2, 0, 1); st = fbm(n, 213, 4, 2)
    col = np.array((0.085, 0.068, 0.045))[None, None] * (0.7 + 0.4 * f[..., None]) * (1 - 0.4 * pit[..., None])
    col = col * (1 - 0.35 * np.clip(st[..., None] * 2, 0, 1)) + np.array((0.09, 0.05, 0.02))[None, None] * 0.35 * np.clip(st[..., None] * 2, 0, 1)   # iron stain
    return img_mat('flint cortex chalky rind', col, np.full((n, n), 0.93, np.float32), h=f * 0.6 - pit, bump=3.0)
  FL, CX = FM.vc_mat(m_flint()), m_cortex(); FLC = FM.vc_mat(m_flint('flint core matte', rough=0.72, rip_k=0.7, bump=3.5, tone=1.25))   # core: matte, ripples catch the light
  # ------------------------------------------------------------------ pad: worn hide, flesh side up, hair at the rim
  RX, RY, PT = 0.34, 0.26, 0.005
  NR, NS = 14, 56; ph_ = [rnd.uniform(0, 6.3) for _ in range(4)]
  def rad(t): return 1 + 0.1 * math.sin(2 * t + ph_[0]) + 0.06 * math.sin(3 * t + ph_[1]) + 0.05 * noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, SEED + 40))) + 0.12 * max(0.0, math.cos(4 * t + ph_[2])) ** 6
  curl = [max(0.0, 0.018 * noise.noise(Vector((math.cos(t) * 1.3, math.sin(t) * 1.3, SEED + 41))) + 0.008) for t in [2 * math.pi * k / NS for k in range(NS)]]
  creases = [(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized(), rnd.uniform(0.62, 0.8)) for _ in range(3)]
  def pz(s, k):   # pad top height at ring fraction s (0 centre .. 1 rim), segment k
    t = 2 * math.pi * k / NS; d = Vector((math.cos(t), math.sin(t), 0)); z = PT
    e = max(0.0, (s - 0.72) / 0.28); z += curl[k % NS] * e * e + 0.006 * e
    for cd, c0 in creases:
      if s > 0.5: z += 0.012 * math.exp(-((d - cd).length / 0.14) ** 2) * min(1, (s - 0.5) / 0.15)
    p_ = Vector((d.x * s * 3, d.y * s * 3, SEED + 44)); wv = 1 - abs(noise.noise(p_ * 1.7)); z += 0.006 * max(0, wv - 0.6) / 0.4 * min(1, max(0, s - 0.35) / 0.25)   # leather wrinkles
    return z
  def pxy(s, k):
    t = 2 * math.pi * k / NS; r = rad(t) * s; return Vector((math.cos(t) * RX * r, math.sin(t) * RY * r, 0))
  PB = bmesh.new(); puv = PB.loops.layers.uv.new('UVMap'); pcl = PB.loops.layers.color.new('Col'); RB = bmesh.new(); ruv = RB.loops.layers.uv.new('UVMap')
  TOP, BOT = {}, {}; RB_V = {}
  for j in range(1, NR + 1):
    s = j / NR
    for k in range(NS):
      q = pxy(s, k); zt = pz(s, k); TOP[j, k] = PB.verts.new((q.x, q.y, zt)); BOT[j, k] = PB.verts.new((q.x, q.y, max(0.0, zt - PT)))
  TOP[0] = PB.verts.new((0, 0, PT)); BOT[0] = PB.verts.new((0, 0, 0))
  def tv(j, k, D): return D[0] if j == 0 else D[j, k % NS]
  def pcol(v):
    s = min(1, v.co.xy.length / 0.4); m_ = 0.82 + 0.14 * noise.noise(v.co * 9 + Vector((SEED, 0, 3))) + 0.06 * noise.noise(v.co * 40)
    m_ *= 1 - 0.38 * max(0, s - 0.6) / 0.4 - 0.15 * max(0, 0.25 - s) / 0.25   # sweat-dark where the knapper's knee and hands rest, dark dried rim
    return (m_, m_ * 0.96, m_ * 0.9, 1)
  for j in range(NR):
    for k in range(NS):
      for D, flip in ((TOP, False), (BOT, True)):
        vs = [tv(j, k, D), tv(j + 1, k, D), tv(j + 1, k + 1, D), tv(j, k + 1, D)]
        vs = list(dict.fromkeys(vs)); vs = vs[::-1] if flip else vs
        if flip:   # underside = hair side (shows where the rim curls up)
          f = RB.faces.new([RB_V.setdefault(v, RB.verts.new(v.co.copy())) for v in vs])
          for l in f.loops: l[ruv].uv = (l.vert.co.x / 0.3, l.vert.co.y / 0.3)
          continue
        f = PB.faces.new(vs)
        for l in f.loops: c_ = l.vert.co; rd = c_.xy.normalized() if c_.xy.length > 1e-6 else Vector((0, 0)); l[puv].uv = ((c_.x + rd.x * c_.z * 2) / 0.5, (c_.y + rd.y * c_.z * 2) / 0.5); l[pcl] = pcol(l.vert) if not flip else (0.6, 0.58, 0.55, 1)
  # rim: the cut edge with the hair showing past it (hair side down), a short fringe of hair out from under the edge
  for k in range(NS):
    a, b = TOP[NR, k], TOP[NR, (k + 1) % NS]; c, d = BOT[NR, (k + 1) % NS], BOT[NR, k]
    o1 = pxy(1.0, k) * 1.018; o2 = pxy(1.0, k + 1) * 1.018
    fa = RB.verts.new((o1.x, o1.y, max(0.0005, d.co.z + 0.0015))); fb = RB.verts.new((o2.x, o2.y, max(0.0005, c.co.z + 0.0015)))
    va, vb = [RB.verts.new(v.co.copy()) for v in (a, b)]; vc, vd = [RB_V.setdefault(v, RB.verts.new(v.co.copy())) for v in (c, d)]
    for q in ((va, fa, fb, vb), (fa, vd, vc, fb)):
      f = RB.faces.new(q)
      for l in f.loops: co = l.vert.co; l[ruv].uv = ((math.atan2(co.y, co.x) + 3.2) * 0.6, co.z * 20 + co.xy.length * 3)
  bmesh.ops.recalc_face_normals(RB, faces=RB.faces)
  if sum(f.normal.z * f.calc_area() for f in RB.faces) > 0:   # underside faces down, band faces out
    for f in RB.faces: f.normal_flip()
  def m_pad():
    n = 1024; f = fbm(n, 221, 6, 3); g = fbm(n, 222, 5, 6); nap = fbm(n, 223, 3, 90); y, x = np.mgrid[0:n, 0:n] / n
    smoke = np.clip(fbm(n, 224, 4, 2) * 1.8, -1, 1)
    sc_ = np.zeros((n, n), np.float32); g_ = np.random.default_rng(225)
    for _ in range(140):   # scuffs and scratches where flakes and the hammerstone have been dragged
      cx, cy, a, L = g_.random(), g_.random(), g_.uniform(0, math.pi), g_.uniform(0.01, 0.06)
      d = np.abs((x - cx) * math.sin(a) - (y - cy) * math.cos(a)); t = (x - cx) * math.cos(a) + (y - cy) * math.sin(a)
      sc_ = np.maximum(sc_, np.exp(-(d / 0.0012) ** 2) * (np.abs(t) < L) * g_.uniform(0.3, 1))
    wr = 1 - np.abs(fbm(n, 226, 5, 5)); wr = np.clip((wr - 0.82) / 0.18, 0, 1) ** 2   # creases
    col = np.array((0.30, 0.2, 0.11))[None, None] * (0.72 + 0.3 * f[..., None] + 0.08 * nap[..., None])
    col *= (1 - 0.35 * np.clip(smoke, 0, 1))[..., None]; col *= (1 - 0.08 * wr)[..., None]; col = col * (1 - 0.25 * sc_[..., None]) + 0.25 * sc_[..., None] * np.array((0.4, 0.3, 0.2))
    return img_mat('hide pad flesh side', col, 0.82 + 0.08 * nap - 0.1 * sc_, h=0.5 * f + 0.15 * nap - 0.3 * wr - 0.2 * sc_, bump=4.0, tile=0.5)
  padmat = FM.vc_mat(m_pad())
  PB.normal_update(); RB.normal_update()
  print('PADUV', uvfix.fix_collapsed(PB)); obj('hide_pad', PB, padmat); obj('hide_pad_hair_edge', RB, K.tint(K.mat('pad_hair', 'curly_teddy_natural'), (0.06, 0.042, 0.03)))
  def pad_top(p): return PT   # items sit in the flat middle (s < 0.55)
  # ------------------------------------------------------------------ flakes and chips
  def flake(Acc_, c, yaw, L, W, Tm, seed, flipv=False, na=8, nb=10):
    r2 = random.Random(seed); ridges = sorted(r2.uniform(-0.45, 0.45) for _ in range(r2.choice((1, 1, 2))))
    bend = r2.uniform(0.04, 0.12) * Tm * 10; w0 = r2.uniform(0.12, 0.3); peak = r2.uniform(0.45, 0.7)
    cps = {side: [(0.0, w0)] + sorted((r2.uniform(0.15, 0.85), r2.uniform(0.55, 1.0)) for _ in range(r2.randint(2, 3))) + [(1.0, r2.uniform(0.02, 0.25))] for side in (-1, 1)}
    def ws(b, side):   # straight runs between a few corners: flakes break along facets, not smooth ovals
      c_ = cps[side]
      for (b0, h0), (b1, h1) in zip(c_, c_[1:]):
        if b0 <= b <= b1: return W * (h0 + (h1 - h0) * (b - b0) / max(1e-6, b1 - b0))
      return W * c_[-1][1]
    def prof(a):
      pts = [(-1.0, 0.0)] + [(rr, 1.0 - 0.12 * i) for i, rr in enumerate(ridges)] + [(1.0, 0.0)]
      for (a0, h0), (a1, h1) in zip(pts, pts[1:]):
        if a0 <= a <= a1: t = (a - a0) / max(1e-6, a1 - a0); return (h0 + (h1 - h0) * t) * (1 - 0.18 * math.sin(math.pi * t))   # facets are concave scars
      return 0.0
    def td(b): return Tm * (1 - b) ** 0.9 * (0.7 + 0.3 * min(1, b / 0.2))
    def tb(b, a): return Tm * 0.45 * math.exp(-((b - 0.06) / 0.09) ** 2) * (1 - a * a)   # bulb of percussion
    bm = Acc_.bm; uvl = Acc_.uv; cl = bm.loops.layers.color.get('Col') or bm.loops.layers.color.new('Col')
    rot = Matrix.Rotation(yaw, 3, 'Z'); V = {}; TH = {}
    for j in range(nb + 1):
      b = j / nb
      for i in range(na + 1):
        a = -1 + 2 * i / na; x = a * ws(b, 1 if a > 0 else -1) + 0.03 * W * noise.noise(Vector((a * 3, b * 5, seed + 2))) * (1 - abs(a)); y = b * L
        zo = bend * math.sin(math.pi * b) * 0.1
        edge = i in (0, na) or j == nb
        zt = zo if edge else zo + td(b) * prof(a) ** 0.85; zb = zo if edge else zo - tb(b, a) - 0.12 * Tm * (1 - a * a) * (1 - b)
        if j == 0 and not edge: zt, zb = zo + 0.55 * Tm * (1 - a * a) ** 0.5, zo - 0.35 * Tm * (1 - a * a) ** 0.5   # striking platform
        for side, z in (('t', zt), ('b', zb)):
          if side == 'b' and edge: V['b', i, j] = V['t', i, j]; continue
          V[side, i, j] = (x, y, z)
        TH[i, j] = 0.0 if edge else zt - zb
    VV = {}
    def gv(key):
      k = key if key in V else None
      p = V[key]
      if isinstance(p, tuple):
        q = Vector(p); q.z = -q.z if flipv else q.z; vv = bm.verts.new(c + rot @ q); VV[key] = vv; V[key] = vv; vv[dl] = TH[key[1], key[2]]
        return vv
      return p
    def face(keys):
      vs = list(dict.fromkeys(gv(k) for k in keys))
      if len(vs) < 3: return
      if flipv: vs = vs[::-1]
      f = bm.faces.new(vs)
      for l in f.loops:
        q = rot.inverted() @ (l.vert.co - c); l[uvl].uv = (0.5 + q.x / 0.1, q.y / 0.1)
        th = l.vert[dl]; k_ = 0.32 + 0.55 * math.exp(-th / 0.0011); l[cl] = (k_, k_ * 0.94, k_ * 0.86, 1)   # thin edges show the flint's grey-brown translucency
    for j in range(nb):
      for i in range(na):
        face([('t', i, j), ('t', i + 1, j), ('t', i + 1, j + 1), ('t', i, j + 1)])
        face([('b', i, j + 1), ('b', i + 1, j + 1), ('b', i + 1, j), ('b', i, j)])
    for i in range(na): face([('t', i, 0), ('b', i, 0), ('b', i + 1, 0), ('t', i + 1, 0)])
  FA = FM.Acc(); dl = FA.bm.verts.layers.float.new('th')
  placed = []
  def free_spot(rmin, rmax, cl_, tries=60):
    for _ in range(tries):
      a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(rmin, rmax); p = Vector((math.cos(a) * r * RX / 0.42, math.sin(a) * r * RY / 0.42 * 0.9, 0))
      if all((p - q).length > cl_ + rq for q, rq in placed): return p
    return None
  CORE_AT = Vector((-0.06, 0.03, 0)); placed.append((CORE_AT, 0.07)); HS_AT = Vector((0.14, -0.05, 0)); placed.append((HS_AT, 0.075))
  nfl = 0
  for k in range(11):
    L = rnd.uniform(0.035, 0.075); W = L * rnd.uniform(0.3, 0.5); p = free_spot(0.05, 0.2, L * 0.55)
    if p is None: continue
    placed.append((p, L * 0.55)); Tm = L * rnd.uniform(0.09, 0.14)
    flake(FA, p - Matrix.Rotation(0, 3, 'Z') @ Vector((0, 0, 0)), rnd.uniform(0, 6.3), L, W, Tm, SEED * 100 + k, flipv=rnd.random() < 0.25); nfl += 1
  for k in range(16):
    L = rnd.uniform(0.008, 0.018); p = free_spot(0.03, 0.24, 0.012)
    if p is None: continue
    placed.append((p, 0.01)); flake(FA, p, rnd.uniform(0, 6.3), L, L * rnd.uniform(0.6, 1.0), L * 0.12, SEED * 100 + 50 + k, na=4, nb=4)
  # sit every flake on the pad: lowest point of each connected piece onto the pad top
  bmesh.ops.recalc_face_normals(FA.bm, faces=FA.bm.faces)
  seenf = set()   # recalc can leave a thin shell inside-out: flip any with negative signed volume (qa/inverted.py)
  for f0 in FA.bm.faces:
    if f0 in seenf: continue
    shell, st = [], [f0]; seenf.add(f0)
    while st:
      f = st.pop(); shell.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g not in seenf: seenf.add(g); st.append(g)
    vol = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) for f in shell for i in range(1, len(f.verts) - 1))
    if vol < 0: bmesh.ops.reverse_faces(FA.bm, faces=shell)
  seen = set()
  for v0 in FA.bm.verts:
    if v0 in seen: continue
    isl, st = [], [v0]; seen.add(v0)
    while st:
      v = st.pop(); isl.append(v)
      for e in v.link_edges:
        o_ = e.other_vert(v)
        if o_ not in seen: seen.add(o_); st.append(o_)
    dz = pad_top(None) + 0.0003 - min(v.co.z for v in isl)
    for v in isl: v.co.z += dz
  fl_o = obj('flint_flakes', FA.bm, FL)
  for p_ in fl_o.data.polygons: p_.use_smooth = False
  # ------------------------------------------------------------------ core: nodule worked down by scars
  CB = bmesh.new(); bmesh.ops.create_icosphere(CB, subdivisions=4, radius=1.0)
  cuv = CB.loops.layers.uv.verify(); ccl = CB.loops.layers.color.new('Col')   # verify: the icosphere may bring its own active UV layer
  for v in CB.verts:
    d = v.co.normalized(); v.co = Vector((d.x * 0.058, d.y * 0.047, d.z * 0.043)) * (1 + 0.16 * noise.noise(d * 1.4 + Vector((SEED, 3, 0))) + 0.05 * noise.noise(d * 4 + Vector((0, SEED, 5))))
  for f in CB.faces: f.material_index = 0
  sid = CB.faces.layers.int.new('scar'); scars = {}
  cdir = Vector((-0.5, 0.4, 0.75)).normalized()
  dirs = [Vector((0.05, -0.1, -1)).normalized()]
  while len(dirs) < int(os.environ.get('CORE_SCARS', '46')):
    d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
    if d.dot(cdir) > 0.3: continue
    if any(d.dot(q) > 0.975 for q in dirs): continue
    dirs.append(d)
  dirs = dirs[1:] + dirs[:1]   # the flat base it sits on is cut last: a clean plane through every scar (no slivers)
  for si, d in enumerate(dirs, 1):
    base = si == len(dirs)
    top = max(v.co.dot(d) for v in CB.verts); o = top - (0.012 if base else (rnd.uniform(0.005, 0.011) if si <= 8 else rnd.uniform(0.0022, 0.0055)))   # big removals first, then small overlapping scars and edge trimming
    res = bmesh.ops.bisect_plane(CB, geom=CB.verts[:] + CB.edges[:] + CB.faces[:], dist=1e-6, plane_co=d * o, plane_no=d, clear_outer=True)
    cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    if not cut: continue
    nf = bmesh.ops.holes_fill(CB, edges=cut, sides=0)['faces']
    if not nf: continue
    for f in nf: f.material_index = 1; f[sid] = si
    e1 = d.orthogonal().normalized(); e1 = Matrix.Rotation(rnd.uniform(0, 6.3), 3, d) @ e1; e2 = d.cross(e1)
    rim = [v for f in nf for v in f.verts]; Rc = max((v.co - d * v.co.dot(d)).length for v in rim) if rim else 0.02
    scars[si] = (d, e1, e2, Rc, d * o)
    tri = bmesh.ops.triangulate(CB, faces=[f for f in nf if f.is_valid], quad_method='BEAUTY', ngon_method='EAR_CLIP')['faces']   # ear clipping: scar outlines are concave
    for f in tri: f.material_index = 1; f[sid] = si
  bmesh.ops.dissolve_degenerate(CB, edges=CB.edges[:], dist=1e-5)   # bisect slivers (zero area)
  # concave scars with ripple rings: subdivide scar faces, then sink each vertex that lies inside ONE scar into a dish
  # (deepest mid-scar, 0 at the ridges) with ripples spreading from that scar's point of impact
  sf = [f for f in CB.faces if f.material_index == 1 and f[sid] in scars]
  ed = list({e for f in sf for e in f.edges})
  bmesh.ops.subdivide_edges(CB, edges=ed, cuts=1, use_grid_fill=True)
  bmesh.ops.triangulate(CB, faces=[f for f in CB.faces if len(f.verts) > 4])
  for v in CB.verts:
    ids = {f[sid] for f in v.link_faces}
    if len(ids) != 1 or not all(f.material_index == 1 for f in v.link_faces): continue
    si_ = ids.pop()
    if si_ not in scars or si_ == len(dirs): continue
    d, e1, e2, Rc, c0 = scars[si_]; q = v.co - c0; lat = (q - d * q.dot(d)).length / max(Rc, 1e-4)
    imp = (q - d * q.dot(d) + e2 * Rc).length
    v.co -= d * (Rc * 0.16 * max(0.0, 1 - lat * lat) + 0.00035 * math.sin(2 * math.pi * imp / 0.0065) * max(0.0, 1 - lat))
  bmesh.ops.recalc_face_normals(CB, faces=CB.faces)
  for e in CB.edges:   # ridges between scars stay crisp, scars shade smooth (concave)
    lf = e.link_faces
    if len(lf) == 2 and (lf[0][sid] != lf[1][sid] or lf[0].material_index != lf[1].material_index): e.smooth = False
  for f in CB.faces:
    for l in f.loops:
      if f.material_index == 1 and f[sid] in scars:
        d, e1, e2, Rc, c0 = scars[f[sid]]; q = l.vert.co - c0; l[cuv].uv = (0.5 + q.dot(e1) / 0.1, (q.dot(e2) + Rc) / 0.1)
        k_ = 0.32 + 0.05 * noise.noise(l.vert.co * 60); l[ccl] = (k_, k_ * 0.95, k_ * 0.88, 1)
      else:
        c_ = l.vert.co; ax = max(range(3), key=lambda i: abs(f.normal[i])); l[cuv].uv = [(c_.y * 8, c_.z * 8), (c_.x * 8, c_.z * 8), (c_.x * 8, c_.y * 8)][ax]
        k_ = 0.8 + 0.2 * noise.noise(c_ * 50 + Vector((SEED, 1, 2))); l[ccl] = (k_, k_ * 0.97, k_ * 0.93, 1)
  zmin = min(v.co.z for v in CB.verts)
  for v in CB.verts: v.co += CORE_AT + Vector((0, 0, pad_top(None) + 0.0003 - zmin))
  CB.normal_update()
  if os.environ.get('UVDBG'):
    for f in list(CB.faces)[:400:40]: print('UVDBG', f.material_index, f[sid], [tuple(round(x, 3) for x in l[cuv].uv) for l in f.loops], round(f.calc_area() * 1e6, 2))
  if os.environ.get('UVDBG'):
    print('UVDBG layers', [l.name for l in CB.loops.layers.uv], CB.loops.layers.uv.active.name, cuv.name)
    z = [f for f in CB.faces if abs((f.loops[1][cuv].uv - f.loops[0][cuv].uv).cross(f.loops[2][cuv].uv - f.loops[0][cuv].uv)) < 1e-9]
    print('UVDBG zero', len(z), len(CB.faces), [(f.material_index, f[sid], round(f.calc_area() * 1e6, 3)) for f in z[:6]])
  print('COREUV', uvfix.fix_collapsed(CB))
  me = bpy.data.meshes.new('flint_core'); CB.to_mesh(me); CB.free(); me.materials.append(CX); me.materials.append(FLC)
  co_ = bpy.data.objects.new('flint_core', me); sc.collection.objects.link(co_); co_.parent = root
  for p_ in me.polygons: p_.use_smooth = True
  # ------------------------------------------------------------------ hammerstone: scanned river cobble (decimated)
  PHS = os.environ.get('HAMMERSTONE', '/tmp/ph_knap/stone_01/stone_01_2k.gltf')
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=PHS); new = [o for o in bpy.data.objects if o not in before]
  hs = [o for o in new if o.type == 'MESH'][0]
  for o in new:
    if o is not hs: bpy.data.objects.remove(o)
    hs.data.materials.clear(); hs.data.materials.append(FM.vc_mat(K.tint(K.mat('cobble', 'rock_boulder_dry'), (0.3, 0.29, 0.27))))
  hb = bmesh.new(); hb.from_mesh(hs.data); huv = hb.loops.layers.uv.verify(); hcl = hb.loops.layers.color.new('Col')
  for f in hb.faces:
    n_ = f.normal; ax = max(range(3), key=lambda i: abs(n_[i]))
    for l in f.loops:
      c_ = l.vert.co; l[huv].uv = ((c_.y, c_.z), (c_.x, c_.z), (c_.x, c_.y))[ax]; l[huv].uv = (l[huv].uv[0] * 3, l[huv].uv[1] * 3)
      k_ = 0.85 + 0.15 * noise.noise(c_ * 30); l[hcl] = (k_, k_, k_ * 0.97, 1)
  hb.to_mesh(hs.data); hb.free()
  for ca_ in list(hs.data.color_attributes):
    if ca_.name != 'Col': hs.data.color_attributes.remove(ca_)
  hs.parent = None; hs.matrix_world = Matrix.Identity(4); hs.name = 'hammerstone'
  md = hs.modifiers.new('dec', 'DECIMATE'); md.ratio = 0.035; bpy.context.view_layer.objects.active = hs; bpy.ops.object.modifier_apply(modifier='dec')
  S_ = 0.78; hs.data.transform(Matrix.Scale(S_, 4))
  zmin = min(v.co.z for v in hs.data.vertices); hs.data.transform(Matrix.Translation(Vector((0, 0, -zmin))))
  hs.location = HS_AT + Vector((0, 0, pad_top(None) + 0.0003)); hs.rotation_euler = (0, 0, rnd.uniform(0, 6.3)); hs.parent = root
  K.marker('use_knap', CORE_AT + Vector((0, 0, 0.06)), 'craft', {'craft': 'knapping', 'tool': 'hammerstone', 'makes': ['flake', 'blade', 'scraper']})
  K.marker('use_sit', Vector((0, -0.45, 0)), 'sit', {'floor': True})
  TW.update(type='knapping_kit', state='flint core part-worked, %d flakes + chips struck off it, hammerstone' % nfl, area_m=[2 * RX, 2 * RY],
            materials=['leather_white', 'curly_teddy_natural', 'stone_01 (scan)', 'flint (baked)'], bedded_m=0.0)

root['tw'] = json.dumps(TW)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH')
print('CAMP_DONE', OUT, json.dumps({'kind': KIND, 'tris': tris}))
