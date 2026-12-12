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
