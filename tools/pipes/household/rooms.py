# Room-kit items the buildings pipeline asks for (exec'd by make.py like camp.py; 12 Dec, coordinator: stock the new
# buildings' rooms). buildings/plan.py ITEM kinds with no household glb: workbench (press room, clock room, works
# floor, workshop, forge/potter rooms); new room types got stand-ins: ward -> hospital_bed, waiting hall / departure
# lounge / check-in hall -> beam_seating. Original designs, no brands.
ROOM_RECIPES = {}
def room_recipe(fn): ROOM_RECIPES[fn.__name__.replace('r_', '', 1)] = fn; return fn

def _mallet(parent, loc, rot, wood):
  n = content('mallet', 'joiner\'s mallet', 'tool', ['hold', 'strike'], parent, loc, rot)
  mesh_obj(n.name + '_head', bm_box(0.13, 0.075, 0.09, (0, 0, 0.045), bevel=0.006, seg=2), wood, parent=n, grain=0)
  mesh_obj(n.name + '_handle', bm_taper_leg((0.0, -0.035, 0.045), (0.0, -0.3, 0.03), 0.028, 0.024, round_=True), wood, parent=n, grain=1)
  return n
def _chisel(nm, parent, loc, rot, steel, grip, w=0.019):
  n = content(nm, 'bevel-edge chisel %d mm' % round(w * 1000), 'tool', ['hold', 'cut'], parent, loc, rot)
  mesh_obj(n.name + '_blade', bm_box(w, 0.13, 0.005, (0, 0.065, 0.011), bevel=0.0008), steel, parent=n, grain=1)
  mesh_obj(n.name + '_grip', bm_taper_leg((0, -0.005, 0.011), (0, -0.12, 0.013), 0.024, 0.028, round_=True), grip, parent=n, grain=2)
  return n

@room_recipe
def r_workbench(hewn=False):
  # Era III-V joiner's bench 1.90 x 0.62, top 0.88 m: laminated beech top with a tool well along the back, wooden
  # front vise (chop on a square guide and a turned wooden screw, it slides open), four through-tenoned legs, low
  # stretchers carrying a shelf of offcuts. Laid out for work: a board in the vise, mallet, two chisels and a plane.
  # hewn=True (era II): split-log top on four staked legs, a peg stop, an adze and a wedge (no vise screw yet).
  parts = []
  if hewn:
    wood = scan_mat('riven split wood', os.environ.get('WOOD', 'rough_wood'), '2k', rough_min=0.55, sat=0.7, target=(0.42, 0.33, 0.24))
    L, W, H, T = 1.8, 0.5, 0.78, 0.09
    top = bm_box(L, W, T, (0, 0, H - T / 2), bevel=0.012, seg=2)
    for v in top.verts: v.co += 0.004 * Vector((noise.noise(v.co * 6), noise.noise(v.co * 6 + Vector((3, 0, 0))), 0))
    parts.append(mesh_obj(ID + '_top', top, wood, grain=0))
    for sx in (-1, 1):
      for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_taper_leg((sx * 0.7, sy * 0.13, H - 0.004), (sx * 0.8, sy * 0.23, 0), 0.07, 0.065, round_=True, seg=12), wood, grain=2))
    parts.append(mesh_obj(ID + '_stop', bm_box(0.05, 0.05, 0.05, (-L / 2 + 0.12, 0, H + 0.025), bevel=0.006), wood, grain=2))
    finish_static(parts)
    n = content('work', 'half-dressed plank on the bench', 'tool', ['hold', 'work'], ROOT, (0.1, 0.02, H), (0, 0, 0.05))
    mesh_obj(n.name + '_plank', bm_box(0.9, 0.18, 0.03, (0, 0, 0.015), bevel=0.003), wood, parent=n, grain=0)
    n = content('adze', 'bronze-bladed adze', 'tool', ['hold', 'cut', 'shape'], ROOT, (-0.8, -0.15, H), (0, 0, 1.5708))
    hz = 0.016
    mesh_obj(n.name + '_haft', bm_taper_leg((0, 0.0, hz), (0, -0.42, hz), 0.03, 0.026, round_=True), wood, parent=n, grain=1)
    mesh_obj(n.name + '_blade', bm_box(0.05, 0.11, 0.01, (0, 0.06, 0.006), bevel=0.002), mat_once('bronze', lambda: flat_mat('cast bronze metal', (0.55, 0.38, 0.20), rough=0.45, metal=1.0)), parent=n)
    n = content('wedge', 'splitting wedge', 'tool', ['hold', 'split'], ROOT, (0.62, -0.12, H), (0, 0, 1.2))
    mesh_obj(n.name + '_w', bm_box(0.05, 0.16, 0.035, (0, 0, 0.0175), bevel=0.004), wood, parent=n, grain=1)
    _mallet(ROOT, (0.75, 0.15, H), (0, 0, -1.5708), wood)
    use_point('work', (0, -W / 2 - 0.35, 0), 'work', facing=[0, 1], height=H)
    use_point('place', (0, 0, H), 'place', surface=[L - 0.1, W - 0.06], height=H)
    META.update(era='II', type='workbench', mass_kg=70, front=[0, -1])
    return
  beech = scan_mat('bench top beech', 'fine_grained_wood', '2k', rough_min=0.5, sat=0.8, target=(0.55, 0.42, 0.30))
  frame = scan_mat('bench frame oak', 'oak_veneer_01', '2k', rough_min=0.5, spec=0.35)
  L, W, H, T = 1.9, 0.62, 0.88, 0.07; wf = 0.42; ww = W - wf - 0.04   # front slab, tool well, back rail
  y0 = -W / 2
  parts.append(mesh_obj(ID + '_slab', bm_box(L, wf, T, (0, y0 + wf / 2, H - T / 2), bevel=0.003), beech, grain=0))
  parts.append(mesh_obj(ID + '_well', bm_box(L - 0.02, ww, 0.018, (0, y0 + wf + ww / 2, H - T + 0.009), bevel=0.002), beech, grain=0))
  parts.append(mesh_obj(ID + '_backrail', bm_box(L, 0.04, T, (0, W / 2 - 0.02, H - T / 2), bevel=0.003), beech, grain=0))
  for sx in (-1, 1):   # end caps close the well
    parts.append(mesh_obj(ID + '_endcap%d' % sx, bm_box(0.03, ww, 0.04, (sx * (L / 2 - 0.015), y0 + wf + ww / 2, H - T + 0.018 + 0.02), bevel=0.002), beech, grain=1))
  lz = H - T; lx = L / 2 - 0.2; ly = W / 2 - 0.08
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_box(0.08, 0.08, lz, (sx * lx, sy * ly, lz / 2), bevel=0.004), frame, grain=2))
    parts.append(mesh_obj(ID + '_endrail%d' % sx, bm_box(0.06, 2 * ly - 0.08, 0.09, (sx * lx, 0, 0.16), bevel=0.003), frame, grain=1))
    parts.append(mesh_obj(ID + '_toprail%d' % sx, bm_box(0.06, 2 * ly - 0.08, 0.07, (sx * lx, 0, lz - 0.035), bevel=0.003), frame, grain=1))
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_stretch%d' % sy, bm_box(2 * lx - 0.08, 0.05, 0.09, (0, sy * ly, 0.16), bevel=0.003), frame, grain=0))
  parts.append(mesh_obj(ID + '_shelf', bm_box(2 * lx - 0.1, 2 * ly - 0.04, 0.02, (0, 0, 0.215), bevel=0.002), frame, grain=0))
  parts.append(mesh_obj(ID + '_stop', bm_box(0.04, 0.04, 0.03, (L / 2 - 0.12, y0 + 0.12, H + 0.015), bevel=0.003), frame, grain=2))
  finish_static(parts)
  # front vise at the left end: chop slides out along -y on its guide bar; turned screw with a tommy bar
  vx = -L / 2 + 0.3
  vz = empty(ID + '_vise', (vx, y0, 0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.16, 'verb': 'open the vise', 'mass_kg': 4})
  mesh_obj(vz.name + '_chop', bm_box(0.46, 0.06, 0.26, (0, -0.032, H - 0.13), bevel=0.004), beech, parent=vz, grain=0)
  sw = mat_once('screwwood', lambda: flat_mat('turned screw hornbeam wood', (0.22, 0.15, 0.08), rough=0.5, bump=0.3))
  scr = mesh_obj(vz.name + '_screw', bm_lathe([(0, 0), (0.022, 0), (0.022, 0.06), (0.032, 0.065), (0.032, 0.1), (0, 0.11)], 24), sw, parent=vz)
  scr.rotation_euler = (math.radians(90), 0, 0); scr.location = (0, -0.062, H - 0.13)
  mesh_obj(vz.name + '_bar', bm_tube([Vector((-0.14, -0.15, H - 0.13)), Vector((0.14, -0.15, H - 0.13))], 0.011, 12), sw, parent=vz)
  mesh_obj(vz.name + '_guide', bm_box(0.04, 0.2, 0.04, (0.17, 0.08, H - 0.22), bevel=0.003), frame, parent=vz, grain=1)
  # contents: board held in the vise, the tools of the job laid out
  n = content('board', 'pine board being planed', 'tool', ['hold', 'work', 'plane'], ROOT, (-0.2, y0 + 0.24, H), (0, 0, 0))
  mesh_obj(n.name + '_b', bm_box(0.62, 0.15, 0.022, (0, 0, 0.011), bevel=0.002), mat_once('pineboard', lambda: scan_mat('pine board', 'wood_planks_dirt', '1k', rough_min=0.55, sat=0.8, target=(0.62, 0.50, 0.36))), parent=n, grain=0)
  steel = mat_once('toolsteel', lambda: flat_mat('tool steel metal', (0.56, 0.56, 0.55), rough=0.35, metal=1.0))
  grip = mat_once('ashgrip', lambda: flat_mat('ash handle wood', (0.21, 0.13, 0.065), rough=0.5, bump=0.3))
  _chisel('chisel0', ROOT, (0.15, y0 + 0.14, H), (0, 0, 0.2), steel, grip, 0.019)
  _chisel('chisel1', ROOT, (0.24, y0 + 0.16, H), (0, 0, 0.12), steel, grip, 0.012)
  _mallet(ROOT, (0.75, y0 + 0.19, H), (0, 0, -1.5708), frame)
  n = content('plane', 'smoothing plane', 'tool', ['hold', 'plane'], ROOT, (-0.05, y0 + wf + ww / 2, H - T + 0.018), (0, 0, 0))
  mesh_obj(n.name + '_body', bm_box(0.24, 0.065, 0.06, (0, 0, 0.03), bevel=0.008, seg=2), beech, parent=n, grain=0)
  mesh_obj(n.name + '_iron', bm_box(0.05, 0.004, 0.09, (0.02, 0, 0.07), bevel=0.001), steel, parent=n)
  n = content('square', 'try square', 'tool', ['hold', 'measure'], ROOT, (-0.45, y0 + wf + 0.02, H - T + 0.018), (0, 0, 1.5708))
  mesh_obj(n.name + '_stock', bm_box(0.12, 0.02, 0.012, (0.06, 0, 0.006), bevel=0.001), frame, parent=n, grain=0)
  mesh_obj(n.name + '_blade', bm_box(0.003, 0.2, 0.0015, (0.118, 0.1, 0.0008)), steel, parent=n)
  use_point('work', (0, y0 - 0.35, 0), 'work', facing=[0, 1], height=H)
  use_point('clamp', (vx, y0 - 0.45, 0), 'open', target='vise', reach=0.5, look_at=[vx, y0 - 0.1, H - 0.1])
  use_point('place', (0.2, y0 + wf / 2, H), 'place', surface=[L - 0.8, wf - 0.04], height=H)
  META.update(era='III', type='workbench', mass_kg=95, front=[0, -1])

@room_recipe
def r_workbench_hewn(): r_workbench(hewn=True)

@room_recipe
def r_hospital_bed():
  # Ward bed, era V-VI: powder-coated steel frame on four braked castors, mattress platform 0.90 x 2.00 at 0.55 m,
  # backrest section hinged 0.70 m from the head (raised 30 deg as a patient sits up; it lifts to 60), head and foot
  # boards of laminate in steel, half side rails at the head, wipe-clean mattress, sheet, pillow, folded blanket,
  # clipboard chart on the foot board, a jug of water and a cup on the over-bed tray shelf.
  parts = []
  pc = mat_once('bedframe', lambda: flat_mat('frame white powder coat', (0.80, 0.80, 0.78), rough=0.4, spec=0.5, bump=0.3))
  lam = mat_once('bedlam', lambda: scan_mat('board laminate beech print', 'fine_grained_wood', '1k', rough_min=0.35, sat=0.8, target=(0.66, 0.54, 0.40)))
  rub = mat_once('rubber', lambda: flat_mat('castor rubber grey', (0.10, 0.10, 0.10), rough=0.8, spec=0.4))
  vinyl = mat_once('mattvinyl', lambda: flat_mat('mattress cover blue vinyl', (0.12, 0.24, 0.38), rough=0.45, spec=0.45, bump=0.3))
  sheet = scan_mat('bed sheet white cotton', 'stretch_poplin', '1k', rough_min=0.75, sat=0.2, target=(0.88, 0.89, 0.88))
  wool = scan_mat('blanket blue wool', 'knitted_fleece', '1k', rough_min=0.8, sat=0.6, target=(0.30, 0.42, 0.55))
  W, L, Z = 0.9, 2.0, 0.55; fz = Z - 0.16   # mattress platform top 0.39, mattress 0.16
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_siderail%d' % sx, bm_box(0.05, L, 0.06, (sx * (W / 2 - 0.025), 0, fz - 0.03), bevel=0.006), pc))
  for sy in (-1, 1):
    parts.append(mesh_obj(ID + '_endrail%d' % sy, bm_box(W - 0.1, 0.05, 0.06, (0, sy * (L / 2 - 0.025), fz - 0.03), bevel=0.006), pc))
    for sx in (-1, 1):
      x, y = sx * (W / 2 - 0.05), sy * (L / 2 - 0.06)
      parts.append(mesh_obj(ID + '_post%d%d' % (sx, sy), bm_box(0.045, 0.045, fz - 0.22, (x, y, 0.16 + (fz - 0.22) / 2), bevel=0.005), pc))
      parts.append(mesh_obj(ID + '_fork%d%d' % (sx, sy), bm_box(0.05, 0.07, 0.036, (x, y, 0.142), bevel=0.004), pc))
      wh = mesh_obj(ID + '_castor%d%d' % (sx, sy), bm_lathe([(0, -0.018), (0.05, -0.018), (0.062, -0.01), (0.062, 0.01), (0.05, 0.018), (0, 0.018)], 24), rub)
      wh.rotation_euler = (0, math.radians(90), 0); wh.location = (x, y, 0.062); parts.append(wh)
  parts.append(mesh_obj(ID + '_deck_foot', bm_box(W - 0.1, L - 0.75, 0.02, (0, -0.35 - 0.025 + 0.0, fz - 0.01), bevel=0.002), pc))
  for sy, hh in ((1, 0.62), (-1, 0.42)):   # head board taller than the foot board
    y = sy * (L / 2 + 0.02)
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_bpost%d%d' % (sx, sy), bm_box(0.04, 0.04, hh, (sx * (W / 2 - 0.02), y, fz - 0.06 + hh / 2), bevel=0.006), pc))
    parts.append(mesh_obj(ID + '_board%d' % sy, bm_box(W - 0.1, 0.02, hh - 0.14, (0, y, fz - 0.06 + hh / 2 + 0.02), bevel=0.006, seg=3), lam, grain=0))
  for sx in (-1, 1):   # half rails at the head, three bars
    for k, z in enumerate((Z + 0.06, Z + 0.2, Z + 0.34)):
      parts.append(mesh_obj(ID + '_rail%d%d' % (sx, k), bm_tube([Vector((sx * (W / 2 + 0.0125), 0.1625, z)), Vector((sx * (W / 2 + 0.0125), L / 2 - 0.1325, z))], 0.011, 12), pc))
    for y in (0.15, L / 2 - 0.12): parts.append(mesh_obj(ID + '_railpost%d_%d' % (sx, int(y * 100)), bm_box(0.025, 0.025, 0.55, (sx * (W / 2 + 0.0125), y, fz + 0.245), bevel=0.004), pc))
  mt = 0.15; parts.append(mesh_obj(ID + '_matt_foot', bm_box(W - 0.08, L - 0.78, mt, (0, -0.35 - 0.03, fz + mt / 2), bevel=0.03, seg=3), vinyl))
  parts.append(mesh_obj(ID + '_sheet_foot', bm_box(W - 0.07, L - 0.78, 0.006, (0, -0.35 - 0.03, fz + mt + 0.003), bevel=0.002), sheet))
  finish_static(parts)
  # backrest: hinged at y = L/2 - 0.72, lifts the head end of deck + mattress; raised 30 deg (a patient sits up)
  hy = L / 2 - 0.73; bl = 0.66
  br = empty(ID + '_backrest', (0, hy, fz + mt), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': 60, 'verb': 'raise the backrest', 'mass_kg': 18, 'no_inside': True})
  mesh_obj(br.name + '_deck', bm_box(W - 0.13, bl, 0.02, (0, bl / 2 + 0.01, -mt - 0.01), bevel=0.002), pc, parent=br)
  mesh_obj(br.name + '_matt', bm_box(W - 0.11, bl, mt, (0, bl / 2 + 0.01, -mt / 2), bevel=0.03, seg=3), vinyl, parent=br)
  mesh_obj(br.name + '_sheet', bm_box(W - 0.10, bl, 0.006, (0, bl / 2 + 0.01, 0.003), bevel=0.002), sheet, parent=br)
  c_pillow('pillow', br, (0, bl - 0.27, 0.007), w=0.6, d=0.4)
  n = content('blanket', 'folded blanket', 'tool', ['cover', 'sleep', 'hold'], ROOT, (0, -L / 2 + 0.35, fz + mt + 0.006))
  mesh_obj(n.name + '_fold', bm_box(W - 0.14, 0.38, 0.06, (0, 0, 0.03), bevel=0.02, seg=3), wool, parent=n)
  n = content('chart', 'patient chart on a clipboard', 'tool', ['hold', 'read', 'write'], ROOT, (0, -L / 2 - 0.033, fz - 0.012), hangs=True)   # hooked over the foot board's top edge
  mesh_obj(n.name + '_board', bm_box(0.23, 0.006, 0.32, (0, -0.003, 0.16), bevel=0.002), mat_once('clipboard', lambda: flat_mat('clipboard hardboard', (0.12, 0.08, 0.045), rough=0.6, bump=0.3)), parent=n)
  mesh_obj(n.name + '_paper', bm_box(0.21, 0.002, 0.28, (0, -0.007, 0.15)), mat_once('chartpaper', lambda: flat_mat('chart paper print', (0.86, 0.86, 0.84), rough=0.8, spec=0.3)), parent=n)
  # tray shelf on the foot board carries water
  parts2 = [mesh_obj(ID + '_tray', bm_box(0.4, 0.16, 0.015, (0.18, -L / 2 - 0.12, fz + 0.36), bevel=0.003), pc),
            mesh_obj(ID + '_traybrk', bm_box(0.02, 0.1, 0.05, (0.18, -L / 2 - 0.08, fz + 0.335), bevel=0.003), pc)]
  finish_static(parts2)
  n = content('jug', 'water jug', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (0.1, -L / 2 - 0.12, fz + 0.3675), volume_l=1.0, holds='water')
  jm = mat_once('jugplastic', lambda: flat_mat('jug clear plastic glass', (0.92, 0.95, 0.97), rough=0.08, spec=0.5, transmission=1.0))
  mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.05, 0), (0.055, 0.15), (0.06, 0.17), (0.055, 0.17), (0.05, 0.15), (0.045, 0.004), (0, 0.004)], 40), jm, parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.005), (0.045, 0.005), (0.049, 0.12), (0, 0.12)], 40), mat_once('water', m_water), parent=n)
  n = content('cup', 'plastic cup of water', 'tool', ['hold', 'fill', 'drink'], ROOT, (0.27, -L / 2 - 0.12, fz + 0.3675), volume_l=0.2, holds='water')
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (0.03, 0), (0.037, 0.095), (0.034, 0.095), (0.028, 0.004), (0, 0.004)], 32), jm, parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.005), (0.028, 0.005), (0.033, 0.07), (0, 0.07)], 32), mat_once('water', m_water), parent=n)
  use_point('lie', (0, -0.1, Z + 0.02), 'lie', head=[0, L / 2 - 0.3], length=round(L - 0.1, 2))
  use_point('sit_edge', (W / 2 - 0.1, -0.3, Z - 0.01), 'sit', seat_h=round(Z - 0.01, 3), facing=[1, 0])
  use_point('raise', (W / 2 + 0.5, hy, 1.0), 'open', target='backrest', reach=0.6)
  use_point('roll', (0, -L / 2 - 0.5, 0.9), 'push', note='four castors, braked')
  META.update(era='VI', type='hospital_bed', mass_kg=110, front=[1, 0], sleeps=1)

@room_recipe
def r_beam_seating():
  # Waiting-hall seating, era V-VI: three moulded seat shells on a steel beam (2 T-legs with floor feet), armrests
  # between seats; seat 0.45 m. A folded newspaper left on one seat.
  parts = []
  steel = mat_once('beamsteel', lambda: brushed_mat('beam brushed steel metal', (0.6, 0.6, 0.6)))
  shell = mat_once('shell', lambda: flat_mat('seat shell graphite plastic', (0.10, 0.11, 0.12), rough=0.45, spec=0.5, bump=0.3))
  rub = mat_once('rubber', lambda: flat_mat('foot pad rubber', (0.05, 0.05, 0.05), rough=0.8, spec=0.4))
  n_ = 3; pitch = 0.6; Lb = n_ * pitch + 0.05; Hs = 0.44
  parts.append(mesh_obj(ID + '_beam', bm_box(Lb, 0.08, 0.05, (0, 0.02, 0.33), bevel=0.004), steel))
  for sx in (-1, 1):
    x = sx * (Lb / 2 - 0.25)
    parts.append(mesh_obj(ID + '_leg%d' % sx, bm_box(0.06, 0.05, 0.27, (x, 0.02, 0.17), bevel=0.004), steel))
    parts.append(mesh_obj(ID + '_foot%d' % sx, bm_box(0.06, 0.5, 0.03, (x, 0.02, 0.02), bevel=0.006), steel))
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_pad%d%d' % (sx, sy), bm_box(0.06, 0.05, 0.005, (x, 0.02 + sy * 0.22, 0.0025)), rub))
  for k in range(n_):
    x = (k - (n_ - 1) / 2) * pitch
    parts.append(mesh_obj(ID + '_brk%d' % k, bm_box(0.06, 0.3, 0.055, (x, 0.0, 0.3825), bevel=0.003), steel))
    s = bm_box(0.5, 0.46, 0.04, (x, -0.02, Hs - 0.02), bevel=0.018, seg=3)
    parts.append(mesh_obj(ID + '_seat%d' % k, s, shell))
    b = bm_box(0.5, 0.035, 0.44, (x, 0.2275, Hs - 0.04 + 0.22), bevel=0.015, seg=3)
    for v in b.verts: v.co.y += 0.05 * ((v.co.z - Hs) / 0.45) ** 2   # raked back
    parts.append(mesh_obj(ID + '_back%d' % k, b, shell))
  for k in range(n_ + 1):
    x = (k - n_ / 2) * pitch
    parts.append(mesh_obj(ID + '_armpost%d' % k, bm_box(0.03, 0.03, 0.275, (x, 0.02, 0.4925), bevel=0.003), steel))
    parts.append(mesh_obj(ID + '_arm%d' % k, bm_box(0.05, 0.36, 0.03, (x, 0.0, Hs + 0.195), bevel=0.01, seg=2), shell))
  finish_static(parts)
  n = content('paper', 'folded newspaper left behind', 'tool', ['hold', 'read'], ROOT, (pitch, -0.04, Hs - 0.0), (0, 0, 0.3))
  mesh_obj(n.name + '_p', bm_box(0.3, 0.22, 0.012, (0, 0, 0.006), bevel=0.003), mat_once('newsprint', lambda: flat_mat('newsprint paper print', (0.74, 0.73, 0.70), rough=0.85, spec=0.3)), parent=n)
  for k in range(n_): use_point('sit%d' % k, ((k - (n_ - 1) / 2) * pitch, -0.06, Hs), 'sit', seat_h=Hs, facing=[0, -1])
  META.update(era='VI', type='beam_seating', mass_kg=38, front=[0, -1], seats=n_)

# ---- era gaps (12 Dec): a four-poster bed (era IV), a kitchen dresser stocked with crockery (era IV-V), a charcoal
# brazier (era III). Original designs, no brands.
@room_recipe
def r_four_poster_bed():
  # Era IV oak four-poster 1.45 x 2.05: turned posts 2.15 m, a tester frame with a linen canopy and a short valance,
  # panelled headboard, rope-corded rails carrying a wool-stuffed tick at 0.62 m (beds sat high, a step-up height),
  # linen sheet, bolster and pillow, a wool coverlet folded at the foot. Curtains hang tied back at the head posts.
  parts = []
  oak = scan_mat('four poster oak', 'oak_veneer_01', '2k', rough_min=0.5, spec=0.35, sat=0.85, target=(0.36, 0.25, 0.15))
  lin = scan_mat('canopy linen cloth', 'stretch_poplin', '1k', rough_min=0.8, sat=0.4, target=(0.70, 0.66, 0.56))
  crt = scan_mat('curtain wool cloth', 'knitted_fleece', '1k', rough_min=0.8, sat=0.6, target=(0.30, 0.10, 0.08))
  tick = scan_mat('mattress tick linen', 'waffle_pique_cotton', '1k', rough_min=0.8, sat=0.3, target=(0.70, 0.66, 0.58))
  sheet = scan_mat('bed sheet linen', 'stretch_poplin', '1k', rough_min=0.8, sat=0.25, target=(0.82, 0.80, 0.74))
  wool = scan_mat('coverlet wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.6, target=(0.26, 0.30, 0.20))
  W, L, PH = 1.45, 2.05, 2.15; rz = 0.40   # rail top
  for sx in (-1, 1):
    for sy in (-1, 1):
      x, y = sx * (W / 2 - 0.05), sy * (L / 2 - 0.05)
      prof = [(0.0, 0.0), (0.055, 0.0), (0.055, 0.5), (0.045, 0.53), (0.05, 0.6), (0.035, 0.7), (0.04, 1.0), (0.032, 1.4), (0.038, 1.5), (0.03, 1.6), (0.03, PH - 0.05), (0.04, PH - 0.03), (0.04, PH), (0.0, PH)]
      po = mesh_obj(ID + '_post%d%d' % (sx, sy), bm_lathe(prof, 20), oak, grain=2); po.location = (x, y, 0); parts.append(po)
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_rail%d' % sx, bm_box(0.05, L - 0.2, 0.16, (sx * (W / 2 - 0.05), 0, rz - 0.08), bevel=0.004), oak, grain=1))
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_endrail%d' % sy, bm_box(W - 0.2, 0.05, 0.16, (0, sy * (L / 2 - 0.05), rz - 0.08), bevel=0.004), oak, grain=0))
  cord = mat_once('bedcord', lambda: flat_mat('bed cord hemp rope fibre', (0.20, 0.15, 0.09), rough=0.85, bump=0.5))
  for k in range(7): parts.append(mesh_obj(ID + '_cord%d' % k, bm_tube([Vector(((k - 3) * 0.18, -L / 2 + 0.08, rz - 0.03)), Vector(((k - 3) * 0.18, L / 2 - 0.08, rz - 0.03))], 0.008, 8), cord))
  parts.append(mesh_obj(ID + '_headboard', bm_box(W - 0.14, 0.04, 0.8, (0, L / 2 - 0.05, rz + 0.48), bevel=0.006), oak, grain=0))
  for k in (-1, 0, 1): parts.append(mesh_obj(ID + '_hpanel%d' % k, bm_box(0.32, 0.012, 0.5, (k * 0.4, L / 2 - 0.076, rz + 0.48), bevel=0.01, seg=2), oak, grain=2))
  tz = PH - 0.12
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_tester%d' % sx, bm_box(0.06, L - 0.12, 0.08, (sx * (W / 2 - 0.05), 0, tz), bevel=0.004), oak, grain=1))
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_testerend%d' % sy, bm_box(W - 0.16, 0.06, 0.08, (0, sy * (L / 2 - 0.05), tz), bevel=0.004), oak, grain=0))
  parts.append(mesh_obj(ID + '_canopy', bm_box(W - 0.16, L - 0.16, 0.01, (0, 0, tz + 0.045)), lin))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_valance%d' % sx, bm_box(0.008, L - 0.14, 0.24, (sx * (W / 2 - 0.016), 0, tz - 0.08), bevel=0.002), crt))
  parts.append(mesh_obj(ID + '_valancef', bm_box(W - 0.14, 0.008, 0.24, (0, -L / 2 + 0.016, tz - 0.08), bevel=0.002), crt))
  for sx in (-1, 1):   # tied-back curtain at each head post: gathered top, cinched at 1.1 m, flaring to the floor
    pts = [(0.09, tz - 0.06), (0.06, 1.6), (0.035, 1.1), (0.08, 0.6), (0.11, 0.05)]
    bm = bmesh.new(); rows = []; seg = 12
    for (r_, z_) in pts: rows.append([bm.verts.new((sx * (W / 2 - 0.05) + math.cos(2 * math.pi * k / seg) * r_ * 0.6, L / 2 - 0.2 + math.sin(2 * math.pi * k / seg) * r_ + 0.004 * math.sin(k * 3 + z_ * 9), z_)) for k in range(seg)])
    for j in range(len(rows) - 1):
      for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    parts.append(mesh_obj(ID + '_curtain%d' % sx, bm, crt))
    parts.append(mesh_obj(ID + '_tie%d' % sx, bm_box(0.08, 0.13, 0.03, (sx * (W / 2 - 0.05), L / 2 - 0.2, 1.1), bevel=0.01), cord))
  mt = 0.2; mz = rz - 0.02
  m = bm_box(W - 0.2, L - 0.22, mt, (0, -0.01, mz + mt / 2), bevel=0.05, seg=4)
  for v in m.verts: v.co.z += 0.006 * noise.noise(v.co * 4) * (1 if v.co.z > mz + mt / 2 else 0)
  parts.append(mesh_obj(ID + '_tick', m, tick))
  top = mz + mt + 0.006
  parts.append(mesh_obj(ID + '_sheet', bm_box(W - 0.18, L - 0.2, 0.006, (0, -0.01, mz + mt + 0.003 + 0.006), bevel=0.002), sheet))
  finish_static(parts)
  n = content('bolster', 'linen bolster', 'tool', ['rest', 'hold'], ROOT, (0, L / 2 - 0.2, top + 0.006))
  b = bm_box(W - 0.3, 0.2, 0.16, (0, 0, 0.08), bevel=0.075, seg=5); mesh_obj(n.name + '_pad', b, sheet, parent=n)
  c_pillow('pillow', ROOT, (0, L / 2 - 0.5, top + 0.006), w=0.62, d=0.4)
  n = content('blanket', 'folded wool coverlet', 'tool', ['cover', 'sleep', 'hold'], ROOT, (0, -L / 2 + 0.38, top + 0.006))
  mesh_obj(n.name + '_fold', bm_box(W - 0.26, 0.42, 0.07, (0, 0, 0.035), bevel=0.025, seg=3), wool, parent=n)
  use_point('lie', (0, -0.1, top + 0.03), 'lie', head=[0, L / 2 - 0.3], length=round(L - 0.3, 2))
  use_point('sit_edge', (W / 2 - 0.16, -0.2, top), 'sit', seat_h=round(top, 3), facing=[1, 0], low=False)
  META.update(era='IV', type='bed', mass_kg=140, front=[0, -1], sleeps=2)

@room_recipe
def r_kitchen_dresser():
  # Era IV-V kitchen dresser 1.50 x 0.48: base 0.88 m with three drawers over two panelled doors (crocks and a flour
  # crock behind them), scrubbed top; open rack 0.26 deep to 2.0 m with two shelves and plate rails. Stocked for a
  # family kitchen: plates stand in the rails, mugs on the shelves, a jug of milk and a bread crock on the top.
  parts = []
  pine = scan_mat('dresser pine', 'wood_planks_dirt', '2k', rough_min=0.55, sat=0.8, target=(0.50, 0.38, 0.24))
  top_w = scan_mat('dresser scrubbed top pine', 'fine_grained_wood', '2k', rough_min=0.6, sat=0.6, target=(0.60, 0.52, 0.40))
  inner = mat_once('dresserinside', lambda: flat_mat('cupboard inside pine wood', (0.42, 0.32, 0.20), rough=0.6, bump=0.3))
  iron = mat_once('dresseriron', lambda: flat_mat('hand forged iron metal', (0.12, 0.11, 0.10), rough=0.55, metal=1.0))
  Wd, Dp, Hb, T = 1.5, 0.48, 0.88, 0.022
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % sx, bm_box(T, Dp, Hb - 0.03, (sx * (Wd / 2 - T / 2), 0, (Hb - 0.03) / 2), bevel=0.002), pine, grain=2))
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 2 * T, 0.02, 0.08, (0, -Dp / 2 + 0.03, 0.04), bevel=0.002), pine, grain=0))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 0.01, 0.01, Hb - 0.03, (0, Dp / 2 - 0.005, (Hb - 0.03) / 2)), inner))
  parts.append(mesh_obj(ID + '_bottom', bm_box(Wd - 2 * T, Dp - 0.04, T, (0, 0.01, 0.08 + T / 2), bevel=0.0015), inner))
  zs = 0.36; parts.append(mesh_obj(ID + '_shelf', bm_box(Wd - 2 * T, Dp - 0.06, T, (0, 0.02, zs), bevel=0.0015), inner))
  dz = Hb - 0.03 - 0.17   # drawer rail under the drawers
  parts.append(mesh_obj(ID + '_drawerrail', bm_box(Wd - 2 * T, Dp - 0.02, T, (0, 0.0, dz - T / 2), bevel=0.0015), inner))
  parts.append(mesh_obj(ID + '_top', bm_box(Wd + 0.04, Dp + 0.03, 0.03, (0, -0.005, Hb - 0.015), bevel=0.004), top_w, grain=0))
  # upper rack
  Dr = 0.26; Hr = 2.0; yb = Dp / 2 - Dr / 2
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_rside%d' % sx, bm_box(T, Dr, Hr - Hb - 0.08, (sx * (Wd / 2 - 0.02 - T / 2), yb, Hb + (Hr - Hb - 0.08) / 2), bevel=0.002), pine, grain=2))
  parts.append(mesh_obj(ID + '_rback', bm_box(Wd - 0.04, 0.012, Hr - Hb - 0.08, (0, Dp / 2 - 0.006, Hb + (Hr - Hb - 0.08) / 2)), pine, grain=2))
  parts.append(mesh_obj(ID + '_cornice', bm_box(Wd + 0.02, Dr + 0.04, 0.08, (0, yb - 0.02, Hr - 0.04), bevel=0.006, seg=2), pine, grain=0))
  rs = [Hb + 0.4, Hb + 0.78]
  for k, z in enumerate(rs):
    parts.append(mesh_obj(ID + '_rshelf%d' % k, bm_box(Wd - 0.04 - 2 * T, Dr - 0.012, T, (0, yb - 0.006, z - T / 2), bevel=0.0015), pine, grain=0))
    parts.append(mesh_obj(ID + '_rail%d' % k, bm_box(Wd - 0.04 - 2 * T, 0.012, 0.025, (0, Dp / 2 - 0.105, z + 0.035), bevel=0.002), pine, grain=0))
  finish_static(parts)
  dh = 0.15; dw = (Wd - 2 * T) / 3
  for k in range(3):
    x = (k - 1) * dw
    dr = empty(ID + '_drawer%d' % k, (x, -Dp / 2, dz), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.3, 'mass_kg': 2})
    mesh_obj(dr.name + '_front', bm_box(dw - 0.006, 0.02, dh - 0.006, (0, -0.01, dh / 2), bevel=0.003), pine, parent=dr, grain=0)
    db = bmesh.new(); bw, bd, bh = dw - 0.03, Dp - 0.08, dh - 0.03
    for (sx_, sy_, sz_, c_) in ((0.01, bd, bh, (-bw / 2 + 0.005, bd / 2, 0.006 + bh / 2)), (0.01, bd, bh, (bw / 2 - 0.005, bd / 2, 0.006 + bh / 2)), (bw, 0.01, bh, (0, bd - 0.005, 0.006 + bh / 2)), (bw, bd, 0.008, (0, bd / 2, 0.01))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_))
    mesh_obj(dr.name + '_box', db, inner, parent=dr)
    kb = mesh_obj(dr.name + '_knob', bm_lathe([(0, 0), (0.012, 0), (0.016, 0.02), (0, 0.026)], 16), pine, parent=dr)
    kb.rotation_euler = (math.radians(90), 0, 0); kb.location = (0, -0.02, dh / 2)
  ddw = Wd / 2 - 0.002; dhh = dz - T - 0.09
  for side in (-1, 1):
    h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * Wd / 2, -Dp / 2, 0.085), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 100 * side, 'mass_kg': 5})
    mesh_obj(h.name + '_slab', bm_box(ddw, 0.02, dhh, (-side * ddw / 2, -0.01, dhh / 2), bevel=0.002), pine, parent=h, grain=2)
    mesh_obj(h.name + '_panel', bm_box(ddw - 0.12, 0.008, dhh - 0.12, (-side * ddw / 2, -0.024, dhh / 2), bevel=0.012, seg=2), pine, parent=h, grain=2)
    lt = mesh_obj(h.name + '_latch', bm_box(0.012, 0.014, 0.07, (0, 0, 0), bevel=0.003), iron, parent=h); lt.location = (-side * (ddw - 0.04), -0.03, dhh * 0.6)
  # behind the doors: stacked bowls and a flour crock
  cer = mat_once('stoneware', lambda: flat_mat('stoneware glaze cream', (0.62, 0.55, 0.42), rough=0.3, spec=0.5))
  n = content('bowls', 'stack of stoneware bowls', 'tool', ['hold', 'place', 'eat'], ROOT, (-0.35, 0.0, zs + T / 2), count=3)
  for k in range(3): mesh_obj(n.name + '_b%d' % k, bm_lathe([(0, 0.0), (0.05, 0.0), (0.09, 0.06), (0.084, 0.062), (0.046, 0.007), (0, 0.007)], 40), cer, parent=n).location = (0, 0, k * 0.018)
  c_store_jar('flour', 'rice', ROOT, (0.3, 0.02, zs + T / 2), r=0.07, h=0.2)
  # on the rack: plates standing in the rails, mugs below them
  for k in range(4):
    x = (k - 1.5) * 0.3
    p = c_plate('plate%d' % k, ROOT, (x, Dp / 2 - 0.035, rs[0]))
    a78 = math.radians(78)   # face to the room, top edge leaning on the back boards, foot on the shelf behind the rail
    p.rotation_euler = (a78, 0, 0); p.location = (x, Dp / 2 - 0.012 - 0.135 * math.cos(a78) - 0.001, rs[0] + 0.135 * math.sin(a78) - 0.0055)   # the rim (2 cm up the plate) is what touches
  for k in range(4): c_cup('mug%d' % k, ROOT, ((k - 1.5) * 0.32, yb - 0.04, rs[1]), (0, 0, 2.4 + 0.5 * k))
  # on the top: a jug of milk and a covered bread crock
  n = content('milk', 'jug of milk', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (0.45, -0.05, Hb), liquid='milk', volume_l=1.2, close='none (open jug)')
  mesh_obj(n.name + '_jug', bm_lathe([(0, 0), (0.06, 0), (0.075, 0.08), (0.065, 0.17), (0.07, 0.2), (0.066, 0.2), (0.061, 0.17), (0.071, 0.08), (0.056, 0.005), (0, 0.005)], 40), cer, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((0.072, 0, 0.16)), Vector((0.11, 0, 0.14)), Vector((0.105, 0, 0.06)), Vector((0.074, 0, 0.05))], 0.008, 10), cer, parent=n)
  mesh_obj(n.name + '_milk', bm_lathe([(0, 0.0055), (0.0555, 0.0055), (0.0705, 0.08), (0.064, 0.14), (0, 0.14)], 40), mat_once('milkliq', lambda: flat_mat('milk drink liquid', (0.85, 0.84, 0.80), rough=0.15, spec=0.5, micro=False)), parent=n)
  c_use(n, 'pour', (0.0, -0.07, 0.2)); c_use(n, 'hold', (0.11, 0, 0.1), grip='one_hand')
  n = content('bread', 'round loaf in a bread crock', 'food', ['hold', 'cut', 'eat'], ROOT, (-0.45, -0.02, Hb))
  mesh_obj(n.name + '_crock', bm_lathe([(0, 0), (0.12, 0), (0.13, 0.13), (0.125, 0.13), (0.114, 0.006), (0, 0.006)], 48), cer, parent=n)
  lf = egg_bm(0.2, 0.2, 24, 12); zmin = min(v.co.z for v in lf.verts)
  for v in lf.verts: v.co.z = (v.co.z - zmin) * 0.5 + 0.0065
  mesh_obj(n.name + '_loaf', lf, mat_once('crust', lambda: flat_mat('bread crust food', (0.42, 0.24, 0.10), rough=0.7, spec=0.35, bump=0.6)), parent=n)
  use_point('open_doors', (0, -Dp / 2 - 0.5, 0.9), 'open', target='door_l', reach=0.6); use_point('open_door_r', (0.3, -Dp / 2 - 0.5, 0.9), 'open', target='door_r', reach=0.6)
  use_point('open_drawer', (0, -Dp / 2 - 0.45, 1.0), 'open', target='drawer1', reach=0.6)
  use_point('store', (0, 0, 0.5), 'store', shelves=4, volume_l=round((Wd - 2 * T) * (Dp - 0.06) * 0.7 * 1000))
  use_point('place', (0, -0.08, Hb), 'place', surface=[Wd - 0.1, Dp - Dr - 0.04], height=Hb)
  META.update(era='IV', type='cupboard', mass_kg=95, front=[0, -1])

@room_recipe
def r_brazier():
  # Era III charcoal brazier: a hammered iron bowl 0.5 m across on three forged legs (rim 0.62 m), a ring of rivets,
  # a heap of charcoal glowing in it, a grill bar across for a pot; iron tongs and a basket of charcoal beside it.
  # Warms a room or a guard post, cooks a little; lit with an ember.
  parts = []
  iron = mat_once('brazieriron', lambda: flat_mat('hammered wrought iron metal', (0.10, 0.09, 0.085), rough=0.6, metal=1.0, bump=0.6))
  R, Hr, D = 0.25, 0.62, 0.17   # bowl radius, rim height, depth
  z0 = Hr - D
  prof = [(0, z0 - 0.004), (R * 0.55, z0 - 0.004), (R * 0.85, z0 + D * 0.35), (R, Hr), (R + 0.02, Hr + 0.006), (R + 0.02, Hr + 0.012), (R - 0.006, Hr + 0.008), (R * 0.85 - 0.006, z0 + D * 0.35 + 0.002), (R * 0.55 - 0.004, z0 + 0.002), (0, z0 + 0.002)]
  parts.append(mesh_obj(ID + '_bowl', bm_lathe(prof, 48, lambda t, z, r: r * (1 + 0.006 * math.sin(7 * t + 30 * z))), iron))
  for k in range(3):
    a = 2 * math.pi * k / 3 + 0.5
    top = Vector((math.cos(a) * R * 0.8, math.sin(a) * R * 0.8, z0 + D * 0.3)); foot = Vector((math.cos(a) * (R + 0.08), math.sin(a) * (R + 0.08), 0.03))
    mid = (top + foot) / 2 + Vector((math.cos(a) * 0.03, math.sin(a) * 0.03, 0))
    parts.append(mesh_obj(ID + '_leg%d' % k, bm_tube([top, mid, foot], 0.013, 10), iron))
    parts.append(mesh_obj(ID + '_foot%d' % k, bm_box(0.06, 0.06, 0.012, (foot.x + math.cos(a) * 0.015, foot.y + math.sin(a) * 0.015, 0.006), bevel=0.004), iron))
  for k in range(16):
    a = 2 * math.pi * k / 16; parts.append(mesh_obj(ID + '_rivet%d' % k, bm_box(0.01, 0.01, 0.006, (math.cos(a) * (R * 0.9 + 0.006), math.sin(a) * (R * 0.9 + 0.006), z0 + D * 0.55), bevel=0.002), iron))
  parts.append(mesh_obj(ID + '_grill', bm_box(0.03, 2 * R + 0.02, 0.012, (0, 0, Hr + 0.018), bevel=0.003), iron))
  # charcoal heap: lumps on the bowl floor
  cb = bmesh.new()
  for i in range(70):
    a = rnd.uniform(0, 6.28); rr = R * 0.6 * math.sqrt(rnd.random()); s_ = rnd.uniform(0.7, 1.2)
    lump = bm_box(0.035 * s_, 0.025 * s_, 0.02 * s_, (0, 0, 0), bevel=0.006, seg=1)
    zb = z0 + 0.012 + (0.0 if i < 30 else 0.02 * (1 - rr / (R * 0.6))) + (0.02 * rr / (R * 0.55)) * (rr > R * 0.55 * 0.8)
    bmesh.ops.rotate(lump, verts=lump.verts, cent=(0, 0, 0), matrix=Euler((rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28))).to_matrix())
    bmesh.ops.translate(lump, verts=lump.verts, vec=(rr * math.cos(a), rr * math.sin(a), zb)); bm_merge(cb, lump)
  parts.append(mesh_obj(ID + '_coals', cb, m_coals()))
  finish_static(parts)
  mesh_obj(ID + '_fire_stream', cp_flames(0, 0, z0 + 0.04, 0.08, n=7, h=(0.08, 0.2)), m_flame(), parent=ROOT)
  n = content('tongs', 'iron fire tongs', 'tool', ['hold', 'grip', 'stir'], ROOT, (R + 0.25, -0.05, 0), (0, 0, 0.4))
  for s in (-1, 1): mesh_obj(n.name + '_arm%d' % s, bm_box(0.012, 0.5, 0.008, (s * 0.012, 0, 0.004), bevel=0.002), iron, parent=n)
  n = content('charcoal', 'basket of charcoal', 'tool', ['hold', 'carry', 'fuel'], ROOT, (-R - 0.3, 0.1, 0), fuel=True, mass_kg=3)
  wick = mat_once('basketwillow', lambda: flat_mat('woven willow basket wood', (0.30, 0.22, 0.12), rough=0.75, bump=0.8))
  mesh_obj(n.name + '_basket', bm_lathe([(0, 0), (0.13, 0), (0.16, 0.18), (0.152, 0.18), (0.122, 0.008), (0, 0.008)], 32, lambda t, z, r: r * (1 + 0.01 * math.sin(40 * t) * math.sin(80 * z))), wick, parent=n)
  ch = bmesh.new()
  for i in range(30):
    a = rnd.uniform(0, 6.28); rr = 0.1 * math.sqrt(rnd.random()); s_ = rnd.uniform(0.7, 1.2)
    lump = bm_box(0.035 * s_, 0.025 * s_, 0.02 * s_, (0, 0, 0), bevel=0.006, seg=1)
    bmesh.ops.translate(lump, verts=lump.verts, vec=(rr * math.cos(a), rr * math.sin(a), 0.02 + 0.06 * rnd.random() + 0.018 * (i > 18))); bm_merge(ch, lump)
  mesh_obj(n.name + '_lumps', ch, mat_once('charcoal', lambda: flat_mat('charcoal lump char', (0.025, 0.023, 0.022), rough=0.8, spec=0.3, bump=0.8)), parent=n)
  empty(ID + '_light_fire', (0, 0, Hr), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 900, 'kelvin': 1800, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel': ID + '_c_charcoal', 'fuel_kg_h': 0.6, 'heat_w': 4000, 'smoke': True})
  use_point('light', (0, 0, z0 + 0.06), 'switch', target=ID + '_light_fire', press='strike', how=['ember carried from the hearth', 'tinder and steel'])
  use_point('cook', (0, 0, Hr + 0.03), 'cook', heat='hot', over='grill bar')
  use_point('place', (0, 0, Hr + 0.024), 'place', surface=[0.03, 0.4], height=round(Hr + 0.024, 3))
  use_point('warm', (0, -0.8, 0.0), 'warm', radius_m=1.6, heat_w=4000, facing=[0, 1])
  META.update(cue='amb_brazier', era='III', type='brazier', mass_kg=22, front=[0, -1])

# ---- era III-IV gaps (12 Dec 17:20): settle (IV), candle_stand (IV), amphora_rack (III), mortar_pestle (III)
@room_recipe
def r_settle():
  # Era IV oak settle 1.40 x 0.50: high panelled back (1.45 m) that keeps the draught off a fireside, shaped arms,
  # the seat is a hinged lid over a box (blankets kept dry by the fire); seat 0.44 m.
  parts = []
  oak = scan_mat('settle oak', os.environ.get('OAKSCAN', 'medieval_wood'), '2k', rough_min=0.5, spec=0.35, sat=0.6, target=(0.19, 0.12, 0.07))   # 14 Dec: dark aged oak, as surviving settles in photos (was mid oak: typicality 0)
  inner = mat_once('settleinside', lambda: flat_mat('box inside oak wood', (0.30, 0.21, 0.12), rough=0.6, bump=0.3))
  iron = mat_once('settleiron', lambda: flat_mat('hand forged iron metal', (0.12, 0.11, 0.10), rough=0.55, metal=1.0))
  wool = scan_mat('settle blanket wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.6, target=(0.38, 0.22, 0.12))
  L, D, Hs, Hb, T = 1.4, 0.5, 0.44, 1.45, 0.025; yb = D / 2 - 0.04   # back panel plane
  for sx in (-1, 1):
    e = bm_box(T + 0.01, D, 0.66, (sx * (L / 2 - (T + 0.01) / 2), 0, 0.33), bevel=0.003)
    parts.append(mesh_obj(ID + '_end%d' % sx, e, oak, grain=2))
    parts.append(mesh_obj(ID + '_arm%d' % sx, bm_box(0.06, D - 0.04, 0.04, (sx * (L / 2 - 0.03), -0.01, 0.68), bevel=0.012, seg=2), oak, grain=1))
  parts.append(mesh_obj(ID + '_front', bm_box(L - 2 * (T + 0.01), T, Hs - 0.03 - 0.03, (0, -D / 2 + 0.06, 0.03 + (Hs - 0.06) / 2), bevel=0.002), oak, grain=0))
  parts.append(mesh_obj(ID + '_floor', bm_box(L - 2 * (T + 0.01), D - 0.12, 0.018, (0, 0.0, 0.06), bevel=0.0015), inner))
  parts.append(mesh_obj(ID + '_back', bm_box(L - 0.02, 0.03, Hb - 0.03, (0, yb + 0.015, 0.015 + (Hb - 0.03) / 2), bevel=0.003), oak, grain=2))
  # 14 Dec: real settles are joined frame-and-panel: stiles, rails and muntins standing proud of the boards, two rows of
  # four fields in the back and three in the box front (was three applied slabs on plain boards: typicality 0)
  fy = yb - 0.01; zr = [Hs + 0.03, Hs + 0.03 + 0.07 + 0.42, Hb - 0.14]; rh = 0.07; xs = [-L / 2 + 0.035 + k * (L - 0.07) / 4 for k in range(5)]
  for z in zr: parts.append(mesh_obj(ID + '_brail%d' % len(parts), bm_box(L - 0.06, 0.02, rh, (0, fy, z + rh / 2), bevel=0.004), oak, grain=0))
  for r in range(2):
    z0, z1 = zr[r] + rh, zr[r + 1]
    for k, x in enumerate(xs): parts.append(mesh_obj(ID + '_mun%d' % len(parts), bm_box(0.06 if 0 < k < 4 else 0.05, 0.02, z1 - z0, (x, fy, (z0 + z1) / 2), bevel=0.004), oak, grain=2))
    for k in range(4):
      fw = (xs[k + 1] - xs[k]) - 0.07; parts.append(mesh_obj(ID + '_field%d' % len(parts), bm_box(fw, 0.008, z1 - z0 - 0.02, ((xs[k] + xs[k + 1]) / 2, yb - 0.004, (z0 + z1) / 2), bevel=0.006, seg=2), oak, grain=2))
  fz0, fz1 = 0.06, Hs - 0.04; fyf = -D / 2 + 0.06 - T / 2 - 0.009; xf = [-(L / 2 - 0.05) + k * (L - 0.1) / 3 for k in range(4)]
  for z in (fz0, fz1 - 0.05): parts.append(mesh_obj(ID + '_frail%d' % len(parts), bm_box(L - 2 * (T + 0.01) - 0.004, 0.018, 0.05, (0, fyf, z + 0.025), bevel=0.003), oak, grain=0))
  for k, x in enumerate(xf[1:-1]): parts.append(mesh_obj(ID + '_fmun%d' % k, bm_box(0.05, 0.018, fz1 - fz0 - 0.1, (x, fyf, (fz0 + fz1) / 2), bevel=0.003), oak, grain=2))
  parts.append(mesh_obj(ID + '_crest', bm_box(L + 0.02, 0.06, 0.06, (0, yb + 0.01, Hb - 0.03), bevel=0.01, seg=2), oak, grain=0))
  parts.append(mesh_obj(ID + '_seatrail', bm_box(L - 2 * (T + 0.01), 0.05, 0.03, (0, yb - 0.025, Hs - 0.022 - 0.001 - 0.015), bevel=0.002), oak, grain=0))
  finish_static(parts)
  lw = L - 2 * 0.06 - 0.006; sw_ = (L - 2 * (T + 0.01) - lw) / 2 - 0.002
  finish_static([mesh_obj(ID + '_seatend%d' % sx, bm_box(sw_, yb - 0.05 - (-D / 2 + 0.045), 0.022, (sx * (lw / 2 + 0.002 + sw_ / 2), (yb - 0.05 + (-D / 2 + 0.045)) / 2, Hs - 0.011), bevel=0.002), oak, grain=0) for sx in (-1, 1)])
  ld = yb - 0.05 - (-D / 2 + 0.045)
  lid = empty(ID + '_lid', (0, yb - 0.05, Hs - 0.022), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -80, 'mass_kg': 6})
  mesh_obj(lid.name + '_board', bm_box(lw, ld, 0.022, (0, -ld / 2, 0.011), bevel=0.003), oak, parent=lid, grain=0)
  for sx in (-1, 1): mesh_obj(lid.name + '_hinge%d' % sx, bm_box(0.05, 0.08, 0.003, (sx * 0.4, -0.04, 0.0235), bevel=0.001), iron, parent=lid)
  n = content('blanket', 'folded wool blankets', 'tool', ['cover', 'sleep', 'hold'], ROOT, (-0.2, -0.02, 0.069))
  mesh_obj(n.name + '_fold', bm_box(0.6, 0.3, 0.16, (0, 0, 0.08), bevel=0.03, seg=3), wool, parent=n)
  for k in range(3): use_point('sit%d' % k, ((k - 1) * 0.42, -0.08, Hs), 'sit', seat_h=Hs, facing=[0, -1])
  use_point('open_lid', (0, -D / 2 - 0.45, 0.8), 'open', target='lid', reach=0.6)
  use_point('store', (0, 0, 0.25), 'store', volume_l=round(lw * (D - 0.12) * 0.34 * 1000))
  META.update(era='IV', type='chest', mass_kg=55, front=[0, -1], seats=3)

@room_recipe
def r_candle_stand():
  # Era IV wrought-iron floor candle stand 1.25 m: tripod foot, square stem, a drip pan and two prickets carrying
  # beeswax candles; a spare candle and a snuffer hang from it.
  parts = []
  iron = mat_once('standiron', lambda: flat_mat('hand forged iron metal', (0.11, 0.10, 0.095), rough=0.55, metal=1.0, bump=0.5))
  wax = mat_once('beeswax', lambda: flat_mat('beeswax candle wax', (0.62, 0.45, 0.18), rough=0.4, spec=0.5))
  H = 1.25
  for k in range(3):
    a = 2 * math.pi * k / 3 + 0.3
    parts.append(mesh_obj(ID + '_foot%d' % k, bm_tube([Vector((0, 0, 0.22)), Vector((math.cos(a) * 0.12, math.sin(a) * 0.12, 0.07)), Vector((math.cos(a) * 0.22, math.sin(a) * 0.22, 0.012))], 0.011, 8), iron))
    parts.append(mesh_obj(ID + '_toe%d' % k, bm_box(0.04, 0.04, 0.01, (math.cos(a) * 0.23, math.sin(a) * 0.23, 0.005), bevel=0.003), iron))
  parts.append(mesh_obj(ID + '_stem', bm_box(0.018, 0.018, H - 0.2, (0, 0, 0.2 + (H - 0.2) / 2), bevel=0.002), iron))
  parts.append(mesh_obj(ID + '_arm', bm_box(0.36, 0.014, 0.012, (0, 0, H - 0.04), bevel=0.002), iron))
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_pan%d' % sx, bm_lathe([(0, 0), (0.05, 0), (0.055, 0.012), (0.051, 0.012), (0.046, 0.003), (0, 0.003)], 32), iron)); parts[-1].location = (sx * 0.17, 0, H - 0.034)
    parts.append(mesh_obj(ID + '_pricket%d' % sx, bm_tube([Vector((sx * 0.17, 0, H - 0.031)), Vector((sx * 0.17, 0, H + 0.01))], 0.003, 6), iron))
  parts.append(mesh_obj(ID + '_hook', bm_tube([Vector((0, 0.009, 0.9)), Vector((0, 0.04, 0.9)), Vector((0, 0.04, 0.87))], 0.003, 6), iron))
  finish_static(parts)
  for sx in (-1, 1):
    n = content('candle%d' % (0 if sx < 0 else 1), 'beeswax candle', 'tool', ['burn', 'fit', 'carry'], ROOT, (sx * 0.17, 0, H - 0.031), burns_h=8)
    mesh_obj(n.name + '_wax', bm_lathe([(0, 0), (0.014, 0), (0.0135, 0.2), (0.009, 0.205), (0, 0.205)], 20), wax, parent=n)
    mesh_obj(n.name + '_wick', bm_tube([Vector((0, 0, 0.204)), Vector((0.001, 0, 0.215))], 0.0012, 6), mat_once('wick', lambda: flat_mat('flax wick sooted', (0.18, 0.15, 0.12), rough=0.8)), parent=n)
  fl = bmesh.new()
  for sx in (-1, 1):
    fs = bm_lathe([(0, 0), (0.005, 0.003), (0.0045, 0.012), (0.002, 0.024), (0, 0.032)], 10); bmesh.ops.translate(fs, verts=fs.verts, vec=(sx * 0.17, 0, H - 0.031 + 0.214)); bm_merge(fl, fs)
  mesh_obj(ID + '_fire_stream', fl, mat_once('candleflame', lambda: flat_mat('candle flame emissive', (1.0, 0.6, 0.2), rough=0.5, emit=((1.0, 0.55, 0.18), 6.0), alpha=0.8)), parent=ROOT)
  n = content('snuffer', 'iron candle snuffer', 'tool', ['hold', 'snuff'], ROOT, (0, 0.04, 0.869), hangs=True)
  mesh_obj(n.name + '_cone', bm_lathe([(0, -0.05), (0.018, -0.05), (0.006, -0.02), (0, -0.018)], 16), iron, parent=n)
  mesh_obj(n.name + '_stick', bm_tube([Vector((0, 0, -0.02)), Vector((0, 0, 0.0))], 0.003, 6), iron, parent=n)
  empty(ID + '_light_fire', (0, 0, H + 0.2), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 26, 'kelvin': 1900, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel': ID + '_c_candle0', 'burn_h': 8})
  use_point('light', (0.17, 0, H + 0.19), 'switch', target=ID + '_light_fire', press='strike', how=['taper lit at the hearth'])
  use_point('carry', (0, 0, 0.7), 'carry', grip='two_hand')
  META.update(era='IV', type='lamp', mass_kg=6, front=[0, -1])

@room_recipe
def r_amphora_rack():
  # Era III storeroom rack: a timber frame with a pierced shelf holding three pointed-base amphorae (two of wine, one
  # of olive oil) stoppered with clay over cork; a ladle and a drinking cup on the top board.
  parts = []
  wood = scan_mat('rack timber', 'rough_wood', '2k', rough_min=0.6, sat=0.7, target=(0.38, 0.29, 0.20))
  clay = scan_mat('amphora fired clay', 'clay_plaster', '1k', rough_min=0.7, sat=0.75, target=(0.52, 0.32, 0.20))
  P = 0.34; L, D, H = 4 * P + 0.12, 0.4, 0.78; zs = 0.32; x0 = -L / 2 + 0.06   # three amphora bays + one board bay
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_post%d%d' % (sx, sy), bm_box(0.06, 0.06, H, (sx * (L / 2 - 0.03), sy * (D / 2 - 0.03), H / 2), bevel=0.004), wood, grain=2))
  for sy in (-1, 1):
    parts.append(mesh_obj(ID + '_rail%d' % sy, bm_box(L - 0.12, 0.05, 0.06, (0, sy * (D / 2 - 0.03), zs), bevel=0.004), wood, grain=0))
    parts.append(mesh_obj(ID + '_toprail%d' % sy, bm_box(L - 0.12, 0.05, 0.05, (0, sy * (D / 2 - 0.03), H - 0.025), bevel=0.004), wood, grain=0))
  edges = [x0]
  for k in range(3): c = x0 + (k + 0.5) * P; edges += [c - 0.06, c + 0.06]
  edges += [x0 + 4 * P]
  for k in range(4):   # slats between the toe gaps; the last one is the whole board bay
    a_, b_ = edges[2 * k], edges[2 * k + 1]
    parts.append(mesh_obj(ID + '_slat%d' % k, bm_box(b_ - a_, D - 0.11, 0.03, ((a_ + b_) / 2, 0, zs + 0.015), bevel=0.003), wood, grain=1))
  finish_static(parts)
  xs = [x0 + (k + 0.5) * P for k in range(3)]; xb = x0 + 3.5 * P
  # amphora: pointed toe passes through the slot, shoulder rests on the slat edges at zs+0.03
  prof = [(0, -0.2), (0.025, -0.19), (0.07, -0.05), (0.13, 0.1), (0.15, 0.28), (0.13, 0.4), (0.06, 0.45), (0.04, 0.5), (0.045, 0.56), (0.04, 0.57), (0.032, 0.57), (0.034, 0.5), (0.05, 0.45), (0.12, 0.4), (0.14, 0.28), (0.12, 0.1), (0.06, -0.04), (0.012, -0.17), (0, -0.175)]
  for k, (what, liq, rgb) in enumerate((('wine', 'wine', (0.20, 0.02, 0.04)), ('wine', 'wine', (0.20, 0.02, 0.04)), ('oil', 'olive oil', (0.55, 0.45, 0.12)))):
    zt = zs + 0.03 + 0.0815   # the jar is 0.12 m across 8.15 cm above its toe origin: there it sits on the slat edges of the 0.12 m gap
    kind = 'drink' if what == 'wine' else 'ingredient'
    uses = ['open', 'pour', 'drink'] if what == 'wine' else ['open', 'pour', 'cook']
    n = content('amphora%d' % k, 'amphora of ' + liq, kind, uses, ROOT, (xs[k], 0, zt), liquid=liq, volume_l=18, close='clay over cork stopper', seated=True)
    a = mesh_obj(n.name + '_jar', bm_lathe(prof, 32), clay, parent=n)
    for s in (-1, 1): mesh_obj(n.name + '_handle%d' % s, bm_tube([Vector((s * 0.04, 0, 0.53)), Vector((s * 0.1, 0, 0.53)), Vector((s * 0.12, 0, 0.44))], 0.014, 8), clay, parent=n)
    mesh_obj(n.name + '_' + liq.replace(' ', '_'), bm_lathe([(0, -0.165), (0.05, -0.04), (0.11, 0.1), (0.13, 0.28), (0.11, 0.38), (0, 0.38)], 32), mat_once('liq_' + what, lambda rgb=rgb, liq=liq: flat_mat(liq + ' drink liquid', rgb, rough=0.05, spec=0.5, micro=False)), parent=n)
    st = empty(n.name + '_stopper', (0, 0, 0.57), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.04, 'detach': True, 'no_inside': True})
    mesh_obj(st.name + '_plug', bm_lathe([(0, -0.03), (0.031, -0.03), (0.031, 0.0), (0.045, 0.0), (0.045, 0.012), (0, 0.016)], 24), mat_once('stopclay', lambda: flat_mat('stopper unfired clay', (0.36, 0.28, 0.20), rough=0.85)), parent=st)
  n = content('cup', 'clay drinking cup', 'tool', ['hold', 'fill', 'drink'], ROOT, (xb - 0.07, -0.05, zs + 0.03), volume_l=0.25)
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (0.03, 0), (0.045, 0.07), (0.041, 0.07), (0.027, 0.005), (0, 0.005)], 32), clay, parent=n)
  n = content('ladle', 'wooden dipper', 'tool', ['hold', 'scoop', 'pour'], ROOT, (xb + 0.08, 0.15, zs + 0.03), (0, 0, -1.5708))
  mesh_obj(n.name + '_bowl', bm_lathe([(0, 0), (0.025, 0), (0.035, 0.03), (0.031, 0.03), (0.022, 0.004), (0, 0.004)], 24), wood, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((0.03, 0, 0.012)), Vector((0.3, 0, 0.012))], 0.008, 8), wood, parent=n)
  use_point('pour', (0, -D / 2 - 0.4, 0.9), 'open', target='amphora0_stopper', reach=0.6)
  use_point('store', (0, 0, zs + 0.3), 'store', volume_l=54)
  use_point('place', (xb, 0, zs + 0.03), 'place', surface=[P - 0.06, D - 0.12], height=zs + 0.03)
  META.update(era='III', type='store_rack', mass_kg=90, front=[0, -1])

@room_recipe
def r_mortar_pestle():
  # Era III stone mortar and pestle: a ground basalt bowl 0.26 m across, a wooden pestle resting in it, grain inside
  # and a little cloth bag of more beside it. Pounds grain, herbs, salt.
  parts = []
  st = scan_mat('mortar basalt stone', 'rock_face_03', '1k', rough_min=0.6, sat=0.4, target=(0.18, 0.17, 0.16))
  wood = scan_mat('pestle olive wood', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8, target=(0.45, 0.33, 0.20))
  R, Hm = 0.13, 0.15
  # 15 Dec (b3 sparse rooms): the bowl was a shallow cone (held 2 l, 0.25 of its bulk, a mortar must hold what it pounds);
  # a real grinding mortar is a deep round cup worn into the block: 2 cm lip, floor 3 cm up, the outside waisted to a foot
  prof = [(0, 0), (0.085, 0), (0.1, 0.012), (0.118, 0.05), (R, Hm * 0.62), (R, Hm - 0.006), (R - 0.006, Hm), (R - 0.02, Hm), (R - 0.024, Hm - 0.008),
          (0.104, 0.115), (0.096, 0.08), (0.08, 0.052), (0.055, 0.036), (0.025, 0.03), (0, 0.029)]
  parts.append(mesh_obj(ID + '_bowl', bm_lathe(prof, 40, lambda t, z, r: r * (1 + 0.012 * math.sin(3 * t + 9 * z))), st))
  finish_static(parts)
  n = content('grain', 'barley being pounded', 'ingredient', ['grind', 'cook'], ROOT, (0, 0, 0.0295))
  mesh_obj(n.name + '_heap', bm_lathe([(0, 0.0), (0.06, 0.0095), (0.072, 0.017), (0, 0.025)], 32), mat_once('barley', lambda: flat_mat('barley grain food', (0.30, 0.22, 0.11), rough=0.7, bump=0.8)), parent=n)
  n = content('pestle', 'olive-wood pestle', 'tool', ['hold', 'pound', 'grind'], ROOT, (0, 0, -0.0215))
  p0 = Vector((0.0, 0.0, 0.07)); p1 = Vector((0.0, 0.21, Hm + 0.09))
  mesh_obj(n.name + '_club', bm_taper_leg(p0, p1, 0.05, 0.03, round_=True, seg=14), wood, parent=n)
  n = content('bag', 'linen bag of barley', 'tool', ['open', 'pour', 'carry'], ROOT, (0.3, -0.05, 0), holds='barley', mass_kg=1.5)
  # sack: soft body slumped on its base, gathered at the neck under a tied cord, the mouth flared open in ruffled folds
  # showing the barley; folds deepen toward the neck where the cloth bunches
  def fold(t, z, r):
    g = min(1.0, max(0.0, (z - 0.06) / 0.11)) if z < 0.175 else 1.0 - 0.5 * min(1.0, (z - 0.175) / 0.05)
    return r * (1 + (0.025 + 0.22 * g) * math.sin(11 * t + 3 * math.sin(2 * t)) + 0.03 * math.sin(3 * t + 7 * z) + 0.02 * math.sin(23 * t) * g)
  prof = [(0, 0), (0.06, 0.0), (0.085, 0.012), (0.098, 0.045), (0.094, 0.09), (0.075, 0.13), (0.04, 0.163), (0.026, 0.175), (0.03, 0.185), (0.05, 0.205),
          (0.062, 0.222), (0.058, 0.226), (0.045, 0.21), (0.024, 0.19), (0.019, 0.18), (0, 0.18)]
  sk = bm_lathe(prof, 64, fold)
  for v in sk.verts: v.co.x += 0.012 * (v.co.z / 0.22) ** 2   # the full top flops a little to one side
  mesh_obj(n.name + '_sack', sk, mat_once('sacklinen', lambda: scan_mat('bag rough linen cloth', 'rough_linen', '1k', rough_min=0.85, sat=0.55, target=(0.36, 0.29, 0.19))), parent=n)
  cord = bm_tube([Vector((math.cos(2 * math.pi * k / 16) * 0.029 + 0.012 * (0.175 / 0.22) ** 2, math.sin(2 * math.pi * k / 16) * 0.029, 0.176)) for k in range(17)], 0.0035, 8)
  mesh_obj(n.name + '_cord', cord, mat_once('sackcord', lambda: flat_mat('tie cord hemp rope fibre', (0.20, 0.15, 0.09), rough=0.85, bump=0.5)), parent=n)
  mesh_obj(n.name + '_tail', bm_tube([Vector((0.04, 0.0, 0.176)), Vector((0.06, -0.01, 0.15)), Vector((0.07, -0.015, 0.11))], 0.003, 6), mat_once('sackcord', lambda: None), parent=n)
  gz = bm_lathe([(0, 0.19), (0.015, 0.188), (0.014, 0.182), (0, 0.182)], 24); bmesh.ops.translate(gz, verts=gz.verts, vec=(0.012 * (0.186 / 0.22) ** 2, 0, 0))
  mesh_obj(n.name + '_grain', gz, mat_once('barley', lambda: None), parent=n)
  use_point('grind', (0, -0.45, 0), 'grind', facing=[0, 1], kneel=True)
  META.update(era='III', type='mortar', mass_kg=11, front=[0, -1])

# ---- next gaps (12 Dec 18:30): dining_couch (III), writing_bureau (V), longcase_clock (V), wash_tub (IV)
@room_recipe
def r_dining_couch():
  # Era III dining couch 2.0 x 0.85: turned wooden legs, a raised headrest scroll at one end, a stuffed wool mattress
  # with a striped cover, two cushions and a folded throw; people reclined on their left elbow to eat.
  parts = []
  wood = scan_mat('couch walnut', 'walnut_veneer', '2k', rough_min=0.5, spec=0.35, sat=0.85, target=(0.30, 0.20, 0.12))
  cover = scan_mat('couch wool cover', 'wool_boucle', '1k', rough_min=0.85, sat=0.6, target=(0.42, 0.20, 0.10))
  cush = scan_mat('cushion linen cover', 'rough_linen', '1k', rough_min=0.85, sat=0.55, target=(0.55, 0.45, 0.28))
  wool = scan_mat('couch throw wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.6, target=(0.22, 0.25, 0.32))
  L, W, Z = 2.0, 0.85, 0.46; fz = Z - 0.12
  for sx in (-1, 1):
    for sy in (-1, 1):
      prof = [(0, 0), (0.03, 0), (0.04, 0.03), (0.028, 0.08), (0.045, 0.14), (0.03, 0.2), (0.035, fz - 0.06), (0.045, fz - 0.04), (0.045, fz - 0.005), (0, fz - 0.005)]
      lg = mesh_obj(ID + '_leg%d%d' % (sx, sy), bm_lathe(prof, 20), wood, grain=2); lg.location = (sx * (L / 2 - 0.08), sy * (W / 2 - 0.08), 0); parts.append(lg)
  parts.append(mesh_obj(ID + '_frame', bm_box(L, W, 0.1, (0, 0, fz - 0.05), bevel=0.01, seg=2), wood, grain=0))
  hx = -L / 2 + 0.05   # headrest scroll rising at the -x end
  bm = bm_box(0.08, W - 0.04, 0.34, (hx, 0, fz + 0.17), bevel=0.03, seg=3)
  for v in bm.verts: v.co.x -= 0.06 * ((v.co.z - fz) / 0.34) ** 2   # it sweeps outward as it rises
  parts.append(mesh_obj(ID + '_headrest', bm, wood, grain=2))
  mt = 0.12; m = bm_box(L - 0.12, W - 0.06, mt, (0.04, 0, fz + mt / 2), bevel=0.04, seg=4)
  for v in m.verts:
    if v.co.z > fz + mt - 0.01: v.co.z -= 0.008 * (1 - (2 * (v.co.x - 0.04) / L) ** 2)
  parts.append(mesh_obj(ID + '_mattress', m, cover))
  finish_static(parts)
  top = fz + mt
  for k, y in enumerate((-0.18, 0.18)):
    n = content('cushion%d' % k, 'stuffed linen cushion', 'tool', ['rest', 'hold'], ROOT, (hx + 0.27, y, top - 0.004), (0, 0, 0.1 * (k - 0.5)))
    c = bm_box(0.36, 0.34, 0.16, (0, 0, 0.08), bevel=0.07, seg=5)
    for v in c.verts: v.co.z = 0.08 + (v.co.z - 0.08) * (1 - 0.55 * (abs(v.co.x) / 0.18) ** 3) * (1 - 0.45 * (abs(v.co.y) / 0.17) ** 3)
    zmin = min(v.co.z for v in c.verts)
    for v in c.verts: v.co.z -= zmin
    mesh_obj(n.name + '_pad', c, cush, parent=n)
  n = content('throw', 'folded wool throw', 'tool', ['cover', 'hold'], ROOT, (L / 2 - 0.35, 0, top - 0.004))
  mesh_obj(n.name + '_fold', bm_box(0.4, W - 0.2, 0.05, (0, 0, 0.025), bevel=0.02, seg=3), wool, parent=n)
  use_point('lie', (0.05, 0, top + 0.02), 'lie', head=[hx + 0.3, 0], length=1.8)
  use_point('sit', (0.2, -W / 2 + 0.15, top), 'sit', seat_h=round(top, 3), facing=[0, -1])
  use_point('recline_eat', (hx + 0.4, 0, top + 0.25), 'eat', posture='reclining on the left elbow', reach_table=[0, -W / 2 - 0.4])
  META.update(era='III', type='sofa', mass_kg=60, front=[0, -1], sleeps=1)

@room_recipe
def r_writing_bureau():
  # Era V slope-front writing bureau 0.95 x 0.50 x 1.05: three long drawers, a fall-front writing lid on lopers that
  # opens to a baize writing surface; pigeonholes inside with letters, an inkwell, a dip pen, a ledger and paper.
  parts = []
  mah = scan_mat('bureau mahogany', 'walnut_veneer', '2k', rough_min=0.4, spec=0.4, sat=0.9, target=(0.28, 0.13, 0.08))
  inner = mat_once('bureauinside', lambda: flat_mat('drawer inside oak wood', (0.36, 0.26, 0.15), rough=0.6, bump=0.3))
  baize = mat_once('baize', lambda: scan_mat('writing baize green wool', 'wool_boucle', '1k', rough_min=0.9, sat=0.7, target=(0.10, 0.20, 0.10)))
  brass = mat_once('bureaubrass', lambda: flat_mat('handle brass metal', (0.75, 0.6, 0.35), rough=0.3, metal=1.0))
  W, D, Hb, T = 0.95, 0.5, 0.78, 0.02   # Hb = top of the drawer carcase = writing height
  Ht = 1.05; dtop = 0.24   # desk section depth at the top
  for sx in (-1, 1):
    sd = bm_box(T, D, Hb, (sx * (W / 2 - T / 2), 0, Hb / 2), bevel=0.002)
    up = bm_box(T, dtop, Ht - Hb, (sx * (W / 2 - T / 2), D / 2 - dtop / 2, Hb + (Ht - Hb) / 2), bevel=0.002)
    bm_merge(sd, up); parts.append(mesh_obj(ID + '_side%d' % sx, sd, mah, grain=2))
    tri = bmesh.new(); vs = [tri.verts.new(p) for p in ((sx * (W / 2 - T), -D / 2, Hb), (sx * (W / 2), -D / 2, Hb), (sx * (W / 2), D / 2 - dtop, Ht), (sx * (W / 2 - T), D / 2 - dtop, Ht), (sx * (W / 2 - T), D / 2 - dtop, Hb), (sx * (W / 2), D / 2 - dtop, Hb))]
    tri.faces.new((vs[0], vs[1], vs[5], vs[4])); tri.faces.new((vs[4], vs[5], vs[2], vs[3])); tri.faces.new((vs[0], vs[3], vs[2], vs[1])); tri.faces.new((vs[0], vs[4], vs[3])); tri.faces.new((vs[1], vs[2], vs[5]))
    bmesh.ops.recalc_face_normals(tri, faces=tri.faces[:]); parts.append(mesh_obj(ID + '_cheek%d' % sx, tri, mah, grain=2))
  parts.append(mesh_obj(ID + '_top', bm_box(W, dtop, T, (0, D / 2 - dtop / 2, Ht - T / 2), bevel=0.003), mah, grain=0))
  parts.append(mesh_obj(ID + '_back', bm_box(W - 2 * T, 0.01, Ht - 0.02, (0, D / 2 - 0.005, (Ht - 0.02) / 2 + 0.02)), inner))
  parts.append(mesh_obj(ID + '_plinth', bm_box(W - 2 * T, 0.02, 0.07, (0, -D / 2 + 0.01, 0.035), bevel=0.002), mah, grain=0))
  parts.append(mesh_obj(ID + '_bed', bm_box(W - 2 * T, D - 0.03, T, (0, 0.005, Hb - T / 2), bevel=0.0015), baize))
  parts.append(mesh_obj(ID + '_apron', bm_box(W - 2 * T, 0.02, Hb - 0.72 - T, (0, -D / 2 + 0.01, 0.72 + (Hb - 0.72 - T) / 2), bevel=0.002), mah, grain=0))   # front rail under the fall
  for k in range(3): parts.append(mesh_obj(ID + '_runner%d' % k, bm_box(W - 2 * T, D - 0.02, 0.012, (0, 0, 0.07 + k * 0.22 - 0.006 + 0.0)), inner))
  ph = Ht - Hb - T   # pigeonholes along the back of the desk well
  parts.append(mesh_obj(ID + '_phbase', bm_box(W - 2 * T, 0.16, 0.012, (0, D / 2 - 0.09, Hb + 0.006)), inner))
  for k in range(6): parts.append(mesh_obj(ID + '_phdiv%d' % k, bm_box(0.008, 0.16, ph - 0.013, (-W / 2 + T + (k + 1) * (W - 2 * T) / 7, D / 2 - 0.09, Hb + 0.012 + (ph - 0.013) / 2)), inner))
  parts.append(mesh_obj(ID + '_phshelf', bm_box(W - 2 * T, 0.16, 0.008, (0, D / 2 - 0.09, Hb + 0.012 + 0.11)), inner))
  finish_static(parts)
  for k in range(3):
    z0 = 0.07 + k * 0.22; dh = 0.21
    dr = empty(ID + '_drawer%d' % k, (0, -D / 2, z0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.36, 'mass_kg': 4})
    mesh_obj(dr.name + '_front', bm_box(W - 2 * T - 0.004, 0.02, dh - 0.004, (0, -0.01, dh / 2), bevel=0.003), mah, parent=dr, grain=0)
    db = bmesh.new(); bw, bd, bh = W - 2 * T - 0.03, D - 0.07, dh - 0.04
    for (sx_, sy_, sz_, c_) in ((0.01, bd, bh, (-bw / 2 + 0.005, bd / 2, 0.006 + bh / 2)), (0.01, bd, bh, (bw / 2 - 0.005, bd / 2, 0.006 + bh / 2)), (bw, 0.01, bh, (0, bd - 0.005, 0.006 + bh / 2)), (bw, bd, 0.008, (0, bd / 2, 0.01))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_))
    mesh_obj(dr.name + '_box', db, inner, parent=dr)
    for sx in (-1, 1): mesh_obj(dr.name + '_pull%d' % sx, bm_tube([Vector((sx * 0.25 - 0.04, -0.022, dh / 2)), Vector((sx * 0.25 - 0.04, -0.04, dh / 2 - 0.01)), Vector((sx * 0.25 + 0.04, -0.04, dh / 2 - 0.01)), Vector((sx * 0.25 + 0.04, -0.022, dh / 2))], 0.004, 8), brass, parent=dr)
  # fall front: hinged along its bottom edge at the carcase top front; closed it lies on the slope, open it is flat
  sl = math.hypot(D - dtop, Ht - Hb); ang = math.degrees(math.atan2(Ht - Hb, D - dtop))
  ff = empty(ID + '_fall', (0, -D / 2, Hb), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': round(180 - ang, 1), 'mass_kg': 5, 'stay': 'lopers'})   # folds forward over its hinge to lie flat at writing height
  f = bm_box(W - 2 * T - 0.004, sl, 0.018, (0, sl / 2, 0.009 + 0.001), bevel=0.003)
  bmesh.ops.rotate(f, verts=f.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(ang), 3, 'X'))
  mesh_obj(ff.name + '_lid', f, mah, parent=ff, grain=0)
  # inside: ledger, paper, inkwell, pen, letters in the pigeonholes
  n = content('ledger', 'bound account ledger', 'tool', ['hold', 'read', 'write'], ROOT, (-0.22, -0.02, Hb + 0.0005))
  mesh_obj(n.name + '_book', bm_box(0.24, 0.32, 0.035, (0, 0, 0.0175), bevel=0.003), mat_once('ledgercloth', lambda: flat_mat('book cloth 0.20 binding', (0.20, 0.06, 0.04), rough=0.6, spec=0.35)), parent=n)
  n = content('paper', 'sheets of writing paper', 'tool', ['hold', 'write'], ROOT, (0.08, -0.06, Hb + 0.0005), (0, 0, 0.08))
  mesh_obj(n.name + '_sheets', bm_box(0.21, 0.3, 0.004, (0, 0, 0.002)), mat_once('paperlaid', lambda: flat_mat('laid writing paper print', (0.80, 0.76, 0.66), rough=0.85, spec=0.3)), parent=n)
  n = content('inkwell', 'glass inkwell of iron-gall ink', 'tool', ['open', 'dip'], ROOT, (0.38, -0.02, Hb + 0.0005), holds='ink')
  mesh_obj(n.name + '_glass', bm_lathe([(0, 0), (0.03, 0), (0.03, 0.04), (0.012, 0.05), (0.012, 0.058), (0.009, 0.058), (0.009, 0.048), (0.026, 0.04), (0.026, 0.004), (0, 0.004)], 24), mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0)), parent=n)
  mesh_obj(n.name + '_ink', bm_lathe([(0, 0.0045), (0.0255, 0.0045), (0.0255, 0.025), (0, 0.025)], 24), mat_once('ink', lambda: flat_mat('oak gall ink liquid', (0.015, 0.012, 0.02), rough=0.05, spec=0.5, micro=False)), parent=n)
  n = content('pen', 'dip pen with steel nib', 'tool', ['hold', 'write', 'dip'], ROOT, (0.26, -0.06, Hb + 0.0005), (0, 0, 1.5708))
  mesh_obj(n.name + '_holder', bm_tube([Vector((-0.08, 0, 0.005)), Vector((0.08, 0, 0.005))], 0.005, 10), mat_once('penwood', lambda: flat_mat('pen holder ebonised wood', (0.04, 0.03, 0.025), rough=0.4)), parent=n)
  mesh_obj(n.name + '_nib', bm_tube([Vector((0.08, 0, 0.005)), Vector((0.1, 0, 0.003))], 0.002, 8), mat_once('nib', lambda: flat_mat('nib steel metal', (0.5, 0.5, 0.5), rough=0.3, metal=1.0)), parent=n)
  n = content('letters', 'bundle of letters', 'tool', ['hold', 'read'], ROOT, (-W / 2 + T + 1.5 * (W - 2 * T) / 7, D / 2 - 0.09, Hb + 0.012))
  mesh_obj(n.name + '_stack', bm_box(0.09, 0.13, 0.05, (0, 0, 0.025), bevel=0.003), mat_once('letterpaper', lambda: flat_mat('letter paper print', (0.72, 0.66, 0.52), rough=0.85, spec=0.3)), parent=n)
  use_point('work', (0, -D / 2 - 0.55, 0), 'work', facing=[0, 1], height=Hb, needs='open fall')
  use_point('open_fall', (0, -D / 2 - 0.45, 0.9), 'open', target='fall', reach=0.6)
  use_point('place', (0, -0.05, Hb), 'place', surface=[W - 0.1, 0.25], height=Hb)
  META.update(era='V', type='desk', mass_kg=55, front=[0, -1])

@room_recipe
def r_longcase_clock():
  # Era V longcase clock 0.50 x 0.28 x 2.10: oak case, hood with a glazed door over a painted dial, a trunk door
  # showing the brass pendulum and two weights on gut lines; winding key on a hook inside the trunk. Strikes hours.
  parts = []
  oak = scan_mat('clock case oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.4, sat=0.85, target=(0.34, 0.22, 0.13))
  inner = mat_once('clockinside', lambda: flat_mat('case inside oak wood', (0.22, 0.15, 0.09), rough=0.6, bump=0.3))
  brass = mat_once('clockbrass', lambda: flat_mat('pendulum brass metal', (0.75, 0.6, 0.35), rough=0.25, metal=1.0))
  dialm = mat_once('dial', lambda: image_mat('painted clock dial print', _dial_img(), 0.5, spec=0.4))
  Wc, Dc, Hc = 0.5, 0.28, 2.1; Tt = 0.018
  parts.append(mesh_obj(ID + '_base', bm_box(Wc, Dc, 0.45, (0, 0, 0.225), bevel=0.004), oak, grain=2))
  wt, dt = 0.36, 0.2
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_tside%d' % sx, bm_box(Tt, dt, 1.1, (sx * (wt / 2 - Tt / 2), 0.02, 0.45 + 0.55), bevel=0.002), oak, grain=2))
  parts.append(mesh_obj(ID + '_tback', bm_box(wt - 2 * Tt, 0.012, 1.1, (0, 0.02 + dt / 2 - 0.006, 1.0)), inner))
  parts.append(mesh_obj(ID + '_waist', bm_box(Wc - 0.04, Dc - 0.02, 0.04, (0, 0, 1.57), bevel=0.006), oak, grain=0))
  parts.append(mesh_obj(ID + '_hood', bm_box(Wc, Dc, 0.44, (0, 0, 1.59 + 0.22), bevel=0.004), oak, grain=2))
  parts.append(mesh_obj(ID + '_cornice', bm_box(Wc + 0.04, Dc + 0.03, 0.07, (0, -0.005, Hc - 0.035), bevel=0.012, seg=2), oak, grain=0))
  parts.append(mesh_obj(ID + '_movement', bm_box(0.24, 0.1, 0.22, (0, 0.02, 1.81)), brass))
  d = bm_box(0.3, 0.3, 0.004); planar_uv(d, 0.3, 0.3, 0.5, 0.5)   # dial painted face-up, then stood on the hood front
  bmesh.ops.rotate(d, verts=d.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X')); bmesh.ops.translate(d, verts=d.verts, vec=(0, -Dc / 2 - 0.002, 1.81))
  parts.append(mesh_obj(ID + '_dial', d, dialm, uv=False))
  for k, ang in enumerate((300, 90)):   # hands at ten past ten
    a = math.radians(ang); ln = 0.09 if k == 0 else 0.12
    parts.append(mesh_obj(ID + '_hand%d' % k, bm_tube([Vector((0, -Dc / 2 - 0.006, 1.81)), Vector((math.cos(a) * ln, -Dc / 2 - 0.006, 1.81 + math.sin(a) * ln))], 0.003, 6), mat_once('hands', lambda: flat_mat('clock hands blued steel metal', (0.06, 0.07, 0.10), rough=0.3, metal=1.0))))
  # pendulum + weights inside the trunk
  parts.append(mesh_obj(ID + '_rod', bm_tube([Vector((0, 0.03, 1.69)), Vector((0, 0.03, 0.9))], 0.004, 8), brass))
  bob = bm_lathe([(0, -0.008), (0.06, -0.004), (0.065, 0), (0.06, 0.004), (0, 0.008)], 32); bmesh.ops.rotate(bob, verts=bob.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90), 3, 'X')); bmesh.ops.translate(bob, verts=bob.verts, vec=(0, 0.03, 0.88))
  parts.append(mesh_obj(ID + '_bob', bob, brass))
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_line%d' % sx, bm_tube([Vector((sx * 0.08, 0.06, 1.69)), Vector((sx * 0.08, 0.06, 1.38))], 0.0012, 6), mat_once('gut', lambda: flat_mat('gut line cord fibre', (0.40, 0.32, 0.20), rough=0.6))))
    parts.append(mesh_obj(ID + '_weight%d' % sx, bm_lathe([(0, 0), (0.03, 0), (0.03, 0.2), (0.01, 0.21), (0, 0.21)], 24), brass)); parts[-1].location = (sx * 0.08, 0.06, 1.17)
  parts.append(mesh_obj(ID + '_keyhook', bm_tube([Vector((0.12, 0.112, 1.3)), Vector((0.12, 0.09, 1.3)), Vector((0.12, 0.09, 1.31))], 0.002, 6), brass))
  finish_static(parts)
  td = empty(ID + '_trunk_door', (-wt / 2 + Tt, -dt / 2 + 0.02, 0.5), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -90, 'mass_kg': 2})
  mesh_obj(td.name + '_slab', bm_box(wt - 2 * Tt - 0.004, 0.016, 1.0, ((wt - 2 * Tt) / 2, -0.008, 0.5), bevel=0.003), oak, parent=td, grain=2)
  hd = empty(ID + '_hood_door', (-Wc / 2 + 0.03, -Dc / 2, 1.63), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -95, 'mass_kg': 1, 'no_inside': True})   # opens onto the dial face (winding holes), not a cavity
  fr = bmesh.new()
  for (sx_, sz_, c_) in ((0.36, 0.03, (0.22, -0.014, 0.015)), (0.36, 0.03, (0.22, -0.014, 0.345)), (0.03, 0.298, (0.055, -0.014, 0.18)), (0.03, 0.298, (0.385, -0.014, 0.18))): bm_merge(fr, bm_box(sx_, 0.016, sz_, c_, bevel=0.002))
  mesh_obj(hd.name + '_frame', fr, oak, parent=hd)
  mesh_obj(hd.name + '_glass', bm_box(0.3, 0.003, 0.3, (0.22, -0.016, 0.18)), mat_once('clockglass', lambda: flat_mat('dial window glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0)), parent=hd)
  n = content('key', 'brass winding key', 'tool', ['hold', 'wind'], ROOT, (0.12, 0.09, 1.306), hangs=True)
  mesh_obj(n.name + '_bow', bm_box(0.04, 0.004, 0.03, (0, 0, -0.015), bevel=0.004), brass, parent=n)
  mesh_obj(n.name + '_shank', bm_tube([Vector((0, 0, -0.03)), Vector((0, 0, -0.08))], 0.004, 8), brass, parent=n)
  use_point('read', (0, -Dc / 2 - 1.2, 1.6), 'read', look_at=[0, -Dc / 2, 1.81], what='time')
  use_point('open_hood', (0, -Dc / 2 - 0.5, 1.6), 'open', target='hood_door', reach=0.6)
  use_point('open_trunk', (0, -Dc / 2 - 0.5, 1.0), 'open', target='trunk_door', reach=0.6)
  use_point('wind', (0, -Dc / 2 - 0.3, 1.75), 'wind', tool='key', needs='open hood', note='8-day movement; wind weekly')
  use_point('set', (0, -Dc / 2 - 0.3, 1.81), 'set', how='turn the minute hand forward')
  META.update(era='V', type='clock', mass_kg=48, front=[0, -1], features=['chime'], chime='strikes the hours on a bell')

def _dial_img(n=512):
  yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1; rr = np.sqrt(xx * xx + yy * yy); a = np.arctan2(yy, xx)
  col = np.ones((n, n, 3), np.float32) * np.array((0.86, 0.82, 0.70), np.float32)   # painted ivory
  ring = (np.abs(rr - 0.78) < 0.008) | (np.abs(rr - 0.62) < 0.006)
  ticks = (rr > 0.62) & (rr < 0.78) & (np.abs(((a / (2 * np.pi) * 60) + 0.5) % 1 - 0.5) < 0.06) & (rr > 0.72)
  hours = (rr > 0.63) & (rr < 0.77) & (np.abs(((a / (2 * np.pi) * 12) + 0.5) % 1 - 0.5) < 0.025)
  col[ring | ticks | hours] = (0.05, 0.04, 0.035)
  sp = (rr > 0.86) & (np.sin(a * 4) > 0.2) & (rr < 0.97); col[sp] = (0.35, 0.18, 0.10)   # painted spandrel flowers in the corners
  col *= (1 + 0.03 * np.random.default_rng(5).normal(0, 1, (n, n)))[..., None]
  return np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)])

@room_recipe
def r_wash_tub():
  # Era IV laundry: a coopered oak tub 0.62 m across on a low stool, half full of soapy water, a ribbed wooden
  # washboard leaning in it, a cake of lye soap on the stool's edge, a shirt soaking; a wooden dolly stick beside it.
  parts = []
  oak = scan_mat('tub staves oak', 'rough_wood', '2k', rough_min=0.55, sat=0.75, target=(0.36, 0.27, 0.17))
  iron = mat_once('hoopiron', lambda: flat_mat('hoop iron metal', (0.10, 0.09, 0.085), rough=0.6, metal=1.0, bump=0.5))
  Hs = 0.3; R, Ht = 0.31, 0.34
  parts.append(mesh_obj(ID + '_stooltop', bm_box(0.75, 0.75, 0.04, (0, 0, Hs - 0.02), bevel=0.006), oak, grain=0))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_sleg%d%d' % (sx, sy), bm_taper_leg((sx * 0.3, sy * 0.3, Hs - 0.04), (sx * 0.34, sy * 0.34, 0.0048), 0.05, 0.045, round_=True), oak, grain=2))
  prof = [(0, Hs), (R - 0.02, Hs), (R, Hs + 0.01), (R + 0.03, Hs + Ht), (R + 0.012, Hs + Ht), (R - 0.016, Hs + 0.03), (0, Hs + 0.03)]
  parts.append(mesh_obj(ID + '_tub', bm_lathe(prof, 48, lambda t, z, r: r * (1 + 0.004 * math.cos(24 * t))), oak, grain=None))
  for z in (Hs + 0.06, Hs + Ht - 0.05):
    rr = R + 0.03 * (z - Hs) / Ht + 0.002
    parts.append(mesh_obj(ID + '_hoop%d' % int(z * 100), bm_lathe([(rr - 0.002, z - 0.018), (rr + 0.003, z - 0.018), (rr + 0.003, z + 0.018), (rr - 0.002, z + 0.018)], 48), iron))
  finish_static(parts)
  zw = Hs + 0.03 + 0.17
  n = content('water', 'soapy wash water', 'ingredient', ['wash', 'pour'], ROOT, (0, 0, Hs + 0.0305), liquid='water', volume_l=round(math.pi * (R - 0.01) ** 2 * 0.17 * 1000))
  rw = R - 0.016 + 0.03 * (0.2 / Ht) - 0.0008
  mesh_obj(n.name + '_water', bm_lathe([(0, 0), (R - 0.016 - 0.0008, 0), (rw, zw - Hs - 0.0305), (0, zw - Hs - 0.0305)], 48), mat_once('soapwater', lambda: flat_mat('soapy water liquid', (0.70, 0.72, 0.68), rough=0.15, spec=0.5, transmission=0.5, micro=False)), parent=n)
  n = content('washboard', 'ribbed wooden washboard', 'tool', ['hold', 'scrub', 'wash'], ROOT, (0.0, 0.17, Hs + 0.031), (math.radians(-20), 0, 0))
  mesh_obj(n.name + '_board', bm_box(0.3, 0.02, 0.5, (0, 0, 0.25), bevel=0.004), oak, parent=n, grain=2)
  for k in range(12): mesh_obj(n.name + '_rib%d' % k, bm_box(0.24, 0.008, 0.008, (0, -0.012, 0.12 + k * 0.022), bevel=0.003), oak, parent=n)
  # a wet shirt slung over the rim: in the water on the inside, over the crest, hanging down the outside
  n = content('shirt', 'wet linen shirt over the rim', 'tool', ['wash', 'wring', 'hold'], ROOT, (0, 0, 0), hangs=True)
  top = Hs + Ht; prof = [(-0.30, top - 0.12), (-0.305, top - 0.05), (-0.312, top - 0.008), (-0.322, top + 0.005), (-0.332, top + 0.008), (-0.343, top + 0.004), (-0.352, top - 0.02), (-0.36, top - 0.09), (-0.366, top - 0.2)]
  sb = bmesh.new(); nx = 12; rows = []
  for (y_, z_) in prof:
    rows.append([sb.verts.new(((i / nx - 0.5) * 0.24, y_ * (1 + 0.04 * ((i / nx - 0.5) * 0.24 / 0.34) ** 2) + 0.004 * math.sin(i * 1.7 + z_ * 40), z_ + 0.003 * math.sin(i * 2.3))) for i in range(nx + 1)])
  for j in range(len(rows) - 1):
    for i in range(nx): sb.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
  sb.normal_update(); bmesh.ops.solidify(sb, geom=sb.faces[:], thickness=0.004); bmesh.ops.recalc_face_normals(sb, faces=sb.faces[:])
  mesh_obj(n.name + '_cloth', sb, mat_once('shirtlinen', lambda: scan_mat('shirt rough linen cloth', 'rough_linen', '1k', rough_min=0.85, sat=0.3, target=(0.62, 0.60, 0.54))), parent=n)
  n = content('soap', 'cake of lye soap', 'tool', ['hold', 'wash'], ROOT, (0.3, -0.3, Hs))
  mesh_obj(n.name + '_cake', bm_box(0.08, 0.05, 0.03, (0, 0, 0.015), bevel=0.008, seg=2), mat_once('lyesoap', lambda: flat_mat('lye soap tallow', (0.55, 0.46, 0.30), rough=0.55, spec=0.4)), parent=n)
  n = content('dolly', 'wooden dolly stick', 'tool', ['hold', 'stir', 'pound'], ROOT, (0.5, 0.0, 0), (0, 0, 0.5))
  mesh_obj(n.name + '_shaft', bm_tube([Vector((0, 0, 0.025)), Vector((0.9, 0, 0.025))], 0.02, 10), oak, parent=n)
  mesh_obj(n.name + '_feet', bm_box(0.06, 0.18, 0.05, (-0.02, 0, 0.025), bevel=0.01), oak, parent=n, grain=1)
  use_point('wash', (0, -0.65, 0), 'wash', facing=[0, 1], stand=True)
  use_point('empty', (R + 0.2, 0, Hs + Ht), 'pour', note='tip the tub over the drain/yard')
  META.update(era='IV', type='wash_tub', mass_kg=30, front=[0, -1])

# ---- round 4 (12 Dec 19:30): cauldron_tripod (III), cheese_press (IV), bronze_mirror (III)
@room_recipe
def r_cauldron_tripod():
  # Era III hearth cooking: three iron legs lashed at the top (1.05 m), a chain with a pot hook, a riveted iron
  # cauldron 0.40 m across over a small wood fire; mutton and barley stew inside, an iron ladle hooked on the rim.
  parts = []
  iron = mat_once('cauldroniron', lambda: flat_mat('hammered wrought iron metal', (0.09, 0.085, 0.08), rough=0.6, metal=1.0, bump=0.6))
  apex = Vector((0, 0, 1.05))
  for k in range(3):
    a = 2 * math.pi * k / 3 + 0.4; ft = Vector((math.cos(a) * 0.55, math.sin(a) * 0.55, 0.012))
    parts.append(mesh_obj(ID + '_leg%d' % k, bm_tube([ft, apex + (ft - apex).normalized() * 0.02], 0.014, 10), iron))
    parts.append(mesh_obj(ID + '_foot%d' % k, bm_box(0.05, 0.05, 0.012, (ft.x, ft.y, 0.006), bevel=0.004), iron))
  parts.append(mesh_obj(ID + '_collar', bm_lathe([(0.0, 1.02), (0.03, 1.02), (0.03, 1.07), (0.0, 1.07)], 16), iron))
  Rc, zc = 0.2, 0.34   # cauldron radius, rim height
  for k in range(9):   # chain links
    z = 1.0 - k * 0.045; ln = bm_box(0.022, 0.006, 0.042, (0, 0, z), bevel=0.003)
    if k % 2: bmesh.ops.rotate(ln, verts=ln.verts, cent=(0, 0, z), matrix=Matrix.Rotation(math.radians(90), 3, 'Z'))
    parts.append(mesh_obj(ID + '_link%d' % k, ln, iron))
  zb = 1.0 - 8 * 0.045 - 0.021   # chain end
  parts.append(mesh_obj(ID + '_bail', bm_tube([Vector((-Rc - 0.012, 0, zc - 0.02)), Vector((-Rc * 0.7, 0, zb - 0.05)), Vector((0, 0, zb)), Vector((Rc * 0.7, 0, zb - 0.05)), Vector((Rc + 0.012, 0, zc - 0.02))], 0.006, 8), iron))
  prof = [(0, zc - Rc * 0.95), (Rc * 0.55, zc - Rc * 0.82), (Rc * 0.9, zc - Rc * 0.45), (Rc, zc - 0.04), (Rc * 0.96, zc), (Rc * 1.02, zc + 0.012), (Rc * 0.98, zc + 0.014), (Rc * 0.92, zc - 0.002), (Rc * 0.95, zc - 0.04), (Rc * 0.86, zc - Rc * 0.45), (Rc * 0.52, zc - Rc * 0.8), (0, zc - Rc * 0.93)]
  parts.append(mesh_obj(ID + '_cauldron', bm_lathe(prof, 48, lambda t, z, r: r * (1 + 0.006 * math.sin(5 * t + 20 * z))), iron))
  for s in (-1, 1): parts.append(mesh_obj(ID + '_lug%d' % s, bm_box(0.03, 0.03, 0.03, (s * (Rc + 0.005), 0, zc - 0.02), bevel=0.006), iron))
  # small wood fire under it: three split sticks in a heap of embers
  wd = m_wood('rough_wood', 'split firewood wood', target=(0.30, 0.22, 0.14))
  for k in range(3):
    a = 2 * math.pi * k / 3 + 1.0
    parts.append(mesh_obj(ID + '_stick%d' % k, bm_tube([Vector((math.cos(a) * 0.24, math.sin(a) * 0.24, 0.025)), Vector((math.cos(a) * 0.03, math.sin(a) * 0.03, 0.07))], 0.025, 8), wd))
  eb = bm_lathe([(0, 0.0), (0.16, 0.0), (0.1, 0.03), (0, 0.04)], 24, lambda t, z, r: r * (1 + 0.1 * math.sin(7 * t)))
  parts.append(mesh_obj(ID + '_embers', eb, m_ash()))   # cold ash bed until lit (glowing coals read white in an unlit room)
  finish_static(parts)
  mesh_obj(ID + '_fire_stream', cp_flames(0, 0, 0.04, 0.06, n=6, h=(0.06, 0.12)), m_flame(), parent=ROOT)
  zi = zc - Rc * 0.93; zl = zc - 0.09
  st = content('stew', 'mutton and barley stew', 'food', ['stir', 'ladle', 'eat', 'cook'], ROOT, (0, 0, zi + 0.0005), hot=True, servings=8)
  def rin(z):   # inner radius of the cauldron at height z (along the inner profile)
    pts = [(zc - Rc * 0.93, 0), (zc - Rc * 0.8, Rc * 0.52), (zc - Rc * 0.45, Rc * 0.86), (zc - 0.04, Rc * 0.95)]
    for (z0_, r0_), (z1_, r1_) in zip(pts, pts[1:]):
      if z0_ <= z <= z1_: return r0_ + (r1_ - r0_) * (z - z0_) / (z1_ - z0_)
    return pts[-1][1]
  sp = [(0, 0)] + [(rin(z) * 0.985 - 0.001, z - zi) for z in np.linspace(zi + 0.01, zl, 6)] + [(rin(zl) * 0.5, zl - zi + 0.006), (0, zl - zi + 0.008)]
  mesh_obj(st.name + '_stew', bm_lathe(sp, 48), mat_once('stew', lambda: flat_mat('mutton barley stew food', (0.22, 0.13, 0.06), rough=0.4, spec=0.45, bump=0.6)), parent=st)
  ld = content('ladle', 'iron ladle', 'tool', ['hold', 'stir', 'ladle'], ROOT, (Rc * 0.98, 0.0, zc + 0.016), hangs=True)
  mesh_obj(ld.name + '_hook', bm_tube([Vector((-0.01, 0, -0.004)), Vector((0.0, 0, 0.004)), Vector((0.02, 0, 0.0)), Vector((0.03, 0, -0.03)), Vector((0.035, 0, -0.18))], 0.005, 8), iron, parent=ld)
  mesh_obj(ld.name + '_bowl', bm_lathe([(0, -0.03), (0.035, -0.02), (0.04, 0.0), (0.036, 0.0), (0.031, -0.016), (0, -0.026)], 20), iron, parent=ld).location = (0.035, 0, -0.18)
  empty(ID + '_light_fire', (0, 0, 0.12), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 1500, 'kelvin': 1850, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel_kg_h': 1.5, 'heat_w': 6000, 'smoke': True})
  use_point('light', (0.0, 0.0, 0.045), 'switch', target=ID + '_light_fire', press='strike', how=['ember carried from the hearth'])
  use_point('stir', (0, 0, zl), 'stir', target=st.name, tool=ld.name); use_point('eat', (0, 0, zl), 'eat', target=st.name, serve='bowl')
  use_point('cook', (0, 0, zi), 'cook', heat='hot', over='wood fire')
  use_point('warm', (0, -0.9, 0), 'warm', radius_m=1.5, heat_w=6000, facing=[0, 1])
  META.update(cue='amb_campfire', era='III', type='cook_pot', mass_kg=28, front=[0, -1])

@room_recipe
def r_cheese_press():
  # Era IV single-screw cheese press: oak bed with a drain lip and spout on two trestle legs, two posts and a beam
  # carrying a turned wooden screw; the follower board rides on the screw into a coopered mould holding a cheese.
  # Raise the screw to take the cheese out; turn it down to press. A bucket catches the whey.
  parts = []
  oak = scan_mat('press oak', 'rough_wood', '2k', rough_min=0.55, sat=0.75, target=(0.40, 0.30, 0.19))
  sw = mat_once('screwwood', lambda: flat_mat('turned screw hornbeam wood', (0.22, 0.15, 0.08), rough=0.5, bump=0.3))
  iron = mat_once('pressiron', lambda: flat_mat('hoop iron metal', (0.10, 0.09, 0.085), rough=0.6, metal=1.0, bump=0.5))
  Hb = 0.55; L, W = 0.7, 0.45
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_trestle%d' % sx, bm_box(0.06, W, 0.06, (sx * 0.25, 0, 0.03), bevel=0.004), oak, grain=1))
    parts.append(mesh_obj(ID + '_leg%d' % sx, bm_box(0.08, 0.08, Hb - 0.11, (sx * 0.25, 0, 0.06 + (Hb - 0.11) / 2), bevel=0.004), oak, grain=2))
    parts.append(mesh_obj(ID + '_post%d' % sx, bm_box(0.08, 0.08, 0.6, (sx * 0.25, 0, Hb + 0.3), bevel=0.004), oak, grain=2))
  parts.append(mesh_obj(ID + '_bed', bm_box(L, W, 0.06, (0, 0, Hb - 0.02), bevel=0.004), oak, grain=0))   # top at Hb + 0.01
  parts.append(mesh_obj(ID + '_spout', bm_box(0.05, 0.1, 0.02, (0, -W / 2 - 0.05, Hb), bevel=0.003), oak, grain=1))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_beam%d' % sx, bm_box(0.29, 0.1, 0.1, (sx * 0.185, 0, Hb + 0.65), bevel=0.004), oak, grain=0))   # the screw runs through a hole in the beam
  for sy in (-1, 1): parts.append(mesh_obj(ID + '_beamcheek%d' % sy, bm_box(0.08, 0.008, 0.1, (0, sy * 0.046, Hb + 0.65), bevel=0.001), oak, grain=0))
  zb = Hb + 0.01; Rm, Hm = 0.13, 0.16
  parts.append(mesh_obj(ID + '_mould', bm_lathe([(Rm, zb), (Rm + 0.015, zb), (Rm + 0.015, zb + Hm), (Rm, zb + Hm)], 40), oak, grain=None))
  for z in (zb + 0.03, zb + Hm - 0.03): parts.append(mesh_obj(ID + '_mhoop%d' % int(z * 1000), bm_lathe([(Rm + 0.015, z - 0.01), (Rm + 0.019, z - 0.01), (Rm + 0.019, z + 0.01), (Rm + 0.015, z + 0.01)], 40), iron))
  finish_static(parts)
  ch = content('cheese', 'fresh pressed cheese', 'food', ['hold', 'cut', 'eat'], ROOT, (0, 0, zb))
  cb = bm_lathe([(0, 0), (Rm - 0.004, 0), (Rm - 0.002, 0.004), (Rm - 0.002, 0.07), (Rm - 0.006, 0.075), (0, 0.075)], 40)
  mesh_obj(ch.name + '_wheel', cb, mat_once('freshcheese', lambda: flat_mat('fresh cheese curd food', (0.62, 0.55, 0.36), rough=0.55, spec=0.45, bump=0.4)), parent=ch)
  zt = zb + 0.075   # cheese top: the follower rests on it
  fo = empty(ID + '_screw', (0, 0, zt), ROOT, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.12, 'verb': 'wind the screw up', 'press': 'wind it down onto the cheese', 'mass_kg': 4, 'no_inside': True})
  mesh_obj(fo.name + '_follower', bm_lathe([(0, 0.0005), (Rm - 0.006, 0.0005), (Rm - 0.006, 0.03), (0, 0.03)], 40), oak, parent=fo, grain=None)
  scr = bm_lathe([(0, 0.03), (0.03, 0.03), (0.03, 0.74 - (zt - Hb)), (0, 0.74 - (zt - Hb))], 20, lambda t, z, r: r * (1 + 0.08 * math.sin(t + z * 120)) if r > 0.01 else r)
  mesh_obj(fo.name + '_thread', scr, sw, parent=fo)
  mesh_obj(fo.name + '_bar', bm_tube([Vector((-0.2, 0, 0.78 - (zt - Hb))), Vector((0.2, 0, 0.78 - (zt - Hb)))], 0.014, 10), sw, parent=fo)
  mesh_obj(fo.name + '_boss', bm_lathe([(0, 0.76 - (zt - Hb)), (0.045, 0.76 - (zt - Hb)), (0.045, 0.80 - (zt - Hb)), (0, 0.80 - (zt - Hb))], 20), sw, parent=fo)
  bk = content('bucket', 'bucket of whey', 'drink', ['open', 'hold', 'pour', 'drink'], ROOT, (0, -W / 2 - 0.08, 0), liquid='whey', volume_l=6, close='none (open bucket)')
  mesh_obj(bk.name + '_staves', bm_lathe([(0, 0), (0.12, 0), (0.14, 0.24), (0.128, 0.24), (0.11, 0.012), (0, 0.012)], 32, lambda t, z, r: r * (1 + 0.004 * math.cos(20 * t))), oak, parent=bk, grain=None)
  mesh_obj(bk.name + '_whey', bm_lathe([(0, 0.0125), (0.1095, 0.0125), (0.123, 0.15), (0, 0.15)], 32), mat_once('whey', lambda: flat_mat('whey drink liquid', (0.62, 0.62, 0.45), rough=0.1, spec=0.5, transmission=0.3, micro=False)), parent=bk)
  use_point('press', (0, -W / 2 - 0.5, 0), 'open', target='screw', reach=0.7, facing=[0, 1])
  use_point('take', (0, -W / 2 - 0.45, zb + 0.1), 'take', target=ch.name, needs='screw raised')
  META.update(era='IV', type='cheese_press', mass_kg=45, front=[0, -1])

@room_recipe
def r_bronze_mirror():
  # Era III polished bronze mirror 0.20 m on a cast stand (tripod foot, fluted stem) 0.42 m tall, set on a small
  # dressing stool-table; a bone comb and a stone kohl pot with its stick beside it. Look into it to see yourself.
  parts = []
  bronze = mat_once('mirrorbronze', lambda: flat_mat('polished bronze mirror metal', (0.80, 0.60, 0.38), rough=0.12, metal=1.0, bump=0.1))
  cast = mat_once('castbronze', lambda: flat_mat('cast bronze metal patina', (0.42, 0.30, 0.17), rough=0.45, metal=1.0))
  wood = scan_mat('mirror table olive wood', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8, target=(0.45, 0.34, 0.22))
  Ht = 0.5; tw_, td_ = 0.5, 0.36
  parts.append(mesh_obj(ID + '_top', bm_box(tw_, td_, 0.03, (0, 0, Ht - 0.015), bevel=0.004), wood, grain=0))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_tleg%d%d' % (sx, sy), bm_taper_leg((sx * 0.2, sy * 0.13, Ht - 0.03), (sx * 0.21, sy * 0.14, 0), 0.035, 0.03, round_=True), wood, grain=2))
  z0 = Ht
  for k in range(3):
    a = 2 * math.pi * k / 3 + 1.5708
    parts.append(mesh_obj(ID + '_foot%d' % k, bm_tube([Vector((0, 0.04, z0 + 0.03)), Vector((math.cos(a) * 0.07, 0.04 + math.sin(a) * 0.07, z0 + 0.006))], 0.006, 8), cast))
  parts.append(mesh_obj(ID + '_stem', bm_lathe([(0, z0 + 0.02), (0.012, z0 + 0.02), (0.009, z0 + 0.1), (0.014, z0 + 0.12), (0.008, z0 + 0.2), (0.012, z0 + 0.22), (0, z0 + 0.22)], 16), cast)); parts[-1].location = (0, 0.04, 0)
  disc = bm_lathe([(0, -0.004), (0.1, -0.004), (0.104, -0.002), (0.104, 0.002), (0.1, 0.004), (0, 0.004)], 64)
  bmesh.ops.rotate(disc, verts=disc.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(80), 3, 'X')); bmesh.ops.translate(disc, verts=disc.verts, vec=(0, 0.04, z0 + 0.22 + 0.105))
  parts.append(mesh_obj(ID + '_disc', disc, bronze))
  finish_static(parts)
  n = content('comb', 'bone comb', 'tool', ['hold', 'comb'], ROOT, (-0.16, -0.08, Ht), (0, 0, 0.3))
  mesh_obj(n.name + '_c', bm_box(0.09, 0.05, 0.005, (0, 0, 0.0025), bevel=0.0015), mat_once('bonecomb', lambda: flat_mat('carved bone comb', (0.58, 0.52, 0.40), rough=0.45, spec=0.4)), parent=n)
  n = content('kohl', 'stone kohl pot with stick', 'tool', ['open', 'apply'], ROOT, (0.16, -0.06, Ht))
  mesh_obj(n.name + '_pot', bm_lathe([(0, 0), (0.022, 0), (0.026, 0.03), (0.016, 0.045), (0.012, 0.045), (0.009, 0.035), (0, 0.035)], 24), mat_once('kohlstone', lambda: flat_mat('carved alabaster stone', (0.55, 0.50, 0.42), rough=0.4, spec=0.45)), parent=n)
  mesh_obj(n.name + '_stick', bm_tube([Vector((0, 0, 0.03)), Vector((0.004, 0, 0.1))], 0.0025, 6), cast, parent=n)
  use_point('look', (0, -0.6, 1.05), 'look', look_at=[0, 0.04, z0 + 0.325], seated=True)
  use_point('place', (0.15, -0.08, Ht), 'place', surface=[0.15, 0.15], height=Ht)
  META.update(era='III', type='mirror', mass_kg=9, front=[0, -1])

# ---- round 5 (12 Dec 20:00): icebox (V), hip_bath (V)
@room_recipe
def r_icebox():
  # Era V oak icebox 0.76 x 0.50 x 1.15: zinc-lined; a lift lid on top over the ice chamber (a block of ice on a
  # grate), a front door below opening on a slatted shelf with milk, butter, cheese and a bowl of eggs; a drip pan
  # under the drain at the bottom. No power: the ice keeps it cold for a day or two.
  parts = []
  oak = scan_mat('icebox oak', 'oak_veneer_01', '2k', rough_min=0.45, spec=0.4, sat=0.85, target=(0.38, 0.26, 0.15))
  zinc = mat_once('zinc', lambda: flat_mat('zinc lining metal', (0.55, 0.56, 0.56), rough=0.45, metal=1.0, bump=0.3))
  brass = mat_once('iceboxbrass', lambda: flat_mat('latch brass metal', (0.75, 0.6, 0.35), rough=0.3, metal=1.0))
  W, D, H, T = 0.76, 0.5, 1.15, 0.04; zi = 0.82   # ice chamber floor
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % sx, bm_box(T, D, H - 0.04, (sx * (W / 2 - T / 2), 0, (H - 0.04) / 2 + 0.0), bevel=0.003), oak, grain=2))
  parts.append(mesh_obj(ID + '_back', bm_box(W - 2 * T, T, H - 0.04, (0, D / 2 - T / 2, (H - 0.04) / 2), bevel=0.002), oak, grain=2))
  parts.append(mesh_obj(ID + '_bottom', bm_box(W - 2 * T, D - T, 0.1, (0, -T / 2, 0.05), bevel=0.002), oak, grain=0))
  parts.append(mesh_obj(ID + '_lining', bm_box(W - 2 * T - 0.002, D - T - 0.002, 0.004, (0, -T / 2, 0.102)), zinc))
  parts.append(mesh_obj(ID + '_divider', bm_box(W - 2 * T, D - T, 0.03, (0, -T / 2, zi - 0.015), bevel=0.002), oak, grain=0))
  parts.append(mesh_obj(ID + '_icefloor', bm_box(W - 2 * T - 0.002, D - T - 0.002, 0.004, (0, -T / 2, zi + 0.002)), zinc))
  parts.append(mesh_obj(ID + '_frontup', bm_box(W - 2 * T, 0.03, H - 0.04 - zi, (0, -D / 2 + 0.015, zi + (H - 0.04 - zi) / 2), bevel=0.002), oak, grain=0))
  parts.append(mesh_obj(ID + '_shelf', bm_box(W - 2 * T, D - T - 0.04, 0.012, (0, -T / 2 + 0.01, 0.45), bevel=0.001), zinc))
  parts.append(mesh_obj(ID + '_pan', bm_lathe([(0, 0), (0.14, 0), (0.15, 0.04), (0.145, 0.04), (0.136, 0.004), (0, 0.004)], 32), zinc)); parts[-1].location = (0, -D / 2 - 0.16, 0)
  finish_static(parts)
  # lift lid over the ice chamber, hinged at the back
  lid = empty(ID + '_lid', (0, D / 2, H - 0.04), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -90, 'mass_kg': 6, 'no_inside': True})   # opens onto the ice block
  mesh_obj(lid.name + '_top', bm_box(W, D + 0.02, 0.04, (0, -D / 2 - 0.01, 0.02), bevel=0.004), oak, parent=lid, grain=0)
  ice = content('ice', 'block of ice', 'tool', ['chip', 'cool'], ROOT, (0, -0.02, zi + 0.004), mass_kg=11, melts_h=36)
  mesh_obj(ice.name + '_block', bm_box(0.42, 0.3, 0.2, (0, 0, 0.1), bevel=0.015, seg=2), mat_once('iceblock', lambda: flat_mat('block ice glass', (0.85, 0.92, 0.96), rough=0.15, spec=0.5, transmission=0.85)), parent=ice)
  # front door to the provision chamber
  dh = zi - 0.03 - 0.1
  dr = empty(ID + '_door', (-W / 2 + T, -D / 2, 0.1), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -90, 'mass_kg': 6})
  mesh_obj(dr.name + '_slab', bm_box(W - 2 * T - 0.004, 0.04, dh - 0.004, ((W - 2 * T) / 2, -0.02, dh / 2), bevel=0.004), oak, parent=dr, grain=2)
  mesh_obj(dr.name + '_panel', bm_box(W - 2 * T - 0.12, 0.008, dh - 0.12, ((W - 2 * T) / 2, -0.044, dh / 2), bevel=0.012, seg=2), oak, parent=dr, grain=2)
  mesh_obj(dr.name + '_latch', bm_box(0.03, 0.03, 0.09, (W - 2 * T - 0.04, -0.055, dh / 2), bevel=0.006), brass, parent=dr)
  zs = 0.45 + 0.006
  n = content('milk', 'jug of milk', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (-0.2, -0.04, zs), liquid='milk', volume_l=1.0, close='muslin cover', keep='cold')
  cer = mat_once('stoneware', lambda: flat_mat('stoneware glaze cream', (0.62, 0.55, 0.42), rough=0.3, spec=0.5))
  mesh_obj(n.name + '_jug', bm_lathe([(0, 0), (0.055, 0), (0.068, 0.07), (0.058, 0.15), (0.063, 0.17), (0.059, 0.17), (0.054, 0.15), (0.064, 0.07), (0.051, 0.005), (0, 0.005)], 40), cer, parent=n)
  mesh_obj(n.name + '_milk', bm_lathe([(0, 0.0055), (0.0505, 0.0055), (0.0635, 0.07), (0.057, 0.125), (0, 0.125)], 40), mat_once('milkliq', lambda: flat_mat('milk drink liquid', (0.85, 0.84, 0.80), rough=0.15, spec=0.5, micro=False)), parent=n)
  c_use(n, 'pour', (0.0, -0.065, 0.17))
  c_butter('butter', ROOT, (0.0, -0.05, zs))
  c_cheese('cheese', ROOT, (0.2, -0.02, zs))
  n = content('eggs', 'bowl of eggs', 'food', ['crack', 'cook', 'eat'], ROOT, (0.05, 0.12, zs), count=5, keep='cold')
  mesh_obj(n.name + '_bowl', bm_lathe([(0, 0), (0.05, 0), (0.09, 0.06), (0.085, 0.062), (0.046, 0.006), (0, 0.006)], 40), cer, parent=n)
  eb = bmesh.new()
  for k, (x, y, z) in enumerate(((0, 0, 0.006), (0.035, 0.0, 0.017), (-0.035, 0.0, 0.017), (0, 0.035, 0.017), (0, -0.035, 0.017))):
    e = egg_bm(0.057, 0.044, 16, 10); M_ = Euler((1.4 if k else 1.5708, 0, k * 1.3)).to_matrix()
    for v in e.verts: v.co = M_ @ v.co
    zm = min(v.co.z for v in e.verts); bmesh.ops.translate(e, verts=e.verts, vec=(x, y, z - zm + 0.0005 + (0.012 if k else 0))); bm_merge(eb, e)
  mesh_obj(n.name + '_eggs', eb, mat_once('eggshell', lambda: flat_mat('brown egg shell food', (0.48, 0.30, 0.18), rough=0.5, spec=0.45)), parent=n)
  use_point('open_lid', (0, -D / 2 - 0.4, 1.3), 'open', target='lid', reach=0.6)
  use_point('open_door', (0, -D / 2 - 0.5, 0.6), 'open', target='door', reach=0.6)
  use_point('store', (0, 0, 0.45), 'store', volume_l=round((W - 2 * T) * (D - T) * (zi - 0.13) * 1000), keeps='cold while ice lasts')
  use_point('empty_pan', (0, -D / 2 - 0.16, 0.04), 'pour', note='empty the melt water daily')
  META.update(era='V', type='icebox', mass_kg=70, front=[0, -1])

@room_recipe
def r_hip_bath():
  # Era V painted tin hip bath 0.95 x 0.62: high sloped back, cream enamel inside, a rolled rim; set on the floor in
  # front of the fire, half filled with warm water carried in jugs; soap on the rim, towel over the back, a copper jug.
  parts = []
  paint = mat_once('hippaint', lambda: flat_mat('bath outside green paint enamel', (0.08, 0.16, 0.12), rough=0.35, spec=0.5, bump=0.3))
  enam = mat_once('hipenamel', lambda: flat_mat('bath inside cream enamel', (0.70, 0.66, 0.56), rough=0.25, spec=0.5))
  L, Wb = 0.95, 0.62
  # body: a round lathe stretched to an oval plan, then the back end (-x) raised into the high backrest
  prof = [(0, 0.0), (0.26, 0.0), (0.29, 0.03), (0.31, 0.3), (0.325, 0.32), (0.315, 0.33), (0.3, 0.32), (0.285, 0.035), (0.255, 0.008), (0, 0.008)]
  bm = bm_lathe(prof, 64)
  for v in bm.verts:
    v.co.x *= L / 0.65; v.co.y *= Wb / 0.65
    k = max(0.0, -v.co.x / (L / 2)) ** 2   # back end climbs
    if v.co.z > 0.05: v.co.z += 0.38 * k * (v.co.z - 0.05) / 0.28
  zt = max(v.co.z for v in bm.verts); xb = min(v.co.x for v in bm.verts if v.co.z > zt - 0.003)   # top of the high back (for the towel)
  parts.append(mesh_obj(ID + '_shell', bm, paint))
  bi = bm_lathe([(0, 0.0085), (0.254, 0.0085), (0.284, 0.036), (0.299, 0.318), (0, 0.318)], 64)   # enamel skin inside
  for v in bi.verts:
    v.co.x *= L / 0.65; v.co.y *= Wb / 0.65
    k = max(0.0, -v.co.x / (L / 2)) ** 2
    if v.co.z > 0.05: v.co.z += 0.38 * k * (v.co.z - 0.05) / 0.28
  bmesh.ops.delete(bi, geom=[f for f in bi.faces if f.calc_center_median().z > 0.31 and abs(f.normal.z) > 0.9], context='FACES')
  parts.append(mesh_obj(ID + '_enamel', bi, enam))
  finish_static(parts)
  zw = 0.16
  n = content('water', 'warm bath water', 'ingredient', ['wash', 'pour'], ROOT, (0, 0, 0.0095), liquid='water', volume_l=55, hot=True)
  wb = bm_lathe([(0, 0), (0.252, 0), (0.281, 0.027), (0.2895 + 0.0005, zw), (0, zw)], 64)
  for v in wb.verts: v.co.x *= L / 0.65 * 0.99; v.co.y *= Wb / 0.65 * 0.99
  mesh_obj(n.name + '_water', wb, mat_once('bathwater', lambda: flat_mat('bath water liquid', (0.80, 0.84, 0.82), rough=0.05, spec=0.5, transmission=0.8, micro=False)), parent=n)
  n = content('soap', 'cake of soap', 'tool', ['hold', 'wash'], ROOT, (L / 2 + 0.12, 0.28, 0.0), (0, 0, 0.4))   # on the floor by the bath, in reach
  mesh_obj(n.name + '_cake', bm_box(0.08, 0.05, 0.03, (0, 0, 0.015), bevel=0.008, seg=2), mat_once('soapcake', lambda: flat_mat('soap cake', (0.62, 0.55, 0.40), rough=0.45, spec=0.45)), parent=n)
  n = content('towel', 'linen towel', 'tool', ['dry', 'hold'], ROOT, (0, 0, 0), hangs=True)
  bmz = bmesh.new()
  prof_ = [(xb + 0.08, zt - 0.2), (xb + 0.045, zt - 0.05), (xb + 0.02, zt + 0.006), (xb - 0.01, zt + 0.012), (xb - 0.04, zt - 0.01), (xb - 0.06, zt - 0.25)]
  rows = []
  for (x_, z_) in prof_: rows.append([bmz.verts.new((x_ + 0.003 * math.sin(i * 1.9), (i / 10 - 0.5) * 0.4, z_ + 0.003 * math.sin(i * 2.7))) for i in range(11)])
  for j in range(len(rows) - 1):
    for i in range(10): bmz.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
  bmz.normal_update(); bmesh.ops.solidify(bmz, geom=bmz.faces[:], thickness=0.004); bmesh.ops.recalc_face_normals(bmz, faces=bmz.faces[:])
  mesh_obj(n.name + '_cloth', bmz, mat_once('towellinen', lambda: scan_mat('towel linen cloth', 'terry_cloth', '1k', rough_min=0.85, sat=0.3, target=(0.70, 0.68, 0.62))), parent=n)
  n = content('jug', 'copper jug of hot water', 'tool', ['hold', 'pour', 'fill'], ROOT, (L / 2 + 0.25, -0.3, 0), holds='hot water', volume_l=4, hot=True)
  cu = mat_once('copperjug', lambda: flat_mat('hammered copper metal', (0.70, 0.36, 0.22), rough=0.35, metal=1.0, bump=0.4))
  mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.09, 0), (0.1, 0.12), (0.06, 0.28), (0.075, 0.33), (0.07, 0.33), (0.055, 0.28), (0.094, 0.12), (0.084, 0.006), (0, 0.006)], 40), cu, parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.0065), (0.0835, 0.0065), (0.0935, 0.12), (0.07, 0.2), (0, 0.2)], 40), mat_once('water', m_water), parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((-0.06, 0, 0.27)), Vector((-0.13, 0, 0.25)), Vector((-0.12, 0, 0.1)), Vector((-0.095, 0, 0.08))], 0.008, 10), cu, parent=n)
  use_point('wash', (0.05, 0, 0.05), 'wash', posture='sit in the water, back against the high end')
  use_point('fill', (L / 2 + 0.2, -0.3, 0.4), 'pour', target='jug', note='filled by hand from jugs heated at the fire')
  META.update(era='V', type='hip_bath', mass_kg=16, front=[0, -1])
