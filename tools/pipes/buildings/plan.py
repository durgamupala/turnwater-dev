# Floor-plan solver for enterable buildings (pure Python, no Blender). spec (buildings.json) -> plan dict:
#   rooms   - per storey: id, type, cell (wall centrelines), clear rect (inside faces), area
#   walls   - axis-aligned centreline segments with thickness, exterior flag, per storey
#   opens   - doors and windows cut into walls (centre along the wall, width, sill, head, which rooms, swing side)
#   stairs  - straight flights (hall plans): footprint, risers, going, bottom/top points
#   slots   - where household items go: room, item kind, box (x0,y0,x1,y1,h), facing (the side a person uses)
# house.py turns a plan into geometry; qa/building_gate.py checks the GEOMETRY (never trusts this file).
# Plans:
#   row   - rooms side by side across the width, front door into the 'entry' room, doors between neighbours
#           (cottages, workshops, shops with a back store)
#   hall  - a hall/landing strip front to back, straight stair along one side of it, rooms both sides
#           (town houses, terraces, family houses)
#   core  - apartments/offices: central corridor along the width, stair core at one end, units both sides
#   python3 plan.py buildings.json ID [SEED]   -> prints the plan JSON
import json, math, os, random, sys

ITEM = {   # nominal footprint (along wall, depth, height) + how it is placed; furnish.py swaps in the real glbs
  'hearth': (1.4, 1.75, 0.4, 'centre'), 'fireplace': (1.32, 0.78, 1.36, 'wall'), 'range_hearth': (1.42, 0.66, 1.09, 'wall'),
  'stove': (0.62, 0.74, 1.15, 'wall'), 'sink_unit': (1.0, 0.68, 1.2, 'wall'), 'fridge': (0.72, 0.66, 1.88, 'wall'),
  'counter': (1.2, 0.6, 0.9, 'wall'), 'coffee_machine': (0.52, 0.42, 0.4, 'on:counter'), 'dining_table': (1.62, 0.92, 0.88, 'centre'),
  'dining_chair': (0.45, 0.5, 0.9, 'around:dining_table|around:trestle_table'), 'sofa': (2.2, 0.98, 0.9, 'wall'), 'tv': (1.3, 0.48, 1.2, 'on:tv_unit|wall'),
  'table_lamp': (0.35, 0.35, 0.5, 'on:side_table'), 'side_table': (0.5, 0.45, 0.55, 'wall'), 'bed_double': (1.73, 2.19, 1.13, 'wall_head'),
  'bed_single': (1.08, 2.14, 1.13, 'wall_head'), 'wardrobe': (1.09, 0.66, 2.0, 'wall'), 'washbasin': (0.6, 0.5, 1.0, 'wall'),
  'toilet': (0.46, 0.7, 0.95, 'wall'), 'bath_tub': (0.75, 1.7, 0.78, 'wall_head'), 'shower': (0.9, 0.9, 2.0, 'corner'),
  'washing_machine': (0.62, 0.66, 1.08, 'wall'), 'desk': (1.4, 0.7, 1.01, 'wall'), 'office_chair': (0.6, 0.6, 1.0, 'front:desk|front:launch_console|around:meeting_table'),
  'shelves': (1.0, 0.35, 1.9, 'wall'), 'shop_counter': (2.02, 0.65, 1.0, 'wall_off:1.2'), 'workbench': (1.9, 0.79, 0.97, 'wall'), 'printing_press': (1.73, 1.79, 1.75, 'wall'), 'ink_brayer': (0.45, 0.37, 0.1, 'on:workbench'), 'patient_monitor': (0.6, 0.6, 1.35, 'near:hospital_bed|wall'), 'departures_board': (2.52, 0.06, 0.92, 'hang:shop_counter,beam_seating'), 'desktop_computer': (0.6, 0.5, 0.5, 'on:shop_counter|on:desk'), 'launch_console': (1.8, 0.9, 1.1, 'wall'), 'workbench_hewn': (1.82, 0.52, 0.88, 'wall'), 'hospital_bed': (0.95, 2.24, 0.95, 'wall_head'), 'beam_seating': (1.85, 0.53, 0.85, 'wall'),
  'forge': (1.86, 2.59, 1.29, 'wall'), 'anvil': (0.6, 0.35, 0.75, 'front:forge'), 'plank_chest': (1.0, 0.5, 0.55, 'wall'), 'cradle': (0.682, 0.952, 0.57, 'near:straw_bed|wall'), 'bread_oven': (1.13, 1.285, 1.08, 'wall'), 'offering_stone': (1.01, 0.61, 0.82, 'wall'), 'grain_bin': (1.06, 0.85, 1.06, 'wall'), 'potters_wheel': (1.34, 0.76, 0.75, 'wall'),
  'log_stool': (0.4, 0.4, 0.45, 'near:hearth|front:workbench|front:workbench_hewn|front:loom|around:trestle_table|near:fireplace|near:spinning_wheel'), 'trestle_table': (1.8, 0.8, 0.75, 'centre|wall'), 'bench': (1.6, 0.35, 0.45, 'wall'),
  'straw_bed': (1.4, 2.0, 0.39, 'wall_head'), 'loom': (1.42, 1.33, 1.71, 'wall'), 'water_jar': (0.45, 0.45, 0.7, 'wall'), 'crock_shelf': (1.2, 0.3, 1.6, 'wall'), 'clay_store_pot': (0.32, 0.32, 0.47, 'near:hearth|near:range_hearth|wall'), 'woven_basket': (0.43, 0.32, 0.41, 'wall|on:bench|on:trestle_table|on:shop_counter'), 'herb_bunch': (0.15, 0.07, 0.34, 'hang:hearth,range_hearth,fireplace,trestle_table,shop_counter,amphora_rack,grain_bin,plank_chest'), 'clay_jug': (0.17, 0.14, 0.22, 'on:trestle_table|on:low_table|on:shop_counter|on:workbench_hewn|on:workbench|on:plank_chest'), 'dish_rack': (0.47, 0.32, 0.3, 'on:counter'), 'storage_jars': (0.29, 0.1, 0.2, 'on:counter|on:shelves'), 'chopping_board': (0.42, 0.26, 0.04, 'on:counter'), 'tea_towel': (0.22, 0.06, 0.42, 'hang:sink_unit,counter'), 'magazine_pile': (0.25, 0.31, 0.02, 'on:coffee_table'), 'table_runner': (1.4, 0.35, 0.004, 'on:dining_table'), 'potted_plant': (0.46, 0.41, 0.98, 'near:sofa|wall'), 'potted_plant_small': (0.35, 0.33, 0.33, 'on:shelves|on:desk'), 'vase_flowers': (0.27, 0.27, 0.58, 'on:dining_table|on:shelves'), 'book_stack': (0.24, 0.18, 0.11, 'on:coffee_table|on:desk'), 'fruit_bowl': (0.28, 0.28, 0.1, 'on:dining_table|on:counter'), 'wall_clock': (0.32, 0.04, 0.32, 'hang:dining_table,counter,stove'),  'oil_lamp': (0.15, 0.1, 0.07, 'on:offering_stone|on:trestle_table|on:shop_counter|on:low_table|on:workbench|on:workbench_hewn|on:plank_chest'),
  # 15 Dec decor for era I-III rooms (sparse e2 main, e3 shop and kitchen): household-pipeline kinds of the room's era or older,
  # sizes measured from their offline builds (make.py, seed 1). Modern decor (book_stack, storage_jars: era VI) stays out of them.
  'carved_bowl': (0.26, 0.24, 0.11, 'on:trestle_table|on:shop_counter|on:low_table|on:workbench|on:workbench_hewn'), 'carved_ladle': (0.34, 0.06, 0.05, 'on:trestle_table|on:workbench'),
  'tally_sticks': (0.34, 0.2, 0.03, 'on:shop_counter|on:trestle_table|on:workbench_hewn|on:workbench|on:plank_chest'), 'bread_board': (0.46, 0.3, 0.11, 'on:trestle_table'),
  'mortar_pestle': (0.54, 0.38, 0.25, 'near:range_hearth|near:hearth|wall'), 'pottage_pot': (0.33, 0.31, 0.35, 'near:hearth|near:range_hearth|wall'),
  'butter_churn': (0.31, 0.31, 1.11, 'wall'), 'amphora_rack': (1.48, 0.4, 1.04, 'wall'),
  'cupboard': (1.04, 0.52, 1.92, 'wall'), 'filing_cabinet': (0.47, 0.67, 1.32, 'wall'), 'meeting_table': (2.4, 1.1, 0.75, 'centre'),
  'armchair': (0.92, 0.95, 0.87, 'wall'), 'floor_lamp': (0.55, 0.44, 1.58, 'wall'),
  'tv_unit': (1.6, 0.46, 1.7, 'wall'), 'coffee_table': (1.1, 0.6, 0.55, 'front:sofa|front:bench|centre'), 'low_table': (1.52, 0.5, 0.43, 'near:hearth|centre'),   # 15 Dec: its glb is 1.52 m long (was 1.0: it stood 0.5 m past its slot)
  'spinning_wheel': (1.07, 0.59, 1.06, 'near:fireplace|near:hearth|wall'),   # 15 Dec more rooms: a wool wheel by the fire (era III)
  'rug': (2.15, 1.4, 0.02, 'under:coffee_table|under:dining_table|under:bed_double'), 'hide_rug': (1.68, 1.01, 0.012, 'under:low_table|near:hearth|under:straw_bed'),
  # wall-hung (household convention: back plane on the wall, hook origin): 'hang' = centred over one of the listed items if it can be, else any free wall
  'wall_picture': (0.84, 0.035, 0.7, 'hang:sofa,bed_double,bed_single,fireplace,side_table,dining_table,desk'), 'wall_mirror': (0.6, 0.03, 0.96, 'hang:washbasin,fireplace,chest_of_drawers'),
}
TOP = {'tv_unit': 0.5}   # hosts whose footprint height includes what stands on them (the TV): their real top
FLAT = {'rug', 'hide_rug'}   # lie on the floor: other furniture may stand on them
WALK_MIN = float(os.environ.get('PLAN_WALK_MIN', '0.6'))   # 15 Dec: a dressed room keeps this share of its floor walkable from its doors (gate: 0.5)
WALK_PHASES = [(0.05, 0.05), (0.0, 0.0), (0.05, 0.0), (0.0, 0.05), (0.025, 0.075), (0.075, 0.025)]   # grid phases the walk guard tries (worst counts)
# rooms the walk guard packs (room_kit:type; PLAN_WALK=all for every room). Only the rooms dressed on 15 Dec by default:
# on every room it repacks 28 other plans (e4-e7 houses and flats, e2 shrine/watchtower), which is Wavecairn's call
WALK_ROOMS = os.environ.get('PLAN_WALK', 'era2:main,era3:shop,era3:kitchen,era3:living,era3:bed,era3:workshop,era3:store,era2:potter_room,era2:sleep').split(',')
ROW_HUNG = {'herb_bunch'}   # hung in a row along a peg rail (15 Dec decor)
USE = {'hearth': ['cook', 'warm', 'sit'], 'fireplace': ['warm'], 'range_hearth': ['cook', 'warm'], 'stove': ['cook', 'switch', 'open'],
       'sink_unit': ['wash', 'switch', 'open'], 'fridge': ['open', 'light'], 'counter': ['place', 'prepare'], 'coffee_machine': ['switch', 'pour'],
       'dining_table': ['place', 'eat'], 'dining_chair': ['sit'], 'sofa': ['sit', 'lie'], 'tv': ['switch', 'watch'], 'table_lamp': ['switch', 'light'],
       'side_table': ['place'], 'bed_double': ['lie', 'sit', 'sleep'], 'bed_single': ['lie', 'sit', 'sleep'], 'wardrobe': ['open', 'store'],
       'washbasin': ['wash', 'switch'], 'toilet': ['sit', 'open'], 'bath_tub': ['wash', 'lie'], 'shower': ['wash', 'switch'],
       'washing_machine': ['open', 'switch', 'wash'], 'desk': ['place', 'work'], 'office_chair': ['sit'], 'shelves': ['place', 'store'],
       'shop_counter': ['trade', 'place'], 'workbench': ['work', 'place', 'clamp'], 'workbench_hewn': ['work', 'place'], 'hospital_bed': ['lie', 'sit', 'sleep', 'raise'], 'beam_seating': ['sit'], 'printing_press': ['print', 'pull', 'ink'], 'ink_brayer': ['ink', 'hold'], 'patient_monitor': ['switch', 'look'], 'departures_board': ['look'], 'desktop_computer': ['switch', 'type', 'look'], 'launch_console': ['switch', 'look', 'work'], 'forge': ['heat', 'work'], 'anvil': ['work'], 'plank_chest': ['open', 'store', 'sit'], 'cradle': ['rock', 'lie'], 'bread_oven': ['bake', 'open'], 'offering_stone': ['place', 'pray'], 'grain_bin': ['open', 'store', 'scoop'], 'potters_wheel': ['throw', 'sit'],
       'log_stool': ['sit'], 'trestle_table': ['place', 'eat'], 'bench': ['sit'], 'straw_bed': ['lie', 'sleep'], 'loom': ['weave'],
       'water_jar': ['pour', 'hold'], 'crock_shelf': ['store', 'take', 'place'], 'potted_plant': ['water', 'look'], 'potted_plant_small': ['water', 'carry'], 'vase_flowers': ['carry', 'look'], 'book_stack': ['read', 'carry'], 'fruit_bowl': ['eat', 'carry'], 'wall_clock': ['look'], 'dish_rack': ['dry', 'place'], 'storage_jars': ['open', 'pour'], 'chopping_board': ['cut', 'carry'], 'tea_towel': ['dry', 'hang'], 'magazine_pile': ['read', 'carry'], 'table_runner': ['look'], 'clay_store_pot': ['open', 'scoop', 'store'], 'woven_basket': ['carry', 'take'], 'herb_bunch': ['take', 'hang'], 'clay_jug': ['pour', 'drink', 'carry'], 'oil_lamp': ['light', 'carry'], 'cupboard': ['open', 'store'], 'filing_cabinet': ['open', 'store'], 'meeting_table': ['place', 'meet'], 'armchair': ['sit'], 'floor_lamp': ['switch', 'light'], 'tv_unit': ['place', 'open', 'store'],
       'carved_bowl': ['hold', 'eat'], 'carved_ladle': ['hold', 'pour'], 'tally_sticks': ['count', 'hold'], 'bread_board': ['cut', 'eat'], 'mortar_pestle': ['grind'], 'spinning_wheel': ['spin', 'sit'], 'pottage_pot': ['stir', 'eat', 'cook'], 'butter_churn': ['churn'], 'amphora_rack': ['store', 'take'],
       'coffee_table': ['place'], 'low_table': ['place', 'eat'], 'rug': ['walk', 'sit'], 'hide_rug': ['walk', 'sit', 'lie'], 'wall_picture': ['look'], 'wall_mirror': ['look']}
RADIATOR_ROOMS = {'living', 'bed', 'dining', 'study', 'office', 'classroom', 'ward', 'hall_room', 'waiting_hall', 'kitchen', 'control_room', 'ticket_office'}
HABITABLE = {'temple_hall', 'check_in_hall', 'departure_lounge', 'control_room', 'press_room', 'ward', 'waiting_hall', 'ticket_office', 'works_floor', 'lamp_watch', 'keep_hall', 'classroom', 'living', 'kitchen', 'bed', 'hall_room', 'shop', 'workshop', 'office', 'dining', 'main', 'study', 'forge_room', 'potter_room', 'weave_room', 'trade_room', 'meeting_hall', 'bake_room', 'guard', 'watch'}

def dd_side(ww, dd, alx):
  """an on-top item's size across its host's long axis"""
  return dd if alx else ww

def lines_to_cells(xs, ys):
  return [(xs[i], ys[j], xs[i + 1], ys[j + 1]) for i in range(len(xs) - 1) for j in range(len(ys) - 1)]

class Plan:
  def __init__(s, spec, seed):
    s.sp = spec; s.rnd = random.Random(seed); s.W, s.D = spec['W'], spec['D']; s.te = spec.get('wall_ext', 0.3); s.ti = spec.get('wall_int', 0.12)
    s.H = spec.get('storey_h', 3.0); s.slab = spec.get('slab', 0.2); s.N = spec.get('storeys', 1)
    s.dw, s.dh = spec.get('door', [0.9, 2.05]); s.rooms, s.opens, s.stairs, s.slots, s.walls = [], [], [], [], []; s.fixtures = []
    s.ex = {'x0': s.te / 2, 'x1': s.W - s.te / 2, 'y0': s.te / 2, 'y1': s.D - s.te / 2}
  def thick(s, orient, c):
    ext = (orient == 'x' and (abs(c - s.ex['y0']) < 1e-6 or abs(c - s.ex['y1']) < 1e-6)) or (orient == 'y' and (abs(c - s.ex['x0']) < 1e-6 or abs(c - s.ex['x1']) < 1e-6))
    return (s.te, True) if ext else (s.ti, False)
  def add_room(s, f, rid, typ, cell, **kw):
    x0, y0, x1, y1 = cell
    t = lambda o, c: s.thick(o, c)[0] / 2
    clear = (x0 + t('y', x0), y0 + t('x', y0), x1 - t('y', x1), y1 - t('x', y1))
    r = dict(id=rid, type=typ, floor=f, cell=[round(v, 4) for v in cell], clear=[round(v, 4) for v in clear],
             area=round((clear[2] - clear[0]) * (clear[3] - clear[1]), 2), **kw)
    s.rooms.append(r); return r
  # ---- walls: union of every room cell edge per storey, merged per line
  def build_walls(s):
    for f in range(s.N):
      segs = {}
      for r in s.rooms:
        if r['floor'] != f: continue
        x0, y0, x1, y1 = r['cell']
        for o, c, a, b in (('x', y0, x0, x1), ('x', y1, x0, x1), ('y', x0, y0, y1), ('y', x1, y0, y1)):
          segs.setdefault((o, round(c, 4)), []).append((a, b))
      for (o, c), iv in segs.items():
        iv.sort(); merged = []
        for a, b in iv:
          if merged and a <= merged[-1][1] + 1e-6: merged[-1][1] = max(merged[-1][1], b)
          else: merged.append([a, b])
        t, ext = s.thick(o, c)
        for a, b in merged: s.walls.append(dict(floor=f, orient=o, c=c, a=round(a, 4), b=round(b, 4), t=t, ext=ext))
  def shared(s, ra, rb):
    """the wall line two rooms share and the overlap interval (clear of the end walls), or None"""
    ax0, ay0, ax1, ay1 = ra['cell']; bx0, by0, bx1, by1 = rb['cell']
    for o, ca, cb, lo, hi in (('y', ax1, bx0, max(ay0, by0), min(ay1, by1)), ('y', ax0, bx1, max(ay0, by0), min(ay1, by1)),
                              ('x', ay1, by0, max(ax0, bx0), min(ax1, bx1)), ('x', ay0, by1, max(ax0, bx0), min(ax1, bx1))):
      if abs(ca - cb) < 1e-6 and hi - lo > 0.2: return o, ca, lo, hi
    return None
  def door(s, f, o, c, lo, hi, ra, rb, into, where='lo', w=None, h=None, kind='door', margin=0.3):
    w = w or s.dw; h = h or s.dh; margin = max(margin, s.te / 2 + 0.12) if s.te >= 0.45 else margin   # thick stone walls: keep the leaf off the wall's inner face
    if hi - lo < w + 2 * margin - 1e-6: return None
    at = {'lo': lo + margin + w / 2, 'hi': hi - margin - w / 2, 'mid': (lo + hi) / 2}[where] if isinstance(where, str) else where
    d = dict(kind=kind, floor=f, orient=o, c=c, at=round(at, 4), w=w, sill=0.0, head=h, rooms=[ra, rb], into=into,
             hinge='lo' if where in ('lo', 'mid') else 'hi')
    s.opens.append(d); return d
  def windows(s, r, ext_edges):
    sp = s.sp; ww, wh, sill = sp.get('window', [1.0, 1.3, 0.9]); f = r['floor']; small = r['type'] in ('bath', 'wc', 'store', 'hall', 'landing')
    if small: ww, wh, sill = min(ww, 0.6), min(wh, 0.7), max(sill, 1.4)
    need = sp.get('daylight', 0.1) * r['area'] if r['type'] in HABITABLE else 0.0      # daylight: glazed area >= 1/10 of floor (building-code rule of thumb)
    got = 0.0
    if sp.get('ribbon') and not small:   # curtain-wall towers: one ribbon opening per outside edge (the skin carries mullions);
      for o, c, lo, hi in ext_edges:                       # storey 0 = glazed lobby/shop front, split around doors
        segs = [(lo + 0.3, hi - 0.3)]
        for op in s.opens:
          if op['floor'] == f and op['orient'] == o and abs(op['c'] - c) < 1e-6:
            l_, r2 = op['at'] - op['w'] / 2 - 0.3, op['at'] + op['w'] / 2 + 0.3
            segs = [x for s_ in segs for x in ((s_[0], min(s_[1], l_)), (max(s_[0], r2), s_[1])) if x[1] - x[0] > 1.0]
        for a_, b_ in segs:
          if f == 0: s.opens.append(dict(kind='shop_window', floor=f, orient=o, c=c, at=round((a_ + b_) / 2, 4), w=round(b_ - a_, 3), sill=0.3, head=round(s.H - 0.45, 3), rooms=[r['id'], None])); got += (b_ - a_) * (s.H - 0.75) * 0.85
          else: s.opens.append(dict(kind=sp.get('window_kind') or sp.get('kit_def', {}).get('window_kind', 'curtain'), floor=f, orient=o, c=c, at=round((a_ + b_) / 2, 4), w=round(b_ - a_, 3), sill=sill, head=sill + wh, rooms=[r['id'], None])); got += (b_ - a_) * wh * 0.85
      r['glazing_m2'] = round(got, 2); return
    for o, c, lo, hi in sorted(ext_edges, key=lambda e: (0 if (e[0] == 'x' and abs(e[1] - s.ex['y0']) < 1e-6) else 1 if e[0] == 'x' else 2, -(e[3] - e[2]))):   # street face first, then back, then sides
      po = 'y' if o == 'x' else 'x'   # a wall thicker than 0.6 m (stone towers) puts the 0.3 m corner pier inside the perpendicular wall: keep the opening clear of its inner face
      lo += max(0.0, s.thick(po, lo)[0] / 2 - 0.3); hi -= max(0.0, s.thick(po, hi)[0] / 2 - 0.3)
      L = hi - lo - 0.6
      fac = {'shutter': 0.75, 'sash': 0.42, 'curtain': 0.85}.get(sp.get('window_kind') or sp.get('kit_def', {}).get('window_kind'), 0.62)   # glass share of the opening, as building_gate measures it
      n_max = max(1, int((L + 0.35) // (ww + 0.35)))                       # as many as fit with 0.35 m piers
      n = min(n_max, max(1, int((L + 0.6) // (ww + 0.6)), math.ceil(max(0.0, need - got) / (ww * wh * fac)))) if r['type'] in HABITABLE else 1
      if L < ww: continue
      for k in range(n):
        if got >= need and k > 0: break
        while n > 1 and (hi - lo - n * ww) / (n + 1) < 0.3: n -= 1   # equal piers, none under 0.3 m
        gap = (hi - lo - n * ww) / (n + 1); at = lo + gap * (k + 1) + ww * (k + 0.5)
        clash = any(op['floor'] == f and op['orient'] == o and abs(op['c'] - c) < 1e-6 and abs(op['at'] - at) < (op['w'] + ww) / 2 + 0.25 for op in s.opens)
        if clash: continue
        s.opens.append(dict(kind=sp.get('window_kind') or sp.get('kit_def', {}).get('window_kind', 'casement'), floor=f, orient=o, c=c, at=round(at, 4), w=ww, sill=sill, head=sill + wh, rooms=[r['id'], None]))
        got += ww * wh * fac   # glass is ~62% of the frame opening once frames and bars are counted
      if got >= need and need > 0 and r['type'] not in sp.get('window_every_side', []): break   # look-out rooms (watch towers) see out of every outside wall
    r['glazing_m2'] = round(got, 2)
  def ext_edges(s, r):
    x0, y0, x1, y1 = r['cell']; e = []
    for o, c, lo, hi in (('x', y0, x0, x1), ('x', y1, x0, x1), ('y', x0, y0, y1), ('y', x1, y0, y1)):
      if s.thick(o, c)[1]: e.append((o, c, lo, hi))
    if s.sp.get('party_walls'): e = [x for x in e if x[0] == 'x']   # terraces: side walls are shared with the neighbours, no windows
    return e

  # ---- plans
  def plan_row(s):
    sp = s.sp; prog = sp['floors'][0]; ws = [float(p.split(':')[1]) if ':' in p else 1.0 for p in prog]; names = [p.split(':')[0] for p in prog]
    xs = [s.ex['x0']]; tot = sum(ws); span = s.ex['x1'] - s.ex['x0']
    for w in ws[:-1]: xs.append(round(xs[-1] + span * w / tot, 3))
    xs.append(s.ex['x1']); R = []
    for i, n in enumerate(names):
      R.append(s.add_room(0, 'f0_%d_%s' % (i, n), n, (xs[i], s.ex['y0'], xs[i + 1], s.ex['y1'])))
    entry = next((r for r in R if r['type'] in sp.get('entry_types', ['main', 'shop', 'living', 'hall_room', 'workshop', 'forge_room'])), R[0])
    lo, hi = entry['cell'][0], entry['cell'][2]
    s.door(0, 'x', s.ex['y0'], lo, hi, None, entry['id'], into=entry['id'], where='mid', w=sp.get('front_door_w'), h=sp.get('front_door_h'), kind='front_door')
    for a, b in zip(R, R[1:]):
      o, c, lo_, hi_ = s.shared(a, b)
      inner = b if b is not entry else a
      s.door(0, o, c, lo_, hi_, a['id'], b['id'], into=inner['id'], where='hi' if s.rnd.random() < 0.5 else 'lo', w=min(s.dw, 0.85))
    if sp.get('glazed_back'): s.glazed_back(R)
    for r in R:
      e = [x for x in s.ext_edges(r) if not (x[0] == 'x' and abs(x[1] - s.ex['y0']) < 1e-6 and r is entry and sp.get('shopfront'))]
      if sp.get('shopfront') and r is entry: s.shopfront(r)
      s.windows(r, e)
  def glazed_back(s, R):
    """floor-to-ceiling glass on the back (y1) face of every lived-in room (Highward flats face open sky), with a
    glazed balcony door in the rooms named in balcony_rooms; the glass runs either side of the door"""
    sp = s.sp; y1 = s.ex['y1']; head = round(s.H - s.slab - 0.12, 3)
    for r in R:
      if r['type'] not in HABITABLE: continue
      x0, _, x1, _ = r['cell']; segs = [(x0 + 0.3, x1 - 0.3)]
      if r['type'] in sp.get('balcony_rooms', []):
        d = s.door(r['floor'], 'x', y1, x0, x1, r['id'], None, into=r['id'], where='mid', w=0.95, h=2.2, kind='balcony_door', margin=0.45)
        if d: segs = [x for s_ in segs for x in ((s_[0], min(s_[1], d['at'] - d['w'] / 2 - 0.25)), (max(s_[0], d['at'] + d['w'] / 2 + 0.25), s_[1])) if x[1] - x[0] > 0.8]
      for a_, b_ in segs:
        s.opens.append(dict(kind='curtain', floor=r['floor'], orient='x', c=y1, at=round((a_ + b_) / 2, 4), w=round(b_ - a_, 3), sill=0.05, head=head, rooms=[r['id'], None]))
  def shopfront(s, r):
    x0, _, x1, _ = r['cell']; dr = [o for o in s.opens if o['kind'] == 'front_door' and o['floor'] == r['floor']][0]
    for lo, hi in ((x0 + 0.4, dr['at'] - dr['w'] / 2 - 0.3), (dr['at'] + dr['w'] / 2 + 0.3, x1 - 0.4)):
      if hi - lo > 0.8:
        s.opens.append(dict(kind='shop_window', floor=r['floor'], orient='x', c=s.ex['y0'], at=round((lo + hi) / 2, 4), w=round(hi - lo, 3), sill=0.5, head=2.3, rooms=[r['id'], None]))
    r['glazing_m2'] = round(sum(o['w'] * (o['head'] - o['sill']) for o in s.opens if o['kind'] == 'shop_window' and o['rooms'][0] == r['id']), 2)

  def plan_hall(s):
    sp = s.sp; hw = sp.get('hall_w', 2.0 if s.N > 1 else 1.3); side = sp.get('hall_side', 'mid')
    span = s.ex['x1'] - s.ex['x0']
    hx = {'left': s.ex['x0'], 'mid': s.ex['x0'] + (span - hw) * sp.get('hall_at', 0.45), 'right': s.ex['x1'] - hw}[side]
    hx = round(hx, 3); hx1 = round(hx + hw, 3)
    # straight flight against the hall's right wall, starting clear of the front door swing
    risers = max(1, round(s.H / 0.18)); rise = s.H / risers; going = 0.25; sw = sp.get('stair_w', 0.9)
    y_s = s.ex['y0'] + s.te / 2 + 1.4; y_e = y_s + (risers - 1) * going + going
    sx1 = hx1 - s.thick('y', hx1)[0] / 2; sx0 = sx1 - sw
    if s.N > 1:
      if y_e + 1.0 > s.ex['y1'] - s.te / 2: raise ValueError('house too shallow for a straight stair: need D >= %.2f' % (y_e + 1.0 + s.te))
      if (sx1 - (hx + s.thick('y', hx)[0] / 2)) - sw < 0.85: raise ValueError('hall too narrow: stair %.2f + passage 0.85' % sw)
      for f in range(s.N - 1):
        s.stairs.append(dict(floor=f, x0=round(sx0, 3), x1=round(sx1, 3), y0=round(y_s, 3), y1=round(y_e, 3), risers=risers, rise=round(rise, 4),
                             going=going, z0=f * s.H, z1=(f + 1) * s.H, dir='+y', bottom=[round((sx0 + sx1) / 2, 3), round(y_s - 0.45, 3), f * s.H],
                             top=[round((sx0 + sx1) / 2, 3), round(y_e + 0.45, 3), (f + 1) * s.H]))
    for f in range(s.N):
      prog = sp['floors'][f]
      left = [p for p in prog if p.startswith('L/')]; right = [p for p in prog if p.startswith('R/')]
      if not left and not right:   # split by weight, heavier side gets more rooms
        left, right = prog[0::2], prog[1::2]
      hall = s.add_room(f, 'f%d_hall' % f, 'hall' if f == 0 else 'landing', (hx, s.ex['y0'], hx1, s.ex['y1']))
      for grp, (a, b), sd in ((left, (s.ex['x0'], hx), 'L'), (right, (hx1, s.ex['x1']), 'R')):
        if b - a < 1.5: continue
        names = [p.split('/')[-1] for p in grp]; ws = [float(n.split(':')[1]) if ':' in n else 1.0 for n in names]; names = [n.split(':')[0] for n in names]
        ys = [s.ex['y0']]; tot = sum(ws); sp_ = s.ex['y1'] - s.ex['y0']
        for w in ws[:-1]: ys.append(round(ys[-1] + sp_ * w / tot, 3))
        ys.append(s.ex['y1'])
        for i, n in enumerate(names):
          r = s.add_room(f, 'f%d_%s%d_%s' % (f, sd, i, n), n, (a, ys[i], b, ys[i + 1]))
          o, c, lo, hi = s.shared(r, hall)
          # right-side doors can't open onto the stair: only in front of its foot or beyond its head
          if sd == 'R' and s.stairs:
            zones = [(lo, min(hi, y_s - 0.05)), (max(lo, y_e + 0.05), hi)]
            zones = [z for z in zones if z[1] - z[0] >= s.dw + 0.4]
            if not zones: raise ValueError('room %s has no door spot clear of the stair' % r['id'])
            lo, hi = max(zones, key=lambda z: z[1] - z[0])
          if f == 0 and sd == 'L':   # the front and back doors hinge on the left and swing along the hall's left wall
            lo, hi = max(lo, s.ex['y0'] + s.te / 2 + (sp.get('front_door_w') or s.dw) + 0.2), min(hi, s.ex['y1'] - s.te / 2 - s.dw - 0.2)
          where = 'lo' if (lo + hi) / 2 < (s.ex['y0'] + s.ex['y1']) / 2 else 'hi'
          s.door(f, o, c, lo, hi, r['id'], hall['id'], into=r['id'], where=where, margin=0.2)
          s.windows(r, s.ext_edges(r))
      if f == 0:
        s.door(0, 'x', s.ex['y0'], hx, hx1, None, hall['id'], into=hall['id'], where=('lo' if s.stairs else 'mid'), w=sp.get('front_door_w'),
               h=sp.get('front_door_h'), kind='front_door', margin=0.15)
        back = sp.get('back_door', True)
        if back: s.door(0, 'x', s.ex['y1'], hx, hx1, hall['id'], None, into=hall['id'], where='lo', kind='back_door', margin=0.15)
      else:
        s.windows(hall, [e for e in s.ext_edges(hall) if abs(e[1] - s.ex['y1']) < 1e-6])
    for st in [x for x in s.stairs if x['floor'] == 0]:   # under-stair cupboard: the low wedge under the flight is a real store in every such house
      s.slots.append(dict(room='f%d_hall' % st['floor'], kind='under_stair_store', box=[st['x0'] + 0.05, st['y1'] - 1.55, st['x1'] - 0.05, st['y1'] - 0.35, 1.1], face='-x', uses=['open', 'store'], fixed=True))

  def plan_core(s):
    """corridor along x at mid depth; stair core (dog-leg) at the x0 end; units both sides of the corridor"""
    sp = s.sp; cw = sp.get('corridor_w', 1.6); core_w = sp.get('core_w', 3.0); ym = (s.ex['y0'] + s.ex['y1']) / 2
    cy0, cy1 = round(ym - cw / 2, 3), round(ym + cw / 2, 3); kx = round(s.ex['x0'] + core_w, 3)
    risers = max(2, round(s.H / 0.175)); risers += risers % 2; rise = s.H / risers; going = 0.27; half = risers // 2
    run = (half - 1) * going + going
    for f in range(s.N):
      prog = sp['floors'][min(f, len(sp['floors']) - 1)]
      core = s.add_room(f, 'f%d_core' % f, 'stair_core', (s.ex['x0'], s.ex['y0'], kx, s.ex['y1']))
      corr = s.add_room(f, 'f%d_corridor' % f, 'corridor', (kx, cy0, s.ex['x1'], cy1))
      o, c, lo, hi = s.shared(core, corr); s.door(f, o, c, lo, hi, core['id'], corr['id'], into=corr['id'], where='mid', margin=0.1, w=1.0)
      units = [u for u in prog]; nside = max(1, (len(units) + 1) // 2)
      for sd, (ya, yb), grp in (('S', (s.ex['y0'], cy0), units[:nside]), ('N', (cy1, s.ex['y1']), units[nside:])):
        if not grp: continue
        xs = [kx]; tot = len(grp); span = s.ex['x1'] - kx
        for i in range(tot - 1): xs.append(round(xs[-1] + span / tot, 3))
        xs.append(s.ex['x1'])
        for i, u in enumerate(grp):
          sub = sp.get('units', {}).get(u)
          if not sub:
            r = s.add_room(f, 'f%d_%s%d_%s' % (f, sd, i, u), u, (xs[i], ya, xs[i + 1], yb))
            o, c, lo, hi = s.shared(r, corr); s.door(f, o, c, lo, hi, r['id'], corr['id'], into=r['id'], where='mid', margin=0.3)
            s.windows(r, s.ext_edges(r)); continue
          # a dwelling: its own rooms side by side, each reaching the outside wall (daylight), front door from the corridor
          # into the first (living) room, doors between neighbours; mirrored on alternate units so bathrooms pair up
          ws = [float(p.split(':')[1]) if ':' in p else 1.0 for p in sub]; nm = [p.split(':')[0] for p in sub]
          if i % 2: ws, nm = ws[::-1], nm[::-1]
          bx = [xs[i]]; tot = sum(ws)
          for w_ in ws[:-1]: bx.append(round(bx[-1] + (xs[i + 1] - xs[i]) * w_ / tot, 3))
          bx.append(xs[i + 1]); R_ = []
          for k, n in enumerate(nm):
            R_.append(s.add_room(f, 'f%d_%s%d_%s_%d' % (f, sd, i, n, k), n, (bx[k], ya, bx[k + 1], yb), unit='f%d_%s%d' % (f, sd, i)))
          liv = next(r for r in R_ if r['type'] == nm[0 if not i % 2 else -1]) if False else next(r for r in R_ if r['type'] == 'living')
          o, c, lo, hi = s.shared(liv, corr); s.door(f, o, c, lo, hi, liv['id'], corr['id'], into=liv['id'], where='mid', margin=0.3, kind='flat_door', w=0.95)
          for a, b in zip(R_, R_[1:]):
            # mirrored units (every second flat) must mirror their doors too: between two inner rooms the leaf swings into
            # the one further from the living room (the bathroom off a bedroom). 'else b' sent it into the bedroom on
            # mirrored units, and with the placement below both leaves swept the corridor end of the bedroom; on a narrow
            # block (apartment block seed 2, 2.55 m bedrooms) the bed no longer fitted anywhere (14 beds unplaced, 15 Dec).
            o, c, lo, hi = s.shared(a, b); far_ = lambda r_: abs(R_.index(r_) - R_.index(liv))
            inner = b if a is liv else a if b is liv else (a if far_(a) > far_(b) else b)
            # the living-room door sits at the outer-wall end ('lo' on the S side); 'a is liv' missed it on mirrored units
            # (living last), which put both leaves at the corridor end of the bedroom
            s.door(f, o, c, lo, hi, a['id'], b['id'], into=inner['id'], where='lo' if (liv in (a, b)) == (sd == 'S') else 'hi', w=0.85, margin=0.25)
          if sp.get('balconies') and f >= 1:   # living room opens onto a balcony through a glazed door (swings in)
            e_ = [e for e in s.ext_edges(liv) if e[0] == 'x']
            if e_:
              o, c, lo, hi = max(e_, key=lambda e: e[3] - e[2])
              s.door(f, o, c, lo, hi, liv['id'], None, into=liv['id'], where='hi' if (i % 2) else 'lo', w=0.9, h=2.15, kind='balcony_door', margin=0.45)
          for r in R_: s.windows(r, s.ext_edges(r))
      s.windows(core, [e for e in s.ext_edges(core) if e[0] == 'y'])
      if f == 0:
        s.door(0, 'x', s.ex['y0'], s.ex['x0'], kx, None, core['id'], into=core['id'], where='mid', w=sp.get('front_door_w', 1.2), kind='front_door', margin=0.2)
      if f < s.N - 1:   # dog-leg: flight 1 up along +y on the east half, half landing at the far end, flight 2 back down on the west half
        cx0 = s.ex['x0'] + s.te / 2; cx1 = kx - s.ti / 2; mid = (cx0 + cx1) / 2; y_s = cy0 - 0.2; land = 1.2
        y_s = s.ex['y1'] - s.te / 2 - land - run
        s.stairs.append(dict(floor=f, kind='dogleg', x0=round(cx0, 3), x1=round(cx1, 3), mid=round(mid, 3), y0=round(y_s, 3), y1=round(y_s + run, 3), land=land,
                             risers=risers, rise=round(rise, 4), going=going, z0=f * s.H, z1=(f + 1) * s.H,
                             bottom=[round((mid + cx1) / 2, 3), round(y_s - 0.45, 3), f * s.H], top=[round((cx0 + mid) / 2, 3), round(y_s - 0.45, 3), (f + 1) * s.H]))

  # ---- item slots: pack each room's things along free wall runs, away from door swings, stairs and low windows
  def furnish(s):
    era = s.sp.get('era', 'V'); kits = s.sp.get('rooms', {})
    for r in s.rooms:
      want = kits.get(r['type'])
      if not want: continue
      x0, y0, x1, y1 = r['clear']; f = r['floor']; blocked = []; rad_c = []
      for op in s.opens:
        if op['floor'] != f or r['id'] not in op['rooms']: continue
        lo, hi = op['at'] - op['w'] / 2 - 0.1, op['at'] + op['w'] / 2 + 0.1
        if op['kind'] in ('door', 'front_door', 'back_door', 'flat_door', 'balcony_door'):
          dep = op['w'] + 0.2 if op.get('into') == r['id'] or op['kind'] != 'door' else 0.9
          blocked.append(s._zone(op, lo, hi, dep, r, h=0))   # nothing stands in a door's swing
        else:
          blocked.append(s._zone(op, lo, hi, op['w'] + 0.15 if op['kind'] == 'shutter' else 0.25, r, h=op['sill']))   # under a window: only things lower than the sill; an inward shutter sweeps a leaf-wide quarter circle (potter's house 12 Dec: shelves in its swing)
          # 13 Dec: a hot-water radiator under each window of a heated room, era V-VII (real rooms have one; ours had bare
          # walls and detail z -1.5..-3.4 on every interior). Nothing stands in front of it (zone h=0).
          if os.environ.get('RADIATORS', '1') != '0' and era in ('V', 'VI', 'VII') and r['type'] in RADIATOR_ROOMS and op['kind'] in ('casement', 'sash') and op['sill'] >= 0.7:
            rw = round(min(op['w'] - 0.1, 1.4), 3); ztop = round(min(0.75, op['sill'] - 0.1), 3)
            if rw >= 0.4: rad_c.append((op, rw, ztop))
      rads, rzones = [], []
      for op, rw, ztop in rad_c:   # never where a door leaf swings (e5: four leaves hit radiators beside their hinges)
        foot = s._zone(op, op['at'] - rw / 2 - 0.1, op['at'] + rw / 2 + 0.1, 0.12, r, h=0)
        doors_ = [s._zone(o2, o2['at'] - o2['w'] / 2 - 0.1, o2['at'] + o2['w'] / 2 + 0.1, o2['w'] + 0.25, r, h=0) for o2 in s.opens
                  if o2['floor'] == f and r['id'] in o2['rooms'] and o2['kind'] in ('door', 'front_door', 'back_door', 'flat_door', 'balcony_door')]
        if any(s._ov(foot, d_) for d_ in doors_): continue
        rzones.append(s._zone(op, op['at'] - rw / 2 - 0.05, op['at'] + rw / 2 + 0.05, 0.25, r, h=0))
        rads.append(dict(kind='radiator', room=r['id'], floor=f, orient=op['orient'], at=op['at'], w=rw, z0=0.15, z1=ztop,
                         face_lo=bool(abs(op['c'] - (r['cell'][1] if op['orient'] == 'x' else r['cell'][0])) < 1e-6)))
      for st in s.stairs:
        if st['floor'] == f or st['floor'] == f - 1: blocked.append((st['x0'] - 0.1, st['y0'] - 0.9, st['x1'] + 0.1, st['y1'] + 0.9, 0))
      best = None
      e_ = s._walk_share(r, []) if ('all' in WALK_ROOMS or '%s:%s' % (s.sp.get('room_kit'), r['type']) in WALK_ROOMS) else 0.0
      walk_min = min(WALK_MIN, e_ - 0.05) if e_ >= 0.5 else None   # rooms an empty walk can't judge (odd shapes) keep the old packing
      for use_r in ((True, False) if rads else (False,)):   # radiators only where the room's furniture still fits (small open-plan flat kitchens need that wall)
        bl_ = blocked + (rzones if use_r else [])
        for attempt in range(40):   # several packings; keep the first that fits everything (else the fullest)
          placed, miss = [], []; s._attempt = attempt
          for kind in want:
            n = 1; opt = kind.endswith('?'); kind = kind.rstrip('?')   # 'kind?' = only if the room has space (small open-plan flats)
            if '*' in kind: kind, n = kind.split('*'); n = int(n)
            for _ in range(n):
              sl = s._place(r, kind, bl_, placed)
              if sl and walk_min is not None and s._walk_share(r, placed + [sl]) < walk_min: sl = None   # it would shut people out of the room: try the next packing, else leave it out
              if sl: placed.append(sl)
              elif not opt: miss.append(kind)
          if best is None or len(miss) < len(best[1]): best = (placed, miss, use_r)
          if not miss: break
        if not best[1]: break
      if best[2]: s.fixtures += rads
      s.slots += best[0]
      if best[1]: r['unplaced'] = best[1]
  def _walk_share(s, r, placed):
    """15 Dec sparse rooms: share of a room's floor a person still walks to from its doors with these things in it, the
    way qa/building_gate.py 'reach' judges it (0.1 m grid, 0.25 m body, anything 5 cm or taller blocks, door leaves
    open 90 degrees into the room they swing into). The dressed e3 shop shut its customer side: a grain bin closed the
    gap past the counter's back end and the door leaf the one past its front (reach 0.11, the gate wants 0.5)."""
    import numpy as np
    # The gate's grid starts 1.5 m outside the building's bounding box, so its phase moves whenever anything outside
    # moves (b3 early exteriors' thatch eave shifted it 3-8 cm and shut the dressed e2 cottage main room at 0.49).
    # Judge the worst of several grid phases so the margin holds whatever the shell does.
    # Seeds: only the doors a person reaches without crossing this room. The gate walks in from the front door; the
    # e2 cottage's sleep room opens only off the main room, so seeding at its door counted the main room's back half
    # as reached when nothing joined it to the front door (b3 round 2: gate 0.49 where the guard said 0.6).
    via = s._reached_without(r['id'])
    if not any(op['floor'] == r['floor'] and r['id'] in op['rooms'] and op['sill'] <= 0.05 and
               ([x if x is not None else 'out' for x in op['rooms'] if x != r['id']] or ['out'])[0] in via for op in s.opens):
      via = None   # reached only by a stair inside it, or nothing joins it to the outside: every door seeds, as before
    return min(s._walk_share1(r, placed, px, py, via) for px, py in WALK_PHASES)
  def _reached_without(s, rid):
    edges = {}
    def link(a, b): edges.setdefault(a, set()).add(b); edges.setdefault(b, set()).add(a)
    for op in s.opens:
      if op['sill'] > 0.05 or len(op['rooms']) != 2: continue
      a, b = [x if x is not None else 'out' for x in op['rooms']]; link(a, b)
    for st in s.stairs:
      sb = (st['x0'], st['y0'], st['x1'], st['y1'])
      lo_ = [q['id'] for q in s.rooms if q['floor'] == st['floor'] and s._ov(sb, q['clear'])]
      hi_ = [q['id'] for q in s.rooms if q['floor'] == st['floor'] + 1 and s._ov(sb, q['clear'])]
      for a in lo_:
        for b in hi_: link(a, b)
    seen, todo = {'out'}, ['out']
    while todo:
      for n in edges.get(todo.pop(), ()):
        if n != rid and n not in seen: seen.add(n); todo.append(n)
    return seen
  def _walk_share1(s, r, placed, px, py, via=None):
    import numpy as np
    x0, y0, x1, y1 = r['clear']; f = r['floor']; RAD, ST = 0.25, 0.1
    xs = np.arange(x0 + px, x1, ST); ys = np.arange(y0 + py, y1, ST)
    if len(xs) < 2 or len(ys) < 2: return 1.0
    X, Y = np.meshgrid(xs, ys)
    free = (X - x0 >= RAD - 1e-6) & (x1 - X >= RAD - 1e-6) & (Y - y0 >= RAD - 1e-6) & (y1 - Y >= RAD - 1e-6)
    def box_d(b): return np.hypot(np.maximum(0, np.maximum(b[0] - X, X - b[2])), np.maximum(0, np.maximum(b[1] - Y, Y - b[3])))
    seeds = np.zeros_like(free)
    for p in placed:
      if p.get('on') or p['kind'] in FLAT or p['box'][4] < 0.05: continue
      free &= box_d(p['box']) >= RAD
    for st in s.stairs:
      if st['floor'] in (f, f - 1): free &= box_d((st['x0'], st['y0'], st['x1'], st['y1'])) >= RAD
    for op in s.opens:
      if op['floor'] != f or r['id'] not in op['rooms'] or op['sill'] > 0.05: continue
      oth = [x if x is not None else 'out' for x in op['rooms'] if x != r['id']] or ['out']
      seed_ok = via is None or oth[0] in via
      lo_side = abs(op['c'] - (r['cell'][1] if op['orient'] == 'x' else r['cell'][0])) < 1e-6; sg = 1 if lo_side else -1
      edge = (y0 if lo_side else y1) if op['orient'] == 'x' else (x0 if lo_side else x1)
      a0, a1 = op['at'] - op['w'] / 2, op['at'] + op['w'] / 2
      if op.get('into') == r['id'] or op['kind'] != 'door':   # the open leaf: a board from the hinge, one leaf wide, into the room
        hg = a0 if op.get('hinge', 'lo') == 'lo' else a1; e2 = edge + sg * op['w']
        lb = (hg - 0.03, min(edge, e2), hg + 0.03, max(edge, e2)) if op['orient'] == 'x' else (min(edge, e2), hg - 0.03, max(edge, e2), hg + 0.03)
        free &= box_d(lb) >= RAD
      zone = (a0, min(edge, edge + sg * 0.45), a1, max(edge, edge + sg * 0.45)) if op['orient'] == 'x' else (min(edge, edge + sg * 0.45), a0, max(edge, edge + sg * 0.45), a1)
      if seed_ok: seeds |= box_d(zone) <= 1e-9
    R = seeds & free
    if not R.any(): return 1.0 if not seeds.any() else 0.0
    while True:
      N = R.copy(); N[1:] |= R[:-1]; N[:-1] |= R[1:]; N[:, 1:] |= R[:, :-1]; N[:, :-1] |= R[:, 1:]; N &= free
      if (N == R).all(): break
      R = N
    return float(R.sum()) / max(1, int(free.sum()))
  def _zone(s, op, lo, hi, dep, r, h):
    x0, y0, x1, y1 = r['clear']
    if op['orient'] == 'x':
      return (lo, y0, hi, y0 + dep, h) if abs(op['c'] - r['cell'][1]) < 1e-6 else (lo, y1 - dep, hi, y1, h)
    return (x0, lo, x0 + dep, hi, h) if abs(op['c'] - r['cell'][0]) < 1e-6 else (x1 - dep, lo, x1, hi, h)
  @staticmethod
  def _ov(a, b, pad=0.0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad
  def _place(s, r, kind, blocked, placed):
    for k_ in kind.split('/'):   # 'bed_double/bed_single': the first that fits (small flats)
      for mode in ITEM[k_][3].split('|'):
        sl = s._place1(r, k_, blocked, placed, mode)
        if sl: return sl
    return None
  def _place1(s, r, kind, blocked, placed, mode):
    w, d, h, _ = ITEM[kind]; x0, y0, x1, y1 = r['clear']; rid = r['id']
    def ok(box, clear_front=None, skip=None):
      if box[0] < x0 - 1e-6 or box[1] < y0 - 1e-6 or box[2] > x1 + 1e-6 or box[3] > y1 + 1e-6: return False
      for b in blocked:
        if s._ov(box, b) and h > b[4]: return False
      for p in placed:
        if skip is not None and p is skip: continue
        if p['kind'] in FLAT or kind in FLAT: continue
        if p['kind'] in ('dining_chair', 'office_chair', 'log_stool', 'anvil') and kind in ('dining_chair', 'office_chair', 'log_stool', 'anvil'):
          if s._ov(box, p['box'], 0.05): return False
        elif s._ov(box, p['box'], 0.02): return False
        if clear_front and s._ov(clear_front, p['box']) and not p['kind'].startswith(('dining_chair', 'office_chair')): return False
      return True
    def mk(box, face, **kw): return dict(room=rid, kind=kind, box=[round(v, 3) for v in box] + [h], face=face, uses=USE.get(kind, []), **kw)
    if mode.startswith('on:'):
      def _on(p_, q_): bb_ = p_['box']; cx_, cy_ = (q_['box'][0] + q_['box'][2]) / 2, (q_['box'][1] + q_['box'][3]) / 2; return bb_[0] < cx_ < bb_[2] and bb_[1] < cy_ < bb_[3]   # q sits on host p
      # 13 Dec decor: several things share a top (coffee machine + dish rack + jars on one counter): slide along the
      # host's long side to the nearest free spot on its top; still one of each kind per host (stacked computers)
      for host in [p for p in placed if p['kind'] == mode[3:] and not any(q['kind'] == kind and q.get('on') == mode[3:] and _on(p, q) for q in placed)]:
        b = host['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        ww, dd = (d, w) if host['face'] in ('+x', '-x') else (w, d)   # turn with the host (a TV on a unit along a y wall)
        if host['face'] not in ('+x', '-x', '+y', '-y'): ww, dd = (max(w, d), min(w, d)) if (b[2] - b[0]) >= (b[3] - b[1]) else (min(w, d), max(w, d))   # free-standing host: long side along its long side (runner ran across the table, 13 Dec)
        others = [] if kind == 'table_runner' else [q['box'] for q in placed if q.get('on') == host['kind'] and _on(host, q) and q['kind'] != 'table_runner']   # things stand ON a runner
        alx = (b[2] - b[0]) >= (b[3] - b[1])
        # 15 Dec decor: when the middle row along the top is full, try a row toward each long edge (a laid table holds
        # board, bowl, jug and lamp in two loose rows, not one line); the middle row is tried first, so rooms that fitted
        # before place exactly as before
        q = ((b[3] - b[1]) if alx else (b[2] - b[0])) / 2 - dd_side(ww, dd, alx) / 2 - 0.03
        for row in ((0.0, -q, q) if q > 0.04 else (0.0,)):
          for k in sorted(range(-40, 41), key=abs):
            ox, oy = (k * 0.05, row) if alx else (row, k * 0.05)
            bx = (cx + ox - ww / 2, cy + oy - dd / 2, cx + ox + ww / 2, cy + oy + dd / 2)
            if bx[0] < b[0] - 1e-3 or bx[1] < b[1] - 1e-3 or bx[2] > b[2] + 1e-3 or bx[3] > b[3] + 1e-3:
              if k == 0 and row == 0.0 and not others: pass   # an item wider than its host's top (a TV on a unit) still sits centred, as before
              else: continue
            if any(s._ov(bx, o_, 0.02) for o_ in others): continue
            return mk(bx, host['face'], z=TOP.get(host['kind'], b[4]), on=host['kind'])
      return None
    if mode.startswith('under:'):   # centred under the host, long sides together; clear of door swings, inside the room
      host = next((p for p in placed if p['kind'] == mode[6:]), None)
      if not host: return None
      b = host['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
      ww, dd = (w, d) if (b[2] - b[0]) >= (b[3] - b[1]) else (d, w)
      offs = sorted(((i * 0.1, j * 0.1) for i in range(-8, 9) for j in range(-8, 9)), key=lambda o: math.hypot(*o))   # never scaled: slide it
      for ox, oy in offs:
        bx = (cx + ox - ww / 2, cy + oy - dd / 2, cx + ox + ww / 2, cy + oy + dd / 2)
        if not s._ov(bx, b): continue   # must still be under the host
        if bx[0] < x0 or bx[1] < y0 or bx[2] > x1 or bx[3] > y1: continue
        if any(s._ov(bx, z_) and z_[4] == 0 for z_ in blocked): continue
        return mk(bx, 'all', by=host['kind'])
      return None
    if mode.startswith('hang'):
      return s._hang(r, kind, mode, blocked, placed, mk, w, d, h)
    if mode.startswith(('around:', 'front:', 'near:')):
      hosts = sorted([p for p in placed if p['kind'] == mode.split(':')[1]], key=lambda p: sum(1 for q in placed if q.get('by_id') == id(p)))
      for host in hosts:
        sl = s._near(r, kind, mode, host, placed, ok, mk, w, d)
        if sl: sl['by_id'] = id(host); return sl
      return None
    if mode == 'centre':
      cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
      cands = []
      for rot in ((x1 - x0) < (y1 - y0), (x1 - x0) >= (y1 - y0)):
        ww, dd = (d, w) if rot else (w, d)
        for i in range(-12, 13):
          for j in range(-12, 13):
            cands.append((math.hypot(i, j) + (0.5 if rot != ((x1 - x0) < (y1 - y0)) else 0), cx + i * 0.2, cy + j * 0.2, ww, dd))
      jit = min(getattr(s, '_attempt', 0), 20) * 0.15   # later packings let centre items (hearth) drift off dead centre: a 1.4x1.75 fire ring in the
      if jit: cands = [(c_[0] + s.rnd.uniform(0, jit),) + c_[1:] for c_ in cands]   # middle of a 3.6 m room left no wall run for the chest (era II tests 13 Dec)
      for _, px, py, ww, dd in sorted(cands):
        bx = (px - ww / 2, py - dd / 2, px + ww / 2, py + dd / 2)
        if ok(bx, (bx[0] - 0.6, bx[1] - 0.6, bx[2] + 0.6, bx[3] + 0.6)): return mk(bx, 'all')
      return None
    # wall modes: try each wall of the room, sliding along it in 0.1 m steps
    off = float(mode.split(':')[1]) if mode.startswith('wall_off') else 0.0
    walls = [('-y', y0), ('+y', y1), ('-x', x0), ('+x', x1)]; s.rnd.shuffle(walls)
    for face_wall, c in walls:
      along_x = face_wall in ('-y', '+y'); a0, a1 = (x0, x1) if along_x else (y0, y1)
      ww, dd = (w, d) if mode != 'wall_head' else (w, d)
      fd = 0.55 if mode == 'wall_head' else 0.75   # beds: a 0.55 m walk past the foot is normal in a small bedroom (13 Dec: household beds grew to 2.14-2.19 m with duvet overhang + 1.12 m headboards that no longer fit under a sill)
      face = {'-y': '+y', '+y': '-y', '-x': '+x', '+x': '-x'}[face_wall]
      steps = int(max(0, (a1 - a0 - ww)) / 0.1) + 1
      order = list(range(steps)); s.rnd.shuffle(order)
      for k in order:
        a = a0 + k * 0.1
        if along_x:
          ya = c + off if face_wall == '-y' else c - off - dd
          box = (a, ya, a + ww, ya + dd)
          front = (a, ya + dd, a + ww, ya + dd + fd) if face_wall == '-y' else (a, ya - fd, a + ww, ya)
        else:
          xa = c + off if face_wall == '-x' else c - off - dd
          box = (xa, a, xa + dd, a + ww)
          front = (xa + dd, a, xa + dd + fd, a + ww) if face_wall == '-x' else (xa - fd, a, xa, a + ww)
        if ok(box, front) and ok(front): return mk(box, face)
    return None

  def _hang(s, r, kind, mode, blocked, placed, mk, w, d, h):
    # a wall item: back on a wall face, centre at eye level (1.5 m), lifted clear of anything standing below it; never over a
    # door/window (or a door's swing) and never where the top would come within 0.25 m of the ceiling
    x0, y0, x1, y1 = r['clear']; ztop = s.H - s.slab - 0.25; prefer = mode.split(':')[1].split(',') if ':' in mode else []
    def top_below(bx):
      t_ = 0.0
      for p in placed:
        if p['kind'] in FLAT: continue
        pb = p['box']
        if s._ov(bx, (pb[0], pb[1], pb[2], pb[3]), 0.0): t_ = max(t_, pb[4] + p.get('z', 0))
      return t_
    def try_at(face_wall, a):
      along_x = face_wall in ('-y', '+y'); c = {'-y': y0, '+y': y1, '-x': x0, '+x': x1}[face_wall]
      if along_x:
        if a - w / 2 < x0 + 0.1 or a + w / 2 > x1 - 0.1: return None
        ya = c if face_wall == '-y' else c - d; box = (a - w / 2, ya, a + w / 2, ya + d); reach = (box[0], min(ya, c - 0.6), box[2], max(ya + d, c + 0.6))
      else:
        if a - w / 2 < y0 + 0.1 or a + w / 2 > y1 - 0.1: return None
        xa = c if face_wall == '-x' else c - d; box = (xa, a - w / 2, xa + d, a + w / 2); reach = (min(xa, c - 0.6), box[1], max(xa + d, c + 0.6), box[3])
      if any(s._ov(box, z_, 0.12) for z_ in blocked): return None
      if kind in ROW_HUNG and any(p['kind'] in ROW_HUNG and s._ov(box, p['box'], 0.03) for p in placed): return None   # bunches side by side on one peg rail, never one over another
      zb = max(1.5 - h / 2, top_below(reach) + 0.15)
      if zb + h > ztop: return None
      return mk(box, {'-y': '+y', '+y': '-y', '-x': '+x', '+x': '-x'}[face_wall], z=round(zb, 3), mount='wall')
    def wall_of(p):   # wall a placed item backs onto (its face is the side people use: the wall is opposite)
      return {'+y': '-y', '-y': '+y', '+x': '-x', '-x': '+x'}.get(p['face'])
    for k_ in prefer:
      for p in [p for p in placed if p['kind'] == k_]:
        wf = wall_of(p)
        if not wf: continue
        b = p['box']; a = (b[0] + b[2]) / 2 if wf in ('-y', '+y') else (b[1] + b[3]) / 2
        for da in ((0.0, -0.24, 0.24, -0.48, 0.48) if kind in ROW_HUNG else (0.0,)):   # 15 Dec: a row of drying bunches over the hearth or counter
          sl = try_at(wf, a + da)
          if sl: return sl
    walls = ['-y', '+y', '-x', '+x']; s.rnd.shuffle(walls)
    for wf in walls:
      a0, a1 = (x0, x1) if wf in ('-y', '+y') else (y0, y1); mid = (a0 + a1) / 2
      for k in sorted(range(int((a1 - a0) / 0.1) + 1), key=lambda k: abs(a0 + k * 0.1 - mid)):
        sl = try_at(wf, a0 + k * 0.1)
        if sl: return sl
    return None
  def _near(s, r, kind, mode, host, placed, ok, mk, w, d):
    b = host['box']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2; hw_, hd_ = (b[2] - b[0]) / 2, (b[3] - b[1]) / 2
    cand = []
    if mode.startswith('around:'):
      for k in (-1, 1):
        for fx in ((-0.25, 0.25) if hw_ * 2 < 2 else (-0.33, 0, 0.33)):
          if hw_ >= hd_: cand.append(((cx + fx * hw_ * 2, cy + k * (hd_ + d / 2 - 0.05)), '-y' if k > 0 else '+y'))
          else: cand.append(((cx + k * (hw_ + d / 2 - 0.05), cy + fx * hd_ * 2), '-x' if k > 0 else '+x'))
      for k in (-1, 1):   # one at each end of the table
        if hw_ >= hd_: cand.append(((cx + k * (hw_ + d / 2 - 0.05), cy), '-x' if k > 0 else '+x'))
        else: cand.append(((cx, cy + k * (hd_ + d / 2 - 0.05)), '-y' if k > 0 else '+y'))
    else:
      faces = [host['face']] if host['face'] != 'all' else ['+x', '-x', '+y', '-y']
      for hf in faces:
        off = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}[hf]
        for g in (0.45, 0.7, 1.0):
          cand.append(((cx + off[0] * (hw_ + g), cy + off[1] * (hd_ + g)), {'+x': '-x', '-x': '+x', '+y': '-y', '-y': '+y'}[hf]))
    for (px, py), face in cand:
      bx = (px - d / 2, py - w / 2, px + d / 2, py + w / 2) if face in ('+x', '-x') else (px - w / 2, py - d / 2, px + w / 2, py + d / 2)
      if ok(bx, skip=host if mode.startswith('around:') else None): return mk(bx, face, by=host['kind'])
    return None
  def solve(s):
    {'row': s.plan_row, 'hall': s.plan_hall, 'core': s.plan_core}[s.sp.get('plan', 'hall')]()
    s.build_walls(); s.furnish()
    for sl in s.slots: sl.pop('by_id', None)
    return dict(id=s.sp['id'], era=s.sp.get('era'), type=s.sp.get('type'), W=s.W, D=s.D, storeys=s.N, storey_h=s.H, slab=s.slab, wall_ext=s.te,
                wall_int=s.ti, rooms=s.rooms, walls=s.walls, opens=s.opens, stairs=s.stairs, slots=s.slots, fixtures=s.fixtures,
                unplaced={r['id']: r['unplaced'] for r in s.rooms if r.get('unplaced')})

def vary(sp, seed):
  """seed 1 = the spec as written; other seeds: footprint +-vary (default 8%), storey count within 'storeys_range',
  and one of the kit's 'variants' (colour/material swaps), so a street of the same type never repeats"""
  if seed <= 1: return sp
  r = random.Random(seed * 7919); sp = json.loads(json.dumps(sp)); v = sp.get('vary', 0.08)
  sp['W'] = round(sp['W'] * (1 + r.uniform(-v, v)), 1); sp['D'] = round(sp['D'] * (1 + r.uniform(-v * 0.6, v)), 1)
  if sp.get('storeys_range'):
    a, b = sp['storeys_range']; n = r.randint(a, b); n = 12 if n == 13 else n   # never 13 (owner rule)
    if n != sp['storeys']: sp['floors'] = (sp['floors'] + [sp['floors'][-1]] * n)[:n]; sp['storeys'] = n
  vs = sp.get('kit_def', {}).get('variants')
  if vs: sp['kit_def'] = dict(sp['kit_def'], **vs[r.randrange(len(vs))]); sp['kit_def']['variant_seed'] = seed
  return sp
def load(path, bid):
  d = json.load(open(path)); base = d.get('defaults', {})
  sp = next(b for b in d['buildings'] if b['id'] == bid); out = dict(base); out.update(sp)
  if 'kit' in sp: k = dict(d['kits'][sp['kit']]); k.update(sp.get('kit_over', {})); out['kit_def'] = k
  out['rooms'] = {**d.get('room_kits', {}).get(sp.get('room_kit', ''), {}), **sp.get('rooms', {})}
  return out
if __name__ == '__main__':
  sp = load(sys.argv[1], sys.argv[2]); p = Plan(sp, int(sys.argv[3]) if len(sys.argv) > 3 else 1).solve()
  print(json.dumps(p, indent=1))
